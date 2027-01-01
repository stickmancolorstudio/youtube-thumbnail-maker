#!/usr/bin/env python3
"""YouTube Thumbnail Maker — bold, readable thumbnails rendered with code.

No design app, no AI image quota. Give it a title, get a 1280x720 PNG with
auto-fitted extra-bold text, highlighted words, an optional badge pill
("PART 3", "NEW", ...), a gradient theme or your own background photo.

Also makes vertical Reel/Shorts covers (1080x1920) and square posts.

Examples:
    python thumbnail_maker.py "10 SAAL *BERMUDA* MEIN AKELA" --badge "PART 3"
    python thumbnail_maker.py "Meri *Lift* Mein 13th Floor" --theme sunset --size reel
    python thumbnail_maker.py "Big Secret" --bg photo.jpg --out thumb.png
    python thumbnail_maker.py --batch examples/batch.json --out-dir out/
    python thumbnail_maker.py --demo
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

SIZES = {
    "youtube": (1280, 720),
    "reel": (1080, 1920),
    "square": (1080, 1080),
}

# name -> (gradient top, gradient bottom, accent, text)
THEMES = {
    "midnight": ((16, 24, 64), (58, 16, 92), (255, 210, 63), (255, 255, 255)),
    "sunset": ((120, 20, 60), (240, 110, 40), (255, 235, 120), (255, 255, 255)),
    "forest": ((8, 60, 44), (20, 120, 80), (180, 255, 140), (255, 255, 255)),
    "candy": ((90, 30, 160), (230, 60, 150), (140, 240, 255), (255, 255, 255)),
    "mono": ((18, 18, 18), (70, 70, 70), (255, 70, 70), (255, 255, 255)),
    "paper": ((250, 244, 224), (238, 220, 180), (200, 40, 40), (30, 30, 30)),
}

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "C:\\Windows\\Fonts\\arialbd.ttf",
]


def find_font(explicit: str | None = None) -> str:
    if explicit:
        if not os.path.exists(explicit):
            raise FileNotFoundError(f"font not found: {explicit}")
        return explicit
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return path
    raise FileNotFoundError(
        "No bold font found. Pass one with --font path/to/Bold.ttf")


def parse_title(title: str) -> list[tuple[str, bool]]:
    """Split a title into (word, highlighted) pairs.

    Words wrapped in *asterisks* are highlighted in the accent colour.
    """
    words: list[tuple[str, bool]] = []
    for token in title.split():
        highlighted = token.startswith("*") and token.endswith("*") and len(token) > 2
        word = token.strip("*") if highlighted else token
        if word:
            words.append((word.upper(), highlighted))
    return words


def gradient(size: tuple[int, int], top: tuple, bottom: tuple) -> Image.Image:
    w, h = size
    img = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / max(h - 1, 1)
        img.putpixel((0, y), tuple(int(top[i] + (bottom[i] - top[i]) * t)
                                    for i in range(3)))
    return img.resize((w, h))


def cover_crop(img: Image.Image, size: tuple[int, int]) -> Image.Image:
    """Resize + centre-crop an image to exactly fill size."""
    w, h = size
    scale = max(w / img.width, h / img.height)
    resized = img.resize((round(img.width * scale), round(img.height * scale)),
                         Image.LANCZOS)
    x = (resized.width - w) // 2
    y = (resized.height - h) // 2
    return resized.crop((x, y, x + w, y + h))


def wrap_words(words, font, draw, max_width, space_w):
    """Greedy word wrap using real measured widths."""
    lines, current, current_w = [], [], 0
    for word, highlighted in words:
        word_w = draw.textlength(word, font=font)
        added = word_w if not current else current_w + space_w + word_w
        if current and added > max_width:
            lines.append(current)
            current, current_w = [(word, highlighted)], word_w
        else:
            current.append((word, highlighted))
            current_w = added
    if current:
        lines.append(current)
    return lines


def fit_title(words, font_path, max_width, max_height, max_lines=4):
    """Largest font size whose wrapped title fits the box."""
    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    for size in range(220, 39, -4):
        font = ImageFont.truetype(font_path, size)
        space_w = probe.textlength(" ", font=font)
        lines = wrap_words(words, font, probe, max_width, space_w)
        line_h = int(size * 1.12)
        if len(lines) <= max_lines and line_h * len(lines) <= max_height:
            return font, lines, line_h
    font = ImageFont.truetype(font_path, 40)
    space_w = probe.textlength(" ", font=font)
    return font, wrap_words(words, font, probe, max_width, space_w), int(40 * 1.12)


def make_thumbnail(title: str, theme: str = "midnight", size_name: str = "youtube",
                   badge: str | None = None, bg_path: str | None = None,
                   font_path: str | None = None, align: str = "left") -> Image.Image:
    if theme not in THEMES:
        raise ValueError(f"unknown theme {theme!r}; choose from {sorted(THEMES)}")
    if size_name not in SIZES:
        raise ValueError(f"unknown size {size_name!r}; choose from {sorted(SIZES)}")
    words = parse_title(title)
    if not words:
        raise ValueError("title is empty")

    size = SIZES[size_name]
    w, h = size
    top, bottom, accent, text_colour = THEMES[theme]
    font_file = find_font(font_path)

    if bg_path:
        base = cover_crop(Image.open(bg_path).convert("RGB"), size)
        base = ImageEnhance.Brightness(base).enhance(0.72)
        # Dark scrim at the bottom so text stays readable on any photo.
        scrim = Image.new("L", (1, h), 0)
        for y in range(h):
            scrim.putpixel((0, y), int(170 * (y / h) ** 1.6))
        black = Image.new("RGB", size, (0, 0, 0))
        base = Image.composite(black, base, scrim.resize(size))
        text_colour = (255, 255, 255)
    else:
        base = gradient(size, top, bottom)
        # Soft accent glow in the top-right corner for depth.
        glow = Image.new("RGB", size, (0, 0, 0))
        gd = ImageDraw.Draw(glow)
        r = int(w * 0.55)
        gd.ellipse([w - r // 2, -r // 2, w + r // 2, r // 2],
                   fill=tuple(int(c * 0.35) for c in accent))
        base = Image.blend(base, Image.blend(base, glow.filter(
            ImageFilter.GaussianBlur(120)), 0.6), 0.55)

    draw = ImageDraw.Draw(base)
    margin = int(w * 0.055)
    badge_h = int(h * 0.11) if badge else 0
    max_w = w - 2 * margin
    max_h = h - 2 * margin - badge_h
    font, lines, line_h = fit_title(words, font_file, max_w, max_h)
    space_w = draw.textlength(" ", font=font)
    stroke = max(2, font.size // 22)

    y = h - margin - line_h * len(lines)  # anchor block to the bottom
    for line in lines:
        line_w = sum(draw.textlength(word, font=font) for word, _ in line) \
            + space_w * (len(line) - 1)
        x = margin if align == "left" else (w - line_w) // 2
        for word, highlighted in line:
            colour = accent if highlighted else text_colour
            draw.text((x + stroke, y + stroke), word, font=font,
                      fill=(0, 0, 0), stroke_width=stroke, stroke_fill=(0, 0, 0))
            draw.text((x, y), word, font=font, fill=colour,
                      stroke_width=stroke,
                      stroke_fill=(0, 0, 0) if text_colour == (255, 255, 255)
                      else (255, 255, 255))
            x += draw.textlength(word, font=font) + space_w
        y += line_h

    if badge:
        badge_font = ImageFont.truetype(font_file, max(28, int(h * 0.052)))
        label = badge.upper()
        tw = draw.textlength(label, font=badge_font)
        pad_x, pad_y = int(h * 0.035), int(h * 0.018)
        x0, y0 = margin, margin
        x1, y1 = x0 + tw + 2 * pad_x, y0 + badge_font.size + 2 * pad_y
        draw.rounded_rectangle([x0, y0, x1, y1], radius=(y1 - y0) // 2,
                               fill=accent)
        draw.text((x0 + pad_x, y0 + pad_y - 2), label, font=badge_font,
                  fill=(20, 20, 20))
    return base


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower().replace("*", "")).strip("-")
    return slug[:60] or "thumbnail"


def save(img: Image.Image, out: str) -> str:
    if out.lower().endswith((".jpg", ".jpeg")):
        img.save(out, "JPEG", quality=92)
    else:
        img.save(out, "PNG")
    return out


def run_batch(batch_path: str, out_dir: str) -> list[str]:
    with open(batch_path, encoding="utf-8") as fh:
        jobs = json.load(fh)
    if not isinstance(jobs, list):
        raise ValueError("batch file must be a JSON list of thumbnail jobs")
    os.makedirs(out_dir, exist_ok=True)
    made = []
    for job in jobs:
        img = make_thumbnail(
            job["title"], theme=job.get("theme", "midnight"),
            size_name=job.get("size", "youtube"), badge=job.get("badge"),
            bg_path=job.get("bg"), align=job.get("align", "left"))
        out = os.path.join(out_dir, job.get("out") or slugify(job["title"]) + ".png")
        made.append(save(img, out))
    return made


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Bold YouTube/Reel thumbnails rendered with code.")
    parser.add_argument("title", nargs="?",
                        help='title text; wrap words in *stars* to highlight')
    parser.add_argument("--theme", default="midnight", choices=sorted(THEMES))
    parser.add_argument("--size", default="youtube", choices=sorted(SIZES),
                        help="youtube 1280x720, reel 1080x1920, square 1080x1080")
    parser.add_argument("--badge", help='small pill label, e.g. "PART 3"')
    parser.add_argument("--bg", help="background photo (cover-cropped + darkened)")
    parser.add_argument("--font", help="path to a bold .ttf font")
    parser.add_argument("--align", default="left", choices=["left", "center"])
    parser.add_argument("--out", help="output file (.png or .jpg)")
    parser.add_argument("--batch", help="JSON list of thumbnail jobs")
    parser.add_argument("--out-dir", default="thumbnails")
    parser.add_argument("--demo", action="store_true",
                        help="make 3 sample thumbnails in ./thumbnails")
    args = parser.parse_args(argv)

    try:
        if args.demo:
            os.makedirs(args.out_dir, exist_ok=True)
            samples = [
                ("10 SAAL *BERMUDA* MEIN AKELA", "midnight", "youtube", "PART 3"),
                ("LIFT MEIN *13TH FLOOR*?", "sunset", "reel", "NEW"),
                ("*100* COLORING PAGES FREE", "forest", "square", None),
            ]
            for title, theme, size_name, badge in samples:
                img = make_thumbnail(title, theme=theme, size_name=size_name,
                                     badge=badge, font_path=args.font)
                out = os.path.join(args.out_dir, slugify(title) + ".png")
                print("made", save(img, out))
            return 0
        if args.batch:
            for out in run_batch(args.batch, args.out_dir):
                print("made", out)
            return 0
        if not args.title:
            parser.error("give a title, or use --batch / --demo")
        if len(args.title.split()) > 7:
            print("tip: thumbnails read best with 3-5 big words; "
                  "yours may shrink to fit.", file=sys.stderr)
        img = make_thumbnail(args.title, theme=args.theme, size_name=args.size,
                             badge=args.badge, bg_path=args.bg,
                             font_path=args.font, align=args.align)
        out = args.out or slugify(args.title) + ".png"
        print("made", save(img, out), f"({img.width}x{img.height})")
        return 0
    except (ValueError, FileNotFoundError) as exc:
        print("error:", exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
