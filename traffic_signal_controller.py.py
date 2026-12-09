import os
import cv2
import numpy as np
import time
from ultralytics import YOLO

# 1. Load standard YOLOv8 model
model = YOLO("yolov8n.pt")

# Weightage system: cycle-1, bike/scooter-2, car/auto-3, bus-4, lorry/truck-5
WEIGHT_MAP = {
    "bicycle": 1,
    "motorcycle": 2,
    "car": 3,
    "bus": 4,
    "truck": 5
}

# 2. Automatic Video Path Finder (Searches current folder, Downloads, and Desktop)
video_filename = "_MConverter.eu_Gemini_Generated_Image_95vevf95vevf95ve (1).mp4"
user_home = os.path.expanduser("~")
search_folders = [
    os.getcwd(),
    os.path.join(user_home, "Downloads"),
    os.path.join(user_home, "OneDrive", "Desktop"),
    os.path.join(user_home, "Desktop"),
]

video_path = None
for folder in search_folders:
    candidate = os.path.join(folder, video_filename)
    if os.path.exists(candidate):
        video_path = candidate
        break

# If still not found by exact name, open a file selection dialog
if video_path is None:
    try:
        import tkinter as tk
        from tkinter import filedialog
        root = tk.Tk()
        root.withdraw()
        print(f"'{video_filename}' not found in default folders. Please select your video file...")
        video_path = filedialog.askopenfilename(
            title="Select Traffic Video File",
            filetypes=[("Video Files", "*.mp4 *.avi *.mov *.mkv"), ("All Files", "*.*")]
        )
        root.destroy()
    except Exception:
        video_path = video_filename

if not video_path or not os.path.exists(video_path):
    print(f"Error: Unable to locate video file. Searched in: {search_folders}")
    exit()

print(f"Loaded video from: {video_path}")
cap = cv2.VideoCapture(video_path)

if not cap.isOpened():
    print(f"Error: Unable to open video source at {video_path}")
    exit()

# Get video resolution
frame_w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
frame_h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
if frame_w == 0 or frame_h == 0:
    frame_w, frame_h = 1920, 1080

# 3. Four Approaches Polygon ROIs
four_ways = {
    "Way 1 (Top-Left)": np.array([
        [int(0.00 * frame_w), int(0.12 * frame_h)],
        [int(0.24 * frame_w), int(0.10 * frame_h)],
        [int(0.38 * frame_w), int(0.44 * frame_h)],
        [int(0.12 * frame_w), int(0.55 * frame_h)],
        [int(0.00 * frame_w), int(0.45 * frame_h)]
    ], np.int32),

    "Way 2 (Top-Right)": np.array([
        [int(0.58 * frame_w), int(0.30 * frame_h)],
        [int(0.66 * frame_w), int(0.19 * frame_h)],
        [int(0.85 * frame_w), int(0.04 * frame_h)],
        [int(1.00 * frame_w), int(0.18 * frame_h)],
        [int(0.68 * frame_w), int(0.42 * frame_h)]
    ], np.int32),

    "Way 3 (Bottom-Right)": np.array([
        [int(0.65 * frame_w), int(0.62 * frame_h)],
        [int(0.96 * frame_w), int(0.62 * frame_h)],
        [int(1.00 * frame_w), int(0.98 * frame_h)],
        [int(0.65 * frame_w), int(0.98 * frame_h)]
    ], np.int32),

    "Way 4 (Bottom-Left)": np.array([
        [int(0.00 * frame_w), int(0.60 * frame_h)],
        [int(0.58 * frame_w), int(0.52 * frame_h)],
        [int(0.65 * frame_w), int(0.78 * frame_h)],
        [int(0.20 * frame_w), int(1.00 * frame_h)],
        [int(0.00 * frame_w), int(1.00 * frame_h)]
    ], np.int32)
}

WAY_NAMES = list(four_ways.keys())
Y_FAR_THRESHOLD = int(0.40 * frame_h)  # Vehicles >= 200m far threshold

# 4. Dynamic Green Time Calculator: Minimum 30s, Maximum 60s
def compute_green_time(weight, min_weight=10, max_weight=80, min_time=30, max_time=60):
    if weight <= min_weight:
        return min_time
    if weight >= max_weight:
        return max_time
    fraction = (weight - min_weight) / (max_weight - min_weight)
    return int(min_time + fraction * (max_time - min_time))

# Clean printout to cmd / Python IDLE Shell
def print_signal_status(active_way, way_weights, way_times, way_counts, reason):
    print("\n" + "=" * 78)
    print(f"[TRAFFIC SIGNAL DECISION] Reason: {reason}")
    print(f"ACTIVE GREEN SIGNAL: >>> {active_way} <<< FOR {way_times[active_way]} SECONDS")
    print("ALL OTHER 3 APPROACHES: [RED]")
    print("=" * 78)
    print(f"{'Approach / Way':<24} | {'Vehicles':<9} | {'Total Weight':<13} | {'Signal State':<14} | {'Green Time'}")
    print("-" * 78)
    for way in WAY_NAMES:
        state = "GREEN" if way == active_way else "RED"
        print(f"{way:<24} | {way_counts[way]:<9} | {way_weights[way]:<13} | {state:<14} | {way_times[way]} seconds")
    print("=" * 78 + "\n")

# Mouse & Keyboard Control State
WINDOW_NAME = "Adaptive 4-Way Traffic Signal Control"
simulated_priority = {way: 99 for way in WAY_NAMES}
quit_requested = False

# On-screen button rectangles: (x1, y1, x2, y2) on 1280x720 display
BUTTONS = {
    "AMBULANCE": (1060, 20,  1260, 60),
    "FIRE":      (1060, 70,  1260, 110),
    "POLICE":    (1060, 120, 1260, 160),
    "CLEAR":     (1060, 170, 1260, 210),
    "QUIT":      (1060, 220, 1260, 260),
}

def handle_mouse(event, x, y, flags, param):
    global simulated_priority, quit_requested
    if event == cv2.EVENT_LBUTTONDOWN:
        for btn_name, (bx1, by1, bx2, by2) in BUTTONS.items():
            if bx1 <= x <= bx2 and by1 <= y <= by2:
                if btn_name == "AMBULANCE":
                    simulated_priority["Way 2 (Top-Right)"] = 1
                    print("\n>>> Ambulance triggered in Way 2 (Top-Right) <<<")
                elif btn_name == "FIRE":
                    simulated_priority["Way 3 (Bottom-Right)"] = 2
                    print("\n>>> Fire Extinguisher triggered in Way 3 (Bottom-Right) <<<")
                elif btn_name == "POLICE":
                    simulated_priority["Way 4 (Bottom-Left)"] = 3
                    print("\n>>> Police Van triggered in Way 4 (Bottom-Left) <<<")
                elif btn_name == "CLEAR":
                    simulated_priority = {way: 99 for way in WAY_NAMES}
                    print("\n>>> Emergency vehicles cleared. Returning to weightage cycle. <<<")
                elif btn_name == "QUIT":
                    quit_requested = True

cv2.namedWindow(WINDOW_NAME)
cv2.setMouseCallback(WINDOW_NAME, handle_mouse)

# State tracking
current_way_index = 0
active_green_way = WAY_NAMES[current_way_index]
current_green_duration = 30
green_start_time = time.time()
initial_decision_made = False
emergency_active = False

print("4-Way Adaptive Traffic Signal Controller Initialized.")
print("Use the on-screen buttons (top-right of video) OR press keys ('a', 'f', 'p', 'c', 'q').\n")

while cap.isOpened():
    success, frame = cap.read()
    if not success:
        cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
        success, frame = cap.read()
        if not success:
            break

    way_weights = {way: 0 for way in WAY_NAMES}
    way_vehicle_counts = {way: 0 for way in WAY_NAMES}
    detected_priority = {way: simulated_priority[way] for way in WAY_NAMES}

    results = model(frame, imgsz=1280, conf=0.18, verbose=False)

    # Draw lane boundary outlines
    for way_name, polygon in four_ways.items():
        is_green = (way_name == active_green_way)
        border_color = (0, 255, 0) if is_green else (0, 0, 255)
        cv2.polylines(frame, [polygon], isClosed=True, color=border_color, thickness=2)

    # Vehicle counting & weighting
    if results[0].boxes is not None:
        for box in results[0].boxes:
            x1, y1, x2, y2 = box.xyxy[0].tolist()
            class_id = int(box.cls[0].item())
            class_name = model.names[class_id].lower()

            cx = int((x1 + x2) / 2)
            cy = int(y2)

            for way_name, polygon in four_ways.items():
                if cv2.pointPolygonTest(polygon, (cx, cy), False) >= 0:
                    way_vehicle_counts[way_name] += 1

                    # Base weight
                    w = WEIGHT_MAP.get(class_name, 0)

                    # Distance Rule: +1 extra weight if bus or truck is >= 200m away
                    if class_name in ["bus", "truck"] and cy <= Y_FAR_THRESHOLD:
                        w += 1

                    way_weights[way_name] += w
                    cv2.circle(frame, (cx, cy), 3, (0, 255, 255), -1)
                    break

    # Calculate allocated green times (30s to 60s) for each way
    way_times = {way: compute_green_time(way_weights[way]) for way in WAY_NAMES}

    # Initial frame trigger
    if not initial_decision_made:
        current_green_duration = way_times[active_green_way]
        print_signal_status(
            active_green_way, way_weights, way_times, way_vehicle_counts,
            "System Started -> Way 1 (Top-Left) Active"
        )
        green_start_time = time.time()
        initial_decision_made = True

    current_time = time.time()
    time_elapsed = current_time - green_start_time

    # Priority Checking: 1: Ambulance > 2: Fire Extinguisher > 3: Police Van
    best_priority_val = min(detected_priority.values())

    if best_priority_val < 99:
        priority_names = {1: "Ambulance", 2: "Fire Extinguisher", 3: "Police Van"}
        target_way = min(detected_priority, key=detected_priority.get)

        if target_way != active_green_way or not emergency_active:
            active_green_way = target_way
            current_way_index = WAY_NAMES.index(target_way)
            green_start_time = time.time()
            current_green_duration = 30
            emergency_active = True
            print_signal_status(
                active_green_way, way_weights, way_times, way_vehicle_counts,
                f"EMERGENCY OVERRIDE: {priority_names[best_priority_val]} Given Immediate Green"
            )
    else:
        # Resume standard weightage cycle once emergency vehicles clear
        if emergency_active:
            emergency_active = False
            green_start_time = time.time()
            current_green_duration = way_times[active_green_way]
            print_signal_status(
                active_green_way, way_weights, way_times, way_vehicle_counts,
                "Emergency Cleared -> Resumed Weightage Cycle"
            )
        elif time_elapsed >= current_green_duration:
            current_way_index = (current_way_index + 1) % len(WAY_NAMES)
            active_green_way = WAY_NAMES[current_way_index]
            current_green_duration = way_times[active_green_way]
            green_start_time = time.time()
            print_signal_status(
                active_green_way, way_weights, way_times, way_vehicle_counts,
                f"Cycle Completed -> Switched to {active_green_way} (Weight: {way_weights[active_green_way]})"
            )

    # HUD Overlay
    time_remaining = max(0, int(current_green_duration - (time.time() - green_start_time)))
    cv2.rectangle(frame, (20, 20), (560, 230), (25, 25, 25), -1)
    cv2.putText(frame, "ADAPTIVE TRAFFIC SIGNAL CONTROLLER", (35, 55),
                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)

    y_pos = 90
    for way_name in WAY_NAMES:
        is_green = (way_name == active_green_way)
        status_label = f"GREEN ({time_remaining}s)" if is_green else "RED"
        label_color = (0, 255, 0) if is_green else (0, 0, 255)

        hud_text = f"{way_name}: W={way_weights[way_name]} | V={way_vehicle_counts[way_name]} [{status_label}]"
        cv2.putText(frame, hud_text, (35, y_pos), cv2.FONT_HERSHEY_SIMPLEX, 0.48, label_color, 2)
        y_pos += 30

    if best_priority_val < 99:
        cv2.putText(frame, "EMERGENCY PREEMPTION ACTIVE!", (35, 220),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 140, 255), 2)

    display_frame = cv2.resize(frame, (1280, 720))

    # Draw clickable control buttons in top-right corner
    button_styles = {
        "AMBULANCE": ("AMBULANCE (A)", (0, 120, 255)),
        "FIRE":      ("FIRE TRUCK (F)", (0, 69, 255)),
        "POLICE":    ("POLICE VAN (P)", (200, 100, 0)),
        "CLEAR":     ("CLEAR ALL (C)", (0, 150, 0)),
        "QUIT":      ("QUIT (Q)",      (0, 0, 200)),
    }
    for btn_key, (bx1, by1, bx2, by2) in BUTTONS.items():
        label, color = button_styles[btn_key]
        cv2.rectangle(display_frame, (bx1, by1), (bx2, by2), color, -1)
        cv2.putText(display_frame, label, (bx1 + 12, by1 + 27),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, (255, 255, 255), 2)

    cv2.imshow(WINDOW_NAME, display_frame)

    # Reliable keyboard + mouse + window close checks
    key = cv2.waitKey(10) & 0xFF
    if key in [ord('q'), ord('Q'), 27] or quit_requested:
        break
    elif key in [ord('a'), ord('A')]:
        simulated_priority["Way 2 (Top-Right)"] = 1
        print("\n>>> Ambulance triggered in Way 2 (Top-Right) <<<")
    elif key in [ord('f'), ord('F')]:
        simulated_priority["Way 3 (Bottom-Right)"] = 2
        print("\n>>> Fire Extinguisher triggered in Way 3 (Bottom-Right) <<<")
    elif key in [ord('p'), ord('P')]:
        simulated_priority["Way 4 (Bottom-Left)"] = 3
        print("\n>>> Police Van triggered in Way 4 (Bottom-Left) <<<")
    elif key in [ord('c'), ord('C')]:
        simulated_priority = {way: 99 for way in WAY_NAMES}
        print("\n>>> Emergency vehicles cleared. Returning to weightage cycle. <<<")

    if cv2.getWindowProperty(WINDOW_NAME, cv2.WND_PROP_VISIBLE) < 1:
        break

cap.release()
cv2.destroyAllWindows()
print("Traffic Signal Controller stopped cleanly.")
