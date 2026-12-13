"""Match summary card for Cricket Paradise Bot.
Keep summary_template.png and the three Poppins .ttf files next to this file."""
import io
import os
import random
import string
import unicodedata
from datetime import datetime, timedelta, timezone

from PIL import Image, ImageDraw, ImageFont

_DIR = os.path.dirname(os.path.abspath(__file__))
_IST = timezone(timedelta(hours=5, minutes=30))
WHITE, PINK = (255, 255, 255), (255, 70, 220)


def _font(style, size):
    return ImageFont.truetype(os.path.join(_DIR, f"Poppins-{style}.ttf"), size)


def _clean(s):
    s = unicodedata.normalize("NFKC", str(s or ""))  # fancy unicode letters -> plain
    s = "".join(c for c in s if c.isascii() and c.isprintable() or "\u00a0" <= c <= "\u024f"
                or "\u0900" <= c <= "\u097f")
    return " ".join(s.split()) or "Player"


def _text(d, x, y, s, style="Medium", size=28, maxw=400, anchor="lm", fill=WHITE):
    f = _font(style, size)
    while size > 14 and d.textlength(s, font=f) > maxw:
        size -= 1
        f = _font(style, size)
    if d.textlength(s, font=f) > maxw:
        while s and d.textlength(s + "…", font=f) > maxw:
            s = s[:-1]
        s += "…"
    d.text((x, y), s, font=f, fill=fill, anchor=anchor)


def summary_png(title="TEAM MATCH", subtitle=None, teams=(), result="", potm="",
                *_extra, club=None, match_id=None, date=None, handle="@CricketParadiseBot", **_kw):
    """teams: two dicts in batting order: name, score, wkts, balls,
    bat=[(name, runs, balls[, not_out])], bowl=[(name, wickets, conceded)] (that team's own bowlers)."""
    im = Image.open(os.path.join(_DIR, "summary_template.png")).convert("RGB")
    d = ImageDraw.Draw(im)
    club = _clean(club or subtitle or title)
    match_id = match_id or "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    date = date or datetime.now(_IST).strftime("%d %b %Y")
    _text(d, 184, 193, club, size=23, maxw=300)
    _text(d, 184, 224, f"#{match_id}", size=22, maxw=300)

    for i, t in enumerate(teams[:2]):
        top, row0 = (309, 380) if i == 0 else (581, 650)
        _text(d, 222, top - 2, _clean(t["name"]).upper(), "BoldItalic", 46, 300)
        _text(d, 815, top + 3, f"Overs {t['balls'] // 6}.{t['balls'] % 6}", "BoldItalic", 28, 250)
        _text(d, 1270, top, f"{t['score']}-{t['wkts']}", "BoldItalic", 50, 190, "mm")
        bats = sorted(t.get("bat", []), key=lambda p: (-p[1], p[2]))[:3]
        # bowlers who bowled AT this team = the other side's bowlers
        other = teams[1 - i].get("bowl", []) if len(teams) > 1 else []
        bowls = sorted(other, key=lambda p: (-p[1], p[2]))[:3]
        for r in range(3):
            y = row0 + r * 52
            if r < len(bats):
                name, runs, balls = bats[r][:3]
                star = "*" if len(bats[r]) > 3 and bats[r][3] else ""
                _text(d, 162, y, _clean(name), maxw=390)
                _text(d, 690, y, f"{runs}{star} ({balls})", maxw=130, anchor="rm")
            if r < len(bowls):
                name, wkts, runs = bowls[r][:3]
                _text(d, 815, y, _clean(name), maxw=390)
                _text(d, 1322, y, f"{wkts} - {runs}", maxw=110, anchor="rm")

    # result line: the last word ("wickets" / "runs") is pink
    res = " ".join(_clean(result.replace("🏆", "")).split())
    head, _, tail = res.rpartition(" ")
    if tail.lower().rstrip("!.") not in ("wickets", "wicket", "runs", "run"):
        head, tail = res, ""
    size = 40
    while size > 20 and d.textlength(f"{head} {tail}", font=_font("BoldItalic", size)) > 620:
        size -= 1
    f = _font("BoldItalic", size)
    x = 757 - d.textlength(f"{head} {tail}".strip(), font=f) / 2
    d.text((x, 836), head, font=f, fill=WHITE, anchor="lm")
    if tail:
        d.text((x + d.textlength(head + " ", font=f), 836), tail, font=f, fill=PINK, anchor="lm")

    _text(d, 206, 940, club, "Bold", 26, 330)
    _text(d, 206, 970, date, size=20, maxw=300)
    _text(d, 735, 946, _clean(potm), "Bold", 27, 290, "mm")
    _text(d, 1070, 951, handle, "Bold", 23, 230, "mm")

    out = io.BytesIO()
    im.save(out, "PNG")
    out.seek(0)
    out.name = "match_summary.png"
    return out
