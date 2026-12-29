# -*- coding: utf-8 -*-
"""逐帧打印跟踪结果与越线判定，排查 0 计数问题。"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import cv2
from ultralytics import YOLO
import config

video = sys.argv[1] if len(sys.argv) > 1 else str(config.DEFAULT_VIDEO)
line_ratio = float(sys.argv[2]) if len(sys.argv) > 2 else config.LINE_RATIO
max_frames = int(sys.argv[3]) if len(sys.argv) > 3 else 240

model = YOLO(str(config.MODEL_PATH))
cap = cv2.VideoCapture(video)
h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
line_y = int(h * line_ratio)
print(f"video={video} h={h} line_y={line_y}")

prev = {}
events = 0
fi = 0
while fi < max_frames:
    ok, frame = cap.read()
    if not ok:
        break
    fi += 1
    r = model.track(frame, persist=True, conf=0.30, iou=0.5,
                    classes=list(config.VEHICLE_CLASSES.keys()),
                    tracker="bytetrack.yaml", device="cpu", verbose=False)
    boxes = r[0].boxes
    if boxes is None or boxes.id is None:
        if fi % 20 == 0:
            print(f"f{fi}: no ids, nboxes={0 if boxes is None else len(boxes)}")
        continue
    ids = boxes.id.int().cpu().tolist()
    cls = boxes.cls.int().cpu().tolist()
    xyxy = boxes.xyxy.cpu().numpy()
    for tid, cid, b in zip(ids, cls, xyxy):
        cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
        p = prev.get(tid)
        cross = ""
        if p is not None:
            py = p[1]
            if py < line_y <= cy:
                cross = " <<< DOWN"; events += 1
            elif py > line_y >= cy:
                cross = " <<< UP"; events += 1
        print(f"f{fi:3d} id={tid:2d} cls={cid} cx={cx:6.1f} cy={cy:6.1f} prev={None if p is None else round(p[1],1)}{cross}")
        prev[tid] = (cx, cy)

print(f"DONE frames={fi} events={events}")
cap.release()
