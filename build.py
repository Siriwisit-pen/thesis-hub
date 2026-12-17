#!/usr/bin/env python3
"""Build the Thesis Hub site.

Reads pages.json, wraps each source page in a real HTML skeleton (artifact
files are fragments: no doctype, charset or viewport), adds a slim navigation
bar, and writes the whole site to docs/ for GitHub Pages.

    python build.py            # build docs/ (เว็บสาธารณะ ไม่มีหน้า private)
    python build.py --check    # validate pages.json and sources only
    python build.py --private  # ชุดส่วนตัว: ทุกหน้า จัดเป็นบท ลง docs-private/ (ไม่ขึ้น git)

หน้าที่มี "private": true หรือ "hub": false จะไม่อยู่ใน docs/ เลย
ชุดส่วนตัวใช้ "chapters" กับ "chapter"/"chapter_order" ของแต่ละหน้าแทน categories
และแสดง "note" (ป้ายบอกว่าแผนเก่าหรือฉบับล่าสุด) ที่หัวหน้า

Standard library only.
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PRIVATE = "--private" in sys.argv
OUT = ROOT / ("docs-private" if PRIVATE else "docs")
MONTHS = ["ม.ค.", "ก.พ.", "มี.ค.", "เม.ย.", "พ.ค.", "มิ.ย.", "ก.ค.", "ส.ค.", "ก.ย.", "ต.ค.", "พ.ย.", "ธ.ค."]

sys.stdout.reconfigure(encoding="utf-8")


def esc(s):
    return html.escape(s, quote=True)


def thai_date(iso):
    y, m, d = iso.split("-")
    return f"{int(d)} {MONTHS[int(m) - 1]} {y}"


# ---------------------------------------------------------------- config

cfg = json.loads((ROOT / "pages.json").read_text(encoding="utf-8"))
site = cfg["site"]
if PRIVATE:
    # ชุดส่วนตัว: รวมข้อมูลจาก pages.private.json (อยู่ใน .gitignore) แล้วจัดเรียงเป็นบทแทนหมวด
    ov_path = ROOT / "pages.private.json"
    if not ov_path.is_file():
        sys.exit("ไม่พบ pages.private.json ซึ่งเป็นข้อมูลเฉพาะชุดส่วนตัว (ไม่ได้อยู่ใน git)")
    ov = json.loads(ov_path.read_text(encoding="utf-8"))
    by_slug_cfg = {p["slug"]: p for p in cfg["pages"]}
    for slug, patch in ov.get("overrides", {}).items():
        by_slug_cfg[slug].update(patch)
    cfg["pages"] += ov.get("pages", [])
    cfg["categories"] = ov["chapters"]
    for p in cfg["pages"]:
        if "chapter" in p:
            p["category"], p["order"] = p["chapter"], p["chapter_order"]
    site["title"] += " · ส่วนตัว"
cat_ids = [c["id"] for c in cfg["categories"]]
cat_by_id = {c["id"]: c for c in cfg["categories"]}


def included(p):
    """หน้านี้อยู่ในชุดที่กำลังสร้างหรือไม่"""
    if PRIVATE:
        return "chapter" in p
    return p.get("hub", True) and not p.get("private", False)


errors = []
seen = set()
for p in cfg["pages"]:
    if p["slug"] in seen:
        errors.append(f"slug ซ้ำ: {p['slug']}")
    seen.add(p["slug"])
    if included(p) and p["category"] not in cat_by_id:
        errors.append(f"{p['slug']}: ไม่มีหมวดหรือบท '{p['category']}'")
    if included(p) and not (ROOT / p["src"]).is_file():
        errors.append(f"{p['slug']}: ไม่พบไฟล์ {p['src']}")
if errors:
    print("ผิดพลาด:\n  " + "\n  ".join(errors))
    sys.exit(1)

# Pages on the hub, in reading order: category order first, then page order.
hub_pages = sorted(
    [p for p in cfg["pages"] if included(p)],
    key=lambda p: (cat_ids.index(p["category"]), p["order"]),
)
by_slug = {p["slug"]: p for p in hub_pages}
for i, p in enumerate(hub_pages):
    p["_prev"] = hub_pages[i - 1] if i > 0 else None
    p["_next"] = hub_pages[i + 1] if i < len(hub_pages) - 1 else None
if PRIVATE:
    site["updated"] = max(p["updated"] for p in hub_pages)

if "--check" in sys.argv:
    mode = "ชุดส่วนตัว" if PRIVATE else "เว็บสาธารณะ"
    print(f"ตรวจแล้ว ({mode}): {len(cfg['pages'])} หน้าในรายการ, {len(hub_pages)} หน้าอยู่ในชุดนี้")
    sys.exit(0)

# ---------------------------------------------------------------- chrome injected into each page

HUB_CSS = """
.hub-bar{box-sizing:border-box;display:flex;flex-wrap:wrap;align-items:center;gap:6px 18px;min-height:44px;margin:0;padding:8px 16px;padding-left:max(16px,env(safe-area-inset-left));padding-right:max(16px,env(safe-area-inset-right));background:#151b20;color:#dfe6ea;font:500 14px/1.45 "IBM Plex Sans Thai","Leelawadee UI","Thonburi",system-ui,sans-serif;letter-spacing:0;text-transform:none}
.hub-bar a{color:#dfe6ea;text-decoration:none;font:inherit;border-radius:3px}
.hub-bar a:hover{color:#f0a674;text-decoration:underline}
.hub-bar a:focus-visible{outline:2px solid #f0a674;outline-offset:2px}
.hub-bar .hub-home{font-weight:600}
.hub-bar .hub-cat{color:#9fb0ba}
.hub-bar .hub-pn{display:flex;gap:18px;margin-left:auto}
.hub-bar .hub-pn a{display:inline-flex;gap:6px;align-items:baseline;white-space:nowrap}
.hub-bar .hub-pn .t{max-width:24ch;overflow:hidden;text-overflow:ellipsis;color:#9fb0ba}
.hub-bar .hub-pn a:hover .t{color:inherit}
.hub-bar .hub-pn .w{display:none}
@media (max-width:720px){.hub-bar .hub-cat,.hub-bar .hub-pn .t{display:none}.hub-bar .hub-pn .w{display:inline}}
@media print{.hub-bar{display:none}}
"""

# ป้ายสถานะ (แผนเดิม/ฉบับล่าสุด) ใช้เฉพาะชุดส่วนตัว เพื่อให้ผลลัพธ์ชุดสาธารณะไม่เปลี่ยน
if PRIVATE:
    HUB_CSS += r"""
.hub-note{box-sizing:border-box;margin:0;padding:10px 16px;padding-left:max(16px,env(safe-area-inset-left));padding-right:max(16px,env(safe-area-inset-right));background:#fbefe0;border-bottom:1px solid #e8cfae;color:#40301f;font:500 14.5px/1.7 "IBM Plex Sans Thai","Leelawadee UI","Thonburi",system-ui,sans-serif;letter-spacing:0;text-transform:none}
.hub-note.latest{background:#e3f1ee;border-bottom-color:#b9d9d3;color:#1d3a35}
.hub-note b{font-weight:600;margin-right:6px}
.hub-note a{color:#8f3f10;font:inherit;text-decoration:underline}
.hub-note.latest a{color:#0d5a50}
@media print{.hub-note{display:none}}
"""

RESET_CSS = (
    ":root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}"
    "body{margin:0;font:14px system-ui,sans-serif;background:#fafaf9}"
    "img{max-width:100%}[hidden]{display:none!important}"
)

HEAD_EL = re.compile(
    r"\s*(?:<title\b.*?</title>|<link\b[^>]*>|<meta\b[^>]*>|<style\b.*?</style>|<!--.*?-->)",
    re.S | re.I,
)


def bar(page, position):
    cat = cat_by_id[page["category"]]["title"]
    pn = ""
    if page["_prev"]:
        pn += f'<a href="../{esc(page["_prev"]["slug"])}/" rel="prev" title="{esc(page["_prev"]["title"])}">← <span class="w">ก่อนหน้า</span><span class="t">{esc(page["_prev"]["title"])}</span></a>'
    if page["_next"]:
        pn += f'<a href="../{esc(page["_next"]["slug"])}/" rel="next" title="{esc(page["_next"]["title"])}"><span class="w">ถัดไป</span><span class="t">{esc(page["_next"]["title"])}</span> →</a>'
    pn = f'<span class="hub-pn">{pn}</span>' if pn else ""
    return (
        f'<div class="hub-bar hub-{position}" role="navigation" aria-label="Thesis Hub">'
        f'<a class="hub-home" href="../../">← {esc(site["title"])}</a>'
        f'<span class="hub-cat">{esc(cat)}</span>{pn}</div>'
    )


NOTE_LABEL = {"old": "แผนเดิม", "latest": "ฉบับล่าสุด", "info": "หมายเหตุ"}


def note_html(page):
    """ป้ายสถานะที่หัวหน้า (เฉพาะชุดส่วนตัว เพราะลิงก์ไปหน้า private ไม่มีในเว็บสาธารณะ)"""
    n = page.get("note")
    if not (PRIVATE and n):
        return ""
    kind = n.get("kind", "info")
    links = " · ".join(
        f'<a href="../{esc(s)}/">{esc(by_slug[s]["title"])}</a>' for s in n.get("see", []) if s in by_slug
    )
    links = f" ดูต่อที่ {links}" if links else ""
    return f'<div class="hub-note {esc(kind)}" role="note"><b>{NOTE_LABEL.get(kind, "หมายเหตุ")}</b>{esc(n["text"])}{links}</div>'


def build_page(page):
    src = (ROOT / page["src"]).read_text(encoding="utf-8")
    top, bottom = bar(page, "top") + note_html(page), bar(page, "bottom")
    robots = '<meta name="robots" content="noindex, nofollow">'

    if re.match(r"\s*<!doctype", src, re.I):
        # Already a full document: add only what is missing.
        add = ""
        if not re.search(r"<meta[^>]+charset", src, re.I):
            add += '<meta charset="utf-8">'
        if not re.search(r'<meta[^>]+name=["\']?viewport', src, re.I):
            add += '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">'
        add += robots
        if not re.search(r"<html[^>]*\slang=", src, re.I):
            src = re.sub(r"<html\b", '<html lang="th"', src, count=1, flags=re.I)
        out, n = re.subn(r"(<head[^>]*>)", lambda m: m.group(1) + add, src, count=1, flags=re.I)
        if n == 0:
            raise SystemExit(f"{page['slug']}: ไม่พบแท็ก <head>")
        # CSS goes last so the page's own <meta charset> stays within the first 1024 bytes.
        out, n = re.subn(r"</head>", lambda m: f"<style>{HUB_CSS}</style></head>", out, count=1, flags=re.I)
        if n == 0:
            raise SystemExit(f"{page['slug']}: ไม่พบแท็ก </head>")
        out, n = re.subn(r"(<body[^>]*>)", lambda m: m.group(1) + top, out, count=1, flags=re.I)
        if n == 0:
            raise SystemExit(f"{page['slug']}: ไม่พบแท็ก <body>")
        out, n = re.subn(r"</body>", lambda m: bottom + "</body>", out, count=1, flags=re.I)
        if n == 0:
            out += bottom
        return out

    # Artifact-style fragment: peel leading head elements, the rest is body.
    pos = 0
    while True:
        m = HEAD_EL.match(src, pos)
        if not m:
            break
        pos = m.end()
    head, body = src[:pos], src[pos:]
    return (
        '<!doctype html>\n<html lang="th">\n<head>\n'
        '<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        f"{robots}\n<style>{RESET_CSS}</style>\n<style>{HUB_CSS}</style>\n"
        f"{head}\n</head>\n<body>\n{top}\n{body}\n{bottom}\n</body>\n</html>\n"
    )


# ---------------------------------------------------------------- home page

def row_html(page, numbered, n):
    search = " ".join([page["title"], page["desc"], page.get("kind", ""), " ".join(page.get("tags", []))]).lower()
    tags = "".join(f"<span>{esc(t)}</span>" for t in page.get("tags", []))
    tags = f'<span class="row-tags">{tags}</span>' if tags else ""
    return (
        f'    <li class="row" data-search="{esc(search)}">'
        f'<a class="row-a" href="p/{esc(page["slug"])}/">'
        f'<span class="row-n" aria-hidden="true">{n}</span>'
        f'<span class="row-main"><span class="row-t">{esc(page["title"])}</span>'
        f'<span class="row-d">{esc(page["desc"])}</span>{tags}</span>'
        f'<span class="row-meta"><span class="kind">{esc(page.get("kind", ""))}</span>'
        f'<span class="date">{thai_date(page["updated"])}</span></span>'
        f'<span class="row-go" aria-hidden="true">→</span></a></li>'
    )


def sections_html():
    out = []
    for cat in cfg["categories"]:
        pages = [p for p in hub_pages if p["category"] == cat["id"]]
        if not pages:
            continue
        numbered = len(pages) > 1
        blurb = f'<p>{esc(cat["blurb"])}</p>' if cat.get("blurb") else ""
        rows = "\n".join(row_html(p, numbered, i + 1) for i, p in enumerate(pages))
        out.append(
            f'  <section class="cat" id="cat-{esc(cat["id"])}">\n'
            f'    <div class="cat-head"><h2>{esc(cat["title"])}</h2>{blurb}</div>\n'
            f'    <ul class="list{"" if numbered else " no-n"}">\n{rows}\n    </ul>\n  </section>'
        )
    return "\n".join(out)


def build_home():
    first = hub_pages[0]
    tpl = (ROOT / "template" / "index.tpl.html").read_text(encoding="utf-8")
    values = {
        "TITLE": esc(site["title"]),
        "SUBTITLE": esc(site["subtitle"]),
        "DESC": esc(site["subtitle"]),
        "START_URL": f'p/{esc(first["slug"])}/',
        "START_TITLE": esc(first["title"]),
        "SECTIONS": sections_html(),
        "COUNT": str(len(hub_pages)),
        "UPDATED": thai_date(site["updated"]),
        "REPO": esc(site["repo"]),
    }
    for k, v in values.items():
        tpl = tpl.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{[A-Z_]+\}\}", tpl)
    if left:
        raise SystemExit(f"template ยังมีตัวแปรที่ไม่ได้แทนค่า: {left}")
    return tpl


# ---------------------------------------------------------------- write

OUT.mkdir(exist_ok=True)
for child in OUT.iterdir():
    shutil.rmtree(child) if child.is_dir() else child.unlink()
(OUT / "p").mkdir()
(OUT / ".nojekyll").write_text("", encoding="utf-8")
(OUT / "index.html").write_text(build_home(), encoding="utf-8")
(OUT / "404.html").write_text(
    '<!doctype html><html lang="th"><head><meta charset="utf-8">'
    '<meta name="viewport" content="width=device-width, initial-scale=1">'
    '<meta name="robots" content="noindex"><title>ไม่พบหน้านี้</title>'
    '<style>body{font:16px/1.7 system-ui,sans-serif;margin:0;padding:48px 20px;max-width:560px;margin-inline:auto}'
    'a{color:#a4501a}</style></head><body><h1>ไม่พบหน้านี้</h1>'
    f'<p><a href="{"./" if PRIVATE else "/thesis-hub/"}">กลับไปหน้ารวม</a></p></body></html>',
    encoding="utf-8",
)

print(f"{'slug':26s} {'หมวด':11s} {'ขนาด':>8s}")
for p in hub_pages:
    d = OUT / "p" / p["slug"]
    d.mkdir(parents=True)
    text = build_page(p)
    (d / "index.html").write_text(text, encoding="utf-8")
    print(f"{p['slug']:26s} {p['category']:11s} {len(text.encode('utf-8')) // 1024:>6d}KB")

skipped = [p["slug"] for p in cfg["pages"] if not included(p)]
print(f"\nสร้างเสร็จ: {len(hub_pages)} หน้า + หน้าแรก -> {OUT.relative_to(ROOT)}/")
if PRIVATE:
    print("ชุดส่วนตัว: docs-private/ อยู่ใน .gitignore ห้ามนำขึ้น GitHub Pages")
if skipped:
    print("ไม่อยู่ในชุดนี้: " + ", ".join(skipped))
