# 基于 YOLOv8 的车辆自动计数系统

计算机视觉开源项目扩展实践。在 **Ultralytics YOLOv8** 目标检测与 **ByteTrack** 多目标跟踪的基础上，
扩展实现了一个具有实际功能的小型应用：**道路车辆越线自动计数系统**，支持小汽车、摩托车、公交车、
卡车四类车辆的检测、跟踪、方向判别、越线计数、结果可视化与统计报表输出。

- **GitHub 仓库**：https://github.com/cbl-star/vehicle-counting-system
- **克隆运行**：`git clone https://github.com/cbl-star/vehicle-counting-system.git`

## 一、原开源项目

| 项目 | 地址 | 说明 |
| --- | --- | --- |
| Ultralytics YOLO（YOLOv8/YOLO11） | https://github.com/ultralytics/ultralytics | 目标检测、跟踪、分割等一体化框架，AGPL-3.0 许可证 |
| 官方文档 | https://docs.ultralytics.com | 安装、预测、跟踪与导出说明 |
| ByteTrack | https://github.com/ifzhang/ByteTrack | 本系统使用其跟踪算法（Ultralytics 已内置 `bytetrack.yaml`） |
| 示例视频来源 | https://github.com/roboflow/supervision | 官方计数教程使用的 `vehicles.mp4`（高速双向车道，已转码为 720p） |

本项目并非仅运行官方示例：在检测与跟踪能力之上，自行设计了**虚拟计数线、轨迹越线方向判定、
按类别/方向统计、事件明细 CSV、柱状图报表、关键帧截图与标注视频输出**等完整业务功能。

## 二、功能特性

1. **车辆检测**：基于 YOLOv8s，识别 COCO 数据集中的小汽车、摩托车、公交车、卡车；
2. **多目标跟踪**：ByteTrack 为每辆车分配稳定 ID，输出轨迹中心点；
3. **越线计数**：在画面中设置水平虚拟计数线，根据中心点穿越方向自动区分“上行 / 下行”
   （也支持 `--orientation vertical` 垂直线，统计“左行 / 右行”）；
4. **类别稳定**：对同一轨迹的多次检测结果做类别投票，减少单帧误分类；
5. **实时可视化**：标注检测框、类别、置信度、跟踪 ID、计数线与实时统计面板（中文由 PIL 绘制，无乱码）；
6. **结果留存**：输出标注视频、越线事件明细（CSV）、分类汇总（CSV）、计数柱状图与关键帧截图；
7. **双模式运行**：支持视频文件模式与单张图片检测模式；
8. **CPU 可运行**：无独立显卡也可运行（`device=cpu`），有 NVIDIA GPU 时改为 `--device 0` 可加速。

## 三、目录结构

```
vehicle-counting-system/
├── config.py               # 全局配置：类别、阈值、计数线位置、路径
├── vehicle_counter.py      # 核心模块：检测+跟踪+越线计数+绘制（PIL 中文）
├── run_demo.py             # 命令行入口：视频/图片模式，生成全部结果
├── tools/
│   ├── download_assets.py  # 下载示例视频、图片与模型权重
│   ├── transcode.py        # 高分辨率视频转码为 720p（CPU 推理加速）
│   ├── inspect_video.py    # 抽取视频参考帧，辅助选择计数线
│   └── debug_track.py      # 逐帧打印跟踪中心点，便于排查
├── samples/                # 示例输入（vehicles.mp4、bus.jpg）
├── outputs/                # 运行结果（标注视频、CSV、图表、截图）
├── requirements.txt
└── README.md
```

## 四、环境配置

建议使用 Python 3.9 ~ 3.11。本机实践环境为 Anaconda `deep` 环境（Python 3.9 +
torch 2.5.1 CPU 版 + ultralytics 8.4.265）。

```bash
# 1. 创建并激活虚拟环境（可选）
conda create -n vehicle-count python=3.10 -y
conda activate vehicle-count

# 2. 安装 CPU 版 PyTorch（有 NVIDIA 显卡可省略，按官网选择 CUDA 版本）
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu

# 3. 安装其余依赖（国内可加 -i https://pypi.tuna.tsinghua.edu.cn/simple）
pip install -r requirements.txt

# 4. 下载示例素材与模型权重（已随项目提供可跳过）
python tools/download_assets.py
```

> 模型权重 `yolov8s.pt`（约 22 MB）首次运行时若不存在，Ultralytics 会自动下载；
> 也可手动从 https://github.com/ultralytics/assets/releases/download/v8.3.0/yolov8s.pt 下载。

## 五、运行方法

```bash
# 视频模式（默认读取 samples/vehicles.mp4，水平计数线位于画面高度 69% 处）
python run_demo.py

# 指定自己的视频
python run_demo.py --source D:/videos/traffic.mp4

# 调整计数线位置（0~1，水平线为高度比例，越小越靠画面上方）与置信度阈值
python run_demo.py --line-ratio 0.69 --conf 0.30

# 垂直线计数（适合车辆横向行驶的视角）
python run_demo.py --orientation vertical --line-ratio 0.5

# 图片模式（仅检测，不做越线计数）
python run_demo.py --image

# 有 NVIDIA 显卡时使用 GPU
python run_demo.py --device 0
```

运行结束后在 `outputs/` 目录查看：

- `annotated_video.mp4`：带计数面板的标注视频；
- `crossing_events.csv`：每次越线的帧号、时间、ID、类别、方向、坐标；
- `count_summary.csv`：按类别 × 方向的汇总；
- `count_chart.png`：计数结果柱状图；
- `snapshots/`：关键帧截图。

## 六、实现原理

1. YOLOv8 对每一帧输出车辆边界框、类别与置信度；
2. `model.track(..., tracker="bytetrack.yaml", persist=True)` 为同一辆车在相邻帧分配一致的 `track_id`；
3. 取检测框中心点 `(cx, cy)`，记录上一帧位置；
4. 当相邻两帧中心点分别位于计数线两侧时判定为一次越线：
   - 水平线：`prev_y < line_y <= cy` 为下行，反之为上行；
   - 垂直线：`prev_x < line_x <= cx` 为右行，反之为左行；
5. 每个轨迹 ID 首次越线时计数一次，并对该轨迹的类别做多数投票，避免车辆在线附近抖动或单帧误分类造成重复/错误统计；
6. 统计结果实时绘制到画面左上角，视频结束后导出 CSV 与柱状图。

## 七、说明与改进方向

- 计数线位置需按视频视角通过 `--line-ratio` 调整，使车辆轨迹稳定穿过该线；
- 本系统针对固定机位道路视频设计；多车道、拥堵遮挡场景可进一步引入区域检测（ROI）、
  轨迹平滑、越线冷却时间与虚拟检测区域；
- 可扩展方向：接入摄像头实时流、增加车型细分、导出 Excel 报表、开发 Gradio/Web 界面、
  与交通流量预测模型联动。

## 八、许可证

本项目代码仅用于课程学习；Ultralytics YOLO 遵循其 AGPL-3.0 许可证，
示例视频 `vehicles.mp4` 来自 Roboflow Supervision 项目示例素材，版权归原作者所有。
