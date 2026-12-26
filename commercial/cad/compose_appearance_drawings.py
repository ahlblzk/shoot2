# -*- coding: utf-8 -*-
"""Compose version B production drawing sheets from cropped orthographic renders."""

import os

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
ORTHO = os.path.join(ROOT, "views", "ortho")
DRAW = os.path.join(ROOT, "drawings")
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
    draw.text((x + mm(85), y + mm(26)), "版本 B", fill=INK, font=font(15))
    draw.text((mm(14), mm(278)), "单位 mm   第一角投影   未注公差 GB/T 1804-m   外形按已确认效果图", fill=MUTED, font=font(14))
    draw.text((mm(14), mm(283)), material + "    2026-12-21", fill=MUTED, font=font(13))


def clean_view(path):
    im = Image.open(path).convert("RGB")
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            if abs(r - 196) <= 8 and abs(g - 196) <= 8 and abs(b - 196) <= 8:
                px[x, y] = (255, 255, 255)
    return im


def content_bbox(im, thresh=250):
    gray = ImageOps.grayscale(im)
    mask = gray.point(lambda p: 255 if p < thresh else 0)
    box = mask.getbbox()
    if box is None:
        return (0, 0, im.size[0], im.size[1])
    pad = 8
    return (
        max(0, box[0] - pad),
        max(0, box[1] - pad),
        min(im.size[0], box[2] + pad),
        min(im.size[1], box[3] + pad),
    )


def prepare(path, world_w_mm):
    im = clean_view(path)
    src_px_per_mm = im.size[0] / float(world_w_mm)
    crop = im.crop(content_bbox(im))
    return crop, src_px_per_mm


def paste_scaled(sheet, crop, src_px_per_mm, sheet_px_per_mm, xy_mm):
    factor = sheet_px_per_mm / src_px_per_mm
    size = (max(1, int(round(crop.size[0] * factor))), max(1, int(round(crop.size[1] * factor))))
    view = crop.resize(size, Image.Resampling.LANCZOS)
    x, y = mm(xy_mm[0]), mm(xy_mm[1])
    sheet.paste(view, (x, y))
    return x, y, size[0], size[1]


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
        draw.text((mm(x_mm), mm(y_mm) + i * 20), line, fill=INK, font=font(15 if i == 0 else 13))


def sheet_emitter():
    img, draw = new_sheet()
    title_block(draw, "SH-EM-002", "发射器总装图", "1:1", "外壳 PC+ABS")
    draw.text((mm(14), mm(12)), "发射器总装图", fill=INK, font=font(26))
    draw.text((mm(14), mm(22)), "外形按效果图：长套筒、后掠握把、双枪口、青色灯带。含电池 1500 g ± 30 g。", fill=MUTED, font=font(14))

    side, side_ppm = prepare(os.path.join(ORTHO, "em-side.png"), 260)
    sx, sy, sw, sh = paste_scaled(img, side, side_ppm, PX, (14, 32))
    draw.text((mm(14), mm(30)), "左侧视 1:1", fill=INK, font=font(14))
    dim_h(draw, sx + 8, sx + sw - 8, sy + sh + 10, "210")
    dim_v(draw, sy + 8, sy + sh - 8, sx + sw + 8, "140")

    front, front_ppm = prepare(os.path.join(ORTHO, "em-front.png"), 80)
    fx, fy, fw, fh = paste_scaled(img, front, front_ppm, PX, (292, 36))
    draw.text((mm(292), mm(30)), "前视 1:1", fill=INK, font=font(14))
    dim_h(draw, fx + 6, fx + fw - 6, fy + fh + 8, "36")

    top, top_ppm = prepare(os.path.join(ORTHO, "em-top.png"), 260)
    tx, ty, tw, th = paste_scaled(img, top, top_ppm, PX, (14, 188))
    draw.text((mm(14), mm(182)), "俯视 1:1", fill=INK, font=font(14))
    dim_v(draw, ty + 4, ty + th - 4, tx + tw + 8, "36")

    notes(draw, 292, 188, [
        "技术要求",
        "1. 壁厚 2.2，PC+ABS。珍珠白、冷灰、电光青。",
        "2. 主板腔 96.0 × 34.0，圆角 R3.0。",
        "3. 上孔激光，下孔前置测距，均在枪口。",
        "4. 扳机释放力默认 24 N，范围 15–35 N。",
        "5. 配重只保留握把仓和套筒仓。电池匣可拆。",
        "6. 开模前复核拔模、卡扣和模具分型。",
    ])
    path = os.path.join(DRAW, "SH_EM_002.png")
    img.save(path)
    return path


def sheet_receiver():
    img, draw = new_sheet()
    title_block(draw, "SH-RX-002", "接收器总装图", "1:1", "外壳 PC+ABS")
    draw.text((mm(14), mm(12)), "接收器总装图", fill=INK, font=font(26))
    draw.text((mm(14), mm(22)), "外形按效果图：圆角方壳、青色侧板、环靶、顶部灯条。有效靶面 Φ80。", fill=MUTED, font=font(14))

    front, front_ppm = prepare(os.path.join(ORTHO, "rx-front.png"), 160)
    fx, fy, fw, fh = paste_scaled(img, front, front_ppm, PX, (16, 36))
    draw.text((mm(16), mm(30)), "前视 1:1", fill=INK, font=font(14))
    dim_h(draw, fx + 8, fx + fw - 8, fy + fh + 10, "128")
    dim_v(draw, fy + 8, fy + fh - 8, fx + fw + 8, "128")
    draw.text((fx + 8, fy + fh - 22), "有效靶面 Φ80    10 环 Φ8", fill=DIM, font=font(13))

    side, side_ppm = prepare(os.path.join(ORTHO, "rx-side.png"), 160)
    sx, sy, sw, sh = paste_scaled(img, side, side_ppm, PX, (168, 40))
    draw.text((mm(168), mm(30)), "侧视 1:1", fill=INK, font=font(14))
    dim_h(draw, sx + 4, sx + sw - 4, sy + sh + 8, "42")

    rear, rear_ppm = prepare(os.path.join(ORTHO, "rx-rear.png"), 160)
    rx, ry, rw, rh = paste_scaled(img, rear, rear_ppm, PX * 0.72, (292, 40))
    draw.text((mm(292), mm(30)), "后视", fill=INK, font=font(14))
    draw.text((rx, ry + rh + 6), "主板腔 98 × 98", fill=DIM, font=font(13))

    notes(draw, 168, 196, [
        "技术要求",
        "1. 外壳 128 × 128 × 42，壁厚 2.2，圆角 R6。",
        "2. 有效靶面 Φ80.0 ± 0.10。环线只作标识。",
        "3. 靶面后为扩散片、相机和 650 nm 窄带。",
        "4. 测距窗在靶面上方，朝向射手。",
        "5. 后凸台接底座俯仰锁。供电 5 V。",
    ])
    path = os.path.join(DRAW, "SH_RX_002.png")
    img.save(path)
    return path


def sheet_base():
    img, draw = new_sheet()
    title_block(draw, "SH-BS-002", "底座总装图", "1:8 / 1:2", "底座 PC+ABS，立杆铝合金")
    draw.text((mm(14), mm(12)), "底座总装图", fill=INK, font=font(26))
    draw.text((mm(14), mm(22)), "外形按效果图：加重方座、圆脚、银色立杆、青色高度锁环。靶心名义高度 1200。", fill=MUTED, font=font(14))

    front, front_ppm = prepare(os.path.join(ORTHO, "sys-front.png"), 1400)
    sx, sy, sw, sh = paste_scaled(img, front, front_ppm, PX / 8.0, (28, 36))
    draw.text((mm(16), mm(30)), "正视 1:8", fill=INK, font=font(14))
    dim_v(draw, sy + 6, sy + sh - 6, sx + sw + 10, "1200")
    dim_h(draw, sx + 4, sx + sw - 4, sy + sh + 10, "240")

    top, top_ppm = prepare(os.path.join(ORTHO, "bs-top.png"), 280)
    tx, ty, tw, th = paste_scaled(img, top, top_ppm, PX / 2.0, (150, 42))
    draw.text((mm(150), mm(30)), "底座俯视 1:2", fill=INK, font=font(14))
    dim_h(draw, tx + 8, tx + tw - 8, ty + th + 10, "240")
    draw.text((tx + 16, ty + th // 2), "板腔 84 × 56", fill=DIM, font=font(13))

    notes(draw, 150, 196, [
        "技术要求",
        "1. 底座 240 × 240，含脚垫总高 48。板腔 84 × 56。",
        "2. 立杆外径 32。锁紧后不得自行下滑。",
        "3. 靶心高度 900–1500，名义位置 1200。",
        "4. 电源 12 V。PoE 经外置分离器进入同一入口。",
        "5. 配重按倾覆试验复核。",
    ])
    path = os.path.join(DRAW, "SH_BS_002.png")
    img.save(path)
    return path


def sheet_system():
    img, draw = new_sheet()
    title_block(draw, "SH-SYS-002", "接收器与底座装配图", "1:8", "装配状态")
    draw.text((mm(14), mm(12)), "接收器与底座装配图", fill=INK, font=font(26))
    draw.text((mm(14), mm(22)), "靶面朝向射手。俯仰锁在接收器后方。高度锁环锁紧后立杆不得自行下滑。", fill=MUTED, font=font(14))

    front, front_ppm = prepare(os.path.join(ORTHO, "sys-front.png"), 1400)
    sx, sy, sw, sh = paste_scaled(img, front, front_ppm, PX / 8.0, (70, 40))
    draw.text((mm(70), mm(32)), "正视 1:8", fill=INK, font=font(14))
    dim_v(draw, sy + 6, sy + sh - 6, sx + sw + 12, "1200")

    notes(draw, 230, 70, [
        "技术要求",
        "1. 接收器装在俯仰座上，靶面中心名义高度 1200。",
        "2. 调节范围 900–1500。",
        "3. 前置测距窗与发射器测距口相对。",
        "4. 底座落地后四脚同时接触。",
        "5. 本图为开模前原始装配图。",
    ])
    path = os.path.join(DRAW, "SH_SYS_002.png")
    img.save(path)
    return path


def write_pdf(paths):
    from PIL import JpegImagePlugin  # noqa: F401

    images = [Image.open(p).convert("RGB") for p in paths]
    pdf = os.path.join(DRAW, "shihuan-appearance-drawings.pdf")
    images[0].save(pdf, save_all=True, append_images=images[1:], resolution=150)
    return pdf


def main():
    paths = [sheet_emitter(), sheet_receiver(), sheet_base(), sheet_system()]
    pdf = write_pdf(paths)
    print("\n".join(paths + [pdf]))


if __name__ == "__main__":
    main()
