# 实验报告大纲（基于 YOLOv8 与 ByteTrack 的车辆自动计数系统）

## 事实依据（全部来自本机真实运行产物）
- 项目目录：vehicle-counting-system；代码：config.py / vehicle_counter.py / run_demo.py / tools/
- 环境：Windows 11 家庭中文版；i7-13700H；无独立 NVIDIA GPU；Python 3.9（conda env deep）；
  torch 2.5.1+cpu、torchvision 0.20.1+cpu、ultralytics 8.4.265、opencv-python 4.13.0、
  numpy 1.26.4、pandas 2.3.3、matplotlib 3.9.4、pillow 9.5.0、python-docx 1.2.0
- 模型：yolov8s.pt（22.6 MB，COCO 预训练）；跟踪器 bytetrack.yaml
- 视频：samples/vehicles.mp4，1280×720，25 fps，538 帧，约 21.5 s；
  源视频来自 Roboflow Supervision 示例 vehicles.mp4（4K 转码），高速双向车道
- 计数线：水平，y=0.69×H≈497 px（参考 supervision 官方教程 1500/2160）
- 运行结果（outputs/count_summary.csv、crossing_events.csv）：
  总计 9 辆＝小汽车 7（上行 2、下行 5）＋卡车 2（下行 2）；摩托车 0、公交车 0
  平均推理+跟踪速度约 11.6 FPS（CPU）
- 图片模式：bus.jpg 检出公交车 1 辆，置信度 0.921
- 产物：annotated_video.mp4（15.6 MB，538 帧）、crossing_events.csv（9 条）、
  count_summary.csv、count_chart.png、snapshots 4 张、annotated_image.jpg

## 章节结构
1. 实验目的（CV 开源项目调研、环境搭建、扩展应用、报告与 GitHub 提交）
2. 选题与开源项目调研（任务要求；YOLOv8/ByteTrack/Supervision 选型表；理由）
3. 实验环境与素材（软硬件表；视频与图片素材来源、参数、版权）
4. 系统设计与实现
   4.1 总体流程（流程图 fig_flow）
   4.2 检测与跟踪原理（YOLOv8 一阶段检测；ByteTrack 卡尔曼+匈牙利匹配）
   4.3 越线计数算法（中心点、相邻帧跨线判定公式、方向、ID 去重、类别投票）
   4.4 工程结构（目录树代码块）
   4.5 关键代码（_check_crossing / 主循环片段）
5. 运行演示与结果分析
   5.1 运行方式（命令）
   5.2 检测跟踪效果（图：多目标跟踪、卡车越线瞬间）
   5.3 计数结果（汇总表、柱状图、9 条事件明细表）
   5.4 图片模式演示（bus.jpg）
   5.5 结果分析与误差讨论（透视与远距离小目标、ID 切换、线位、统计口径、CPU 速度）
6. 总结与改进方向
7. GitHub 提交与复现说明（仓库地址占位、提交物清单、推送命令、.gitignore）
参考文献（Ultralytics、ByteTrack、Supervision、COCO、OpenCV 等真实链接）

## 格式
- A4，四边 2.5 cm；封面 + 自动目录（TOC 1-2 级）+ 正文分节，正文页脚居中页码从 1 起
- Title 黑体 18；H1 黑体 16（实际按学习指南 14）；H2 黑体 12；正文宋体 12、1.5 倍行距、首行缩进 2 字符
- 表题在表上、图题在图下，10.5 pt 居中；表头浅灰 #D9D9D9；代码 Consolas 9 pt
- 封面字段：学院预填“人工智能与机器人学院”（官网 2026-12 更新名称），专业/指导教师留空待用户填
