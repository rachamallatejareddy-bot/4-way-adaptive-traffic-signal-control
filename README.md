# 4-way-adaptive-traffic-signal-controL
YOLOv8-based 4-way adaptive traffic signal control system with weight-based green timing and emergency vehicle preemption
# AI-Based 4-Way Adaptive Traffic Signal Control System

An adaptive traffic signal controller powered by **YOLOv8** and **OpenCV** that dynamically allocates green light durations (30s–60s) across a 4-way intersection based on vehicle class weightage, distance bonuses, and emergency vehicle priority preemption.

## Key Features
- **4-Way Polygon ROI Counting:** Tracks vehicle counts across all four approaches independently.
- **Class-Based Weightage:** Bicycle (1), Motorcycle (2), Car/Auto (3), Bus (4), Truck/Lorry (5), plus a `+1` distance bonus for heavy vehicles $\ge 200\text{m}$ away.
- **Dynamic Green Time Allocation:** Scales active green time between **30 seconds** (min) and **60 seconds** (max) while keeping the remaining three approaches red.
- **Emergency Preemption Hierarchy:** Immediately overrides standard cycles in strict priority order: **Ambulance > Fire Extinguisher > Police Van**.

- ## CONTROLS: 
- **A / AMBULANCE:** Trigger Ambulance priority in Way 2
- **F / FIRE TRUCK:** Trigger Fire Engine priority in Way 3
- **P / POLICE VAN:** Trigger Police Van priority in Way 4
- **C / CLEAR ALL:** Clear emergency preemption and resume weightage cycle
- **Q / QUIT:** Close application

## Trouble Shooters
if keys on keyboards are not working while  the  script is running use the keys on the screen to give trigger emergency vehicles in ways. And click C button to  close the application to do the normal weightage cycle. 


## Installation & Usage
```bash
pip install -r requirements.txt
python traffic_signal_controller.py

