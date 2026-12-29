# -*- coding: utf-8 -*-
"""抽取视频若干帧并打印参数，用于选择计数线位置。"""
import sys
import cv2
from pathlib import Path

video = sys.argv[1] if len(sys.argv) > 1 else "samples/street-detection.mp4"
out_dir = Path("outputs/inspect")
out_dir.mkdir(parents=True, exist_ok=True)

cap = cv2.VideoCapture(video)
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
fps = cap.get(cv2.CAP_PROP_FPS)
print(f"{video}: {w}x{h} @ {fps:.2f}fps, {total} frames")

for ratio in (0.05, 0.25, 0.5, 0.75, 0.95):
    idx = int(total * ratio)
    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
    ok, frame = cap.read()
    if ok:
        p = out_dir / f"{Path(video).stem}_{int(ratio*100):02d}.jpg"
        cv2.imwrite(str(p), frame)
        print("saved", p)
cap.release()
