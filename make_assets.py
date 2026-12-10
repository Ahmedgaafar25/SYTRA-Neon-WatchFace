#!/usr/bin/env python3
"""Generate dial / hand / preview artwork for the SYTRA Neon watch face."""
import math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = "/home/hatch/workspace/galaxy-watchface"
DRAW = f"{ROOT}/project/res/drawable"
S = 2  # render at 2x the 450 coordinate space
W = 450 * S
C = W // 2

CYAN = (34, 211, 238)
VIOLET = (167, 139, 250)
ROSE = (251, 113, 133)
WHITE = (241, 245, 249)
SLATE = (100, 116, 139)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def make_dial():
    img = Image.new("RGB", (W, W), (4, 7, 18))
    px = img.load()
    inner, outer = (13, 20, 42), (3, 5, 13)
    for y in range(W):
        for x in range(W):
            d = math.hypot(x - C, y - C) / C
            px[x, y] = lerp(inner, outer, min(d, 1.0) ** 1.4)
    # soft colour glows
    glow = Image.new("RGB", (W, W), (0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse([C - 330, -260, C + 330, 260], fill=(0, 60, 80))
    gd.ellipse([C - 340, W - 240, C + 340, W + 280], fill=(45, 20, 80))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    img = Image.blend(img, Image.blend(img, glow, 0.55), 0.8)
    d = ImageDraw.Draw(img, "RGBA")
    # rings
    for r, col, wd in [(222, (51, 65, 85, 255), 3), (204, (30, 41, 59, 160), 2),
                       (160, (30, 41, 59, 90), 2)]:
        d.ellipse([C - r * S, C - r * S, C + r * S, C + r * S],
                  outline=col, width=wd * S)
    # ticks
    for i in range(60):
        ang = math.radians(i * 6 - 90)
        hour = i % 5 == 0
        r1 = 190 if hour else 200
        r2 = 219
        col = WHITE + (255,) if hour else SLATE + (200,)
        d.line([C + r1 * S * math.cos(ang), C + r1 * S * math.sin(ang),
                C + r2 * S * math.cos(ang), C + r2 * S * math.sin(ang)],
               fill=col, width=(7 if hour else 3) * S)
    # hour dots at quarters inside the tick ring
    for i in range(4):
        ang = math.radians(i * 90 - 90)
        x, y = C + 176 * S * math.cos(ang), C + 176 * S * math.sin(ang)
        d.ellipse([x - 5 * S, y - 5 * S, x + 5 * S, y + 5 * S],
                  fill=(148, 163, 184, 220))
    img.save(f"{DRAW}/dial.png")
    return img


def make_hand(name, w_units, len_units, tail_units, tip_round=True):
    """White hand pointing up; pivot at (w/2, len) in unit space."""
    w, h = w_units * S, (len_units + tail_units) * S
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = w / 2
    tip_y, pivot_y = 2 * S, len_units * S
    half = w / 2 - 1 * S
    # tapered body
    d.polygon([(cx - half * 0.45, tip_y + 14 * S), (cx, tip_y),
               (cx + half * 0.45, tip_y + 14 * S),
               (cx + half, pivot_y), (cx + half * 0.7, h - 2 * S),
               (cx - half * 0.7, h - 2 * S), (cx - half, pivot_y)],
              fill=(255, 255, 255, 255))
    img.save(f"{DRAW}/{name}.png")
    return img


def make_second():
    w, h = 8 * S, 220 * S
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = w / 2
    d.rounded_rectangle([cx - 1.6 * S, 0, cx + 1.6 * S, h], radius=1.6 * S,
                        fill=(255, 255, 255, 255))
    # counterweight circle near the tail
    cy = 203 * S
    d.ellipse([cx - 4 * S, cy - 4 * S, cx + 4 * S, cy + 4 * S],
              fill=(255, 255, 255, 255))
    img.save(f"{DRAW}/second.png")
    return img


def tint(img, color):
    solid = Image.new("RGBA", img.size, color + (255,))
    solid.putalpha(img.split()[3])
    return solid


def rotate_hand(hand, color, angle_deg, canvas):
    h = tint(hand, color)
    # pivot in hand image coords
    return h.rotate(-angle_deg, resample=Image.BICUBIC, expand=False,
                    center=(h.width / 2, hand.height - 0))  # placeholder, replaced below


def paste_hand(canvas, hand, color, angle_deg, pivot_y_units):
    h = tint(hand, color)
    layer = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    layer.alpha_composite(h, (C - h.width // 2, C - pivot_y_units * S))
    rot = layer.rotate(-angle_deg, resample=Image.BICUBIC, center=(C, C))
    canvas.alpha_composite(rot)


def font(path, size):
    return ImageFont.truetype(path, size * S)


def make_preview(dial, hour, minute, second):
    img = dial.convert("RGBA").copy()
    d = ImageDraw.Draw(img, "RGBA")
    # accent arcs (0 deg = top, clockwise) -> PIL: 0 = 3 o'clock, clockwise
    def arc(start, end, col):
        r = 216 * S
        d.arc([C - r, C - r, C + r, C + r], start=start - 90, end=end - 90,
              fill=col + (255,), width=5 * S)
    arc(-60, 40, CYAN)
    arc(120, 190, VIOLET)
    # pills
    def pill(x, y, w, h):
        d.rounded_rectangle([x * S, y * S, (x + w) * S, (y + h) * S],
                            radius=h * S / 2, fill=(10, 16, 34, 205),
                            outline=(51, 65, 85, 255), width=2 * S)
    pill(105, 42, 240, 40)
    pill(30, 203, 86, 46)
    pill(334, 203, 86, 46)
    pill(145, 300, 160, 56)
    pill(155, 366, 140, 40)
    sans_b = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    sans = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    d.text((C, 63 * S), "Thu 10 Dec", font=font(sans_b, 24),
           fill=WHITE + (255,), anchor="mm")
    d.text((C, 100 * S), "S Y T R A", font=font(sans_b, 16),
           fill=(148, 163, 184, 255), anchor="mm")
    d.text((C, 124 * S), "29\u00b0 Sunny", font=font(sans_b, 19),
           fill=CYAN + (255,), anchor="mm")
    d.text((73 * S, 220 * S), "8,432", font=font(sans_b, 20),
           fill=WHITE + (255,), anchor="mm")
    d.text((73 * S, 240 * S), "STEPS", font=font(sans_b, 11),
           fill=(148, 163, 184, 255), anchor="mm")
    d.text((377 * S, 220 * S), "\u2665 72", font=font(sans_b, 20),
           fill=ROSE + (255,), anchor="mm")
    d.text((377 * S, 240 * S), "BPM", font=font(sans_b, 11),
           fill=(148, 163, 184, 255), anchor="mm")
    d.text((C, 329 * S), "10:08", font=font(sans_b, 46),
           fill=WHITE + (255,), anchor="mm")
    # battery icon + text (sample 82%)
    bx, by = 172 * S, 379 * S
    d.rounded_rectangle([bx, by, bx + 26 * S, by + 14 * S], radius=3 * S,
                        outline=WHITE + (255,), width=2 * S)
    d.rectangle([bx + 27 * S, by + 4 * S, bx + 30 * S, by + 10 * S],
                fill=WHITE + (255,))
    d.rounded_rectangle([bx + 2 * S, by + 2 * S, bx + (2 + 22 * 0.82) * S,
                         by + 12 * S], radius=2 * S, fill=CYAN + (255,))
    d.text((248 * S, 387 * S), "82%", font=font(sans_b, 23),
           fill=WHITE + (255,), anchor="mm")
    # hands at 10:08:32
    paste_hand(img, hour, CYAN, (10 + 8 / 60) * 30, 115)
    paste_hand(img, minute, WHITE, 8 * 6 + 32 * 0.1, 165)
    paste_hand(img, second, ROSE, 32 * 6, 185)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([C - 9 * S, C - 9 * S, C + 9 * S, C + 9 * S], fill=ROSE + (255,))
    d.ellipse([C - 3.5 * S, C - 3.5 * S, C + 3.5 * S, C + 3.5 * S],
              fill=WHITE + (255,))
    img.convert("RGB").save(f"{DRAW}/preview.png")
    img.convert("RGB").resize((720, 720), Image.LANCZOS).save(
        f"{ROOT}/preview.jpg", quality=92)


if __name__ == "__main__":
    dial = make_dial()
    hour = make_hand("hour", 22, 115, 15)
    minute = make_hand("minute", 16, 165, 15)
    second = make_second()
    make_preview(dial, hour, minute, second)
    print("assets done")
