# -*- coding: utf-8 -*-
"""把高分辨率示例视频转码为 1280x720，便于 CPU 推理；同时抽取参考帧。"""
import sys
from pathlib import Path
import cv2

src = Path(sys.argv[1])
dst = Path(sys.argv[2])
width = int(sys.argv[3]) if len(sys.argv) > 3 else 1280

cap = cv2.VideoCapture(str(src))
fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
h0 = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
w0 = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = round(h0 * width / w0)
print(f"source {w0}x{h0} @ {fps:.1f}fps {total} frames -> {width}x{height}")

dst.parent.mkdir(parents=True, exist_ok=True)
writer = cv2.VideoWriter(str(dst), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
out_dir = Path("outputs/inspect")
out_dir.mkdir(parents=True, exist_ok=True)
saved = set()
i = 0
while True:
    ok, frame = cap.read()
    if not ok:
        break
    i += 1
    frame = cv2.resize(frame, (width, height), interpolation=cv2.INTER_AREA)
    writer.write(frame)
    for ratio in (0.1, 0.3, 0.5, 0.7, 0.9):
        if ratio not in saved and i >= int(total * ratio):
            cv2.imwrite(str(out_dir / f"{dst.stem}_{int(ratio*100):02d}.jpg"), frame)
            saved.add(ratio)
writer.release()
cap.release()
print(f"done {i} frames -> {dst} ({dst.stat().st_size/1024/1024:.1f} MB)")
