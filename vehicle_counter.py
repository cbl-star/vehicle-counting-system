# -*- coding: utf-8 -*-
"""
车辆自动计数系统核心模块
=======================
在 Ultralytics YOLOv8 目标检测 + ByteTrack 多目标跟踪的基础上扩展：
1. 对小汽车、摩托车、公交车、卡车四类车辆进行检测与跟踪；
2. 在画面中设置一条虚拟计数线（支持水平线 / 垂直线），依据跟踪轨迹中心点越线方向自动计数；
3. 输出带检测框、轨迹 ID、计数线和实时统计面板的标注画面；
4. 记录每一次越线事件（帧号、时间、ID、类别、方向、坐标），供 CSV 与图表分析。

方向定义（画面坐标系：x 向右、y 向下）：
- 水平线：“下行”=中心点由线上方移到线下方（y 增大）；“上行”反之；
- 垂直线：“右行”=中心点由线左侧移到线右侧（x 增大）；“左行”反之。
"""
from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from ultralytics import YOLO

import config


# ---------------- 中文字体（cv2.putText 不支持中文，统一用 PIL 绘制） ----------------
_FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",      # 微软雅黑
    r"C:\Windows\Fonts\msyhbd.ttc",
    r"C:\Windows\Fonts\simhei.ttf",    # 黑体
    r"C:\Windows\Fonts\simsun.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
    "/System/Library/Fonts/PingFang.ttc",
]
_font_cache: Dict[int, ImageFont.FreeTypeFont] = {}


def get_font(size: int) -> ImageFont.FreeTypeFont:
    if size in _font_cache:
        return _font_cache[size]
    for path in _FONT_CANDIDATES:
        try:
            font = ImageFont.truetype(path, size)
            _font_cache[size] = font
            return font
        except Exception:
            continue
    font = ImageFont.load_default()
    _font_cache[size] = font
    return font


def text_size(text: str, size: int) -> Tuple[int, int]:
    font = get_font(size)
    box = font.getbbox(text)
    return box[2] - box[0], box[3] - box[1]


@dataclass
class CrossingEvent:
    frame: int
    time_sec: float
    track_id: int
    cls_id: int
    class_name: str
    direction: str          # 上行 / 下行 / 左行 / 右行
    x: float
    y: float


@dataclass
class TrackState:
    prev_pos: Optional[Tuple[float, float]] = None
    counted: bool = False
    cls_id: int = -1
    last_frame: int = -1
    votes: Dict[int, int] = field(default_factory=dict)  # 类别投票，稳定最终类别


class VehicleCounter:
    """检测—跟踪—越线计数器。"""

    def __init__(
        self,
        model_path: str = str(config.MODEL_PATH),
        line_ratio: float = config.LINE_RATIO,
        line_orientation: str = config.LINE_ORIENTATION,
        conf: float = config.CONF_THRES,
        iou: float = config.IOU_THRES,
        device: str = config.DEVICE,
        lost_gap: int = 15,
    ):
        self.model = YOLO(model_path)
        self.line_ratio = line_ratio
        self.line_orientation = line_orientation  # "horizontal" / "vertical"
        self.conf = conf
        self.iou = iou
        self.device = device
        self.lost_gap = lost_gap

        self.states: Dict[int, TrackState] = {}
        self.events: List[CrossingEvent] = []
        # counts[class_name][direction] = 数量
        self.counts: Dict[str, Dict[str, int]] = defaultdict(
            lambda: {"上行": 0, "下行": 0, "左行": 0, "右行": 0}
        )
        self.frame_idx = 0
        self.infer_times: List[float] = []
        # 本帧待绘制文本：(text, x, y_top, size, color_bgr)
        self._texts: List[Tuple[str, int, int, int, Tuple[int, int, int]]] = []

    # ---------- 对外统计 ----------
    def summary(self) -> Dict[str, int]:
        """返回按类别汇总的总数（不分方向）。"""
        return {name: sum(d.values()) for name, d in self.counts.items()}

    def total(self) -> int:
        return sum(sum(d.values()) for d in self.counts.values())

    # ---------- 核心处理 ----------
    def process_frame(self, frame: np.ndarray, fps: float = 25.0) -> np.ndarray:
        """处理一帧 BGR 图像，返回标注后的帧。"""
        self.frame_idx += 1
        h, w = frame.shape[:2]
        line_pos = int((h if self.line_orientation == "horizontal" else w) * self.line_ratio)

        t0 = time.time()
        results = self.model.track(
            frame,
            persist=True,
            conf=self.conf,
            iou=self.iou,
            classes=list(config.VEHICLE_CLASSES.keys()),
            tracker=config.TRACKER,
            device=self.device,
            verbose=False,
        )
        self.infer_times.append(time.time() - t0)

        annotated = frame.copy()
        self._texts = []
        self._draw_count_line(annotated, w, h, line_pos)

        boxes = results[0].boxes
        if boxes is not None and boxes.id is not None:
            ids = boxes.id.int().cpu().tolist()
            cls_ids = boxes.cls.int().cpu().tolist()
            confs = boxes.conf.cpu().tolist()
            xyxy = boxes.xyxy.cpu().numpy()

            for tid, cid, cf, box in zip(ids, cls_ids, confs, xyxy):
                if cid not in config.VEHICLE_CLASSES:
                    continue
                x1, y1, x2, y2 = box
                cx, cy = (x1 + x2) / 2.0, (y1 + y2) / 2.0
                name = config.VEHICLE_CLASSES[cid]

                state = self.states.setdefault(tid, TrackState(cls_id=cid))
                state.cls_id = cid
                state.votes[cid] = state.votes.get(cid, 0) + 1

                # 目标丢失若干帧后重新出现，旧坐标不可信，重置轨迹
                if self.frame_idx - state.last_frame > self.lost_gap:
                    state.prev_pos = None
                state.last_frame = self.frame_idx

                # 越线判定：每个轨迹 ID 只在首次穿越时计数，避免抖动重复
                if state.prev_pos is not None and not state.counted:
                    px, py = state.prev_pos
                    direction = self._check_crossing(px, py, cx, cy, line_pos)
                    if direction is not None:
                        # 用整条轨迹的多数类别作为最终类别，减少单帧误分类影响
                        stable_cid = max(state.votes, key=state.votes.get)
                        stable_name = config.VEHICLE_CLASSES[stable_cid]
                        self._register_crossing(
                            tid, stable_cid, stable_name, direction, cx, cy, fps
                        )
                        state.counted = True
                state.prev_pos = (cx, cy)

                self._draw_vehicle(annotated, box, tid, name, cf, cid)

        self._draw_panel(annotated, w, h)
        self._render_texts(annotated)
        return annotated

    def _check_crossing(self, px: float, py: float, cx: float, cy: float,
                        line_pos: int) -> Optional[str]:
        if self.line_orientation == "horizontal":
            if py < line_pos <= cy:
                return "下行"
            if py > line_pos >= cy:
                return "上行"
        else:
            if px < line_pos <= cx:
                return "右行"
            if px > line_pos >= cx:
                return "左行"
        return None

    def _register_crossing(self, tid, cid, name, direction, cx, cy, fps):
        ev = CrossingEvent(
            frame=self.frame_idx,
            time_sec=round(self.frame_idx / max(fps, 1e-6), 2),
            track_id=tid,
            cls_id=cid,
            class_name=name,
            direction=direction,
            x=round(cx, 1),
            y=round(cy, 1),
        )
        self.events.append(ev)
        self.counts[name][direction] += 1

    # ---------- 绘制（图形用 cv2，文字收集后用 PIL 统一绘制） ----------
    def _add_text(self, text: str, x: int, y_top: int, size: int,
                  color_bgr=(255, 255, 255)):
        self._texts.append((text, int(x), int(y_top), size, color_bgr))

    def _draw_count_line(self, img, w, h, line_pos):
        green = (0, 200, 0)
        if self.line_orientation == "horizontal":
            cv2.line(img, (0, line_pos), (w, line_pos), green, 2, cv2.LINE_AA)
            label = "计数线（水平）"
            tw, th = text_size(label, 18)
            cv2.rectangle(img, (8, line_pos - th - 12), (8 + tw + 14, line_pos - 2),
                          (0, 150, 0), -1)
            self._add_text(label, 15, line_pos - th - 10, 18)
        else:
            cv2.line(img, (line_pos, 0), (line_pos, h), green, 2, cv2.LINE_AA)
            label = "计数线（垂直）"
            tw, th = text_size(label, 18)
            cv2.rectangle(img, (line_pos + 4, 8), (line_pos + tw + 18, 8 + th + 10),
                          (0, 150, 0), -1)
            self._add_text(label, line_pos + 11, 12, 18)

    def _draw_vehicle(self, img, box, tid, name, conf, cid):
        x1, y1, x2, y2 = [int(v) for v in box]
        color = config.CLASS_COLORS.get(cid, (200, 200, 200))
        cv2.rectangle(img, (x1, y1), (x2, y2), color, 2, cv2.LINE_AA)

        label = f"{name}#{tid} {conf:.2f}"
        size = 16
        tw, th = text_size(label, size)
        pad = 5
        box_top = max(0, y1 - th - pad * 2)
        cv2.rectangle(img, (x1, box_top), (x1 + tw + pad * 2, box_top + th + pad * 2),
                      color, -1)
        self._add_text(label, x1 + pad, box_top + pad - 1, size)

        cx, cy = int((x1 + x2) / 2), int((y1 + y2) / 2)
        cv2.circle(img, (cx, cy), 4, (0, 0, 255), -1)
        cv2.circle(img, (cx, cy), 4, (255, 255, 255), 1, cv2.LINE_AA)

    def _draw_panel(self, img, w, h):
        title = "车辆计数统计（实时）"
        rows = []
        for name in config.VEHICLE_CLASSES.values():
            d = self.counts.get(name, {"上行": 0, "下行": 0, "左行": 0, "右行": 0})
            if self.line_orientation == "horizontal":
                rows.append(f"{name}：{d['上行'] + d['下行']} 辆（上 {d['上行']} / 下 {d['下行']}）")
            else:
                rows.append(f"{name}：{d['左行'] + d['右行']} 辆（左 {d['左行']} / 右 {d['右行']}）")
        rows.append(f"总计：{self.total()} 辆")

        pad_x, pad_y = 14, 12
        title_size, row_size = 20, 17
        row_h = 27
        widths = [text_size(title, title_size)[0]]
        widths += [text_size(r, row_size)[0] for r in rows]
        panel_w = max(widths) + pad_x * 2
        panel_h = pad_y * 2 + title_size + 10 + row_h * len(rows)

        x0, y0 = 12, 12
        cv2.rectangle(img, (x0, y0), (x0 + panel_w, y0 + panel_h), (0, 0, 0), -1)
        cv2.rectangle(img, (x0, y0), (x0 + panel_w, y0 + panel_h), (255, 255, 255), 1)

        self._add_text(title, x0 + pad_x, y0 + pad_y - 2, title_size, (0, 255, 255))
        ty = y0 + pad_y + title_size + 8
        for i, row in enumerate(rows):
            color = (0, 255, 0) if row.startswith("总计") else (255, 255, 255)
            self._add_text(row, x0 + pad_x, ty + i * row_h, row_size, color)

    def _render_texts(self, img: np.ndarray):
        if not self._texts:
            return
        pil_img = Image.fromarray(cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil_img)
        for text, x, y_top, size, color_bgr in self._texts:
            # BGR -> RGB
            rgb = (color_bgr[2], color_bgr[1], color_bgr[0])
            draw.text((x, y_top), text, font=get_font(size), fill=rgb)
        img[:, :, :] = cv2.cvtColor(np.asarray(pil_img), cv2.COLOR_RGB2BGR)

    def avg_fps(self) -> float:
        if not self.infer_times:
            return 0.0
        return 1.0 / (sum(self.infer_times) / len(self.infer_times))
