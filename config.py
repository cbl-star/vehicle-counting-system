# -*- coding: utf-8 -*-
"""车辆自动计数系统全局配置。"""
from pathlib import Path

# 项目根目录
ROOT = Path(__file__).resolve().parent
SAMPLES_DIR = ROOT / "samples"
OUTPUTS_DIR = ROOT / "outputs"
SNAPSHOT_DIR = OUTPUTS_DIR / "snapshots"

for _d in (SAMPLES_DIR, OUTPUTS_DIR, SNAPSHOT_DIR):
    _d.mkdir(parents=True, exist_ok=True)

# YOLO 权重（首次运行自动下载，也可用 tools/download_assets.py 预先下载）
# 本机无 GPU，使用 yolov8s 在准确率与 CPU 速度间取平衡；低配机器可换回 yolov8n.pt
MODEL_PATH = ROOT / "yolov8s.pt"

# COCO 数据集中的车辆类别：id -> 中文名
VEHICLE_CLASSES = {
    2: "小汽车",
    3: "摩托车",
    5: "公交车",
    7: "卡车",
}

# 各类别绘制颜色（BGR）
CLASS_COLORS = {
    2: (64, 160, 255),    # 小汽车-橙
    3: (255, 180, 60),    # 摩托车-蓝
    5: (80, 200, 120),    # 公交车-绿
    7: (180, 120, 255),   # 卡车-紫
}

# 检测与跟踪参数
CONF_THRES = 0.30          # 置信度阈值
IOU_THRES = 0.5            # NMS IoU 阈值
TRACKER = "bytetrack.yaml" # 跟踪器配置（Ultralytics 自带 ByteTrack）

# 计数虚拟线：
# LINE_ORIENTATION = "horizontal" 时，LINE_RATIO 表示线在画面高度中的比例；
# LINE_ORIENTATION = "vertical"   时，LINE_RATIO 表示线在画面宽度中的比例。
# vehicles.mp4 为高速双向车道视角，参考 supervision 官方教程取 y=1500/2160≈0.69
LINE_ORIENTATION = "horizontal"
LINE_RATIO = 0.69

# 运行设备：有 NVIDIA 显卡可改为 "0"，否则使用 "cpu"
DEVICE = "cpu"

# 示例视频与图片
DEFAULT_VIDEO = SAMPLES_DIR / "vehicles.mp4"
DEFAULT_IMAGE = SAMPLES_DIR / "bus.jpg"
