"""Shared slide-building helpers (colours, shapes, text, pictures, new_slide) used by both decks."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageChops
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent                # tools/: screenshots and slide images are kept in tools/demo
PITCH = HERE.parent / "docs" / "presentation"          # finished decks and videos go to docs/presentation/
FIGURES = HERE.parent / "docs" / "report" / "fig"
DEMO = HERE / "demo"
CROP = DEMO / "crop"
CROP.mkdir(exist_ok=True)

BRAND, DARK, TINT = "0E6B6B", "094B4F", "E0F2F1"
INK, MUTED, LINE, PAGE = "16292B", "566B6D", "D6E4E3", "F5F9F9"
CRIT, ORANGE, GREEN, AMBER = "C62828", "EF6C00", "2E7D32", "F9A825"
FONT = "Segoe UI"


def rgb(h: str) -> RGBColor:
    """Convert a hex colour such as '0E6B6B' to a PowerPoint colour."""
    return RGBColor.from_string(h)


# ---------------------------------------------------------------- screenshots: trim to the real content
def trim(name: str) -> Path:
    """Cut the browser menu and empty page area so only the app content remains."""
    im = Image.open(DEMO / f"{name}.png").convert("RGB")
    im = im.crop((140, 62, 1260, im.height))
    bg = Image.new("RGB", im.size, (245, 249, 249))
    box = ImageChops.difference(im, bg).getbbox()
    if box:
        im = im.crop((0, 0, im.width, min(im.height, box[3] + 16)))
    out = CROP / f"{name}.png"
    im.save(out)
    return out


# ---------------------------------------------------------------- drawing helpers
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
NARRATION: list[str] = []


def box(slide, x, y, w, h, fill=None, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08):
    """Draw a filled rectangle (optionally rounded or outlined)."""
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    if fill:
        s.fill.solid()
        s.fill.fore_color.rgb = rgb(fill)
    else:
        s.fill.background()
    if line:
        s.line.color.rgb = rgb(line)
        s.line.width = Pt(1)
    else:
        s.line.fill.background()
    s.shadow.inherit = False
    return s


def text(slide, x, y, w, h, content, size=18, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.1):
    """Add a text box with font, size, colour, alignment and line spacing."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    lines = content if isinstance(content, list) else [content]
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        run = p.add_run()
        run.text = line
        run.font.name, run.font.size, run.font.bold = FONT, Pt(size), bold
        run.font.color.rgb = rgb(color)
    return tb


def picture(slide, path: Path, x, y, w, h):
    """Place an image inside the box (x, y, w, h), keeping its shape, with a thin frame."""
    with Image.open(path) as im:
        ratio = im.width / im.height
    pw, ph = (w, w / ratio) if w / h < ratio else (h * ratio, h)
    px, py = x + (w - pw) / 2, y + (h - ph) / 2
    frame = box(slide, px - 0.04, py - 0.04, pw + 0.08, ph + 0.08, fill="FFFFFF", line=LINE, radius=0.02)
    frame.shadow.inherit = False
    slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))


def new_slide(title: str, subtitle: str = "", narration: str = "", dark: bool = False):
    """Start a new slide with a title, subtitle and speaker notes (narration)."""
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = rgb(DARK if dark else PAGE)
    if not dark:
        box(s, 0, 0, 13.333, 0.12, fill=BRAND, shape=MSO_SHAPE.RECTANGLE)
        text(s, 0.6, 0.4, 12.1, 0.8, title, 32, True, INK)
        if subtitle:
            text(s, 0.6, 1.1, 12.1, 0.5, subtitle, 16, False, MUTED)
        text(s, 0.6, 7.05, 8, 0.3, "GHS Alert Prioritisation Model  |  Global Health Security", 10, False, MUTED)
    s.notes_slide.notes_text_frame.text = narration
    NARRATION.append(narration)
    return s


def card(slide, x, y, w, h, heading, body, accent=BRAND, head_size=17, body_size=13.5):
    """A white card with a coloured edge, a heading and a short paragraph."""
    box(slide, x, y, w, h, fill="FFFFFF", line=LINE)
    box(slide, x, y + 0.15, 0.07, h - 0.3, fill=accent, shape=MSO_SHAPE.RECTANGLE)
    text(slide, x + 0.25, y + 0.12, w - 0.4, 0.5, heading, head_size, True, INK)
    text(slide, x + 0.25, y + 0.62, w - 0.4, h - 0.7, body, body_size, False, MUTED)


def stat(slide, x, y, w, number, label, color=BRAND):
    """A big number with a label underneath."""
    box(slide, x, y, w, 1.45, fill="FFFFFF", line=LINE)
    text(slide, x, y + 0.12, w, 0.8, number, 38, True, color, PP_ALIGN.CENTER)
    text(slide, x + 0.1, y + 0.9, w - 0.2, 0.5, label, 12.5, False, MUTED, PP_ALIGN.CENTER)


