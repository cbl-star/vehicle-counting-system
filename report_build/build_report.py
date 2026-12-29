# -*- coding: utf-8 -*-
"""生成《基于 YOLOv8 与 ByteTrack 的车辆自动计数系统实验报告》Word 文档。"""
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
FIGS = ROOT / "report_build" / "figs"
OUT = ROOT / "基于YOLOv8车辆自动计数系统实验报告.docx"

doc = Document()

# ============================ 基础样式 ============================
def set_run_font(run, cn="宋体", en="Times New Roman", size=12, bold=False, color=(0, 0, 0)):
    run.font.name = en
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = RGBColor(*color)
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), cn)
    rFonts.set(qn("w:ascii"), en)
    rFonts.set(qn("w:hAnsi"), en)

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(12)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
normal.paragraph_format.line_spacing = 1.5
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.space_after = Pt(0)
normal.paragraph_format.first_line_indent = Pt(24)

for name, size, before, after in [("Heading 1", 14, 10, 6), ("Heading 2", 12, 8, 4)]:
    st = doc.styles[name]
    st.font.name = "Times New Roman"
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = RGBColor(0, 0, 0)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
    st.paragraph_format.space_before = Pt(before)
    st.paragraph_format.space_after = Pt(after)
    st.paragraph_format.first_line_indent = Pt(0)
    st.paragraph_format.keep_with_next = True

# 页面设置 A4 + 2.5cm
sec0 = doc.sections[0]
for s in (sec0,):
    s.page_width, s.page_height = Cm(21.0), Cm(29.7)
    s.top_margin = s.bottom_margin = s.left_margin = s.right_margin = Cm(2.5)

# ============================ 辅助函数 ============================
def para(text="", size=12, cn="宋体", bold=False, align=None, indent=True,
         space_after=0, line=1.5, color=(0, 0, 0)):
    p = doc.add_paragraph()
    if align is not None:
        p.alignment = align
    pf = p.paragraph_format
    pf.line_spacing = line
    pf.space_after = Pt(space_after)
    pf.first_line_indent = Pt(24) if indent else Pt(0)
    if text:
        r = p.add_run(text)
        set_run_font(r, cn=cn, size=size, bold=bold, color=color)
    return p

def h1(text):
    p = doc.add_heading(level=1)
    r = p.add_run(text)
    set_run_font(r, cn="黑体", size=14, bold=True)
    return p

def h2(text):
    p = doc.add_heading(level=2)
    r = p.add_run(text)
    set_run_font(r, cn="黑体", size=12, bold=True)
    return p

def caption(text):
    p = para(text, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False,
             space_after=6, line=1.0)
    return p

def add_image(path, width_cm=14.5):
    with Image.open(path) as im:
        w, h = im.size
    if h > w:
        width_cm = 9.0
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.space_before = Pt(4)
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    return p

def shade_cell(cell, fill="D9D9D9"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)

def set_cell_text(cell, text, bold=False, size=10.5, align=WD_ALIGN_PARAGRAPH.CENTER):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.space_before = Pt(2)
    r = p.add_run(str(text))
    set_run_font(r, size=size, bold=bold)

def make_table(headers, rows, widths=None, body_align=None):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tbl = table._tbl
    tblPr = tbl.tblPr
    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    tblPr.append(layout)

    for j, htext in enumerate(headers):
        c = table.rows[0].cells[j]
        shade_cell(c)
        set_cell_text(c, htext, bold=True)
    # 表头重复 + 行不可拆分
    trPr = table.rows[0]._tr.get_or_add_trPr()
    th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
    cs = OxmlElement("w:cantSplit"); trPr.append(cs)

    for i, row in enumerate(rows, start=1):
        trPr = table.rows[i]._tr.get_or_add_trPr()
        cs = OxmlElement("w:cantSplit"); trPr.append(cs)
        for j, val in enumerate(row):
            c = table.rows[i].cells[j]
            if body_align and body_align[j] == "l":
                al = WD_ALIGN_PARAGRAPH.LEFT
            elif body_align and body_align[j] == "r":
                al = WD_ALIGN_PARAGRAPH.RIGHT
            else:
                al = WD_ALIGN_PARAGRAPH.CENTER
            set_cell_text(c, val, align=al)

    if widths:
        for j, wcm in enumerate(widths):
            for row in table.rows:
                row.cells[j].width = Cm(wcm)

    # 小表整体保持在同一页：除最后一行外，单元格段落与下一行同页；表题与首行同页
    for row in table.rows[:-1]:
        for c in row.cells:
            for pgh in c.paragraphs:
                pgh.paragraph_format.keep_with_next = True
    prev_el = tbl.getprevious()
    if prev_el is not None and prev_el.tag == qn("w:p"):
        from docx.text.paragraph import Paragraph
        Paragraph(prev_el, table._parent).paragraph_format.keep_with_next = True
    return table

def code_block(code, size=9):
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = table.rows[0].cells[0]
    shade_cell(cell, "F6F8FA")
    cell.width = Cm(16.0)
    p0 = cell.paragraphs[0]
    p0.paragraph_format.first_line_indent = Pt(0)
    p0.paragraph_format.line_spacing = 1.15
    for i, line in enumerate(code.split("\n")):
        p = p0 if i == 0 else cell.add_paragraph()
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(line if line else " ")
        set_run_font(r, cn="宋体", en="Consolas", size=size)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table

def add_hyperlink(paragraph, url, text, size=10.5):
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:eastAsia"), "宋体")
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rPr.append(rFonts)
    sz = OxmlElement("w:sz"); sz.set(qn("w:val"), str(int(size * 2))); rPr.append(sz)
    color = OxmlElement("w:color"); color.set(qn("w:val"), "0563C1"); rPr.append(color)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rPr.append(u)
    new_run.append(rPr)
    t = OxmlElement("w:t"); t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)

# ============================ 封面 ============================
for _ in range(2):
    para("", indent=False)
p = para("湖南工商大学", size=26, cn="黑体", bold=True,
         align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, space_after=10)
para("计算机视觉开源项目扩展实践", size=15, cn="楷体",
     align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, space_after=30)
para("实 验 报 告", size=36, cn="黑体", bold=True,
     align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, space_after=36)
para("——基于 YOLOv8 与 ByteTrack 的车辆自动计数系统", size=15, cn="黑体",
     align=WD_ALIGN_PARAGRAPH.CENTER, indent=False, space_after=40)

cover_items = [
    ("课程名称", "计算机视觉（开源项目实践）"),
    ("实践题目", "基于 YOLOv8 与 ByteTrack 的车辆自动计数系统"),
    ("专　　业", "人工智能"),
    ("班　　级", "智城2402班"),
    ("学　　号", "2429020039"),
    ("姓　　名", "陈贝琳"),
    ("学　　院", "人工智能与机器人学院"),
    ("指导教师", "文　豪"),
]
for label, value in cover_items:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing = 1.8
    r1 = p.add_run(f"{label}：")
    set_run_font(r1, cn="黑体", size=13, bold=True)
    r2 = p.add_run(value)
    set_run_font(r2, cn="宋体", size=13)

for _ in range(2):
    para("", indent=False)
para("2026 年 12 月 29 日", size=13, align=WD_ALIGN_PARAGRAPH.CENTER, indent=False)

# ============================ 目录节 ============================
toc_sec = doc.add_section(WD_SECTION.NEW_PAGE)
toc_sec.page_width, toc_sec.page_height = Cm(21.0), Cm(29.7)
toc_sec.top_margin = toc_sec.bottom_margin = Cm(2.5)
toc_sec.left_margin = toc_sec.right_margin = Cm(2.5)

para("目　录", size=16, cn="黑体", bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
     indent=False, space_after=10)

toc_p = doc.add_paragraph()
toc_p.paragraph_format.first_line_indent = Pt(0)
run = toc_p.add_run()
fld_begin = OxmlElement("w:fldChar"); fld_begin.set(qn("w:fldCharType"), "begin")
instr = OxmlElement("w:instrText"); instr.set(qn("xml:space"), "preserve")
instr.text = r'TOC \o "1-2" \h \z \u'
fld_sep = OxmlElement("w:fldChar"); fld_sep.set(qn("w:fldCharType"), "separate")
placeholder = OxmlElement("w:t"); placeholder.text = "（打开文档后右键“更新域”即可生成目录页码）"
fld_end = OxmlElement("w:fldChar"); fld_end.set(qn("w:fldCharType"), "end")
run._r.append(fld_begin); run._r.append(instr); run._r.append(fld_sep)
run._r.append(placeholder); run._r.append(fld_end)
set_run_font(run, size=10.5)

# ============================ 正文节 ============================
body_sec = doc.add_section(WD_SECTION.NEW_PAGE)
body_sec.page_width, body_sec.page_height = Cm(21.0), Cm(29.7)
body_sec.top_margin = body_sec.bottom_margin = Cm(2.5)
body_sec.left_margin = body_sec.right_margin = Cm(2.5)

# 页脚页码（仅正文节）
for sec in doc.sections:
    sec.footer.is_linked_to_previous = False
    for p in sec.footer.paragraphs:
        p.text = ""
footer_p = body_sec.footer.paragraphs[0]
footer_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
footer_p.paragraph_format.first_line_indent = Pt(0)
fr = footer_p.add_run()
b = OxmlElement("w:fldChar"); b.set(qn("w:fldCharType"), "begin")
it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = "PAGE"
e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), "end")
fr._r.append(b); fr._r.append(it); fr._r.append(e)
set_run_font(fr, size=10.5)
# 正文页码从 1 开始
sectPr = body_sec._sectPr
pgNum = OxmlElement("w:pgNumType"); pgNum.set(qn("w:start"), "1")
sectPr.append(pgNum)

# ---------- 1 实验目的 ----------
h1("1 实验目的")
para("本次实践以 GitHub 上的计算机视觉开源项目为基础，完成“环境配置—模型跑通—功能扩展—结果演示—报告撰写”的完整流程，具体目标如下：")
for t in [
    "（1）调研并选择一个与目标检测相关的 CV 开源项目，理解其功能、许可证与基本使用方法；",
    "（2）在本机 Windows 环境中完成 Python 依赖、PyTorch 与预训练权重的配置，成功跑通官方检测与跟踪能力；",
    "（3）在开源模型之上自主实现一个具有实际功能的小型应用——基于虚拟计数线的车辆自动计数系统，完成检测、跟踪、越线判定、统计报表与可视化；",
    "（4）使用真实视频运行系统，保存标注视频、事件明细、汇总表与统计图，依据真实结果撰写实验报告；",
    "（5）将代码、演示与报告整理到 GitHub 仓库，形成可复现、可提交的完整作业成果。",
]:
    para(t)

# ---------- 2 选题与开源项目调研 ----------
h1("2 选题与开源项目调研")
h2("2.1 任务要求")
para("题干要求在 GitHub 上选择一个计算机视觉开源项目（可从目标检测、姿态估计、图像分割、图像生成等方向中选择），配置环境并跑通，再自主实现一个有实际功能的小型应用，最终提交 GitHub 项目地址、代码、运行演示与实验报告。参考项目包括 Ultralytics YOLO、YOLOv5、MediaPipe、rembg、Diffusers 等。")
h2("2.2 开源项目选型")
para("结合本机无独立 NVIDIA GPU、CPU 可运行、资料丰富且便于扩展的特点，本项目选择 Ultralytics YOLOv8 作为检测框架，并使用其内置的 ByteTrack 多目标跟踪器，在其上扩展车辆越线计数业务。主要开源项目如表 1 所示。")
caption("表 1　主要开源项目与用途")
make_table(
    ["项目", "地址", "在本系统中的作用"],
    [
        ["Ultralytics YOLOv8", "github.com/ultralytics/ultralytics", "车辆目标检测，提供预训练权重与 model.track 跟踪接口"],
        ["ByteTrack", "github.com/ifzhang/ByteTrack", "多目标跟踪算法，为每辆车分配稳定 track_id（Ultralytics 内置 bytetrack.yaml）"],
        ["Roboflow Supervision", "github.com/roboflow/supervision", "越线计数教程与示例视频 vehicles.mp4 的来源参考"],
        ["COCO 数据集", "cocodataset.org", "YOLOv8 预训练数据集，含小汽车、摩托车、公交车、卡车等类别"],
        ["OpenCV", "opencv.org", "视频读写、绘制检测框与标注视频编码"],
    ],
    widths=[3.4, 5.6, 7.0], body_align=["l", "l", "l"],
)
h2("2.3 选型理由")
para("第一，YOLOv8 是当前使用最广泛的一阶段检测框架之一，文档完善、安装简单，CPU 环境下使用 yolov8s 权重仍可达到约 11.6 FPS 的处理速度，适合课程实践；第二，Ultralytics 已将 ByteTrack 集成进 model.track 接口，无需额外部署跟踪服务；第三，“目标检测＋跟踪＋越线计数”是智慧交通中的典型应用（车流量统计、路口流量分析、停车场管理等），业务闭环完整，便于展示从算法到报表的工程能力，而不是简单运行官方示例。")

# ---------- 3 实验环境与素材 ----------
h1("3 实验环境与素材")
h2("3.1 软硬件环境")
para("实验在个人笔记本上完成，未使用独立显卡，全部推理与视频处理均在 CPU 上运行，真实环境信息如表 2 所示。")
caption("表 2　实验软硬件环境（实测）")
make_table(
    ["类别", "配置 / 版本"],
    [
        ["操作系统", "Microsoft Windows 11 家庭中文版"],
        ["处理器", "13th Gen Intel Core i7-13700H"],
        ["显卡", "无独立 NVIDIA GPU，使用 CPU 推理（torch.cuda.is_available()=False）"],
        ["Python", "3.9（Anaconda 虚拟环境 deep）"],
        ["深度学习框架", "torch 2.5.1+cpu、torchvision 0.20.1+cpu"],
        ["检测框架", "ultralytics 8.4.265（YOLOv8s 权重，ByteTrack 跟踪器）"],
        ["视觉与数据处理", "opencv-python 4.13.0.92、Pillow 9.5.0、numpy 1.26.4、pandas 2.3.3"],
        ["可视化与文档", "matplotlib 3.9.4、python-docx 1.2.0、PowerShell"],
    ],
    widths=[3.6, 12.4], body_align=["l", "l"],
)
h2("3.2 实验素材")
para("视频素材选用 Roboflow Supervision 官方越线计数教程使用的 vehicles.mp4：原片为 3840×2160、25 fps、538 帧的高速双向车道画面，为降低 CPU 解码与推理压力，使用 OpenCV 等比转码为 1280×720（共 538 帧，约 21.5 秒），画面中包含小汽车与卡车，双向车流清晰。图片素材使用 Ultralytics 官方示例 bus.jpg（城市公交车场景），用于验证图片检测模式。素材版权归原作者所有，仅用于课程学习。")

# ---------- 4 系统设计与实现 ----------
h1("4 系统设计与实现")
h2("4.1 总体流程")
para("系统采用“逐帧检测—多目标跟踪—越线判定—统计输出”的流水线结构，如图 1 所示。视频逐帧读入后，YOLOv8s 输出车辆边界框，ByteTrack 为目标分配轨迹编号，计数模块依据目标中心点与虚拟计数线的位置关系判断是否越线，最后实时绘制标注画面并在视频结束后导出 CSV 与柱状图。")
add_image(FIGS / "fig_flow.png", 15.5)
caption("图 1　车辆自动计数系统处理流程")

h2("4.2 检测与跟踪原理")
para("YOLOv8 是一阶段目标检测模型，将图像划分为网格并直接回归边界框坐标与类别概率，具有速度快、精度较高的特点。本系统只保留 COCO 数据集中与交通相关的四类目标：小汽车（类别 2）、摩托车（类别 3）、公交车（类别 5）和卡车（类别 7），置信度阈值设为 0.30，NMS 的 IoU 阈值设为 0.50。")
para("ByteTrack 是一种“关联每一个检测框”的多目标跟踪算法：它先用高置信度检测框与卡尔曼滤波预测的轨迹进行匹配，再利用低置信度检测框二次匹配，以减少遮挡场景下的目标丢失；匹配成功后为同一辆车分配稳定的 track_id。Ultralytics 通过 model.track(..., tracker=\"bytetrack.yaml\", persist=True) 调用该能力，persist=True 保证视频帧之间的跟踪状态连续。")

h2("4.3 越线计数算法")
para("在画面中设置一条水平虚拟计数线，其纵坐标 line_y = 画面高度 × 0.69（720p 下约为 497 像素，位置参考 Supervision 官方教程的 1500/2160）。对每个跟踪目标，取检测框中心点 (cx, cy)，并记录其上一帧中心点纵坐标 py。当相邻两帧中心点分别位于计数线两侧时，判定为一次越线：")
code_block(
    "下行：py < line_y <= cy      （中心点由线上方移动到线下方，y 增大）\n"
    "上行：py > line_y >= cy      （中心点由线下方移动到线上方，y 减小）"
)
para("为避免同一辆车在线附近抖动导致重复计数，系统为每个 track_id 维护 counted 标志，仅在该轨迹第一次穿越计数线时计数一次；同时记录目标丢失帧数，若同一 ID 消失超过 15 帧后重新出现，则重置其历史坐标，防止跨场景误判。针对单帧类别误判（例如卡车在部分帧被识别为小汽车），系统对同一轨迹的所有检测类别进行多数投票，以投票结果作为该次越线事件的最终类别。")
para("若车辆横向行驶，可通过 --orientation vertical 切换为垂直计数线，判定逻辑相应改为比较中心点横坐标，并统计“左行 / 右行”，无需修改核心代码。")

h2("4.4 工程结构")
para("项目按“配置—核心算法—入口—工具—产物”组织，目录结构如下：")
code_block(
    "vehicle-counting-system/\n"
    "├── config.py               # 类别、阈值、计数线位置、路径等全局配置\n"
    "├── vehicle_counter.py      # 检测+跟踪+越线计数+中文绘制核心模块\n"
    "├── run_demo.py             # 命令行入口（视频/图片模式，生成全部结果）\n"
    "├── tools/\n"
    "│   ├── download_assets.py  # 下载示例素材与 yolov8s.pt\n"
    "│   ├── transcode.py        # 4K 视频转码为 720p\n"
    "│   ├── inspect_video.py    # 抽取参考帧以选择计数线\n"
    "│   └── debug_track.py      # 逐帧打印轨迹中心点，便于排查\n"
    "├── samples/                # vehicles.mp4（主演示视频）、bus.jpg\n"
    "├── outputs/                # 标注视频、CSV、柱状图、关键帧截图\n"
    "├── requirements.txt\n"
    "└── README.md"
)

h2("4.5 关键代码")
para("越线方向判定与轨迹去重是本系统自行扩展的核心逻辑，节选如下：")
code_block(
    "def _check_crossing(self, px, py, cx, cy, line_pos):\n"
    "    if self.line_orientation == \"horizontal\":\n"
    "        if py < line_pos <= cy:\n"
    "            return \"下行\"\n"
    "        if py > line_pos >= cy:\n"
    "            return \"上行\"\n"
    "    else:\n"
    "        if px < line_pos <= cx:\n"
    "            return \"右行\"\n"
    "        if px > line_pos >= cx:\n"
    "            return \"左行\"\n"
    "    return None\n"
    "\n"
    "# 每个轨迹 ID 仅首次越线计数；类别取整条轨迹的多数投票\n"
    "if state.prev_pos is not None and not state.counted:\n"
    "    direction = self._check_crossing(px, py, cx, cy, line_pos)\n"
    "    if direction is not None:\n"
    "        stable_cid = max(state.votes, key=state.votes.get)\n"
    "        self._register_crossing(tid, stable_cid, name, direction, cx, cy, fps)\n"
    "        state.counted = True"
)

# ---------- 5 运行演示与结果分析 ----------
h1("5 运行演示与结果分析")
h2("5.1 运行方式")
para("在项目根目录激活 deep 环境后，执行以下命令即可复现全部结果：")
code_block(
    "python run_demo.py                         # 默认视频模式\n"
    "python run_demo.py --line-ratio 0.69       # 调整计数线位置\n"
    "python run_demo.py --orientation vertical  # 垂直计数线\n"
    "python run_demo.py --image                 # 图片检测模式\n"
    "python run_demo.py --device 0             # 有 NVIDIA 显卡时使用 GPU"
)
para("程序逐帧处理视频，在画面左上角实时绘制分车辆类别的上行/下行统计面板，并在 outputs 目录输出标注视频、越线事件明细 CSV、分类汇总 CSV、柱状图与关键帧截图。")

h2("5.2 检测跟踪效果")
para("图 2 为视频第 134 帧，画面中同时出现多辆小汽车与一辆卡车，检测框、类别、置信度与跟踪 ID 均稳定显示，右侧车道远离相机的车辆也能被检测并分配 ID。图 3 为第 457 帧，一辆白色重型卡车正越过绿色计数线，检测置信度为 0.88，统计面板同步更新为 7 辆。")
add_image(FIGS / "fig_track.jpg", 14.5)
caption("图 2　多目标检测与跟踪效果（第 134 帧）")
add_image(FIGS / "fig_cross.jpg", 14.5)
caption("图 3　卡车越过计数线瞬间（第 457 帧）")

h2("5.3 计数结果")
para("视频全部 538 帧处理完成后，系统共记录 9 次越线事件，汇总结果如表 3 与图 4 所示：小汽车 7 辆（上行 2、下行 5），卡车 2 辆（均为下行），摩托车与公交车为 0；平均推理加跟踪速度约为 11.6 FPS（CPU）。")
caption("表 3　车辆越线计数汇总（真实运行结果）")
make_table(
    ["车辆类别", "上行（辆）", "下行（辆）", "合计（辆）"],
    [
        ["小汽车", "2", "5", "7"],
        ["摩托车", "0", "0", "0"],
        ["公交车", "0", "0", "0"],
        ["卡车", "0", "2", "2"],
        ["总计", "2", "7", "9"],
    ],
    widths=[4.0, 3.6, 3.6, 3.6],
)
add_image(FIGS / "fig_chart.png", 13.5)
caption("图 4　车辆越线计数结果柱状图")
para("每一次越线均写入 crossing_events.csv，包含帧号、时间、跟踪 ID、类别、方向与中心点坐标，共 9 条记录，全部明细如表 4 所示（CSV 文件位于项目 outputs 目录）。")
caption("表 4　越线事件明细（共 9 条）")
make_table(
    ["帧号", "时间(s)", "ID", "类别", "方向", "x", "y"],
    [
        ["30", "1.20", "2", "小汽车", "下行", "494.0", "497.5"],
        ["40", "1.60", "4", "小汽车", "下行", "502.3", "498.7"],
        ["49", "1.96", "3", "卡车", "下行", "250.4", "498.0"],
        ["56", "2.24", "9", "小汽车", "上行", "1068.1", "495.6"],
        ["232", "9.28", "10", "小汽车", "下行", "356.5", "500.2"],
        ["371", "14.84", "16", "小汽车", "下行", "309.5", "500.5"],
        ["401", "16.04", "41", "小汽车", "上行", "1091.6", "494.4"],
        ["465", "18.60", "22", "卡车", "下行", "256.0", "499.6"],
        ["509", "20.36", "40", "小汽车", "下行", "391.1", "498.9"],
    ],
    widths=[1.8, 2.0, 1.6, 2.4, 2.0, 2.4, 2.4],
)

h2("5.4 图片模式演示")
para("除视频外，系统支持单张图片检测。对官方示例 bus.jpg 运行图片模式，yolov8s 正确检出 1 辆公交车，置信度为 0.921，标注结果如图 5 所示。")
add_image(FIGS / "fig_image.jpg", 9.5)
caption("图 5　图片模式公交车检测结果（置信度 0.921）")

h2("5.5 结果分析与误差讨论")
para("从运行结果看，系统能够完成“检测—跟踪—越线—统计—报表”的完整闭环，计数事件与画面中车辆通过计数线的过程一致。结合视频视角，仍存在以下误差来源：")
for t in [
    "（1）透视与小目标：高速远端车辆尺寸很小，YOLOv8s 存在漏检，部分车辆在到达计数线前丢失轨迹；",
    "（2）跟踪 ID 切换：遮挡、车辆重叠或检测抖动时 ByteTrack 可能分配新 ID，导致同一辆车被重复计数或类别抖动（本系统已用 ID 去重与类别投票缓解，但无法完全消除）；",
    "（3）计数线位置：计数线位于画面下方（约 69% 高度），视频开始时已经位于线下方的车辆不会被统计，因此结果是“通过该线的车辆数”，不等同于画面中出现的全部车辆数；",
    "（4）方向口径：本视频为双向车道，左侧车道车辆驶向镜头（下行）、右侧车道车辆驶离镜头（上行），方向统计与车道走向一致；",
    "（5）性能：CPU 上约 11.6 FPS，可满足离线分析；若接入实时摄像头，建议使用 yolov8n 轻量权重、降低输入分辨率或使用 GPU 加速。",
]:
    para(t)

# ---------- 6 总结 ----------
h1("6 总结与改进方向")
para("本次实践在 Ultralytics YOLOv8 与 ByteTrack 开源项目的基础上，独立设计并实现了车辆越线自动计数系统，完成了环境搭建、视频与图片两种模式的真实运行、9 次越线事件的统计与可视化，以及代码、数据和报告的整理。通过该项目，作者对目标检测、多目标跟踪、坐标几何判定、CSV/图表报表和工程化组织有了更具体的理解。")
para("后续可从以下方向改进：一是引入区域检测（ROI）与轨迹平滑，降低远端小目标漏检和 ID 切换影响；二是增加越线冷却时间与虚拟检测区域，适应拥堵、多车道场景；三是接入摄像头或 RTSP 实时流，开发 Gradio/Web 操作界面；四是扩展车型细分、车流量时序曲线与 Excel 报表，并与交通流量预测模型联动。")

# ---------- 7 GitHub ----------
h1("7 GitHub 提交与复现说明")
para("项目代码与演示产物已提交至 GitHub 仓库（公开仓库）：")
code_block("https://github.com/cbl-star/vehicle-counting-system")
para("仓库提交物包括：全部源码（config.py、vehicle_counter.py、run_demo.py、tools/）、requirements.txt、README.md、示例视频 samples/vehicles.mp4、运行结果 outputs/（标注视频、CSV、柱状图、截图）以及本实验报告（Word 与 PDF 版本）。模型权重 yolov8s.pt 已在 .gitignore 中忽略，首次运行时由 Ultralytics 自动下载。")
para("老师或同学克隆仓库并复现全部结果的常用命令如下：")
code_block(
    "git clone https://github.com/cbl-star/vehicle-counting-system.git\n"
    "cd vehicle-counting-system\n"
    "pip install -r requirements.txt\n"
    "python run_demo.py"
)
para("如在本机已有代码目录中更新，可执行 git pull 同步最新提交；运行方式与参数说明详见仓库 README.md。")

# ---------- 参考文献 ----------
h1("参考文献")
refs = [
    ("[1] Ultralytics. YOLOv8 Documentation. ", "https://docs.ultralytics.com"),
    ("[2] Ultralytics. ultralytics GitHub Repository. ", "https://github.com/ultralytics/ultralytics"),
    ("[3] Zhang Y, Sun P, Jiang Y, et al. ByteTrack: Multi-Object Tracking by Associating Every Detection Box. ECCV, 2022. ", "https://github.com/ifzhang/ByteTrack"),
    ("[4] Roboflow. Supervision: Count Objects Crossing the Line. ", "https://supervision.roboflow.com/latest/notebooks/count-objects-crossing-the-line/"),
    ("[5] Lin T Y, Maire M, Belongie S, et al. Microsoft COCO: Common Objects in Context. ", "https://cocodataset.org"),
    ("[6] OpenCV. Open Source Computer Vision Library. ", "https://opencv.org"),
    ("[7] Roboflow. Supervision Video Examples (vehicles.mp4). ", "https://github.com/roboflow/supervision"),
]
for text, url in refs:
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(0)
    p.paragraph_format.line_spacing = 1.5
    r = p.add_run(text)
    set_run_font(r, size=10.5)
    add_hyperlink(p, url, url, size=10.5)

doc.save(OUT)
print("saved:", OUT)
