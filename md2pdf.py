# -*- coding: utf-8 -*-
# AI使用声明：
# - 是否使用AI大模型辅助：是
# - 使用环节：概念理解/代码调试/逻辑梳理/改进设计
# - AI工具名称：其他（WorkBuddy）
# - 本人确认核心代码由本人独立编写，理解每一行代码的含义
"""把实验报告.md 渲染为 PDF（matplotlib PdfPages，支持中文/表格/代码块/插图）。"""
import os
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

HERE = os.path.dirname(os.path.abspath(__file__))
MD = os.path.join(HERE, "实验报告.md")
OUT = os.path.join(HERE, "实验报告.pdf")

plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei", "SimSun", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

PAGE_W, PAGE_H = 8.27, 11.69  # A4
MARGIN = 0.55
MAX_LINES = 48


class Page:
    def __init__(self, pdf):
        self.pdf = pdf
        self.fig = None
        self.y = 0.0
        self.n = 0

    def new(self):
        if self.fig is not None:
            self.save()
        self.fig = plt.figure(figsize=(PAGE_W, PAGE_H))
        self.fig.patch.set_facecolor("white")
        self.y = 1.0 - MARGIN / PAGE_H

    def save(self):
        self.fig.savefig(self.pdf, format="pdf")
        plt.close(self.fig)
        self.fig = None

    def space(self, h):
        if self.y - h < MARGIN / PAGE_H:
            self.new()
        self.y -= h


def wrap(text, width):
    """按显示宽度折行（中文按 2 单位计）。"""
    lines, cur, w = [], "", 0
    for ch in text:
        cw = 2 if ord(ch) > 127 else 1
        if w + cw > width:
            lines.append(cur)
            cur, w = "", 0
        cur += ch
        w += cw
    if cur:
        lines.append(cur)
    return lines or [""]


def draw_lines(page, lines, size=9.2, color="#1a1a1a", lh=0.020, weight="normal",
               family=None, mono=False):
    for line in lines:
        page.space(lh + 0.003)
        # 代码块含中文，用支持中文的 SimHei 而非等宽字体，避免缺字
        fam = "SimHei" if mono else family
        page.fig.text(MARGIN / PAGE_W, page.y, line, fontsize=size, color=color,
                      fontweight=weight, va="top", family=fam)


def add_image(page, path, max_h=0.34):
    """按可用页宽等比缩放插图；过高时按 max_h 限制并居中。

    注意：ax 的尺寸用「图坐标比例」表示，而像素宽高比是物理尺寸比，
    两者必须分别换算，否则宽图会被错误地缩成一小块。
    """
    if not os.path.exists(path):
        return
    img = plt.imread(path)
    ratio = img.shape[1] / img.shape[0]          # 宽 / 高（像素）
    avail_w_frac = (PAGE_W - 2 * MARGIN) / PAGE_W
    # 图坐标下的宽高比 = 物理宽高比 × (页面高 / 页面宽)
    frac_ratio = ratio * (PAGE_H / PAGE_W)
    w_frac = avail_w_frac
    h_frac = w_frac / frac_ratio
    if h_frac > max_h:                            # 太高则按高度上限等比缩小
        h_frac = max_h
        w_frac = h_frac * frac_ratio
    if page.y - h_frac < MARGIN / PAGE_H:
        page.new()
    x_frac = MARGIN / PAGE_W + (avail_w_frac - w_frac) / 2.0   # 居中
    ax = page.fig.add_axes([x_frac, page.y - h_frac, w_frac, h_frac])
    ax.imshow(img)
    ax.axis("off")
    page.y -= h_frac + 0.02


def parse_table(lines, i):
    rows = []
    while i < len(lines) and lines[i].strip().startswith("|"):
        cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
        if not all(re.fullmatch(r":?-{3,}:?", c or "-") for c in cells):
            rows.append(cells)
        i += 1
    return rows, i


CODE_FILES = [
    ("build_scene.py", "场景搭建脚本"),
    ("cart_pole3d_env.py", "Gymnasium 环境封装"),
    ("env_check.py", "环境自检脚本"),
    ("dqn-train-v2.py", "DQN 训练程序"),
    ("dqn-demo-v2.py", "DQN 演示程序"),
]


def expand_appendix(text):
    """把 {{APPENDIX_CODE}} 展开为各源文件全文（Markdown 代码块）。"""
    out = []
    for line in text:
        if line.strip() != "{{APPENDIX_CODE}}":
            out.append(line)
            continue
        for fname, desc in CODE_FILES:
            path = os.path.join(HERE, fname)
            if not os.path.exists(path):
                continue
            out.append("")
            out.append("### %s —— %s" % (fname, desc))
            out.append("")
            out.append("```")
            with open(path, encoding="utf-8") as f:
                for src in f.read().splitlines():
                    # 制表符展开为 4 空格，超长行截断保证排版
                    out.append(src.replace("\t", "    ")[:108])
            out.append("```")
    return out


def render():
    text = expand_appendix(open(MD, encoding="utf-8").read().splitlines())
    with PdfPages(OUT) as pdf:
        page = Page(pdf)
        page.new()
        i = 0
        in_code = False
        while i < len(text):
            line = text[i]
            s = line.strip()
            if s.startswith("```"):
                in_code = not in_code
                i += 1
                continue
            if in_code:
                # 逐行渲染，page.space 会自动分页，长源码不会溢出
                draw_lines(page, [line[:108] if line else " "], size=6.6,
                           color="#123a5e", lh=0.0125, mono=True)
                i += 1
                continue
            # Markdown 图片：![](path)
            m = re.match(r"^!\[.*?\]\((.+?)\)\s*$", s)
            if m:
                img_path = os.path.join(HERE, m.group(1))
                page.space(0.008)
                add_image(page, img_path, max_h=0.30)
                page.space(0.008)
                i += 1
                continue
            if s.startswith("|") and i + 1 < len(text) and re.match(r"^\s*\|[\s:\-\|]+\|\s*$", text[i + 1]):
                rows, i = parse_table(text, i)
                if rows:
                    page.space(0.006)
                    hdr = rows[0]
                    ncol = len(hdr)
                    col_w = (PAGE_W - 2 * MARGIN) / ncol
                    # 表头
                    page.space(0.026)
                    for j, c in enumerate(hdr):
                        for k, ln in enumerate(wrap(c, int(col_w * 12))[:2]):
                            page.fig.text(MARGIN / PAGE_W + j * col_w / PAGE_W,
                                          page.y - k * 0.012, ln, fontsize=7.4,
                                          fontweight="bold", color="white", va="top")
                    page.fig.add_artist(plt.Rectangle(
                        (MARGIN / PAGE_W, page.y - 0.024), (PAGE_W - 2 * MARGIN) / PAGE_W,
                        0.026, transform=page.fig.transFigure, color="#2b5b84", zorder=-1))
                    page.y -= 0.026
                    for r in rows[1:]:
                        cell_lines = [wrap(c, int(col_w * 12)) for c in r[:ncol]]
                        nr = max(len(x) for x in cell_lines)
                        rh = max(0.018, nr * 0.012)
                        if page.y - rh < MARGIN / PAGE_H:
                            page.new()
                            page.space(0.026)
                            for j, c in enumerate(hdr):
                                page.fig.text(MARGIN / PAGE_W + j * col_w / PAGE_W, page.y,
                                              wrap(c, int(col_w * 12))[0], fontsize=7.4,
                                              fontweight="bold", color="white", va="top")
                            page.fig.add_artist(plt.Rectangle(
                                (MARGIN / PAGE_W, page.y - 0.024),
                                (PAGE_W - 2 * MARGIN) / PAGE_W, 0.026,
                                transform=page.fig.transFigure, color="#2b5b84", zorder=-1))
                            page.y -= 0.026
                        for j, cls in enumerate(cell_lines):
                            for k, ln in enumerate(cls[:4]):
                                page.fig.text(MARGIN / PAGE_W + j * col_w / PAGE_W + 0.002,
                                              page.y - k * 0.012, ln, fontsize=7.0,
                                              color="#222", va="top")
                        page.y -= rh + 0.004
                    page.space(0.006)
                continue
            if s.startswith("# "):
                page.space(0.01)
                draw_lines(page, wrap(s[2:], 66), size=17, weight="bold", color="#12314f", lh=0.032)
                page.space(0.006)
            elif s.startswith("## "):
                page.space(0.014)
                draw_lines(page, wrap(s[3:], 72), size=12.5, weight="bold", color="#1b4f7a", lh=0.026)
                page.space(0.004)
            elif s.startswith("### "):
                page.space(0.010)
                draw_lines(page, wrap(s[4:], 78), size=10.5, weight="bold", color="#245b87", lh=0.023)
            elif s == ">":
                page.space(0.006)   # 空引用行：仅作段间距，不渲染 ">" 字符
            elif s.startswith("> "):
                draw_lines(page, wrap(s[2:], 92), size=8.6, color="#555", lh=0.018)
            elif s.startswith("- ") or re.match(r"^\d+\.\s", s):
                draw_lines(page, wrap("  " + s, 96), size=8.9, lh=0.018)
            elif s == "---":
                page.space(0.010)
                page.fig.add_artist(plt.Line2D(
                    [MARGIN / PAGE_W, 1 - MARGIN / PAGE_W], [page.y, page.y],
                    transform=page.fig.transFigure, color="#ccc", lw=0.8))
                page.space(0.012)
            elif s == "":
                page.space(0.008)
            else:
                # 行内加粗/代码简单处理：去 markdown 标记
                clean = re.sub(r"\*\*(.+?)\*\*", r"\1", s)
                clean = re.sub(r"`(.+?)`", r"\1", clean)
                draw_lines(page, wrap(clean, 96), size=9.0, lh=0.0185)
            i += 1
        page.save()
    print("[完成] PDF 已生成：%s (%.2f MB)" % (OUT, os.path.getsize(OUT) / 1024 / 1024))
    # 同时输出按学号姓名正式命名的副本，便于直接提交
    import shutil
    formal = os.path.join(HERE, "202330807154_陈本深_项目报告.pdf")
    shutil.copyfile(OUT, formal)
    print("[完成] 正式命名副本：%s (%.2f MB)" % (formal, os.path.getsize(formal) / 1024 / 1024))


if __name__ == "__main__":
    render()
