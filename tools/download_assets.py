# -*- coding: utf-8 -*-
"""下载演示所需的示例视频、示例图片与 YOLOv8s 权重（已存在则跳过）。"""
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SAMPLES = ROOT / "samples"
SAMPLES.mkdir(exist_ok=True)

ASSETS = {
    SAMPLES / "car-detection.mp4":
        "https://github.com/intel-iot-devkit/sample-videos/raw/master/car-detection.mp4",
    SAMPLES / "bus.jpg":
        "https://github.com/ultralytics/ultralytics/raw/main/ultralytics/assets/bus.jpg",
    ROOT / "yolov8s.pt":
        "https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8s.pt",
}


def download(path: Path, url: str):
    if path.exists() and path.stat().st_size > 1024:
        print(f"[跳过] {path.name} 已存在")
        return
    print(f"[下载] {url}")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=120) as resp, open(path, "wb") as f:
        while True:
            chunk = resp.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
    print(f"[完成] {path.name} ({path.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    for p, u in ASSETS.items():
        try:
            download(p, u)
        except Exception as e:
            print(f"[失败] {p.name}: {e}\n可稍后重跑，或手动下载后放到对应位置。")
