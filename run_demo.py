# -*- coding: utf-8 -*-
"""
车辆自动计数系统 —— 命令行演示入口
==================================
用法：
    python run_demo.py                      # 使用默认示例视频 samples/car-detection.mp4
    python run_demo.py --source 你的视频.mp4
    python run_demo.py --image samples/bus.jpg   # 图片模式（仅检测计数，不做越线）
    python run_demo.py --line-ratio 0.55    # 调整计数线位置

输出（outputs/ 目录）：
    annotated_video.mp4      带检测框、跟踪 ID、计数线和统计面板的演示视频
    crossing_events.csv      每一次越线事件明细
    count_summary.csv        按类别 × 方向的汇总计数
    count_chart.png          计数结果柱状图
    snapshots/               运行过程中自动保存的关键帧截图
"""
from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import cv2
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config
from vehicle_counter import VehicleCounter

# Windows 中文字体
plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "Arial Unicode MS"]
plt.rcParams["axes.unicode_minus"] = False


def save_chart(summary_df: pd.DataFrame, out_path: Path, directions):
    fig, ax = plt.subplots(figsize=(8, 4.8), dpi=150)
    classes = summary_df["车辆类别"].tolist()
    x = list(range(len(classes)))
    w = 0.36 if len(directions) == 2 else 0.22
    colors = {"上行": "#4C9BE8", "下行": "#F2994A",
              "左行": "#6FCF97", "右行": "#BB6BD9"}
    for i, direction in enumerate(directions):
        offset = (i - (len(directions) - 1) / 2) * w
        vals = summary_df[direction].tolist()
        bars = ax.bar([j + offset for j in x], vals, width=w,
                      label=direction, color=colors[direction])
        ax.bar_label(bars, padding=2)
    ax.set_xticks(x)
    ax.set_xticklabels(classes)
    ax.set_ylabel("车辆数（辆）")
    ax.set_title("车辆越线计数结果（按类别与方向）")
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    ax.set_ylim(0, max(1, summary_df[directions].max().max()) + 1.5)
    fig.tight_layout()
    fig.savefig(out_path)
    plt.close(fig)


def run_video(args):
    source = Path(args.source)
    if not source.is_absolute():
        source = config.ROOT / source
    if not source.exists():
        raise FileNotFoundError(
            f"找不到视频文件：{source}\n可先运行 python tools/download_assets.py 下载示例视频。"
        )

    cap = cv2.VideoCapture(str(source))
    if not cap.isOpened():
        raise RuntimeError(f"无法打开视频：{source}")

    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    out_video = config.OUTPUTS_DIR / "annotated_video.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(out_video), fourcc, fps, (width, height))

    orientation = args.orientation or config.LINE_ORIENTATION
    directions = ["上行", "下行"] if orientation == "horizontal" else ["左行", "右行"]

    counter = VehicleCounter(
        model_path=str(config.MODEL_PATH),
        line_ratio=args.line_ratio,
        line_orientation=orientation,
        conf=args.conf,
        device=args.device,
    )

    # 清理上一轮截图，避免旧文件混入结果
    for old in config.SNAPSHOT_DIR.glob("*.jpg"):
        old.unlink()

    snapshot_frames = {int(total_frames * r) for r in (0.25, 0.55, 0.85)} if total_frames > 0 else set()
    print(f"[信息] 视频 {source.name}：{width}x{height} @ {fps:.1f} fps，共 {total_frames} 帧")

    frame_idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame_idx += 1
        annotated = counter.process_frame(frame, fps=fps)
        writer.write(annotated)

        if frame_idx in snapshot_frames:
            snap = config.SNAPSHOT_DIR / f"frame_{frame_idx:05d}.jpg"
            cv2.imwrite(str(snap), annotated)

        if frame_idx % 50 == 0:
            print(f"  已处理 {frame_idx}/{total_frames or '?'} 帧，当前计数 {counter.total()} 辆")

    cap.release()
    writer.release()

    # 事件明细
    events_df = pd.DataFrame([e.__dict__ for e in counter.events])
    events_path = config.OUTPUTS_DIR / "crossing_events.csv"
    if events_df.empty:
        events_df = pd.DataFrame(columns=["frame", "time_sec", "track_id", "cls_id",
                                          "class_name", "direction", "x", "y"])
    events_df.to_csv(events_path, index=False, encoding="utf-8-sig")

    # 汇总（保留四个方向列，未使用的方向为 0）
    rows = []
    for name in config.VEHICLE_CLASSES.values():
        d = counter.counts.get(name, {})
        row = {"车辆类别": name}
        for direction in ("上行", "下行", "左行", "右行"):
            row[direction] = d.get(direction, 0)
        row["合计"] = sum(row[k] for k in ("上行", "下行", "左行", "右行"))
        rows.append(row)
    summary_df = pd.DataFrame(rows)
    summary_path = config.OUTPUTS_DIR / "count_summary.csv"
    summary_df.to_csv(summary_path, index=False, encoding="utf-8-sig")

    chart_path = config.OUTPUTS_DIR / "count_chart.png"
    save_chart(summary_df, chart_path, directions)

    # 末帧截图
    last_snap = config.SNAPSHOT_DIR / "last_frame.jpg"
    # 重新读取输出视频最后一帧成本较高，这里直接用最后处理帧
    cv2.imwrite(str(last_snap), annotated)

    print("\n===== 计数汇总 =====")
    print(summary_df.to_string(index=False))
    print(f"总计：{counter.total()} 辆；平均推理速度：{counter.avg_fps():.1f} FPS（{args.device}）")
    print(f"[输出] 标注视频：{out_video}")
    print(f"[输出] 事件明细：{events_path}")
    print(f"[输出] 汇总表：{summary_path}")
    print(f"[输出] 统计图：{chart_path}")


def run_image(args):
    source = Path(args.source)
    if not source.is_absolute():
        source = config.ROOT / source
    if not source.exists():
        raise FileNotFoundError(f"找不到图片：{source}")

    from ultralytics import YOLO
    model = YOLO(str(config.MODEL_PATH))
    results = model.predict(str(source), conf=args.conf, device=args.device, verbose=False)
    res = results[0]
    annotated = res.plot()

    out_img = config.OUTPUTS_DIR / "annotated_image.jpg"
    cv2.imwrite(str(out_img), annotated)

    counts = {}
    if res.boxes is not None:
        for cid in res.boxes.cls.int().cpu().tolist():
            if cid in config.VEHICLE_CLASSES:
                name = config.VEHICLE_CLASSES[cid]
                counts[name] = counts.get(name, 0) + 1
    print("[图片模式] 检测结果：", counts, "总计", sum(counts.values()))
    print(f"[输出] {out_img}")


def main():
    parser = argparse.ArgumentParser(description="基于 YOLOv8+ByteTrack 的车辆自动计数系统")
    parser.add_argument("--source", default=None, help="视频或图片路径（默认按模式取示例文件）")
    parser.add_argument("--image", action="store_true", help="按图片模式运行")
    parser.add_argument("--line-ratio", type=float, default=config.LINE_RATIO,
                        help="计数线位置比例：水平线为高度比例，垂直线为宽度比例，0~1")
    parser.add_argument("--orientation", choices=["horizontal", "vertical"],
                        default=None, help="计数线方向：horizontal 水平（默认）/ vertical 垂直")
    parser.add_argument("--conf", type=float, default=config.CONF_THRES, help="置信度阈值")
    parser.add_argument("--device", default=config.DEVICE, help="cpu 或 0（GPU）")
    args = parser.parse_args()

    is_image = args.image or (
        args.source is not None and Path(args.source).suffix.lower() in {".jpg", ".jpeg", ".png", ".bmp"}
    )
    if args.source is None:
        args.source = str(config.DEFAULT_IMAGE if is_image else config.DEFAULT_VIDEO)

    if is_image:
        run_image(args)
    else:
        run_video(args)


if __name__ == "__main__":
    main()
