# -*- coding: utf-8 -*-
"""绘制系统总体流程图。"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei"]
plt.rcParams["axes.unicode_minus"] = False

fig, ax = plt.subplots(figsize=(9.2, 3.4), dpi=200)
ax.set_xlim(0, 100)
ax.set_ylim(0, 36)
ax.axis("off")

steps = [
    ("视频/图片输入\n(逐帧读取)", "#EAF2FB", "#4C9BE8"),
    ("YOLOv8s 目标检测\n车辆框 + 置信度", "#EAF7EE", "#3FA960"),
    ("ByteTrack 多目标跟踪\n分配稳定 track_id", "#FFF4E5", "#E8912D"),
    ("中心点越线判定\n方向 + 轨迹去重", "#F3EAFB", "#8E63C7"),
    ("统计与输出\nCSV / 图表 / 视频", "#FDECEC", "#D9534F"),
]
w, h, gap, y = 17.2, 15, 2.0, 10.5
x = 1.5
centers = []
for text, fc, ec in steps:
    box = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.2",
                         linewidth=1.6, edgecolor=ec, facecolor=fc)
    ax.add_patch(box)
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=10.5, color="#222222", linespacing=1.5)
    centers.append((x, x + w, y + h / 2))
    x += w + gap

for i in range(len(centers) - 1):
    x1 = centers[i][1]
    x2 = centers[i + 1][0]
    arr = FancyArrowPatch((x1 + 0.2, 18), (x2 - 0.2, 18),
                          arrowstyle="-|>", mutation_scale=16,
                          linewidth=1.6, color="#555555")
    ax.add_patch(arr)

ax.text(50, 30.5, "车辆自动计数系统处理流程", ha="center", va="center",
        fontsize=13, fontweight="bold", color="#1a1a1a")
ax.text(50, 4.2, "每帧独立完成检测—跟踪—判定；越线事件按 track_id 去重后写入结果文件",
        ha="center", va="center", fontsize=9.5, color="#666666")

fig.tight_layout()
fig.savefig(r"report_build/figs/fig_flow.png", bbox_inches="tight", facecolor="white")
print("flowchart saved")
