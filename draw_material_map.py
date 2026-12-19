"""绘制角色培养材料一图流（1920x1080）。"""

from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from PIL import Image, ImageDraw, ImageFilter

from AmbrApi.data_source import download_from_ambr
from AmbrApi.models import Character
from image_utils import load_font
from path import FONT, GACHA_IMG, ICON, MATERIALS, MATERIAL_MAP_RESULT


WIDTH, HEIGHT = 1920, 1080
ART_WIDTH = 640
PANEL_TOP, PANEL_BOTTOM = 188, 1046

SANS_FONT = "SourceHanSansCN-Bold.otf"
SERIF_FONT = "SourceHanSerifCN-Bold.otf"
NUMBER_FONT = "bahnschrift_regular.ttf"

ELEMENT_THEMES: dict[str, dict[str, tuple[int, int, int]]] = {
    "火": {
        "primary": (218, 80, 63), "dark": (155, 42, 45), "light": (247, 193, 169),
        "bar": (210, 77, 59), "art_top": (115, 25, 37), "art_bottom": (226, 99, 78),
        "glow": (255, 196, 126), "page_bg": (248, 241, 232), "panel_bg": (255, 251, 245),
        "cell_bg": (255, 246, 239), "card_border": (244, 214, 201), "line": (239, 213, 198),
        "text": (56, 40, 32), "muted": (139, 116, 98), "shadow": (230, 216, 201),
        "border_outer": (221, 196, 178), "border_inner": (240, 221, 204),
    },
    "水": {
        "primary": (63, 133, 202), "dark": (29, 73, 120), "light": (171, 216, 246),
        "bar": (53, 123, 192), "art_top": (16, 48, 92), "art_bottom": (68, 151, 214),
        "glow": (128, 211, 255), "page_bg": (237, 243, 249), "panel_bg": (250, 252, 255),
        "cell_bg": (240, 247, 254), "card_border": (199, 220, 239), "line": (208, 225, 240),
        "text": (33, 43, 58), "muted": (100, 118, 137), "shadow": (205, 218, 231),
        "border_outer": (177, 200, 222), "border_inner": (213, 228, 241),
    },
    "风": {
        "primary": (55, 160, 144), "dark": (21, 91, 86), "light": (176, 231, 216),
        "bar": (46, 147, 131), "art_top": (12, 67, 70), "art_bottom": (65, 164, 146),
        "glow": (162, 246, 211), "page_bg": (234, 244, 240), "panel_bg": (249, 253, 251),
        "cell_bg": (238, 249, 245), "card_border": (194, 228, 216), "line": (204, 229, 221),
        "text": (31, 49, 47), "muted": (96, 124, 116), "shadow": (201, 222, 215),
        "border_outer": (176, 210, 200), "border_inner": (207, 230, 222),
    },
    "雷": {
        "primary": (139, 95, 198), "dark": (70, 42, 112), "light": (220, 197, 245),
        "bar": (127, 86, 188), "art_top": (48, 28, 84), "art_bottom": (139, 98, 201),
        "glow": (214, 162, 255), "page_bg": (243, 239, 249), "panel_bg": (253, 250, 255),
        "cell_bg": (247, 241, 254), "card_border": (220, 204, 240), "line": (225, 214, 239),
        "text": (46, 36, 62), "muted": (119, 105, 143), "shadow": (220, 209, 233),
        "border_outer": (199, 180, 223), "border_inner": (223, 210, 240),
    },
    "草": {
        "primary": (93, 160, 75), "dark": (40, 84, 45), "light": (190, 229, 169),
        "bar": (82, 148, 66), "art_top": (26, 63, 39), "art_bottom": (101, 169, 85),
        "glow": (190, 241, 145), "page_bg": (237, 245, 231), "panel_bg": (251, 254, 247),
        "cell_bg": (242, 251, 236), "card_border": (203, 228, 187), "line": (212, 231, 200),
        "text": (39, 54, 34), "muted": (111, 130, 99), "shadow": (211, 224, 202),
        "border_outer": (186, 211, 170), "border_inner": (214, 231, 204),
    },
    "冰": {
        "primary": (89, 163, 199), "dark": (31, 80, 111), "light": (186, 225, 242),
        "bar": (77, 150, 187), "art_top": (20, 56, 86), "art_bottom": (104, 177, 213),
        "glow": (185, 236, 255), "page_bg": (235, 244, 250), "panel_bg": (250, 253, 255),
        "cell_bg": (239, 248, 254), "card_border": (196, 223, 239), "line": (206, 227, 240),
        "text": (31, 47, 61), "muted": (98, 121, 139), "shadow": (204, 221, 233),
        "border_outer": (173, 205, 224), "border_inner": (207, 228, 241),
    },
    "岩": {
        "primary": (198, 148, 68), "dark": (101, 67, 27), "light": (247, 225, 179),
        "bar": (189, 140, 61), "art_top": (67, 44, 20), "art_bottom": (206, 157, 81),
        "glow": (255, 224, 154), "page_bg": (247, 241, 229), "panel_bg": (255, 252, 243),
        "cell_bg": (255, 248, 232), "card_border": (238, 219, 183), "line": (237, 222, 194),
        "text": (58, 45, 30), "muted": (139, 118, 87), "shadow": (229, 215, 192),
        "border_outer": (217, 194, 155), "border_inner": (238, 221, 190),
    },
}
DEFAULT_THEME = ELEMENT_THEMES["火"]


@lru_cache(maxsize=None)
def _font(name: str, size: int):
    return load_font(FONT / name, size)


def _fit_font(draw: ImageDraw.ImageDraw, text: str, font_name: str,
              max_size: int, min_size: int, max_width: float):
    for size in range(max_size, min_size - 1, -1):
        font = _font(font_name, size)
        if draw.textlength(text, font=font) <= max_width:
            return font
    return _font(font_name, min_size)


def _split_name(name: str) -> list[str]:
    """按语义把一个较长的材料名拆成两行。"""
    if name.startswith("「") and "」" in name:
        index = name.index("」") + 1
        if 0 < index < len(name):
            return [name[:index], name[index:]]
    if "的" in name:
        index = name.index("的") + 1
        if 0 < index < len(name):
            return [name[:index], name[index:]]
    for suffix in ("碎屑", "断片"):
        if name.endswith(suffix) and len(name) > len(suffix):
            return [name[: -len(suffix)], name[-len(suffix):]]
    if name.endswith("块") and len(name) > 1:
        return [name[:-1], name[-1:]]
    if len(name) > 4:
        mid = (len(name) + 1) // 2
        return [name[:mid], name[mid:]]
    return [name]


def _name_layout(draw: ImageDraw.ImageDraw, name: str, max_width: float,
                 max_size: int = 20, min_size: int = 11):
    """返回（分行列表, 字体）。优先一行，放不下时最多分两行。"""
    for size in range(max_size, min_size - 1, -1):
        font = _font(SANS_FONT, size)
        if draw.textlength(name, font=font) <= max_width:
            return [name], font
        lines = _split_name(name)
        if len(lines) <= 2 and all(draw.textlength(line, font=font) <= max_width for line in lines):
            return lines, font
    return [name], _font(SANS_FONT, min_size)


@lru_cache(maxsize=None)
def _material_icon(icon: str) -> Optional[Image.Image]:
    """加载材料图标；项目里没有时从安柏计划补全。"""
    if not icon:
        return None
    path = MATERIALS / f"{icon}.png"
    if not path.exists():
        try:
            download_from_ambr(path)
        except Exception as exc:  # 网络失败时用占位图，不中断整张图
            print(f">>>>>>材料图标下载失败[{icon}]：{exc}")
            return None
    if not path.exists():
        return None
    try:
        with Image.open(path) as image:
            return image.convert("RGBA")
    except Exception:
        return None


def _paste_icon(canvas: Image.Image, icon: str, center: tuple[int, int],
                size: int, theme: dict, fallback_char: str = "") -> None:
    cx, cy = center
    image = _material_icon(icon)
    if image is not None:
        icon_image = image.resize((size, size), Image.LANCZOS)
        canvas.alpha_composite(icon_image, (cx - size // 2, cy - size // 2))
        return

    draw = ImageDraw.Draw(canvas)
    radius = size // 2
    if fallback_char == "摩拉":
        # 摩拉图标缺失时的兜底：画一个文字钱币作为占位。
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius),
                     fill=(205, 161, 82), outline=(148, 105, 44), width=3)
        inner = radius - 6
        draw.ellipse((cx - inner, cy - inner, cx + inner, cy + inner),
                     fill=(246, 218, 142), outline=(224, 184, 101), width=2)
        draw.text((cx, cy - 1), "摩", font=_font(SANS_FONT, max(15, int(size * 0.42))),
                  fill=(124, 85, 35), anchor="mm")
        return

    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius),
                 fill=theme["light"], outline=theme["primary"], width=2)
    if fallback_char:
        draw.text((cx, cy - 1), fallback_char[:1],
                  font=_font(SANS_FONT, max(14, int(size * 0.42))),
                  fill=theme["primary"], anchor="mm")


def _draw_count_bar(draw: ImageDraw.ImageDraw, rect: tuple[float, float, float, float],
                    text: str, theme: dict, size: int = 23, radius: int = 10) -> None:
    """绘制贴合卡片左右和底边的数量栏，文字按实际墨迹居中。"""
    x1, top, x2, bottom = rect
    draw.rounded_rectangle((x1, top, x2, bottom), radius=radius, fill=theme["bar"])
    # 只保留下方两个圆角，把数量栏上边切平，与卡片内容贴合
    draw.rectangle((x1, top, x2, top + radius), fill=theme["bar"])
    font = _fit_font(draw, text, NUMBER_FONT, size, max(11, size - 8), x2 - x1 - 10)
    # 以数字实际墨迹的包围盒居中，而不是按字体上下伸部居中，避免视觉上偏上/偏下
    bbox = draw.textbbox((0, 0), text, font=font, anchor="la")
    text_x = round((x1 + x2) / 2 - (bbox[0] + bbox[2]) / 2)
    text_y = round(top + (bottom - top) / 2 - (bbox[1] + bbox[3]) / 2)
    draw.text((text_x, text_y), text, font=font, fill=(255, 255, 255), anchor="la")


def _page_background(theme: dict) -> Image.Image:
    page = Image.new("RGBA", (WIDTH, HEIGHT), theme["page_bg"] + (255,))
    light = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(light)
    draw.ellipse((1280, -260, 2200, 680), fill=(255, 255, 255, 120))
    draw.ellipse((600, 760, 1500, 1500), fill=theme["light"] + (45,))
    draw.ellipse((1500, 520, 2200, 1320), fill=theme["light"] + (40,))
    light = light.filter(ImageFilter.GaussianBlur(170))
    return Image.alpha_composite(page, light)


def _illustration(chara: Character, theme: dict) -> Image.Image:
    """绘制左侧渐变背景并合成角色立绘。"""
    top, bottom = theme["art_top"], theme["art_bottom"]
    base = Image.new("RGBA", (ART_WIDTH, HEIGHT), top + (255,))
    gradient_draw = ImageDraw.Draw(base)
    for y in range(HEIGHT):
        t = max(0.0, min(1.0, (y / (HEIGHT - 1) - 0.10) / 0.90))
        color = tuple(int(round(a + (b - a) * t)) for a, b in zip(top, bottom))
        gradient_draw.line((0, y, ART_WIDTH, y), fill=color + (255,))

    # 柔光背景
    glow = Image.new("RGBA", (ART_WIDTH, HEIGHT), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow)
    glow_draw.ellipse((-220, 160, 560, 940), fill=theme["glow"] + (120,))
    glow_draw.ellipse((180, -120, 760, 460), fill=(255, 255, 255, 40))
    glow = glow.filter(ImageFilter.GaussianBlur(135))
    base = Image.alpha_composite(base, glow)

    # 装饰圆环
    deco = Image.new("RGBA", (ART_WIDTH, HEIGHT), (0, 0, 0, 0))
    deco_draw = ImageDraw.Draw(deco)
    for box, alpha, width in (
        ((-170, 70, 500, 740), 30, 2),
        ((90, -150, 700, 460), 22, 2),
        ((280, 590, 860, 1170), 24, 3),
        ((-90, 640, 330, 1060), 20, 2),
    ):
        deco_draw.ellipse(box, outline=(255, 255, 255, alpha), width=width)
    for i in range(9):
        x = 60 + i * 74
        deco_draw.line((x, 0, x - 290, HEIGHT), fill=(255, 255, 255, 10), width=2)
    base = Image.alpha_composite(base, deco)

    # 角色立绘（居中裁切填满左侧区域）
    filename = f"UI_Gacha_AvatarImg_{chara.icon.split('_')[-1]}.png"
    splash_path = GACHA_IMG / filename
    if not splash_path.exists():
        try:
            download_from_ambr(splash_path)
        except Exception as exc:
            print(f">>>>>>角色立绘获取失败[{chara.name}]：{exc}")
    if splash_path.exists():
        try:
            with Image.open(splash_path) as image:
                source = image.convert("RGBA")
            crop_h = source.height
            crop_w = int(round(crop_h * ART_WIDTH / HEIGHT))
            if crop_w > source.width:
                crop_w = source.width
                crop_h = int(round(crop_w * HEIGHT / ART_WIDTH))
            left = max(0, min(source.width - crop_w, (source.width - crop_w) // 2))
            top_y = max(0, min(source.height - crop_h, (source.height - crop_h) // 2))
            cropped = source.crop((left, top_y, left + crop_w, top_y + crop_h))
            cropped = cropped.resize((ART_WIDTH, HEIGHT), Image.LANCZOS)
            base.alpha_composite(cropped, (0, 0))
        except Exception as exc:
            print(f">>>>>>角色立绘处理失败[{chara.name}]：{exc}")

    # 底部暗角，承托左下角署名
    bottom_fade = Image.new("RGBA", (ART_WIDTH, HEIGHT), (0, 0, 0, 0))
    fade_draw = ImageDraw.Draw(bottom_fade)
    for y in range(int(HEIGHT * 0.78), HEIGHT):
        alpha = int((((y / (HEIGHT - 1)) - 0.78) / 0.22) ** 1.6 * 150)
        fade_draw.line((0, y, ART_WIDTH, y), fill=theme["art_top"] + (alpha,))
    base = Image.alpha_composite(base, bottom_fade)

    return base


def _draw_panel_shell(draw: ImageDraw.ImageDraw, box: tuple[int, int, int, int],
                      theme: dict, title: str, subtitle: Optional[str] = None,
                      header_height: int = 46) -> tuple[int, int, int, int]:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle((x1 + 2, y1 + 6, x2 + 2, y2 + 6), radius=20,
                           fill=theme["shadow"])
    draw.rounded_rectangle(box, radius=18, fill=theme["panel_bg"],
                           outline=theme["border_outer"], width=2)
    header_radius = 17
    draw.rounded_rectangle((x1 + 1, y1 + 1, x2 - 1, y1 + header_height + header_radius),
                           radius=header_radius, fill=theme["primary"])
    # 只保留上方两个圆角，把标题栏底边切平，避免与下方圆角卡片重叠产生缺口
    draw.rectangle((x1 + 1, y1 + header_height, x2 - 1, y1 + header_height + header_radius),
                   fill=theme["panel_bg"])
    draw.rounded_rectangle((x1 + 1, y1 + 1, x2 - 1, y2 - 1), radius=17,
                           outline=theme["border_outer"], width=2)

    title_font = _font(SANS_FONT, 27)
    draw.text((x1 + 20, y1 + header_height / 2), title, font=title_font,
              fill=(255, 255, 255), anchor="lm")
    if subtitle:
        sub_font = _fit_font(draw, subtitle, SANS_FONT, 20, 13, (x2 - x1) * 0.48)
        draw.text((x2 - 18, y1 + header_height / 2), subtitle, font=sub_font,
                  fill=(255, 248, 241), anchor="rm")
    # 卡片从标题栏底边直接开始排布，标题栏与卡片贴合
    return x1 + 8, y1 + header_height, x2 - 8, y2 - 8


def _draw_main_cell(canvas: Image.Image, rect: tuple[float, float, float, float],
                    item: dict[str, Any], theme: dict) -> None:
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = rect
    card = rect
    left, top, right, bottom = card
    cx = (left + right) / 2
    width = right - left
    radius = 12
    draw.rounded_rectangle(card, radius=radius, fill=theme["cell_bg"])

    lines, name_font = _name_layout(draw, str(item["name"]), width - 14, 20, 12)
    line_height = name_font.size + 3
    block_height = len(lines) * line_height
    name_area = 46
    start_y = top + 8 + (name_area - block_height) / 2
    for index, line in enumerate(lines):
        draw.text((cx, start_y + index * line_height + line_height / 2), line,
                  font=name_font, fill=theme["text"], anchor="mm")

    bar_height = 32
    bar_top = bottom - bar_height
    icon_top = top + 8 + name_area + 2
    icon_bottom = bar_top - 4
    icon_size = min(82, max(34, int(icon_bottom - icon_top)))
    _paste_icon(canvas, str(item.get("icon") or ""),
                (int(cx), int((icon_top + icon_bottom) / 2)), icon_size,
                theme, fallback_char=str(item["name"]))
    draw = ImageDraw.Draw(canvas)
    _draw_count_bar(draw, (left, bar_top, right, bottom), str(item["count"]), theme, 24, radius)
    draw.rounded_rectangle(card, radius=radius, outline=theme["card_border"], width=1)


def _draw_compact_main_cell(canvas: Image.Image, rect: tuple[float, float, float, float],
                            item: dict[str, Any], theme: dict, cell_height: float) -> None:
    """格子较多时使用的竖向紧凑格子（5~6 行）。"""
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = rect
    card = rect
    left, top, right, bottom = card
    cx = (left + right) / 2
    width = right - left
    radius = 10
    draw.rounded_rectangle(card, radius=radius, fill=theme["cell_bg"])
    large = cell_height >= 140
    lines, name_font = _name_layout(draw, str(item["name"]), width - 12,
                                    16 if large else 14, 9)
    line_height = name_font.size + 2
    block_height = len(lines) * line_height
    name_area = 34 if large else 28
    start_y = top + 4 + (name_area - block_height) / 2
    for index, line in enumerate(lines):
        draw.text((cx, start_y + index * line_height + line_height / 2), line,
                  font=name_font, fill=theme["text"], anchor="mm")
    bar_height = 25 if large else 22
    bar_top = bottom - bar_height
    icon_top = top + 4 + name_area + 1
    icon_bottom = bar_top - 3
    icon_size = min(66 if large else 52, max(24, int(icon_bottom - icon_top)))
    _paste_icon(canvas, str(item.get("icon") or ""),
                (int(cx), int((icon_top + icon_bottom) / 2)), icon_size,
                theme, fallback_char=str(item["name"]))
    draw = ImageDraw.Draw(canvas)
    _draw_count_bar(draw, (left, bar_top, right, bottom), str(item["count"]),
                    theme, 19 if large else 17, radius)
    draw.rounded_rectangle(card, radius=radius, outline=theme["card_border"], width=1)


def _draw_row_main_cell(canvas: Image.Image, rect: tuple[float, float, float, float],
                        item: dict[str, Any], theme: dict) -> None:
    """格子很多（7 行以上，如旅行者天赋）时使用的横向紧凑格子。"""
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = rect
    card = rect
    left, top, right, bottom = card
    width, height = right - left, bottom - top
    radius = 8
    draw.rounded_rectangle(card, radius=radius, fill=theme["cell_bg"])

    bar_height = max(18, min(22, int(height * 0.21)))
    bar_top = bottom - bar_height
    content_top, content_bottom = top + 4, bar_top - 2
    icon_size = min(44, max(26, int(content_bottom - content_top - 4)))
    icon_cx = left + 8 + icon_size / 2
    icon_cy = (content_top + content_bottom) / 2
    _paste_icon(canvas, str(item.get("icon") or ""),
                (int(icon_cx), int(icon_cy)), icon_size,
                theme, fallback_char=str(item["name"]))
    draw = ImageDraw.Draw(canvas)

    text_x1 = left + 10 + icon_size
    text_x2 = right - 6
    text_cx = (text_x1 + text_x2) / 2
    text_width = text_x2 - text_x1
    lines, name_font = _name_layout(draw, str(item["name"]), text_width, 14, 8)
    line_height = name_font.size + 1
    block_height = len(lines) * line_height
    start_y = content_top + max(0, (content_bottom - content_top - block_height) / 2)
    for index, line in enumerate(lines):
        draw.text((text_cx, start_y + index * line_height + line_height / 2), line,
                  font=name_font, fill=theme["text"], anchor="mm")
    _draw_count_bar(draw, (left, bar_top, right, bottom), str(item["count"]), theme, 14, radius)
    draw.rounded_rectangle(card, radius=radius, outline=theme["card_border"], width=1)


def _draw_main_panel(canvas: Image.Image, box: tuple[int, int, int, int],
                     panel: dict[str, Any], theme: dict) -> None:
    draw = ImageDraw.Draw(canvas)
    body = _draw_panel_shell(draw, box, theme, panel["title"], panel.get("subtitle"), 46)
    bx1, by1, bx2, by2 = body
    cells = panel.get("cells", [])
    cols = 3
    rows = max(4, math.ceil(len(cells) / cols))
    body_height = by2 - by1
    if rows <= 4:
        top_gap, row_gap, bottom_pad, col_gap = 12, 12, 24, 8
        card_h = min(180, (body_height - top_gap - bottom_pad - row_gap * (rows - 1)) // rows)
    else:
        # 旅行者等材料特别多的情况：保留小间距并压缩卡片高度
        top_gap, row_gap, bottom_pad, col_gap = 8, 6, 8, 6
        card_h = (body_height - top_gap - bottom_pad - row_gap * (rows - 1)) // rows
    card_w = (bx2 - bx1 - col_gap * (cols - 1)) // cols
    for index, item in enumerate(cells):
        row, col = divmod(index, cols)
        left = bx1 + col * (card_w + col_gap)
        top = by1 + top_gap + row * (card_h + row_gap)
        rect = (left, top, left + card_w, top + card_h)
        if rows <= 4:
            _draw_main_cell(canvas, rect, item, theme)
        elif rows <= 6:
            _draw_compact_main_cell(canvas, rect, item, theme, card_h)
        else:
            _draw_row_main_cell(canvas, rect, item, theme)


def _draw_small_cell(canvas: Image.Image, rect: tuple[float, float, float, float],
                     item: dict[str, Any], theme: dict) -> None:
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = rect
    cx = (x1 + x2) / 2
    width = x2 - x1
    radius = 13
    draw.rounded_rectangle(rect, radius=radius, fill=theme["cell_bg"])
    lines, name_font = _name_layout(draw, str(item["name"]), width - 8, 15, 10)
    line_height = name_font.size + 2
    block_height = len(lines) * line_height
    start_y = y1 + 8 + (38 - block_height) / 2
    for index, line in enumerate(lines):
        draw.text((cx, start_y + index * line_height + line_height / 2), line,
                  font=name_font, fill=theme["text"], anchor="mm")
    bar_height = 25
    bar_top = y2 - bar_height
    icon_top = y1 + 8 + 38
    icon_bottom = bar_top - 3
    icon_size = min(54, max(22, int(icon_bottom - icon_top)))
    _paste_icon(canvas, str(item.get("icon") or ""),
                (int(cx), int((icon_top + icon_bottom) / 2)), icon_size,
                theme, fallback_char=str(item["name"]))
    draw = ImageDraw.Draw(canvas)
    _draw_count_bar(draw, (x1, bar_top, x2, y2), str(item["count"]), theme, 15, radius)
    draw.rounded_rectangle(rect, radius=radius, outline=theme["card_border"], width=1)


def _draw_wide_card(canvas: Image.Image, rect: tuple[float, float, float, float],
                    item: dict[str, Any], theme: dict) -> None:
    draw = ImageDraw.Draw(canvas)
    x1, y1, x2, y2 = rect
    cx = (x1 + x2) / 2
    width, height = x2 - x1, y2 - y1
    if height >= 175:
        name_size, name_area, max_icon, bar_height, bar_font, pad_top, radius = 20, 46, 78, 32, 21, 8, 15
    elif height >= 160:
        name_size, name_area, max_icon, bar_height, bar_font, pad_top, radius = 19, 42, 70, 30, 20, 7, 15
    elif height >= 135:
        name_size, name_area, max_icon, bar_height, bar_font, pad_top, radius = 18, 38, 62, 28, 18, 6, 14
    else:
        name_size, name_area, max_icon, bar_height, bar_font, pad_top, radius = 16, 30, 50, 24, 16, 5, 12
    draw.rounded_rectangle(rect, radius=radius, fill=theme["cell_bg"])

    lines, name_font = _name_layout(draw, str(item["name"]), width - 16,
                                    name_size, max(9, name_size - 4))
    line_height = name_font.size + (3 if height >= 160 else 2)
    block_height = len(lines) * line_height
    start_y = y1 + pad_top + (name_area - block_height) / 2
    for index, line in enumerate(lines):
        draw.text((cx, start_y + index * line_height + line_height / 2), line,
                  font=name_font, fill=theme["text"], anchor="mm")

    bar_top = y2 - bar_height
    icon_top = y1 + pad_top + name_area + 2
    icon_bottom = bar_top - 4
    icon_size = min(max_icon, max(22, int(icon_bottom - icon_top)))
    _paste_icon(canvas, str(item.get("icon") or ""),
                (int(cx), int((icon_top + icon_bottom) / 2)), icon_size,
                theme, fallback_char=str(item["name"]))
    draw = ImageDraw.Draw(canvas)
    _draw_count_bar(draw, (x1, bar_top, x2, y2), str(item["count"]), theme, bar_font, radius)
    draw.rounded_rectangle(rect, radius=radius, outline=theme["card_border"], width=1)


def _draw_small_panel(canvas: Image.Image, box: tuple[int, int, int, int],
                      panel: dict[str, Any], theme: dict,
                      wide_height: Optional[int] = None) -> None:
    draw = ImageDraw.Draw(canvas)
    body = _draw_panel_shell(draw, box, theme, panel["title"], None, 46)
    bx1, by1, bx2, by2 = body
    content_top = by1 + 12
    available = by2 - 8 - content_top
    gap = 12
    normal_h, wide_h = 178, 186

    items = panel.get("items", [])
    rows: list[tuple[str, list[Any]]] = []
    index = 0
    while index < len(items):
        item = items[index]
        if int(item.get("span", 1)) == 1 and index + 1 < len(items) and int(items[index + 1].get("span", 1)) == 1:
            rows.append(("pair", [item, items[index + 1]]))
            index += 2
        elif int(item.get("span", 1)) == 1:
            rows.append(("single", [item]))
            index += 1
        else:
            rows.append(("wide", [item]))
            index += 1
    if not rows:
        return
    if all(kind == "wide" for kind, _ in rows):
        # 小面板统一为单列：卡片从标题栏下方开始排布，按可用高度拉伸/压缩
        count = len(rows)
        if wide_height is not None:
            wide_h = wide_height
        else:
            wide_h = max(120, min(220, (available - gap * (count - 1)) // count))
    else:
        base_total = sum(normal_h if kind in ("pair", "single") else wide_h for kind, _ in rows)
        total_h = base_total + gap * max(0, len(rows) - 1)
        if total_h > available:
            gap = 8
            remaining = available - gap * max(0, len(rows) - 1)
            scale = remaining / base_total
            normal_h = max(92, int(normal_h * scale))
            wide_h = max(120, int(wide_h * scale))
    y = content_top

    pair_gap = 6
    half_w = (bx2 - bx1 - pair_gap) / 2
    for kind, row_items in rows:
        if kind == "pair":
            for i, item in enumerate(row_items):
                x = bx1 + i * (half_w + pair_gap)
                _draw_small_cell(canvas, (x, y, x + half_w, y + normal_h), item, theme)
            y += normal_h + gap
        elif kind == "single":
            item = row_items[0]
            _draw_wide_card(canvas, (bx1, y, bx2, y + normal_h), item, theme)
            y += normal_h + gap
        else:
            _draw_wide_card(canvas, (bx1, y, bx2, y + wide_h), row_items[0], theme)
            y += wide_h + gap


def _draw_header(canvas: Image.Image, chara: Character, theme: dict) -> None:
    draw = ImageDraw.Draw(canvas)

    # 元素标志
    badge = (668, 40, 780, 152)
    draw.rounded_rectangle(badge, radius=24, fill=theme["primary"])
    draw.rounded_rectangle((badge[0] + 4, badge[1] + 4, badge[2] - 4, badge[3] - 4),
                           radius=20, outline=theme["light"], width=2)
    element_path = ICON / f"{chara.element}.png"
    if element_path.exists():
        with Image.open(element_path) as image:
            element_icon = image.convert("RGBA").resize((76, 76), Image.LANCZOS)
        canvas.alpha_composite(element_icon, (668 + 56 - 38, 40 + 56 - 38))
    draw = ImageDraw.Draw(canvas)

    # 星级
    star_path = ICON / f"{chara.rank}star.png"
    if star_path.exists():
        with Image.open(star_path) as image:
            stars = image.convert("RGBA")
        canvas.alpha_composite(stars, (800, 49))
    draw = ImageDraw.Draw(canvas)

    # 称号 + 角色名
    title = chara.title_name.strip("「」").replace("·", " · ")
    title_font = _fit_font(draw, title, SERIF_FONT, 66, 42, 870)
    draw.text((800, 118), title, font=title_font, fill=theme["text"], anchor="lm")

    # 外框
    draw.rounded_rectangle((18, 18, WIDTH - 18, HEIGHT - 18), radius=26,
                           outline=theme["border_outer"], width=2)
    draw.rounded_rectangle((25, 25, WIDTH - 25, HEIGHT - 25), radius=21,
                           outline=theme["border_inner"], width=1)


def material_map_file_name(chara: Character) -> str:
    """材料地图的输出文件名（不含扩展名）。"""
    if chara.name == "旅行者":
        return f"旅行者{chara.element}" if chara.icon.endswith("PlayerGirl") else f"旅行者男{chara.element}"
    return chara.name


def draw_material_map(chara: Character, panels: dict[str, Any],
                      save_path: Optional[Path] = None) -> Path:
    """绘制并保存一名角色的材料地图。

    :param chara: 角色模型
    :param panels: update.build_material_map_panels 生成的四个面板的数据
    :param save_path: 输出文件路径，默认 results/material_map/{角色名}.png
    :return: 实际保存的路径
    """
    print(f">>>>>>角色[{chara.name}]材料地图 开始制作")
    theme = ELEMENT_THEMES.get(chara.element, DEFAULT_THEME)

    page = _page_background(theme)
    illustration = _illustration(chara, theme)
    page.alpha_composite(illustration, (0, 0))
    draw = ImageDraw.Draw(page)
    draw.rectangle((ART_WIDTH, 0, ART_WIDTH + 6, HEIGHT), fill=theme["primary"])
    draw.rectangle((ART_WIDTH + 6, 0, ART_WIDTH + 9, HEIGHT), fill=theme["light"])

    _draw_header(page, chara, theme)

    # 面板区域整体向右微调并略收窄，最右列与页面边框之间留出 15px 间距
    main1 = (678, PANEL_TOP, 1093, PANEL_BOTTOM)
    main2 = (1111, PANEL_TOP, 1526, PANEL_BOTTOM)
    small1 = (1542, PANEL_TOP, 1704, PANEL_BOTTOM)
    small2 = (1718, PANEL_TOP, 1880, PANEL_BOTTOM)
    _draw_main_panel(page, main1, panels["ascension"], theme)
    _draw_main_panel(page, main2, panels["talent"], theme)
    # Lv80 与 A1-E8-Q8 使用相同的卡片高度，材料较多的面板决定该高度
    small_body_top = PANEL_TOP + 46
    small_available = (PANEL_BOTTOM - 8) - (small_body_top + 12)
    max_small_rows = max(
        1,
        len(panels["lv80"].get("items", [])),
        len(panels["talent_plan"].get("items", [])),
    )
    small_card_height = max(
        120, min(180, (small_available - 12 * (max_small_rows - 1)) // max_small_rows)
    )
    _draw_small_panel(page, small1, panels["lv80"], theme, small_card_height)
    _draw_small_panel(page, small2, panels["talent_plan"], theme, small_card_height)

    if save_path is None:
        MATERIAL_MAP_RESULT.mkdir(parents=True, exist_ok=True)
        save_path = MATERIAL_MAP_RESULT / f"{material_map_file_name(chara)}.png"
    save_path = Path(save_path)
    save_path.parent.mkdir(parents=True, exist_ok=True)
    page.convert("RGB").save(save_path, format="PNG", optimize=False, compress_level=6)
    print(f">>>>>>角色[{chara.name}]材料地图 制作完成")
    return save_path
