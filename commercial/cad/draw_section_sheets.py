# -*- coding: utf-8 -*-
"""Section sheets for the photoelectric shooting set, drawn from the confirmed renders."""

from __future__ import annotations

import math
import os

from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.pagesizes import A3, landscape
from reportlab.pdfgen import canvas as pdfcanvas

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "structure", "sections")
FONT_REG = r"C:\Windows\Fonts\msyh.ttc"
FONT_BD = r"C:\Windows\Fonts\msyhbd.ttc"
DPI = 180
PAGE_W, PAGE_H = 420.0, 297.0

INK = (28, 32, 36)
INK2 = (70, 78, 86)
MUTED = (110, 118, 126)
LINE = (36, 40, 46)
THIN = (130, 138, 146)
PAPER = (255, 255, 255)
SHELL = (232, 235, 238)
CAVITY = (250, 251, 252)
CYAN = (0, 196, 214)
CYAN_DK = (0, 148, 166)
STEEL = (168, 174, 180)
STEEL_DK = (88, 94, 102)
PCB = (46, 122, 78)
PCB_DK = (28, 84, 52)
BATT = (48, 54, 62)
LASER = (188, 68, 60)
LENS = (86, 164, 194)
DIFF = (232, 228, 214)
WEIGHT = (88, 92, 98)
ORANGE = (196, 112, 48)
WHITE = (255, 255, 255)
HATCH = (96, 104, 112)
CUT = (176, 48, 48)


def mm(v: float) -> int:
    return int(round(v * DPI / 25.4))


def font(size_mm: float, bold: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_BD if bold and os.path.exists(FONT_BD) else FONT_REG
    return ImageFont.truetype(path, max(10, mm(size_mm)))


class Sheet:
    def __init__(self) -> None:
        self.img = Image.new("RGB", (mm(PAGE_W), mm(PAGE_H)), PAPER)
        self.d = ImageDraw.Draw(self.img)

    def p(self, x: float, y: float) -> tuple[int, int]:
        return mm(x), mm(PAGE_H - y)

    def line(self, a, b, fill=LINE, w=0.25) -> None:
        self.d.line([self.p(*a), self.p(*b)], fill=fill, width=max(1, mm(w)))

    def poly(self, pts, fill=None, outline=LINE, w=0.3) -> None:
        xy = [self.p(x, y) for x, y in pts]
        self.d.polygon(xy, fill=fill, outline=outline)
        if outline:
            self.d.line(xy + [xy[0]], fill=outline, width=max(1, mm(w)))

    def rect(self, x, y, w, h, fill=None, outline=LINE, lw=0.3) -> None:
        self.d.rectangle([self.p(x, y + h), self.p(x + w, y)], fill=fill, outline=outline, width=max(1, mm(lw)))

    def rrect(self, x, y, w, h, r, fill=None, outline=LINE, lw=0.3) -> None:
        self.d.rounded_rectangle(
            [self.p(x, y + h), self.p(x + w, y)],
            radius=max(1, mm(r)),
            fill=fill,
            outline=outline,
            width=max(1, mm(lw)),
        )

    def circle(self, cx, cy, r, fill=None, outline=LINE, lw=0.3) -> None:
        self.d.ellipse(
            [self.p(cx - r, cy + r), self.p(cx + r, cy - r)],
            fill=fill,
            outline=outline,
            width=max(1, mm(lw)),
        )

    def text(self, x, y, s, size=2.6, fill=INK, bold=False, anchor="lm") -> None:
        self.d.text(self.p(x, y), s, font=font(size, bold), fill=fill, anchor=anchor)

    def hatch_poly(self, pts, spacing=1.5, angle=45.0) -> None:
        mask = Image.new("L", self.img.size, 0)
        ImageDraw.Draw(mask).polygon([self.p(x, y) for x, y in pts], fill=255)
        hatch = Image.new("RGB", self.img.size, PAPER)
        hd = ImageDraw.Draw(hatch)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        minx, maxx = min(xs) - 6, max(xs) + 6
        miny, maxy = min(ys) - 6, max(ys) + 6
        span = (maxx - minx) + (maxy - miny)
        rad = math.radians(angle)
        dx, dy = math.cos(rad), math.sin(rad)
        nx, ny = -dy, dx
        n = int(span / spacing) + 6
        for i in range(-n, n):
            ox = minx + i * spacing * nx
            oy = miny + i * spacing * ny
            hd.line(
                [self.p(ox - dx * span, oy - dy * span), self.p(ox + dx * span, oy + dy * span)],
                fill=HATCH,
                width=max(1, mm(0.16)),
            )
        self.img.paste(hatch, mask=mask)
        self.d = ImageDraw.Draw(self.img)
        self.poly(pts, fill=None, outline=LINE, w=0.28)

    def hatch_ring(self, outer, inner, spacing=1.5) -> None:
        mask = Image.new("L", self.img.size, 0)
        md = ImageDraw.Draw(mask)
        md.polygon([self.p(x, y) for x, y in outer], fill=255)
        md.polygon([self.p(x, y) for x, y in inner], fill=0)
        hatch = Image.new("RGB", self.img.size, SHELL)
        hd = ImageDraw.Draw(hatch)
        xs = [p[0] for p in outer]
        ys = [p[1] for p in outer]
        minx, maxx = min(xs) - 6, max(xs) + 6
        miny, maxy = min(ys) - 6, max(ys) + 6
        span = (maxx - minx) + (maxy - miny)
        rad = math.radians(45)
        dx, dy = math.cos(rad), math.sin(rad)
        nx, ny = -dy, dx
        n = int(span / spacing) + 6
        for i in range(-n, n):
            ox = minx + i * spacing * nx
            oy = miny + i * spacing * ny
            hd.line(
                [self.p(ox - dx * span, oy - dy * span), self.p(ox + dx * span, oy + dy * span)],
                fill=HATCH,
                width=max(1, mm(0.16)),
            )
        self.img.paste(hatch, mask=mask)
        self.d = ImageDraw.Draw(self.img)
        self.poly(outer, fill=None, outline=LINE, w=0.35)
        self.poly(inner, fill=None, outline=LINE, w=0.22)

    def arrow(self, x, y, dx, dy, size=2.0) -> None:
        length = math.hypot(dx, dy) or 1.0
        ux, uy = dx / length, dy / length
        px, py = -uy, ux
        self.poly(
            [
                (x, y),
                (x - ux * size + px * size * 0.32, y - uy * size + py * size * 0.32),
                (x - ux * size - px * size * 0.32, y - uy * size - py * size * 0.32),
            ],
            fill=INK,
            outline=INK,
            w=0.1,
        )

    def dim_h(self, x0, x1, y, text) -> None:
        self.line((x0, y), (x1, y), INK, 0.18)
        self.line((x0, y - 1.3), (x0, y + 1.3), INK, 0.18)
        self.line((x1, y - 1.3), (x1, y + 1.3), INK, 0.18)
        self.arrow(x0, y, -1, 0)
        self.arrow(x1, y, 1, 0)
        self.text((x0 + x1) / 2.0, y + 2.5, text, 2.3, INK, anchor="mm")

    def dim_v(self, x, y0, y1, text, right=True) -> None:
        self.line((x, y0), (x, y1), INK, 0.18)
        self.line((x - 1.3, y0), (x + 1.3, y0), INK, 0.18)
        self.line((x - 1.3, y1), (x + 1.3, y1), INK, 0.18)
        self.arrow(x, y0, 0, -1)
        self.arrow(x, y1, 0, 1)
        self.text(x + (2.4 if right else -2.4), (y0 + y1) / 2.0, text, 2.3, INK, anchor="lm" if right else "rm")

    def balloon(self, x, y, n) -> None:
        self.circle(x, y, 2.5, fill=WHITE, outline=INK, lw=0.28)
        self.text(x, y, str(n), 2.2, INK, True, anchor="mm")

    def callout(self, x, y, bx, by, n) -> None:
        self.circle(x, y, 0.5, fill=INK, outline=INK, lw=0.1)
        self.line((x, y), (bx, by), INK2, 0.16)
        self.balloon(bx, by, n)

    def parts_table(self, x, y, rows, title="零件表") -> None:
        self.text(x, y, title, 2.8, INK, True)
        yy = y - 5.4
        self.rect(x, yy - 4.2 * len(rows) - 1.2, 118, 4.2 * len(rows) + 5.4, fill=None, outline=THIN, lw=0.2)
        self.text(x + 2, yy, "序号", 2.1, MUTED)
        self.text(x + 14, yy, "名称", 2.1, MUTED)
        self.text(x + 62, yy, "规格", 2.1, MUTED)
        yy -= 4.0
        for n, name, spec in rows:
            self.text(x + 2, yy, str(n), 2.15, INK)
            self.text(x + 14, yy, name, 2.15, INK)
            self.text(x + 62, yy, spec, 2.15, INK2)
            yy -= 4.0

    def notes(self, x, y, lines) -> None:
        for i, t in enumerate(lines):
            self.text(x, y - i * 4.6, t, 2.35 if i else 2.7, INK, bold=(i == 0))

    def frame_and_title(self, name, number, scale, rev="D") -> None:
        self.rect(8, 8, 404, 281, fill=None, outline=INK, lw=0.5)
        self.rect(10, 10, 400, 277, fill=None, outline=INK, lw=0.2)
        self.rect(232, 10, 178, 28, fill=None, outline=INK, lw=0.35)
        self.line((232, 24), (410, 24), INK, 0.25)
        self.line((292, 10), (292, 38), INK, 0.25)
        self.line((352, 10), (352, 38), INK, 0.25)
        self.text(236, 31.2, "十环科技", 3.2, INK, True)
        self.text(236, 16.8, name, 2.8, INK, True)
        self.text(296, 31.2, number, 2.6, INK)
        self.text(296, 16.8, f"比例 {scale}", 2.4, INK)
        self.text(356, 31.2, "第一角投影", 2.4, INK)
        self.text(356, 16.8, f"版本 {rev}", 2.4, INK)
        self.text(12, 13.2, "单位 mm    未注公差 GB/T 1804-m    未注圆角 R1.5    外壳壁厚 2.2", 2.2, MUTED)

    def save(self, path: str) -> None:
        self.img.save(path, "PNG")


def draw_emitter_sheet() -> str:
    s = Sheet()
    s.frame_and_title("发射器纵剖面图", "SH-SEC-EM-001", "1:1")
    s.text(16, 278, "按确认效果图绘制。枪口在左。A—A 过枪管轴线与握把中面。", 2.5, INK2)
    s.text(16, 271.5, "A—A  纵剖面", 3.3, INK, True)

    ox, oy = 22.0, 108.0

    def X(x):
        return ox + x

    def Y(z):
        return oy + z

    outer = [
        (X(2), Y(110)),
        (X(6), Y(132)),
        (X(16), Y(136)),
        (X(194), Y(136)),
        (X(206), Y(130)),
        (X(208), Y(116)),
        (X(204), Y(108)),
        (X(176), Y(106)),
        (X(188), Y(100)),
        (X(200), Y(78)),
        (X(206), Y(52)),
        (X(202), Y(30)),
        (X(198), Y(2)),
        (X(160), Y(2)),
        (X(156), Y(28)),
        (X(152), Y(54)),
        (X(146), Y(80)),
        (X(138), Y(86)),
        (X(86), Y(86)),
        (X(78), Y(78)),
        (X(22), Y(78)),
        (X(16), Y(86)),
        (X(16), Y(108)),
        (X(2), Y(110)),
    ]
    inner = [
        (X(6), Y(112)),
        (X(10), Y(130)),
        (X(18), Y(133.2)),
        (X(192), Y(133.2)),
        (X(202), Y(128)),
        (X(203.5), Y(117)),
        (X(200), Y(111)),
        (X(174), Y(109)),
        (X(186), Y(100)),
        (X(196), Y(78)),
        (X(201), Y(52)),
        (X(197), Y(32)),
        (X(193), Y(6)),
        (X(164), Y(6)),
        (X(160), Y(30)),
        (X(156), Y(56)),
        (X(150), Y(80)),
        (X(142), Y(83.5)),
        (X(90), Y(83.5)),
        (X(82), Y(80.5)),
        (X(26), Y(80.5)),
        (X(20), Y(88)),
        (X(20), Y(110)),
        (X(6), Y(112)),
    ]
    s.hatch_ring(outer, inner, 1.45)
    s.poly(inner, fill=CAVITY, outline=LINE, w=0.2)

    # slide cavity already inside inner; draw functional parts
    s.rrect(X(8), Y(119.0), 4.4, 9.6, 1.0, fill=STEEL_DK, outline=LINE, lw=0.2)
    s.rrect(X(12.6), Y(119.2), 40.0, 9.2, 1.0, fill=LASER, outline=LINE, lw=0.22)
    s.circle(X(8.4), Y(123.8), 1.2, fill=ORANGE, outline=LINE, lw=0.12)
    s.rrect(X(8), Y(108.8), 4.0, 8.2, 0.8, fill=STEEL, outline=LINE, lw=0.2)
    s.rect(X(8.2), Y(109.2), 2.0, 7.4, fill=LENS, outline=LINE, lw=0.12)
    s.rrect(X(12.4), Y(109.4), 23.0, 7.0, 0.6, fill=STEEL_DK, outline=LINE, lw=0.2)

    s.line((X(16), Y(128.8)), (X(54), Y(128.8)), CYAN_DK, 0.65)
    s.line((X(54), Y(128.8)), (X(68), Y(104.2)), CYAN_DK, 0.65)

    s.rect(X(100), Y(123.0), 20.0, 4.0, fill=WEIGHT, outline=LINE, lw=0.2)
    s.rrect(X(132), Y(114.8), 30.0, 15.0, 1.0, fill=STEEL, outline=LINE, lw=0.22)
    s.rect(X(162), Y(119.2), 10.0, 6.0, fill=STEEL_DK, outline=LINE, lw=0.18)
    s.rect(X(40), Y(111.6), 120.0, 1.6, fill=CYAN, outline=CYAN_DK, lw=0.12)
    s.rrect(X(176), Y(118.8), 9.0, 7.2, 0.8, fill=CYAN, outline=CYAN_DK, lw=0.16)

    s.rect(X(20), Y(136), 3.0, 6.0, fill=STEEL_DK, outline=LINE, lw=0.18)
    s.rect(X(196), Y(136), 2.2, 6.0, fill=STEEL_DK, outline=LINE, lw=0.18)
    s.rect(X(201), Y(136), 2.2, 6.0, fill=STEEL_DK, outline=LINE, lw=0.18)

    s.rect(X(64), Y(91.0), 96.0, 1.6, fill=PCB, outline=PCB_DK, lw=0.2)
    s.rect(X(78), Y(92.8), 10.0, 3.2, fill=(36, 40, 46), outline=LINE, lw=0.12)
    s.circle(X(112), Y(97.4), 10.0, fill=STEEL, outline=LINE, lw=0.22)
    s.circle(X(112), Y(97.4), 3.0, fill=STEEL_DK, outline=LINE, lw=0.12)

    s.rrect(X(108), Y(66.5), 7.5, 16.0, 1.2, fill=STEEL_DK, outline=LINE, lw=0.22)
    s.circle(X(112), Y(84.8), 1.5, fill=ORANGE, outline=LINE, lw=0.12)
    s.rect(X(114.5), Y(88.8), 4.2, 2.0, fill=STEEL, outline=LINE, lw=0.12)
    s.rrect(X(94), Y(64.0), 40.0, 16.5, 4.0, fill=PAPER, outline=LINE, lw=0.28)

    s.rrect(X(20), Y(64.5), 52.0, 13.5, 1.8, fill=SHELL, outline=LINE, lw=0.28)
    s.circle(X(32), Y(71.2), 4.0, fill=STEEL_DK, outline=LINE, lw=0.18)
    s.circle(X(48), Y(71.2), 4.0, fill=STEEL_DK, outline=LINE, lw=0.18)
    s.circle(X(32), Y(71.2), 1.8, fill=LENS, outline=LINE, lw=0.1)
    s.circle(X(48), Y(71.2), 1.8, fill=LENS, outline=LINE, lw=0.1)

    s.rect(X(171.8), Y(18.0), 10.4, 50.0, fill=BATT, outline=LINE, lw=0.22)
    s.rect(X(173.2), Y(20.0), 7.6, 7.0, fill=STEEL, outline=LINE, lw=0.12)
    s.circle(X(177), Y(44.0), 5.0, fill=WEIGHT, outline=LINE, lw=0.16)
    s.rect(X(160), Y(4.0), 34.0, 3.6, fill=SHELL, outline=LINE, lw=0.18)

    s.dim_h(X(2), X(208), Y(-10), "210")
    s.dim_v(X(216), Y(2), Y(140), "140")
    s.dim_h(X(12.6), X(52.6), Y(148), "40")
    s.dim_v(X(148), Y(18), Y(68), "50")

    s.callout(X(32), Y(124), X(32), Y(156), 1)
    s.callout(X(24), Y(113), X(8), Y(96), 2)
    s.callout(X(40), Y(128.8), X(70), Y(156), 3)
    s.callout(X(110), Y(125), X(110), Y(156), 4)
    s.callout(X(147), Y(122), X(168), Y(156), 5)
    s.callout(X(112), Y(91.8), X(78), Y(100), 6)
    s.callout(X(112), Y(97.4), X(128), Y(108), 7)
    s.callout(X(112), Y(74), X(86), Y(58), 8)
    s.callout(X(177), Y(43), X(214), Y(50), 9)
    s.callout(X(177), Y(36), X(214), Y(28), 10)
    s.callout(X(36), Y(71), X(18), Y(54), 11)
    s.callout(X(180), Y(122), X(214), Y(128), 12)

    s.parts_table(
        248,
        268,
        [
            (1, "激光模组", "VLM-650-62T  Ø10×40"),
            (2, "前置测距", "DWM3000，下枪口"),
            (3, "校准光导", "透明 PMMA → D2"),
            (4, "套筒配重", "Q235  20×10×4"),
            (5, "后座电磁铁", "JF-0530B  6 V"),
            (6, "主板", "96.0 × 34.0  R3"),
            (7, "枪声喇叭", "Ø20 × 3"),
            (8, "扳机组件", "霍尔 + Ø3 磁钢"),
            (9, "2S 电池", "10.4 × 34 × 50"),
            (10, "握把配重", "Q235  Ø10×30"),
            (11, "下挂传感仓", "效果图外形"),
            (12, "校准窗", "青色 PC，不透 650 nm"),
        ],
    )

    s.text(248, 198, "B—B  握把横剖面", 3.1, INK, True)
    bx, by = 268.0, 112.0
    s.rrect(bx, by, 36, 78, 4, fill=SHELL, outline=LINE, lw=0.35)
    s.hatch_poly([(bx, by), (bx + 2.2, by), (bx + 2.2, by + 78), (bx, by + 78)], 1.3)
    s.hatch_poly([(bx + 33.8, by), (bx + 36, by), (bx + 36, by + 78), (bx + 33.8, by + 78)], 1.3)
    s.rect(bx + 2.2, by + 2.2, 31.6, 73.6, fill=CAVITY, outline=THIN, lw=0.16)
    s.rect(bx + 1.0, by + 56.0, 34.0, 1.6, fill=PCB, outline=PCB_DK, lw=0.16)
    s.rect(bx + 1.0, by + 16.0, 34.0, 50.0, fill=BATT, outline=LINE, lw=0.22)
    s.circle(bx + 18, by + 30, 5.0, fill=WEIGHT, outline=LINE, lw=0.16)
    s.dim_h(bx, bx + 36, by - 8, "36")
    s.text(bx + 18, by + 40, "电池宽 34", 2.2, WHITE, True, anchor="mm")

    s.notes(
        16,
        92,
        [
            "技术要求",
            "1. 外形按确认效果图，包络 210 × 140 × 36。",
            "2. 枪口上孔出激光，下孔为前置测距窗。",
            "3. 青色校准窗只作外观；650 nm 回光经透明光导到主板 D2。",
            "4. 配重只保留握把仓和套筒仓，整枪含电池 1500 g ± 30 g。",
            "5. 激光 Class 1/2 须装上实管后按 IEC 60825-1 测量。",
            "6. 本图为结构剖面，不作模具图。",
        ],
    )

    path = os.path.join(OUT, "SH-SEC-EM-001.png")
    s.save(path)
    return path


def draw_receiver_sheet() -> str:
    s = Sheet()
    s.frame_and_title("接收器光路剖面图", "SH-SEC-RX-001", "1:1")
    s.text(16, 278, "正面 128 × 128 保持不变。扩散板到镜头按约 110 mm 物距布置，后部光腔加长。", 2.5, INK2)
    s.text(16, 271.5, "正面", 3.3, INK, True)

    fx, fy = 24.0, 128.0
    s.rrect(fx, fy, 128, 128, 6, fill=SHELL, outline=LINE, lw=0.4)
    s.rect(fx + 10, fy + 118.5, 78, 4.0, fill=CYAN, outline=CYAN_DK, lw=0.16)
    s.rrect(fx + 50, fy + 104, 28, 8, 1.2, fill=LENS, outline=LINE, lw=0.16)
    for dx in (-6, -2, 2, 6):
        s.circle(fx + 64 + dx, fy + 98, 0.75, fill=STEEL_DK, outline=None, lw=0)
    s.circle(fx + 64, fy + 58, 40, fill=WHITE, outline=LINE, lw=0.28)
    for r in (4, 8, 12, 16, 20, 24, 28, 32, 36, 40):
        s.circle(fx + 64, fy + 58, r, fill=None, outline=INK2, lw=0.16)
    s.text(fx + 64, fy + 58, "10", 3.0, INK, True, anchor="mm")
    s.rect(fx - 3.2, fy + 12, 6.4, 104, fill=CYAN, outline=CYAN_DK, lw=0.16)
    s.rect(fx + 124.8, fy + 12, 6.4, 104, fill=CYAN, outline=CYAN_DK, lw=0.16)
    s.line((fx - 8, fy + 64), (fx + 136, fy + 64), CUT, 0.28)
    s.text(fx - 10, fy + 64, "C", 3.0, CUT, True, anchor="rm")
    s.text(fx + 138, fy + 64, "C", 3.0, CUT, True, anchor="lm")
    s.dim_h(fx, fx + 128, fy - 10, "128")
    s.dim_v(fx + 146, fy, fy + 128, "128")
    s.dim_h(fx + 24, fx + 104, fy + 10, "Φ80")

    s.text(188, 271.5, "C—C  光路剖面", 3.3, INK, True)
    sx, sy = 196.0, 122.0
    depth = 152.0
    outer = [
        (sx, sy + 4),
        (sx + 4, sy),
        (sx + depth - 4, sy),
        (sx + depth, sy + 4),
        (sx + depth, sy + 124),
        (sx + depth - 4, sy + 128),
        (sx + 4, sy + 128),
        (sx, sy + 124),
    ]
    inner = [
        (sx + 2.2, sy + 5.2),
        (sx + 5.2, sy + 2.2),
        (sx + depth - 5.2, sy + 2.2),
        (sx + depth - 2.2, sy + 5.2),
        (sx + depth - 2.2, sy + 122.8),
        (sx + depth - 5.2, sy + 125.8),
        (sx + 5.2, sy + 125.8),
        (sx + 2.2, sy + 122.8),
    ]
    s.hatch_ring(outer, inner, 1.45)
    s.poly(inner, fill=CAVITY, outline=LINE, w=0.18)

    s.rect(sx + 2.6, sy + 24, 1.5, 80, fill=WHITE, outline=LINE, lw=0.16)
    s.rect(sx + 4.4, sy + 22, 2.0, 84, fill=DIFF, outline=LINE, lw=0.16)
    s.circle(sx + 9.0, sy + 64, 1.3, fill=ORANGE, outline=LINE, lw=0.12)
    s.line((sx + 6.4, sy + 64), (sx + 116, sy + 64), CYAN_DK, 0.22)
    s.rect(sx + 114.8, sy + 56, 2.0, 16, fill=LASER, outline=LINE, lw=0.14)
    s.rrect(sx + 117.2, sy + 57, 15.7, 14, 1.0, fill=LENS, outline=LINE, lw=0.18)
    s.rect(sx + 133.4, sy + 55, 12, 18, fill=STEEL_DK, outline=LINE, lw=0.18)
    s.rect(sx + 136.2, sy + 18, 1.6, 98, fill=PCB, outline=PCB_DK, lw=0.18)
    s.rect(sx + 3.2, sy + 104, 2.0, 10, fill=LENS, outline=LINE, lw=0.14)
    s.rect(sx + 6.2, sy + 102.6, 13, 13, fill=STEEL_DK, outline=LINE, lw=0.16)
    s.rect(sx + 42, sy + 126.4, 68, 1.6, fill=CYAN, outline=CYAN_DK, lw=0.12)
    s.rrect(sx + 58, sy - 14, 36, 14, 1.6, fill=SHELL, outline=LINE, lw=0.25)

    s.dim_h(sx, sx + depth, sy - 22, "152")
    s.dim_h(sx + 4.4, sx + 117.2, sy + 10, "约 110")
    s.dim_v(sx + depth + 8, sy, sy + 128, "128")

    s.callout(sx + 3.4, sy + 70, sx + 22, sy + 142, 1)
    s.callout(sx + 5.4, sy + 48, sx + 34, sy + 136, 2)
    s.callout(sx + 9.0, sy + 64, sx + 28, sy + 48, 3)
    s.callout(sx + 115.8, sy + 64, sx + 104, sy + 142, 4)
    s.callout(sx + 125, sy + 64, sx + 150, sy + 136, 5)
    s.callout(sx + 139.4, sy + 64, sx + 168, sy + 128, 6)
    s.callout(sx + 137, sy + 30, sx + 168, sy + 28, 7)
    s.callout(sx + 12.5, sy + 109, sx + 46, sy + 142, 8)
    s.callout(sx + 76, sy - 7, sx + 108, sy - 7, 9)

    s.parts_table(
        16,
        108,
        [
            (1, "靶面标识板", "白色 PC  1.5，Φ80"),
            (2, "扩散板", "乳白 PMMA  90×90×2"),
            (3, "解码光敏管", "SFH 2716，看散射光"),
            (4, "窄带滤光片", "MidOpt BN660"),
            (5, "镜头", "SA-03620B  Ø14×15.7"),
            (6, "全局快门相机", "ArduCAM B0109"),
            (7, "主板", "98 × 98"),
            (8, "前置测距", "DWM3000，靶面上沿"),
            (9, "俯仰安装座", "接立杆顶部"),
        ],
    )
    s.notes(
        150,
        108,
        [
            "技术要求",
            "1. 有效靶面 Φ80.0，10 环 Φ8.0，0.1 环 = 0.40。",
            "2. 相机只求光斑位置；枪号由扩散板后光敏管解码。",
            "3. 镜头无红外截止，前方加 BN660。",
            "4. 效果图薄壳深度装不下 110 mm 光路，本剖面按加长光腔。",
            "5. 底座送来 5 V，靶头再降到 3.3 V。",
            "6. 视场和 0.1 环精度须样机实测。",
        ],
    )

    path = os.path.join(OUT, "SH-SEC-RX-001.png")
    s.save(path)
    return path


def draw_system_sheet() -> str:
    s = Sheet()
    s.frame_and_title("靶机整机剖面图", "SH-SEC-SYS-001", "1:6 / 1:2")
    s.text(16, 278, "按确认效果图绘制。立式靶架：加重底座、可调立杆、顶部接收器。", 2.5, INK2)
    s.text(16, 271.5, "D—D  整机纵剖面  1:6", 3.3, INK, True)

    sc = 1.0 / 6.0
    ox, oy = 86.0, 46.0

    def X(x):
        return ox + x * sc

    def Y(z):
        return oy + z * sc

    s.rrect(X(-120), Y(8), 240 * sc, 40 * sc, 1.0, fill=SHELL, outline=LINE, lw=0.32)
    s.rect(X(-42), Y(20), 84 * sc, 2.0, fill=PCB, outline=PCB_DK, lw=0.14)
    s.rect(X(30), Y(24), 8, 6, fill=STEEL_DK, outline=LINE, lw=0.14)
    for fx in (-108, 108):
        s.circle(X(fx), Y(10), 20 * sc, fill=SHELL, outline=LINE, lw=0.22)
        s.circle(X(fx), Y(4), 17 * sc, fill=STEEL, outline=LINE, lw=0.18)

    s.rect(X(-16), Y(48), 32 * sc, 1088 * sc, fill=STEEL, outline=LINE, lw=0.28)
    s.rect(X(-12.2), Y(48), 24.4 * sc, 1088 * sc, fill=CAVITY, outline=THIN, lw=0.12)
    s.line((X(0), Y(52)), (X(0), Y(1130)), ORANGE, 0.4)

    s.rrect(X(-23), Y(600), 46 * sc, 28 * sc, 0.8, fill=CYAN, outline=CYAN_DK, lw=0.22)
    s.rect(X(23), Y(608), 10, 8, fill=STEEL_DK, outline=LINE, lw=0.16)

    s.rrect(X(-18), Y(1144), 36 * sc, 22 * sc, 0.8, fill=SHELL, outline=LINE, lw=0.22)
    rx0, rz0 = -18.0, 1136.0
    s.rrect(X(rx0), Y(rz0), 152 * sc, 128 * sc, 1.0, fill=SHELL, outline=LINE, lw=0.32)
    s.rect(X(rx0 + 3), Y(rz0 + 24), 2.0, 80 * sc, fill=WHITE, outline=LINE, lw=0.1)
    s.rect(X(rx0 + 6), Y(rz0 + 22), 2.0, 84 * sc, fill=DIFF, outline=LINE, lw=0.1)
    s.rect(X(rx0 + 116), Y(rz0 + 57), 16 * sc, 14 * sc, fill=LENS, outline=LINE, lw=0.1)
    s.rect(X(rx0 + 134), Y(rz0 + 55), 12 * sc, 18 * sc, fill=STEEL_DK, outline=LINE, lw=0.1)
    s.rect(X(rx0 + 50), Y(rz0 + 124), 50 * sc, 1.6, fill=CYAN, outline=CYAN_DK, lw=0.1)

    s.line((X(-30), Y(1200)), (X(150), Y(1200)), CUT, 0.2)
    s.text(X(154), Y(1200), "靶心 1200", 2.2, CUT, anchor="lm")

    s.dim_v(X(-148), Y(0), Y(1200), "1200", right=False)
    s.dim_h(X(-120), X(120), Y(-8), "240")
    s.dim_v(X(148), Y(0), Y(48), "48")
    s.callout(X(0), Y(614), X(28), Y(700), 1)
    s.callout(X(0), Y(400), X(28), Y(400), 2)
    s.callout(X(0), Y(24), X(28), Y(80), 3)
    s.callout(X(rx0 + 76), Y(rz0 + 64), X(28), Y(1188), 4)

    s.text(248, 271.5, "底座局部剖面  1:2", 3.1, INK, True)
    k = 0.5
    bx, by = 266.0, 176.0

    def BX(x):
        return bx + (x + 120) * k

    def BY(z):
        return by + z * k

    s.rrect(BX(-120), BY(8), 240 * k, 40 * k, 1.6, fill=SHELL, outline=LINE, lw=0.32)
    s.hatch_poly([(BX(-120), BY(8)), (BX(120), BY(8)), (BX(120), BY(12.2)), (BX(-120), BY(12.2))], 1.25)
    s.hatch_poly([(BX(-120), BY(43.8)), (BX(120), BY(43.8)), (BX(120), BY(48)), (BX(-120), BY(48))], 1.25)
    s.rect(BX(-42), BY(20), 84 * k, 2.0, fill=PCB, outline=PCB_DK, lw=0.16)
    s.rect(BX(98), BY(24), 8, 8, fill=STEEL_DK, outline=LINE, lw=0.16)
    s.rect(BX(-16), BY(48), 32 * k, 34, fill=STEEL, outline=LINE, lw=0.26)
    s.rect(BX(-12.2), BY(48), 24.4 * k, 34, fill=CAVITY, outline=THIN, lw=0.12)
    s.line((BX(0), BY(22)), (BX(0), BY(78)), ORANGE, 0.45)
    s.circle(BX(-108), BY(10), 10, fill=SHELL, outline=LINE, lw=0.22)
    s.circle(BX(108), BY(10), 10, fill=SHELL, outline=LINE, lw=0.22)
    s.dim_h(BX(-120), BX(120), BY(-8), "240")
    s.dim_v(BX(132), BY(0), BY(48), "48")

    s.text(248, 152, "立杆横剖面  1:1", 3.1, INK, True)
    cx, cy = 286.0, 112.0
    s.circle(cx, cy, 16, fill=STEEL, outline=LINE, lw=0.32)
    s.circle(cx, cy, 12.5, fill=CAVITY, outline=LINE, lw=0.22)
    s.circle(cx, cy, 2.2, fill=ORANGE, outline=LINE, lw=0.16)
    s.dim_h(cx - 16, cx + 16, cy - 24, "Φ32")
    s.text(cx + 22, cy, "内孔走 5 V 电缆", 2.3, INK2, anchor="lm")

    s.parts_table(
        248,
        78,
        [
            (1, "高度锁环", "青色，锁紧立杆"),
            (2, "立杆电缆", "底座 5 V 上行"),
            (3, "底座电源板", "84 × 56，12 V 入"),
            (4, "接收器", "加长光腔，靶心 1200"),
        ],
    )
    s.notes(
        16,
        92,
        [
            "技术要求",
            "1. 靶心名义高度 1200，调节范围 900–1500。",
            "2. 立杆外径 32。青色锁环锁紧高度。",
            "3. 底座 12 V 输入，或 PoE 分离器的 12 V。",
            "4. 底座向靶头送 5 V，电缆从立杆内孔上行。",
            "5. 四只圆脚外伸后总宽约 256。倾覆配重待复核。",
            "6. 本图为结构剖面，不作模具图。",
        ],
    )

    path = os.path.join(OUT, "SH-SEC-SYS-001.png")
    s.save(path)
    return path


def write_pdf(pngs: list[str], pdf_path: str) -> None:
    c = pdfcanvas.Canvas(pdf_path, pagesize=landscape(A3))
    pw, ph = landscape(A3)
    for png in pngs:
        c.drawImage(png, 0, 0, width=pw, height=ph, preserveAspectRatio=True, anchor="c")
        c.showPage()
    c.save()


def main() -> None:
    os.makedirs(OUT, exist_ok=True)
    pngs = [draw_emitter_sheet(), draw_receiver_sheet(), draw_system_sheet()]
    pdf = os.path.join(OUT, "shihuan-section-drawings.pdf")
    write_pdf(pngs, pdf)
    for p in pngs + [pdf]:
        print(p)


if __name__ == "__main__":
    main()
