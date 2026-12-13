"""Lobby banners: host's profile photo inside the ring and "Host - @username" in the pill.
Needs lobby_solo.jpg, lobby_team.jpg and lobby_font.ttf in the same folder (and Pillow)."""
import io
import os
import unicodedata

from PIL import Image, ImageDraw, ImageFont, ImageOps

_DIR = os.path.dirname(os.path.abspath(__file__))
CENTER, RADIUS = (1337, 433), 276            # profile photo circle
PILL_TEXT_BOX = (548, 815, 1126, 877)        # area that holds "Host - @Username"
PINK, WHITE, DARK = (255, 45, 160), (255, 255, 255), (16, 0, 11)


def _font(size):
    return ImageFont.truetype(os.path.join(_DIR, "lobby_font.ttf"), size)


def _clean(label: str) -> str:
    """Turn fancy Unicode letters into normal ones and drop what the font can't draw (emoji etc.)."""
    s = unicodedata.normalize("NFKC", label or "")
    return "".join(c for c in s if 32 <= ord(c) < 0x250).strip() or "Host"


def make_lobby_banner(mode: str, label: str, photo: bytes | None = None) -> io.BytesIO:
    """mode: "solo" or "team". label: "@username" or the host's name."""
    img = Image.open(os.path.join(_DIR, f"lobby_{mode}.jpg")).convert("RGB")
    label = _clean(label)
    d = 2 * RADIUS
    pic = None
    if photo:
        try:
            pic = ImageOps.fit(Image.open(io.BytesIO(photo)).convert("RGB"), (d, d), Image.LANCZOS)
        except Exception:
            pic = None
    if pic is None:  # no visible profile photo: show the host's initial
        pic = Image.new("RGB", (d, d), (70, 0, 45))
        ImageDraw.Draw(pic).text((RADIUS, RADIUS), label.lstrip("@")[:1].upper(),
                                 font=_font(260), fill=WHITE, anchor="mm")
    mask = Image.new("L", (d * 4, d * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, d * 4 - 1, d * 4 - 1), fill=255)
    img.paste(pic, (CENTER[0] - RADIUS, CENTER[1] - RADIUS), mask.resize((d, d), Image.LANCZOS))

    draw = ImageDraw.Draw(img)
    draw.rounded_rectangle(PILL_TEXT_BOX, radius=30, fill=DARK)
    head, size = "Host - ", 46
    width = PILL_TEXT_BOX[2] - PILL_TEXT_BOX[0] - 24
    while size > 24 and draw.textlength(head + label, font=_font(size)) > width:
        size -= 2
    font = _font(size)
    while len(label) > 3 and draw.textlength(head + label, font=font) > width:
        label = label[:-2] + "…"
    x = (PILL_TEXT_BOX[0] + PILL_TEXT_BOX[2] - draw.textlength(head + label, font=font)) / 2
    y = (PILL_TEXT_BOX[1] + PILL_TEXT_BOX[3]) / 2
    draw.text((x, y), head, font=font, fill=WHITE, anchor="lm")
    draw.text((x + draw.textlength(head, font=font), y), label, font=font, fill=PINK, anchor="lm")

    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    out.seek(0)
    out.name = "lobby.jpg"
    return out
