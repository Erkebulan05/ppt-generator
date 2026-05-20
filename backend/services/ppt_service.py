from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from lxml import etree
import requests
from io import BytesIO
from PIL import Image as PILImage

THEMES = {
    "dark":   {"bg":(10,10,20),    "bg2":(22,22,42),   "title":(255,255,255), "text":(180,180,210), "accent":(108,99,255), "accent2":(167,139,250), "muted":(50,50,80)},
    "light":  {"bg":(248,250,252), "bg2":(226,232,240), "title":(15,23,42),   "text":(71,85,105),   "accent":(99,102,241), "accent2":(79,70,229),   "muted":(203,213,225)},
    "ocean":  {"bg":(4,30,55),     "bg2":(8,52,92),    "title":(224,242,254), "text":(147,210,240), "accent":(14,165,233), "accent2":(56,189,248),  "muted":(20,80,120)},
    "forest": {"bg":(3,38,18),     "bg2":(6,62,30),    "title":(220,252,231), "text":(134,239,172), "accent":(34,197,94),  "accent2":(74,222,128),  "muted":(20,80,40)},
    "sunset": {"bg":(60,8,8),      "bg2":(92,16,12),   "title":(255,237,213), "text":(253,186,116), "accent":(249,115,22), "accent2":(251,146,60),  "muted":(120,40,20)},
    "royal":  {"bg":(38,10,90),    "bg2":(60,22,122),  "title":(243,232,255), "text":(216,180,254), "accent":(168,85,247), "accent2":(192,132,252), "muted":(80,30,140)},
}

ICONS = {
    "ai":"🤖","artificial":"🧠","intelligence":"🧠","machine":"⚙️","data":"📊",
    "future":"🚀","history":"📜","learn":"📚","deep":"🔬","neural":"🕸️",
    "vision":"👁️","language":"💬","model":"🏗️","computer":"💻","robot":"🦾",
    "science":"🔭","business":"💼","health":"❤️","climate":"🌍","energy":"⚡",
    "space":"🌌","security":"🔐","cloud":"☁️","mobile":"📱","social":"🌐",
    "growth":"📈","innovation":"💡","network":"🕸️","strategy":"♟️","team":"👥",
}

def rgb(t): return RGBColor(*t)

def set_bg(slide, color):
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = rgb(color)

def fetch_image(url):
    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        return BytesIO(r.content)
    except:
        return None

def crop_and_resize(image_stream, target_w_px, target_h_px):
    """Crop image to exact aspect ratio then resize."""
    try:
        img = PILImage.open(image_stream)
        img_w, img_h = img.size
        target_ratio = target_w_px / target_h_px
        img_ratio = img_w / img_h

        if img_ratio > target_ratio:
            # Crop width
            new_w = int(img_h * target_ratio)
            left = (img_w - new_w) // 2
            img = img.crop((left, 0, left + new_w, img_h))
        else:
            # Crop height
            new_h = int(img_w / target_ratio)
            top = (img_h - new_h) // 2
            img = img.crop((0, top, img_w, top + new_h))

        img = img.resize((target_w_px, target_h_px), PILImage.LANCZOS)
        output = BytesIO()
        img.save(output, format='JPEG', quality=92)
        output.seek(0)
        return output
    except:
        if image_stream:
            image_stream.seek(0)
        return image_stream

def add_picture_cropped(slide, url, x, y, w, h):
    """Fetch, crop to exact ratio, and place image."""
    stream = fetch_image(url)
    if not stream:
        return False
    w_px = int(w * 150)
    h_px = int(h * 150)
    cropped = crop_and_resize(stream, w_px, h_px)
    try:
        slide.shapes.add_picture(cropped, Inches(x), Inches(y), Inches(w), Inches(h))
        return True
    except:
        return False

def add_shape(slide, x, y, w, h, color, alpha=100, shape_type=1):
    s = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = rgb(color)
    s.line.fill.background()
    if alpha < 100:
        try:
            sp = s._element
            sf = sp.find('.//' + qn('a:solidFill'))
            if sf is not None:
                sc = sf.find(qn('a:srgbClr'))
                if sc is not None:
                    a = etree.SubElement(sc, qn('a:alpha'))
                    a.set('val', str(int(alpha * 1000)))
        except:
            pass
    return s

def add_text(slide, x, y, w, h, text, size, bold=False, color=(255,255,255),
             align=PP_ALIGN.LEFT, italic=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = rgb(color)
    return box

def get_icon(title):
    t = title.lower()
    for k, v in ICONS.items():
        if k in t: return v
    return "✦"

def draw_num(slide, n, theme):
    add_text(slide, 12.75, 7.1, 0.45, 0.28, f"{n:02d}", 7,
             bold=True, color=theme["accent2"], align=PP_ALIGN.CENTER)

def draw_tag(slide, text, theme, x, y):
    w = min(len(text) * 0.095 + 0.35, 3.0)
    add_shape(slide, x, y, w, 0.24, theme["accent"], alpha=18)
    add_text(slide, x + 0.1, y + 0.02, w, 0.22,
             text.upper(), 7, bold=True, color=theme["accent2"])

def add_bullets_list(slide, bullets, x, y, w, theme, max_b=5, size=13):
    for j, b in enumerate(bullets[:max_b]):
        by = y + j * 0.78
        # dot
        add_shape(slide, x, by + 0.26, 0.07, 0.07, theme["accent"], alpha=90, shape_type=9)
        add_text(slide, x + 0.2, by, w - 0.2, 0.72, b, size, color=theme["text"])

# ─────────────────────────────────────────────────────
# LAYOUT 1 — HERO: image RIGHT half, text LEFT
# ─────────────────────────────────────────────────────
def layout_hero(slide, data, theme, i):
    set_bg(slide, theme["bg"])

    img_url = data.get("image")

    # Left panel subtle bg
    add_shape(slide, 0, 0, 6.8, 7.5, theme["bg2"], alpha=60)

    # Right image — perfectly cropped to 6.53 x 7.5
    if img_url:
        ok = add_picture_cropped(slide, img_url, 6.8, 0, 6.53, 7.5)
        if ok:
            add_shape(slide, 6.8, 0, 6.53, 7.5, theme["accent"], alpha=22)
            # Fade left edge of image
            add_shape(slide, 6.6, 0, 0.5, 7.5, theme["bg"], alpha=92)
            add_shape(slide, 6.9, 0, 0.3, 7.5, theme["bg"], alpha=60)
    else:
        add_shape(slide, 6.8, 0, 6.53, 7.5, theme["accent"], alpha=10)
        add_text(slide, 8.5, 2.2, 3.5, 3.0, get_icon(data["title"]),
                 88, color=theme["accent2"], align=PP_ALIGN.CENTER)

    # Left accent bar
    add_shape(slide, 0, 0, 0.05, 7.5, theme["accent"])

    # Content
    draw_tag(slide, f"Slide {i+1}", theme, 0.5, 1.2)
    add_text(slide, 0.5, 1.7, 5.9, 2.5, data["title"], 30,
             bold=True, color=theme["title"])
    add_shape(slide, 0.5, 4.3, 4.0, 0.035, theme["accent"])
    add_bullets_list(slide, data.get("bullets",[]), 0.5, 4.5, 5.9, theme, max_b=4)
    draw_num(slide, i+1, theme)


# ─────────────────────────────────────────────────────
# LAYOUT 2 — SPLIT LEFT: image LEFT half, text RIGHT
# ─────────────────────────────────────────────────────
def layout_split_left(slide, data, theme, i):
    set_bg(slide, theme["bg"])

    img_url = data.get("image")

    # Image left — cropped to 6.0 x 7.5
    if img_url:
        ok = add_picture_cropped(slide, img_url, 0, 0, 6.0, 7.5)
        if ok:
            add_shape(slide, 0, 0, 6.0, 7.5, theme["accent"], alpha=20)
            add_shape(slide, 5.5, 0, 0.8, 7.5, theme["bg"], alpha=90)
            add_shape(slide, 5.8, 0, 0.5, 7.5, theme["bg"], alpha=70)
    else:
        add_shape(slide, 0, 0, 6.0, 7.5, theme["accent"], alpha=10)
        add_text(slide, 0.5, 2.2, 5.0, 3.0, get_icon(data["title"]),
                 88, color=theme["accent2"], align=PP_ALIGN.CENTER)

    # Right panel
    add_shape(slide, 13.28, 0, 0.05, 7.5, theme["accent"])

    draw_tag(slide, "Key Points", theme, 6.5, 1.2)
    add_text(slide, 6.5, 1.7, 6.5, 2.2, data["title"], 28,
             bold=True, color=theme["title"])
    add_shape(slide, 6.5, 4.0, 4.5, 0.035, theme["accent"])
    add_bullets_list(slide, data.get("bullets",[]), 6.5, 4.2, 6.4, theme, max_b=4)
    draw_num(slide, i+1, theme)


# ─────────────────────────────────────────────────────
# LAYOUT 3 — MAGAZINE: image top strip 38%, content below
# ─────────────────────────────────────────────────────
def layout_magazine(slide, data, theme, i):
    set_bg(slide, theme["bg"])

    img_url = data.get("image")

    # Top image strip — cropped to 13.33 x 2.85
    if img_url:
        ok = add_picture_cropped(slide, img_url, 0, 0, 13.33, 2.85)
        if ok:
            add_shape(slide, 0, 0, 13.33, 2.85, theme["accent"], alpha=20)
            # Bottom fade
            add_shape(slide, 0, 2.3, 13.33, 0.7, theme["bg"], alpha=85)
    else:
        add_shape(slide, 0, 0, 13.33, 2.85, theme["accent"], alpha=12)
        add_text(slide, 5.5, 0.5, 2.5, 2.0, get_icon(data["title"]),
                 56, color=theme["accent2"], align=PP_ALIGN.CENTER)

    # Separator line
    add_shape(slide, 0, 2.82, 13.33, 0.04, theme["accent"])

    # Title
    add_text(slide, 0.6, 3.05, 12.1, 1.4, data["title"], 26,
             bold=True, color=theme["title"])

    # Two-col bullets
    bullets = data.get("bullets", [])
    mid = (len(bullets) + 1) // 2
    for col, col_b in enumerate([bullets[:mid], bullets[mid:]]):
        bx = 0.6 + col * 6.4
        for j, b in enumerate(col_b[:3]):
            by = 4.6 + j * 0.72
            add_shape(slide, bx, by + 0.26, 0.07, 0.07, theme["accent"], alpha=90, shape_type=9)
            add_text(slide, bx + 0.22, by, 5.9, 0.68, b, 12, color=theme["text"])

    draw_tag(slide, f"Topic {i+1}", theme, 0.6, 2.6)
    draw_num(slide, i+1, theme)


# ─────────────────────────────────────────────────────
# LAYOUT 4 — CARDS: icon card left, bullet cards right
# ─────────────────────────────────────────────────────
def layout_cards(slide, data, theme, i):
    set_bg(slide, theme["bg"])

    # Decorative bg blobs
    add_shape(slide, 9.0, -0.5, 5.0, 5.0, theme["accent"], alpha=5)
    add_shape(slide, -0.5, 5.5, 4.0, 3.5, theme["accent2"], alpha=4)

    # Top accent line
    add_shape(slide, 0, 0, 13.33, 0.05, theme["accent"])

    # Icon card
    add_shape(slide, 0.4, 0.6, 3.3, 6.2, theme["bg2"], alpha=85)
    add_shape(slide, 0.4, 0.6, 3.3, 0.04, theme["accent"])
    add_text(slide, 0.4, 1.3, 3.3, 3.2, get_icon(data["title"]),
             80, color=theme["accent2"], align=PP_ALIGN.CENTER)
    add_text(slide, 0.5, 4.8, 3.1, 1.0, data["title"][:28], 9,
             bold=True, color=theme["accent2"], align=PP_ALIGN.CENTER)

    # Title right
    add_text(slide, 4.2, 0.55, 8.8, 1.7, data["title"], 24,
             bold=True, color=theme["title"])
    add_shape(slide, 4.2, 2.35, 8.8, 0.035, theme["accent"])

    # Bullet cards
    bullets = data.get("bullets", [])
    for j, b in enumerate(bullets[:5]):
        by = 2.6 + j * 0.78
        add_shape(slide, 4.2, by, 8.8, 0.65, theme["bg2"], alpha=70)
        add_shape(slide, 4.2, by, 0.04, 0.65, theme["accent"])
        add_text(slide, 4.4, by + 0.1, 8.4, 0.5, b, 12, color=theme["text"])

    draw_num(slide, i+1, theme)


# ─────────────────────────────────────────────────────
# LAYOUT 5 — CINEMATIC: fullbleed image, bold overlay
# ─────────────────────────────────────────────────────
def layout_cinematic(slide, data, theme, i):
    set_bg(slide, (0, 0, 0))

    img_url = data.get("image")

    if img_url:
        ok = add_picture_cropped(slide, img_url, 0, 0, 13.33, 7.5)
        if ok:
            # Dark overlay for readability
            add_shape(slide, 0, 0, 13.33, 7.5, (0, 0, 0), alpha=58)
            # Left gradient
            add_shape(slide, 0, 0, 7.0, 7.5, (0, 0, 0), alpha=35)
    else:
        add_shape(slide, 0, 0, 13.33, 7.5, theme["bg2"], alpha=80)

    # Left accent strip
    add_shape(slide, 0, 0, 0.06, 7.5, theme["accent"])

    # Title left side
    draw_tag(slide, "Insight", theme, 0.6, 1.6)
    add_text(slide, 0.6, 2.1, 7.2, 2.8, data["title"], 32,
             bold=True, color=(255, 255, 255))
    add_shape(slide, 0.6, 5.0, 2.8, 0.04, theme["accent"])

    # Right side: numbered bullets
    bullets = data.get("bullets", [])
    for j, b in enumerate(bullets[:5]):
        by = 1.1 + j * 1.15
        add_shape(slide, 8.2, by, 0.42, 0.42, theme["accent"], alpha=28, shape_type=9)
        add_text(slide, 8.2, by, 0.42, 0.42, str(j+1), 9,
                 bold=True, color=theme["accent2"], align=PP_ALIGN.CENTER)
        add_text(slide, 8.78, by, 4.3, 0.95, b, 12, color=(220, 220, 230))

    draw_num(slide, i+1, theme)


# ─────────────────────────────────────────────────────
# LAYOUT 6 — MINIMAL: clean text, small accent image
# ─────────────────────────────────────────────────────
def layout_minimal(slide, data, theme, i):
    set_bg(slide, theme["bg"])

    img_url = data.get("image")

    # Small image top-right corner — cropped to 4.5 x 3.2
    if img_url:
        ok = add_picture_cropped(slide, img_url, 8.7, 0.4, 4.3, 3.1)
        if ok:
            add_shape(slide, 8.7, 0.4, 4.3, 3.1, theme["accent"], alpha=18)
    else:
        add_shape(slide, 8.7, 0.4, 4.3, 3.1, theme["accent"], alpha=10)
        add_text(slide, 9.5, 0.8, 2.8, 2.2, get_icon(data["title"]),
                 56, color=theme["accent2"], align=PP_ALIGN.CENTER)

    # Left content — full height
    add_shape(slide, 0, 0, 0.05, 7.5, theme["accent"])

    draw_tag(slide, f"Part {i+1}", theme, 0.5, 0.5)
    add_text(slide, 0.5, 1.0, 7.8, 2.2, data["title"], 30,
             bold=True, color=theme["title"])
    add_shape(slide, 0.5, 3.3, 5.5, 0.035, theme["accent"])

    add_bullets_list(slide, data.get("bullets", []), 0.5, 3.6, 7.8, theme, max_b=5)
    draw_num(slide, i+1, theme)


# ─────────────────────────────────────────────────────
LAYOUTS = [
    layout_hero,
    layout_split_left,
    layout_magazine,
    layout_cards,
    layout_cinematic,
    layout_minimal,
]

def create_ppt(slides: list, template: str = "dark") -> str:
    theme = THEMES.get(template, THEMES["dark"])
    prs = Presentation()
    prs.slide_width = Inches(13.33)
    prs.slide_height = Inches(7.5)

    # ── TITLE SLIDE ──────────────────────────────────
    title_text = slides[0].get("title", "Presentation") if slides else "Presentation"
    # Subtitle = first bullet of first slide
    subtitle_text = ""
    if slides and slides[0].get("bullets"):
        subtitle_text = slides[0]["bullets"][0]

    title_slide = prs.slides.add_slide(prs.slide_layouts[6])
    try:
        layout_title_slide(title_slide, title_text, subtitle_text, theme)
    except Exception:
        set_bg(title_slide, theme["bg"])
        add_text(title_slide, 1.0, 2.5, 11.33, 2.5, title_text, 44,
                 bold=True, color=theme["title"], align=PP_ALIGN.CENTER)

    # ── CONTENT SLIDES ───────────────────────────────
    for i, slide_data in enumerate(slides):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        layout_fn = LAYOUTS[i % len(LAYOUTS)]
        try:
            layout_fn(slide, slide_data, theme, i)
        except Exception:
            try:
                set_bg(slide, theme["bg"])
                add_shape(slide, 0, 0, 0.05, 7.5, theme["accent"])
                add_text(slide, 0.5, 0.8, 12.3, 2.0, slide_data.get("title", ""), 30,
                         bold=True, color=theme["title"])
                add_shape(slide, 0.5, 3.0, 12.0, 0.035, theme["accent"])
                for j, b in enumerate(slide_data.get("bullets", [])[:5]):
                    add_text(slide, 0.5, 3.3 + j * 0.78, 12.0, 0.72,
                             f"▸  {b}", 13, color=theme["text"])
            except:
                pass

    # ── FINAL SLIDE ──────────────────────────────────
    final_slide = prs.slides.add_slide(prs.slide_layouts[6])
    try:
        layout_final_slide(final_slide, title_text, theme)
    except Exception:
        set_bg(final_slide, theme["bg"])
        add_text(final_slide, 1.0, 2.8, 11.33, 2.0, "Thank You", 54,
                 bold=True, color=theme["title"], align=PP_ALIGN.CENTER)

    prs.save("output.pptx")
    return "output.pptx"

# ─────────────────────────────────────────────────────
# TITLE SLIDE — beautiful cover
# ─────────────────────────────────────────────────────
def layout_title_slide(slide, title, subtitle, theme):
    set_bg(slide, theme["bg"])

    # Background decoration blobs
    add_shape(slide, 8.0, -1.5, 7.0, 7.0, theme["accent"], alpha=7)
    add_shape(slide, -1.5, 4.0, 6.0, 6.0, theme["accent2"], alpha=5)
    add_shape(slide, 4.0, 2.5, 5.0, 5.0, theme["accent"], alpha=4)

    # Top accent bar full width
    add_shape(slide, 0, 0, 13.33, 0.06, theme["accent"])

    # Bottom accent bar
    add_shape(slide, 0, 7.44, 13.33, 0.06, theme["accent"])

    # Left thick accent strip
    add_shape(slide, 0, 0, 0.08, 7.5, theme["accent"])

    # Center content
    # Logo / badge
    add_shape(slide, 5.5, 1.2, 2.33, 0.32, theme["accent"], alpha=20)
    add_text(slide, 5.5, 1.2, 2.33, 0.32, "✦  SLIDEAI",
             8, bold=True, color=theme["accent2"], align=PP_ALIGN.CENTER)

    # Main title — very large
    add_text(slide, 0.8, 1.9, 11.7, 2.8, title, 42,
             bold=True, color=theme["title"], align=PP_ALIGN.CENTER)

    # Accent divider line centered
    add_shape(slide, 5.3, 4.85, 2.73, 0.05, theme["accent"])

    # Subtitle
    if subtitle:
        add_text(slide, 1.0, 5.1, 11.33, 0.8, subtitle, 15,
                 color=theme["text"], align=PP_ALIGN.CENTER, italic=True)

    # Bottom meta row
    add_shape(slide, 0.8, 6.6, 11.73, 0.035, theme["muted"])
    add_text(slide, 0.8, 6.7, 5.0, 0.4, "AI Generated Presentation",
             8, color=theme["text"], align=PP_ALIGN.LEFT)
    add_text(slide, 7.5, 6.7, 5.03, 0.4, "Made with SlideAI",
             8, color=theme["accent2"], align=PP_ALIGN.RIGHT)


# ─────────────────────────────────────────────────────
# FINAL SLIDE — thank you / questions
# ─────────────────────────────────────────────────────
def layout_final_slide(slide, title, theme):
    set_bg(slide, theme["bg"])

    # Radial glow center
    add_shape(slide, 3.5, 1.0, 6.33, 6.0, theme["accent"], alpha=6)
    add_shape(slide, 4.5, 2.0, 4.33, 4.0, theme["accent2"], alpha=5)

    # Top + bottom bars
    add_shape(slide, 0, 0, 13.33, 0.06, theme["accent"])
    add_shape(slide, 0, 7.44, 13.33, 0.06, theme["accent"])
    add_shape(slide, 0, 0, 0.08, 7.5, theme["accent"])

    # Big "Thank You"
    add_text(slide, 0.8, 1.5, 11.7, 2.2, "Thank You", 54,
             bold=True, color=theme["title"], align=PP_ALIGN.CENTER)

    # Accent line
    add_shape(slide, 5.0, 3.85, 3.33, 0.06, theme["accent"])

    # Questions line
    add_text(slide, 1.0, 4.1, 11.33, 0.8, "Questions & Discussion",
             16, color=theme["accent2"], align=PP_ALIGN.CENTER, italic=True)

    # Topic reminder
    if title:
        add_text(slide, 1.5, 5.1, 10.33, 0.6, f"Topic: {title}",
                 11, color=theme["text"], align=PP_ALIGN.CENTER)

    # Bottom badge
    add_shape(slide, 5.5, 6.4, 2.33, 0.32, theme["accent"], alpha=20)
    add_text(slide, 5.5, 6.4, 2.33, 0.32, "✦  SLIDEAI",
             8, bold=True, color=theme["accent2"], align=PP_ALIGN.CENTER)