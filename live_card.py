"""Live /score picture for team matches.
Needs live_template.jpg and lobby_font.ttf in the same folder (and Pillow)."""
import io
import os
import unicodedata
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageDraw, ImageFont

_DIR = os.path.dirname(os.path.abspath(__file__))
WHITE, PINK = (255, 255, 255), (255, 60, 170)


def _font(size):
    return ImageFont.truetype(os.path.join(_DIR, "lobby_font.ttf"), size)


def _clean(s):
    s = unicodedata.normalize("NFKC", str(s or ""))
    return " ".join("".join(c for c in s if 32 <= ord(c) < 0x250).split()) or "PLAYER"


def _erase(img, box):
    """Remove the sample text: blend each row between the clean pixels left and right of the box."""
    x0, y0, x1, y1 = box
    px = img.load()
    for y in range(y0, y1):
        a, b = px[x0 - 1, y], px[x1, y]
        for x in range(x0, x1):
            t = (x - x0 + 1) / (x1 - x0 + 1)
            px[x, y] = tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _text(d, xy, value, size, fill=WHITE, anchor="mm", width=None):
    value = str(value)
    while width and size > 14 and d.textlength(value, font=_font(size)) > width:
        size -= 1
    while width and len(value) > 3 and d.textlength(value, font=_font(size)) > width:
        value = value[:-2] + "…"
    d.text(xy, value, font=_font(size), fill=fill, anchor=anchor)


def _bar(d, box, share, fill):
    x0, y0, x1, y1 = box
    r = (y1 - y0) // 2
    d.rounded_rectangle(box, radius=r, fill=(25, 4, 18), outline=(255, 120, 200), width=2)
    share = min(max(share, 0), 1)
    if share > 0:
        d.rounded_rectangle((x0, y0, x0 + max(int((x1 - x0) * share), 2 * r), y1), radius=r, fill=fill)


def make_live_card(c: dict) -> bytes:
    img = Image.open(os.path.join(_DIR, "live_template.jpg")).convert("RGB")
    for box in [(892, 80, 1062, 112), (1112, 80, 1350, 112),                       # top pill
                (1440, 58, 1612, 122),                                             # date and time
                (852, 193, 1210, 220), (850, 250, 1612, 314), (850, 330, 1612, 393),  # batting
                (855, 440, 1200, 468), (852, 486, 1606, 532),                      # bowling
                (905, 632, 1185, 662), (1255, 632, 1540, 662),                     # prediction
                (960, 668, 1145, 742), (1290, 668, 1515, 742), (902, 752, 1518, 806),
                (300, 297, 520, 326), (140, 329, 570, 377), (150, 380, 575, 502),  # main score
                (250, 507, 510, 538),
                (112, 556, 260, 622), (282, 556, 442, 622), (460, 556, 612, 622), (630, 556, 788, 622),
                (108, 637, 440, 662), (468, 637, 788, 662), (105, 663, 440, 692), (468, 663, 788, 692)]:
        _erase(img, box)
    d = ImageDraw.Draw(img)
    dark = img.getpixel((480, 795))  # the bowling box is plain, so paint over its sample text
    d.rounded_rectangle((160, 772, 825, 851), radius=14, fill=dark)
    inn2, final = c["target"] is not None, c["final"]
    bat, bowl = _clean(c["bat"]).upper(), _clean(c["bowl"]).upper()
    balls, max_balls = c["balls"], max(c["overs"] * 6, 1)
    overs = f"{balls // 6}.{balls % 6}"
    crr = c["score"] * 6 / balls if balls else 0.0
    left = max(max_balls - balls, 0)

    _text(d, (902, 96), f"{'FINAL' if final else 'LIVE'} - INN {c['innings']}", 22, anchor="lm", width=160)
    _text(d, (1228, 96), f"AFTER {overs} OVERS", 22, width=230)
    now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    _text(d, (1531, 72), now.strftime("%d %b %Y").upper(), 22)
    _text(d, (1524, 105), now.strftime("%I:%M %p IST"), 21)

    _text(d, (858, 206), f"BATTING NOW - {bat}", 21, anchor="lm", width=345)
    for i, y in enumerate((282, 357)):
        p = c["batters"][i] if i < len(c["batters"]) else None
        if not p:
            _text(d, (860, y), "-", 28, anchor="lm")
            continue
        _text(d, (860, y - 12), _clean(p["name"]).upper() + ("*" if i == 0 else ""), 28, anchor="lm", width=390)
        _text(d, (860, y + 19), "ON STRIKE" if i == 0 else "NON-STRIKER", 17, anchor="lm")
        sr = f"{p['r'] * 100 / p['b']:.0f}" if p["b"] else "0"
        for x, v in zip((1284, 1358, 1427, 1492), (p["r"], p["b"], p["4"], p["6"])):
            _text(d, (x, y), v, 30)
        _text(d, (1565, y), sr, 30, fill=PINK)

    _text(d, (862, 454), f"BOWLING NOW - {bowl}", 21, anchor="lm", width=330)
    p = c["bowler"]
    if p:
        _text(d, (860, 509), _clean(p["name"]).upper(), 27, anchor="lm", width=380)
        eco = f"{p['r'] * 6 / p['b']:.2f}" if p["b"] else "0.00"
        for x, v in zip((1284, 1358, 1440, 1538), (f"{p['b'] // 6}.{p['b'] % 6}", p["r"], p["w"], eco)):
            _text(d, (x, 509), v, 28)
    else:
        _text(d, (1224, 509), "INNINGS OVER" if final else "WAITING FOR BOWLER", 28, fill=PINK)

    win = c["win"]  # chance of the batting side, None in the 1st innings
    if win is None:
        _text(d, (1044, 647), "PROJECTED SCORE", 20)
        _text(d, (1400, 647), "BALLS LEFT", 20)
        _text(d, (1052, 705), c["proj"], 62)
        _text(d, (1400, 705), left, 62, fill=PINK)
        _bar(d, (905, 760, 1515, 800), balls / max_balls, PINK)
    else:
        a = round(win * 100)
        _text(d, (1044, 647), f"{bowl} - BOWLING", 20, width=270)
        _text(d, (1400, 647), f"{bat} - BATTING", 20, width=280)
        _text(d, (1052, 705), f"{100 - a}%", 62)
        _text(d, (1400, 705), f"{a}%", 62, fill=PINK)
        _bar(d, (905, 760, 1515, 800), (100 - a) / 100, PINK)

    _text(d, (408, 311), f"CHASING {c['target']}" if inn2 else "1ST INNINGS", 21)
    _text(d, (350, 353), bat, 40, width=410)
    _text(d, (358, 440), f"{c['score']}/{c['wkts']}", 124, width=410)
    _text(d, (378, 522), f"{overs} / {c['overs']} OVERS", 23)
    need = max(c["target"] - c["score"], 0) if inn2 else None
    stats = ([("REQ", need), ("BALLS LEFT", left), ("REQ RATE", f"{need * 6 / left:.2f}" if left else "-")]
             if inn2 else [("WICKETS", c["wkts"]), ("BALLS LEFT", left), ("PROJECTED", c["proj"])])
    stats.append(("CURR RATE", f"{crr:.2f}"))
    for i, (x, (label, v)) in enumerate(zip((182, 358, 534, 708), stats)):
        _text(d, (x, 567), label, 17, width=145)
        _text(d, (x, 601), v, 34, fill=PINK if i == 2 else WHITE, width=145)
    goal = c["target"] if inn2 else max(c["proj"], 1)
    _text(d, (110, 649), "RUNS", 17, anchor="lm")
    _text(d, (436, 649), f"{c['score']} / {goal}", 17, anchor="rm")
    _text(d, (472, 649), "BALLS BOWLED", 17, anchor="lm")
    _text(d, (783, 649), f"{balls} / {max_balls}", 17, anchor="rm")
    _bar(d, (108, 665, 436, 690), c["score"] / goal, PINK)
    _bar(d, (471, 665, 783, 690), balls / max_balls, (245, 170, 215))

    _text(d, (292, 794), bowl, 36, width=260)
    other = c["other"]  # the bowling side's own innings (score, wickets) or None
    _text(d, (277, 832), f"TARGET {c['target']}" if inn2 else "YET TO BAT", 24, fill=PINK, width=260)
    _text(d, (678, 803), f"{other[0]}/{other[1]}" if other else "-", 74, width=290)

    out = io.BytesIO()
    img.save(out, "JPEG", quality=92)
    return out.getvalue()
