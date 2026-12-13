"""Player of the Match picture: the player's profile photo inside the crowned ring.
Needs potm_template.png and lobby_font.ttf in the same folder (and Pillow)."""
import io
import os
import unicodedata

from PIL import Image, ImageDraw, ImageFont, ImageOps

_DIR = os.path.dirname(os.path.abspath(__file__))
BOX = (1028, 135, 1560, 638)      # inside of the ring
CROWN = (1203, 80, 1366, 146)     # redrawn on top of the photo


def make_potm_image(name: str, avatar: bytes | None = None) -> io.BytesIO:
    base = Image.open(os.path.join(_DIR, "potm_template.png")).convert("RGB")
    img = base.copy()
    w, h = BOX[2] - BOX[0], BOX[3] - BOX[1]
    pic = None
    if avatar:
        try:
            pic = ImageOps.fit(Image.open(io.BytesIO(avatar)).convert("RGB"), (w, h), Image.LANCZOS)
        except Exception:
            pic = None
    if pic is None:  # no visible profile photo: show the player's initial
        pic = Image.new("RGB", (w, h), (70, 0, 45))
        s = unicodedata.normalize("NFKC", name or "")
        initial = next((c for c in s if c.isalnum() and ord(c) < 0x250), "?").upper()
        font = ImageFont.truetype(os.path.join(_DIR, "lobby_font.ttf"), 260)
        ImageDraw.Draw(pic).text((w / 2, h / 2), initial, font=font, fill="white", anchor="mm")
    mask = Image.new("L", (w * 4, h * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, w * 4 - 1, h * 4 - 1), fill=255)
    img.paste(pic, BOX[:2], mask.resize((w, h), Image.LANCZOS))
    # put the crown back over the photo (only its own shape, not the old picture around it)
    crown = Image.new("L", img.size, 0)
    ImageDraw.Draw(crown).polygon(
        [(1203, 80), (1366, 80), (1366, 122), (1356, 143), (1285, 137), (1214, 146), (1203, 124)], fill=255)
    img.paste(base, (0, 0), crown)
    out = io.BytesIO()
    img.save(out, "JPEG", quality=90)
    out.seek(0)
    out.name = "potm.jpg"
    return out
