# -*- coding: utf-8 -*-
"""Compose dimensioned physical structure drawing sheets."""

import os

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
ORTHO = os.path.join(ROOT, "structure", "ortho")
DRAW = os.path.join(ROOT, "structure")
os.makedirs(DRAW, exist_ok=True)

PX = 8
W, H = 420 * PX, 297 * PX
FONT = r"C:\Windows\Fonts\msyh.ttc"
INK = (28, 32, 36)
DIM = (20, 70, 110)
MUTED = (70, 76, 82)


def font(size):
    return ImageFont.truetype(FONT, size)


def mm(value):
    return int(round(value * PX))


def new_sheet():
    img = Image.new("RGB", (W, H), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([mm(8), mm(8), mm(412), mm(289)], outline=INK, width=2)
    return img, draw


def title_block(draw, number, title, scale, material):
    x, y, w, h = mm(248), mm(250), mm(164), mm(36)
    draw.rectangle([x, y, x + w, y + h], outline=INK, width=2)
    draw.line([x, y + mm(12), x + w, y + mm(12)], fill=INK, width=1)
    draw.line([x, y + mm(24), x + w, y + mm(24)], fill=INK, width=1)
    draw.line([x + mm(82), y + mm(12), x + mm(82), y + h], fill=INK, width=1)
    draw.text((x + mm(3), y + mm(2)), "十环科技", fill=INK, font=font(20))
    draw.text((x + mm(3), y + mm(14)), title, fill=INK, font=font(16))
    draw.text((x + mm(85), y + mm(14)), number, fill=INK, font=font(16))
    draw.text((x + mm(3), y + mm(26)), "比例 " + scale, fill=INK, font=font(15))
    draw.text((x + mm(85), y + mm(26)), "版本 C", fill=INK, font=font(15))
    draw.text((mm(14), mm(278)), "单位 mm   第一角投影   未注公差 GB/T 1804-m   壁厚 2.2   外形按已确认效果图", fill=MUTED, font=font(14))
    draw.text((mm(14), mm(283)), material + "    2026-12-21", fill=MUTED, font=font(13))


def clean_view(path):
    im = Image.open(path).convert("RGB")
    px = im.load()
    w, h = im.size
    br, bg, bb = px[2, 2]
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if abs(r - br) <= 10 and abs(g - bg) <= 10 and abs(b - bb) <= 10:
                px[x, y] = (255, 255, 255)
            elif r > 236 and g > 236 and b > 236:
                px[x, y] = (255, 255, 255)
    return im


def content_bbox(im, thresh=248):
    gray = ImageOps.grayscale(im)
    mask = gray.point(lambda p: 255 if p < thresh else 0)
    box = mask.getbbox()
    if box is None:
        return (0, 0, im.size[0], im.size[1])
    pad = 6
    return (
        max(0, box[0] - pad),
        max(0, box[1] - pad),
        min(im.size[0], box[2] + pad),
        min(im.size[1], box[3] + pad),
    )


def prepare(path):
    im = clean_view(path)
    return im.crop(content_bbox(im))


def paste_fit(sheet, crop, box_mm):
    x, y, w, h = [mm(v) for v in box_mm]
    scale = min(w / crop.size[0], h / crop.size[1])
    size = (max(1, int(crop.size[0] * scale)), max(1, int(crop.size[1] * scale)))
    view = crop.resize(size, Image.Resampling.LANCZOS)
    px = x + (w - size[0]) // 2
    py = y + (h - size[1]) // 2
    sheet.paste(view, (px, py))
    return px, py, size[0], size[1]


def dim_h(draw, x1, x2, y, text):
    draw.line([x1, y, x2, y], fill=DIM, width=1)
    draw.line([x1, y - 5, x1, y + 5], fill=DIM, width=1)
    draw.line([x2, y - 5, x2, y + 5], fill=DIM, width=1)
    tw = draw.textlength(text, font=font(15))
    draw.text(((x1 + x2) / 2 - tw / 2, y + 3), text, fill=DIM, font=font(15))


def dim_v(draw, y1, y2, x, text):
    draw.line([x, y1, x, y2], fill=DIM, width=1)
    draw.line([x - 5, y1, x + 5, y1], fill=DIM, width=1)
    draw.line([x - 5, y2, x + 5, y2], fill=DIM, width=1)
    draw.text((x + 5, (y1 + y2) / 2 - 8), text, fill=DIM, font=font(15))


def notes(draw, x_mm, y_mm, lines):
    for i, line in enumerate(lines):
        draw.text((mm(x_mm), mm(y_mm) + i * 18), line, fill=INK, font=font(15 if i == 0 else 13))


def sheet_emitter():
    img, draw = new_sheet()
    title_block(draw, "SH-ST-EM-001", "发射器实物结构图", "见图", "外壳 PC+ABS")
    draw.text((mm(14), mm(12)), "发射器实物结构图", fill=INK, font=font(26))
    draw.text((mm(14), mm(22)), "外形按效果图。剖视给出主板、电池、握把配重、套筒配重、激光模组和前置测距。", fill=MUTED, font=font(14))

    sx, sy, sw, sh = paste_fit(img, prepare(os.path.join(ORTHO, "em-side.png")), (14, 34, 230, 118))
    draw.text((mm(14), mm(30)), "左侧视", fill=INK, font=font(14))
    dim_h(draw, sx + 6, sx + sw - 6, sy + sh + 8, "210")
    dim_v(draw, sy + 6, sy + sh - 6, sx + sw + 6, "140")

    fx, fy, fw, fh = paste_fit(img, prepare(os.path.join(ORTHO, "em-front.png")), (268, 34, 52, 118))
    draw.text((mm(268), mm(30)), "前视", fill=INK, font=font(14))
    dim_h(draw, fx + 4, fx + fw - 4, fy + fh + 8, "36")

    tx, ty, tw, th = paste_fit(img, prepare(os.path.join(ORTHO, "em-section.png")), (14, 168, 230, 78))
    draw.text((mm(14), mm(162)), "结构剖视", fill=INK, font=font(14))
    draw.text((mm(14), mm(246)), "主板 96.0×34.0    电池匣    握把配重    套筒配重    激光模组    前置测距", fill=DIM, font=font(12))

    notes(draw, 268, 168, [
        "技术要求",
        "1. 外形 210 × 140 × 36。",
        "2. 含电池 1500 g ± 30 g。",
        "3. 壁厚 2.2。",
        "4. 主板腔 96.0 × 34.0，R3.0。",
        "5. 上孔激光，下孔前置测距。",
        "6. 扳机 24 N，范围 15–35 N。",
        "7. 配重只在握把仓和套筒仓。",
        "8. 电池匣可拆。",
        "9. 开模前复核拔模与分型。",
    ])
    path = os.path.join(DRAW, "SH-ST-EM-001.png")
    img.save(path)
    return path


def sheet_receiver():
    img, draw = new_sheet()
    title_block(draw, "SH-ST-RX-001", "接收器实物结构图", "见图", "外壳 PC+ABS")
    draw.text((mm(14), mm(12)), "接收器实物结构图", fill=INK, font=font(26))
    draw.text((mm(14), mm(22)), "外形按效果图。有效靶面 Φ80。剖视给出扩散片、窄带、相机和主板 98 × 98。", fill=MUTED, font=font(14))

    fx, fy, fw, fh = paste_fit(img, prepare(os.path.join(ORTHO, "rx-front.png")), (16, 36, 128, 128))
    draw.text((mm(16), mm(30)), "前视", fill=INK, font=font(14))
    dim_h(draw, fx + 4, fx + fw - 4, fy + fh + 8, "128")
    dim_v(draw, fy + 4, fy + fh - 4, fx + fw + 6, "128")
    draw.text((mm(16), mm(176)), "有效靶面 Φ80    10 环 Φ8", fill=DIM, font=font(13))

    sx, sy, sw, sh = paste_fit(img, prepare(os.path.join(ORTHO, "rx-side.png")), (168, 36, 70, 128))
    draw.text((mm(168), mm(30)), "侧视", fill=INK, font=font(14))
    dim_h(draw, sx + 2, sx + sw - 2, sy + sh + 8, "42")

    qx, qy, qw, qh = paste_fit(img, prepare(os.path.join(ORTHO, "rx-section.png")), (268, 36, 70, 128))
    draw.text((mm(268), mm(30)), "结构剖视", fill=INK, font=font(14))
    draw.text((mm(268), mm(176)), "主板腔 98 × 98", fill=DIM, font=font(13))

    notes(draw, 16, 196, [
        "技术要求",
        "1. 外壳 128 × 128 × 42，壁厚 2.2。有效靶面 Φ80.0 ± 0.10。10 环直径 8.0。",
        "2. 靶面后依次为扩散片、650 nm 窄带和相机。测距窗和状态灯在靶面上方。",
        "3. 主板腔 98 × 98。后凸台接底座俯仰锁。供电 5 V，由底座提供。",
    ])
    path = os.path.join(DRAW, "SH-ST-RX-001.png")
    img.save(path)
    return path


def sheet_base():
    img, draw = new_sheet()
    title_block(draw, "SH-ST-BS-001", "底座实物结构图", "见图", "底座 PC+ABS，立杆铝合金")
    draw.text((mm(14), mm(12)), "底座实物结构图", fill=INK, font=font(26))
    draw.text((mm(14), mm(22)), "外形按效果图。俯视给出圆脚和电源入口。剖视给出板腔 84 × 56。", fill=MUTED, font=font(14))

    sx, sy, sw, sh = paste_fit(img, prepare(os.path.join(ORTHO, "bs-side.png")), (16, 36, 70, 200))
    draw.text((mm(16), mm(30)), "正视", fill=INK, font=font(14))
    dim_h(draw, sx + 2, sx + sw - 2, sy + sh + 8, "240")

    tx, ty, tw, th = paste_fit(img, prepare(os.path.join(ORTHO, "bs-top.png")), (110, 40, 120, 120))
    draw.text((mm(110), mm(30)), "底座俯视", fill=INK, font=font(14))
    dim_h(draw, tx + 4, tx + tw - 4, ty + th + 8, "240")

    qx, qy, qw, qh = paste_fit(img, prepare(os.path.join(ORTHO, "bs-section.png")), (268, 40, 120, 120))
    draw.text((mm(268), mm(30)), "底座剖视", fill=INK, font=font(14))
    draw.text((mm(268), mm(168)), "板腔 84 × 56", fill=DIM, font=font(13))

    notes(draw, 110, 196, [
        "技术要求",
        "1. 底座 240 × 240，含脚垫总高 48。板腔 84 × 56。",
        "2. 立杆外径 32。高度锁环锁紧后不得自行下滑。",
        "3. 靶心高度 900–1500，名义位置 1200。电源 12 V。",
        "4. 顶部俯仰座固定接收器。配重按倾覆试验复核。",
    ])
    path = os.path.join(DRAW, "SH-ST-BS-001.png")
    img.save(path)
    return path


def sheet_system():
    img, draw = new_sheet()
    title_block(draw, "SH-ST-SYS-001", "接收器与底座装配结构图", "见图", "装配状态")
    draw.text((mm(14), mm(12)), "接收器与底座装配结构图", fill=INK, font=font(26))
    draw.text((mm(14), mm(22)), "靶面朝向射手。俯仰锁在接收器后方。高度锁环锁紧后立杆不得自行下滑。", fill=MUTED, font=font(14))

    sx, sy, sw, sh = paste_fit(img, prepare(os.path.join(ORTHO, "sys-front.png")), (40, 36, 120, 200))
    draw.text((mm(40), mm(30)), "正视", fill=INK, font=font(14))
    dim_v(draw, sy + 4, sy + sh - 4, sx + sw + 8, "1200")
    dim_h(draw, sx + 2, sx + sw - 2, sy + sh + 8, "240")

    notes(draw, 220, 70, [
        "技术要求",
        "1. 接收器装在俯仰座上，靶面中心名义高度 1200。",
        "2. 调节范围 900–1500。立杆外径 32。",
        "3. 前置测距窗与发射器测距口相对。",
        "4. 底座落地后四脚同时接触。",
        "5. 发射器、接收器与底座按本套结构图装配。",
        "6. 本图为开模前实物结构原始图。",
    ])
    path = os.path.join(DRAW, "SH-ST-SYS-001.png")
    img.save(path)
    return path


def write_pdf(paths):
    from PIL import JpegImagePlugin  # noqa: F401

    images = [Image.open(p).convert("RGB") for p in paths]
    pdf = os.path.join(DRAW, "shihuan-structure-drawings.pdf")
    images[0].save(pdf, save_all=True, append_images=images[1:], resolution=150)
    return pdf


def main():
    paths = [sheet_emitter(), sheet_receiver(), sheet_base(), sheet_system()]
    pdf = write_pdf(paths)
    print("\n".join(paths + [pdf]))


if __name__ == "__main__":
    main()
