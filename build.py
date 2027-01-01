#!/usr/bin/env python3
"""マテ葉椎 ビルドスクリプト。

articles/*.md と movies.md・heroes.md を読み、記事HTML・index.html・
tags.html・movies.html・heroes.html・feed.xml を生成する。
使い方: python3 build.py
"""
import hashlib
import html
import re
from datetime import date, datetime, timezone
from email.utils import format_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARTICLES_DIR = ROOT / "articles"
MOVIES_FILE = ROOT / "movies.md"
HEROES_FILE = ROOT / "heroes.md"
SITE_NAME = "マテ葉椎"
SITE_DESC = "水辺や街の隙間、自転車で巡った場所や、手元で試している小さな実験の個人アーカイブ。"
SITE_URL = "https://matebashii.github.io/"
YEAR = f"2026-{date.today().year}" if date.today().year > 2026 else "2026"

CATEGORIES = {
    "雑識": ("zoshiki", "<ruby>雑識<rt>ぞうしき</rt></ruby>"),
    "断片": ("danpen", "断片"),
    "試作": ("shisaku", "試作"),
}

CSS_COMMON = """
    :root {
      color-scheme: light dark;
      --bg: #ffffff;
      --bg-movies: #d8cfc4;
      --ink: #556b2f;
      --ink-2: #5f7040;
      --muted: #71805a;
      --line: #e2e6da;
      --line-2: #d5dcc8;
      --counter-bg: #556b2f;
      --counter-digit: #71805a;
    }
    @media (prefers-color-scheme: dark) {
      :root {
        --bg: #1a1a18;
        --bg-movies: #211e19;
        --ink: #b7c69c;
        --ink-2: #a9bc8f;
        --muted: #93a37e;
        --line: #33382d;
        --line-2: #3d4436;
        --counter-bg: #3a4729;
        --counter-digit: #556b2f;
      }
      /* 白背景の木のアイコンを墨色の背景になじませる */
      .site-icon img { filter: invert(0.9) hue-rotate(180deg); }
      /* 地図も暗くする */
      #places-map { background: var(--bg); }
      #places-map .leaflet-tile-pane { filter: invert(0.9) hue-rotate(180deg) brightness(0.9) contrast(0.9); }
      #places-map .leaflet-bar a { background: #26261f; color: var(--ink); border-color: var(--line-2); }
      #places-map .leaflet-bar a:hover { background: #2e2e26; }
      #places-map .leaflet-control-attribution { background: rgba(26, 26, 24, 0.8); color: var(--muted); }
      #places-map .leaflet-control-attribution a { color: var(--ink-2); }
      #places-map .leaflet-popup-content-wrapper,
      #places-map .leaflet-popup-tip { background: #26261f; color: var(--ink); }
    }
    * { box-sizing: border-box; }
    .site-icon { margin: 48px 0 8px; text-align: center; }
    .x-link { margin: 0 0 8px; text-align: center; }
    .site-icon img { width: 72px; height: 72px; }
    html { scroll-behavior: smooth; }
    html, body {
      margin: 0; padding: 0; min-height: 100dvh;
      background-color: var(--bg); color: var(--ink);
      font-family: "Shippori Mincho", "Hiragino Mincho ProN", serif;
      -webkit-text-size-adjust: 100%;
    }
    body {
      display: flex; flex-direction: column; align-items: center;
      padding: max(64px, env(safe-area-inset-top)) max(24px, env(safe-area-inset-right))
               max(64px, env(safe-area-inset-bottom)) max(24px, env(safe-area-inset-left));
      line-height: 2.0;
    }
    .container { width: 100%; max-width: 560px; }
    .counter { text-align: center; margin-top: 48px; }
    .counter .digits { display: inline-flex; gap: 3px; background: var(--counter-bg); padding: 6px 8px; border-radius: 4px; }
    .counter .digits span { background: var(--counter-digit); color: #fff; font-family: monospace; font-weight: 700; font-size: 16px; width: 16px; height: 20px; line-height: 20px; text-align: center; border-radius: 2px; }
    footer { margin-top: 64px; text-align: center; font-size: 12px; color: var(--muted); letter-spacing: 0.1em; }
    a { color: var(--ink); }
"""


def head(title, description, path=""):
    url = SITE_URL + path
    return f"""<!DOCTYPE html>
<html lang="ja">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
  <meta name="color-scheme" content="light dark">
  <meta name="theme-color" media="(prefers-color-scheme: light)" content="#ffffff">
  <meta name="theme-color" media="(prefers-color-scheme: dark)" content="#1a1a18">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(description, quote=True)}">
  <meta property="og:title" content="{html.escape(title, quote=True)}">
  <meta property="og:description" content="{html.escape(description, quote=True)}">
  <meta property="og:type" content="website">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{SITE_URL}hero.jpg">
  <link rel="icon" href="icon-512.png" type="image/png">
  <link rel="apple-touch-icon" href="apple-touch-icon.png">
  <meta name="apple-mobile-web-app-title" content="マテ葉椎">
  <link rel="alternate" type="application/rss+xml" title="{SITE_NAME}" href="feed.xml">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Shippori+Mincho:wght@400;500&display=swap" rel="stylesheet">
"""


def parse_article(path):
    text = path.read_text(encoding="utf-8")
    meta = {}
    body = text
    if text.startswith("---"):
        _, fm, body = text.split("---", 2)
        for line in fm.strip().splitlines():
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.strip()
    tags = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
    return {
        "stem": path.stem,
        "title": meta.get("title", path.stem),
        "date": meta.get("date", "1970-01-01"),
        "category": meta.get("category", "雑識"),
        "tags": tags,
        "description": meta.get("description", ""),
        "place": meta.get("place", ""),
        "note": meta.get("note", ""),
        "order": int(meta.get("order", "0") or 0),
        "thumb": (re.search(r"!\[[^\]]*\]\(([^\s)]+)", body).group(1) if re.search(r"!\[[^\]]*\]\(([^\s)]+)", body) else ""),
        "body": body.strip(),
    }


def inline(text):
    text = html.escape(text)
    text = re.sub(r"\[audio\]\(([^)]+)\)",
                  r'<audio controls preload="metadata" src="\1" style="width:100%;margin:24px 0;"></audio>', text)
    def _img(m):
        alt, src, cap = m.group(1), m.group(2), m.group(3)
        if cap:
            return f'<figure class="photo"><img src="{src}" alt="{alt}"><figcaption>{cap}</figcaption></figure>'
        return f'<img src="{src}" alt="{alt}">'
    text = re.sub(r'!\[([^\]]*)\]\(([^\s)]+)(?:\s+&quot;(.+?)&quot;)?\)', _img, text)
    text = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<a href="\2">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"\*([^*]+)\*", r"<em>\1</em>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    return text


def md_to_html(md):
    out, lines, i = [], md.splitlines(), 0
    while i < len(lines):
        line = lines[i].rstrip()
        if not line.strip():
            i += 1
            continue
        m = re.match(r"^(#{1,3})\s+(.*)", line)
        if m:
            level = len(m.group(1)) + 1  # h1は記事タイトル用
            out.append(f"<h{level}>{inline(m.group(2))}</h{level}>")
            i += 1
            continue
        if line.startswith("> "):
            buf = []
            while i < len(lines) and lines[i].startswith("> "):
                buf.append(lines[i][2:])
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(buf))}</p></blockquote>")
            continue
        if re.match(r"^[-*]\s+", line):
            items = []
            while i < len(lines) and re.match(r"^[-*]\s+", lines[i]):
                items.append(re.sub(r"^[-*]\s+", "", lines[i]))
                i += 1
            lis = "\n".join(f"          <li>{inline(x)}</li>" for x in items)
            out.append(f'<ul class="category-list">\n{lis}\n        </ul>')
            continue
        buf = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,3}\s|[-*]\s|> )", lines[i]):
            buf.append(lines[i].strip())
            i += 1
        joined = ''.join(buf)
        if joined.strip().startswith("!["):
            out.append(inline(joined.strip()))
        else:
            out.append(f"<p>{inline(joined)}</p>")
    return "\n        ".join(out)


def plain_excerpt(md, limit=120):
    text = re.sub(r"[#>*`\-]", "", md)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:limit] + ("…" if len(text) > limit else "")


def tag_slug(tag):
    known = {"開設": "opening", "アーカイブ": "archive"}
    if tag in known:
        return known[tag]
    slug = re.sub(r"[^0-9A-Za-z_-]+", "-", tag).strip("-").lower()
    # ビルドのたびに変わらないよう、タグ名から決定的に作る
    return slug or ("tag-" + str(int(hashlib.md5(tag.encode("utf-8")).hexdigest()[:8], 16) % 100000))


def fmt_date(d):
    return d.replace("-", ".")


def article_page(a, prev_a, next_a):
    cat_html = CATEGORIES.get(a["category"], ("zoshiki", a["category"]))[1]
    desc = a["description"] or plain_excerpt(a["body"])
    tag_links = " ".join(
        f'<a href="tags.html#{tag_slug(t)}">#{html.escape(t)}</a>' for t in a["tags"]
    )
    ref_items = []
    if a["place"]:
        ref_items.append(f"<li>場所・対象：{html.escape(a['place'])}</li>")
    if tag_links:
        ref_items.append(f"<li>キーワード：{tag_links}</li>")
    ref = ""
    if ref_items:
        ref = f"""
        <aside class="reference-box">
          <h2>参照・メモ</h2>
          {f'<p class="reference-note">{html.escape(a["note"])}</p>' if a.get("note") else ''}
          <ul>
            {''.join(ref_items)}
          </ul>
        </aside>"""
    nav = []
    if prev_a:
        nav.append(f'<a href="{prev_a["stem"]}.html">← {html.escape(prev_a["title"])}</a>')
    if next_a:
        nav.append(f'<a href="{next_a["stem"]}.html">{html.escape(next_a["title"])} →</a>')
    nav_html = ""
    if nav:
        nav_html = f'\n      <nav class="prev-next">{"".join(f"<span>{n}</span>" for n in nav)}</nav>'
    return head(f'{a["title"]} — {SITE_NAME}', desc, a["stem"] + ".html") + f"""  <style>{CSS_COMMON}
    header {{ margin-bottom: 48px; text-align: center; }}
    .site-title {{ font-size: 16px; letter-spacing: 0.2em; margin: 0; font-weight: 400; }}
    .site-title a {{ text-decoration: none; }}
    .article-meta {{ display: flex; gap: 12px; font-size: 13px; color: var(--muted); margin: 0 0 8px; }}
    h1 {{ font-size: clamp(20px, 5vw, 24px); font-weight: 400; letter-spacing: 0.08em;
          margin: 0 0 36px; border-bottom: 1px solid var(--line); padding-bottom: 16px; }}
    article p {{ font-size: 15px; margin: 0 0 24px; }}
    article img {{ max-width: 100%; height: auto; }}
    .photo {{ margin: 32px 0; }}
    .photo img {{ display: block; width: 100%; }}
    .photo figcaption {{ font-size: 13px; color: var(--muted); margin-top: 8px; }}
    article blockquote {{ margin: 0 0 24px; padding-left: 1em; border-left: 1px solid var(--line-2); color: var(--ink-2); }}
    .category-list {{ list-style: none; padding: 0 0 0 1em; margin: 0 0 24px; font-size: 15px;
                      border-left: 1px solid var(--line-2); }}
    .category-list li {{ margin-bottom: 10px; }}
    .reference-box {{ margin-top: 48px; padding-top: 20px; border-top: 1px solid var(--line);
                      font-size: 13px; color: var(--ink-2); }}
    .reference-box h2 {{ font-size: 13px; font-weight: 400; letter-spacing: 0.12em;
                         margin: 0 0 12px; color: var(--muted); }}
    .reference-box ul {{ list-style: none; padding: 0; margin: 0; }}
    .reference-note {{ font-size: 13px; color: var(--muted); margin: 0 0 12px; }}
    .reference-box li {{ margin-bottom: 6px; }}
    .reference-box a {{ text-decoration: none; border-bottom: 1px solid var(--line-2); }}
    .prev-next {{ display: flex; justify-content: space-between; gap: 16px; margin-top: 48px; font-size: 14px; }}
    .prev-next a {{ color: var(--ink-2); text-decoration: none; border-bottom: 1px solid var(--line-2); }}
    .back-link {{ margin-top: 40px; text-align: center; font-size: 14px; }}
    .back-link a {{ color: var(--ink-2); text-decoration: none; }}
  </style>
</head>
<body>
  <div class="container">
    <header><p class="site-title"><a href="./">{SITE_NAME}</a></p></header>
    <main>
      <article>
        <div class="article-meta"><span>{fmt_date(a['date'])}</span><span>[{cat_html}]</span></div>
        <h1>{html.escape(a['title'])}</h1>
        {md_to_html(a['body'])}{ref}
      </article>{nav_html}
      <p class="back-link"><a href="./">← 記憶へ戻る</a></p>
    </main>
    <p class="site-icon"><a href="#" aria-label="一番上へ戻る"><img src="icon-512.png" alt=""></a></p>
    <p class="x-link"><a href="https://x.com/matebashii_toji" target="_blank" rel="noopener" aria-label="X（旧Twitter）"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg></a></p>
    <footer>&copy; {YEAR} トージ</footer>
  </div>
</body>
</html>
"""


def index_page(articles, movies=None, heroes=None):
    current_hero = heroes[0] if heroes else {"file": "hero.jpg", "note": ""}
    recent_movies = []
    for entries in (movies or {}).values():
        recent_movies.extend(entries)
    recent_movies.sort(key=lambda e: e["date"], reverse=True)
    recent_movies = recent_movies[:5]
    recent_movie_items = "\n".join(
        f'          <li><span class="date">{fmt_date(e["date"]) if e["date"] else "—"}</span>'
        f'<span>{html.escape(e["title"])}</span></li>'
        for e in recent_movies)
    recent_movies_section = ""
    if recent_movies:
        recent_movies_section = f"""      <section id="recent-movies">
        <div class="section-header"><h2>最近見た映画</h2><a href="movies.html" class="tag-link">映画の記録 →</a></div>
        <ul class="recent-movie-list">
{recent_movie_items}
        </ul>
      </section>
"""
    items = []
    for a in articles:
        cat_key, cat_html = CATEGORIES.get(a["category"], ("zoshiki", a["category"]))
        thumb = f'<a class="thumb" href="{a["stem"]}.html"><img src="{a["thumb"]}" alt=""></a>' if a["thumb"] else ""
        items.append(f"""          <li class="log-item" data-category="{cat_key}" data-date="{a['date']}" data-order="{a['order']}">
            {thumb}
            <a class="log-title" href="{a['stem']}.html">{html.escape(a['title'])}</a>
            <span class="date">{fmt_date(a['date'])}</span>
            <span class="category-label">[{cat_html}]</span>
          </li>""")
    months = {}
    for a in articles:
        months.setdefault(a["date"][:7], []).append(a)
    archive_items = "\n".join(
        f'          <li><strong>{m[:4]}年{int(m[5:7])}月</strong>（{len(v)}件）：' +
        "、".join(f'<a href="{x["stem"]}.html">{html.escape(x["title"])}</a>' for x in v) + "</li>"
        for m, v in sorted(months.items(), reverse=True))
    return head(SITE_NAME, SITE_DESC) + f"""  <style>{CSS_COMMON}
    header {{ margin-bottom: 36px; text-align: center; }}
    h1 {{ font-size: clamp(24px, 6vw, 32px); font-weight: 400; letter-spacing: 0.25em;
          margin: 0 0 12px; padding-left: 0.25em; }}
    .subtitle {{ font-size: 13px; color: var(--muted); letter-spacing: 0.15em; margin: 0; }}
    .hero-image {{ margin: 0 0 16px; }}
    .hero-image a {{ display: block; }}
    .hero-image img {{ display: block; width: 100%; height: auto; }}
    .quick-nav {{ display: flex; justify-content: center; gap: 10px; font-size: 11px; margin: 0 0 56px; white-space: nowrap; }}
    .quick-nav a {{ color: var(--ink-2); text-decoration: none; border-bottom: 1px solid var(--line-2); padding-bottom: 1px; }}
    section {{ margin-bottom: 56px; }}
    .section-header {{ display: flex; justify-content: space-between; align-items: baseline;
                       border-bottom: 1px solid var(--line); padding-bottom: 8px; margin-bottom: 16px; }}
    h2 {{ font-size: 14px; font-weight: 400; letter-spacing: 0.15em; color: var(--muted); margin: 0; }}
    .tag-link {{ font-size: 13px; color: var(--muted); text-decoration: none; }}
    .controls {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline;
                 gap: 12px 16px; margin-bottom: 24px; font-size: 13px; color: var(--muted); }}
    .filter-group {{ display: flex; flex-wrap: wrap; gap: 14px; }}
    .filter-btn {{ appearance: none; font-family: inherit; font-size: 13px; color: var(--muted); background: none;
                   border: 0; border-bottom: 1px solid transparent; padding: 0 0 1px; cursor: pointer; }}
    .filter-btn.is-active {{ color: var(--ink); border-bottom-color: var(--ink); }}
    .sort-select {{ font-family: inherit; font-size: 13px; color: var(--muted); background: none; border: 0;
                    border-bottom: 1px solid var(--line-2); border-radius: 0; padding: 0 4px 1px 0; cursor: pointer; }}
    .log-list {{ list-style: none; padding: 0; margin: 0; }}
    .log-item {{ display: flex; flex-wrap: wrap; gap: 6px 14px; margin-bottom: 28px; padding-bottom: 20px; border-bottom: 1px solid var(--line-2); font-size: 15px; align-items: center; }}
    .log-item.is-hidden {{ display: none; }}
    .date, .category-label {{ color: var(--muted); font-size: 13px; white-space: nowrap; }}
    .log-item .thumb {{ flex-basis: 100%; border-bottom: 0; }}
    .log-item .thumb img {{ width: 85%; height: auto; display: block; }}
    .log-title {{ flex-basis: 100%; font-size: 17px; border-bottom: 0 !important; }}
    .log-item a {{ text-decoration: none; border-bottom: 1px solid var(--line-2); padding-bottom: 1px; }}
    .empty-msg {{ color: var(--muted); font-size: 14px; }}
    .recent-movie-list {{ list-style: none; padding: 0; margin: 0; font-size: 15px; }}
    .recent-movie-list li {{ display: flex; gap: 16px; margin-bottom: 10px; }}
    .recent-movie-list .date {{ flex: 0 0 76px; padding-top: 2px; }}
    .about-text {{ font-size: 15px; margin: 0 0 16px; }}
    .category-list {{ list-style: none; padding: 0 0 0 1em; margin: 0; font-size: 15px;
                      border-left: 1px solid var(--line-2); }}
    .category-list li {{ margin-bottom: 10px; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <h1>{SITE_NAME}</h1>
      <p class="subtitle">水辺、街の隙間。</p>
    </header>
    <figure class="hero-image"><a href="heroes.html" aria-label="これまでのトップ画像を見る"><img src="{html.escape(current_hero['file'], quote=True)}" alt="{html.escape(current_hero['note'] or 'トップ画像', quote=True)}"></a></figure>
    <nav class="quick-nav" aria-label="ページ内案内">
      <a href="#logs">記憶</a><a href="#recent-movies">映画</a><a href="#archive">月ごとの記録</a><a href="#places">今まで行った場所</a><a href="#about">このサイトについて</a>
    </nav>
    <main>
      <section id="logs">
        <div class="section-header"><h2>記憶</h2><a href="tags.html" class="tag-link">タグ索引 →</a></div>
        <div class="controls">
          <div class="filter-group" role="group" aria-label="区分で絞り込み">
            <button type="button" class="filter-btn is-active" data-category="all">すべて</button>
            <button type="button" class="filter-btn" data-category="zoshiki">雑識</button>
            <button type="button" class="filter-btn" data-category="danpen">断片</button>
            <button type="button" class="filter-btn" data-category="shisaku">試作</button>
          </div>
          <select id="sort-order" class="sort-select" aria-label="並び替え">
            <option value="desc">新しい順</option><option value="asc">古い順</option>
          </select>
        </div>
        <ul id="log-list" class="log-list">
{chr(10).join(items)}
        </ul>
        <p id="empty-msg" class="empty-msg" hidden>該当する記録はまだありません。</p>
      </section>
{recent_movies_section}      <section id="archive">
        <div class="section-header"><h2>月ごとの記録</h2></div>
        <ul class="category-list">
{archive_items}
        </ul>
      </section>
      <section id="places">
        <div class="section-header"><h2>今まで行った場所</h2></div>
        <link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css">
        <div id="places-map" style="width:100%;height:360px;"></div>
        <script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
        <script>
          const places = [
            ["来島海峡大橋", 34.1219, 132.9847],
            ["東京ドイツ村", 35.4178, 140.0228],
            ["ラウンドワンスタジアム武蔵村山店", 35.7469, 139.3889],
            ["ENEOS 16号線袖ヶ浦インターSS付近", 35.4171, 139.9578]
          ];
          const map = L.map('places-map');
          L.tileLayer('https://tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png', {{
            attribution: '&copy; OpenStreetMap contributors'
          }}).addTo(map);
          const bounds = [];
          places.forEach(([name, lat, lng]) => {{
            L.marker([lat, lng]).addTo(map).bindPopup(name);
            bounds.push([lat, lng]);
          }});
          map.fitBounds(bounds, {{ padding: [30, 30] }});
        </script>
      </section>
      <section id="about">
        <div class="section-header"><h2>このサイトについて</h2></div>
        <p class="about-text">観察と実験の個人アーカイブ。</p>
        <ul class="category-list">
          <li><strong><ruby>雑識<rt>ぞうしき</rt></ruby></strong>：出かけた場所の観察や、調べたこと・考えたことをまとめた読み物。</li>
          <li><strong>断片</strong>：写真を中心とした、風景の切り取りや短いメモ。</li>
          <li><strong>試作</strong>：手を動かして試したことや、小さな実験の経過。</li>
          <li><strong>映画</strong>：見た映画の記録と、あらすじや見どころ。</li>
        </ul>
        <p class="about-text" style="font-size:13px; margin-top:24px;">マテ葉椎：マテリアル（素材）の葉を、一枚ずつ綴じていく木のこと。もともとは千葉のあたりに多い常緑樹の名前から。</p>
        <p class="about-text" style="font-size:13px; margin-top:24px;">掲載している文章・写真・音声の無断転載はご遠慮ください。<br>（リンクや引用は、出典を明記のうえご自由にどうぞ。）</p>
      </section>
      <p class="counter"><span class="digits" id="counter-digits"></span></p>
      <script>
        fetch('https://countmypage.com/pphlogger.php?id=matebashii&showme=y&st=img')
          .then(r => r.text())
          .then(t => {{
            const m = t.match(/Visits: (\d+)/);
            const n = (m ? m[1] : '0').padStart(6, '0');
            document.getElementById('counter-digits').innerHTML =
              n.split('').map(d => '<span>' + d + '</span>').join('');
          }})
          .catch(() => {{
            const img = new Image();
            img.alt = 'アクセス数';
            img.src = 'https://countmypage.com/pphlogger.php?id=matebashii&showme=y&st=img';
            document.getElementById('counter-digits').replaceWith(img);
          }});
      </script>
    </main>
    <p class="site-icon"><a href="#" aria-label="一番上へ戻る"><img src="icon-512.png" alt=""></a></p>
    <p class="x-link"><a href="https://x.com/matebashii_toji" target="_blank" rel="noopener" aria-label="X（旧Twitter）"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg></a></p>
    <footer>&copy; {YEAR} トージ</footer>
  </div>
  <script>
    (() => {{
      const buttons = Array.from(document.querySelectorAll('.filter-btn'));
      const sortSelect = document.getElementById('sort-order');
      const list = document.getElementById('log-list');
      const emptyMsg = document.getElementById('empty-msg');
      let currentCategory = 'all';
      function updateList() {{
        const items = Array.from(list.querySelectorAll('.log-item'));
        const direction = sortSelect.value === 'asc' ? 1 : -1;
        items.sort((a, b) => ((a.dataset.date || '').localeCompare(b.dataset.date || '') || ((+a.dataset.order || 0) - (+b.dataset.order || 0))) * direction);
        let visible = 0;
        items.forEach((item) => {{
          list.appendChild(item);
          const match = currentCategory === 'all' || item.dataset.category === currentCategory;
          item.classList.toggle('is-hidden', !match);
          if (match) visible += 1;
        }});
        emptyMsg.hidden = visible > 0;
      }}
      buttons.forEach((btn) => btn.addEventListener('click', () => {{
        currentCategory = btn.dataset.category;
        buttons.forEach((b) => b.classList.toggle('is-active', b === btn));
        updateList();
      }}));
      sortSelect.addEventListener('change', updateList);
      updateList();
    }})();
  </script>
</body>
</html>
"""


def tags_page(articles):
    by_tag = {}
    for a in articles:
        for t in a["tags"]:
            by_tag.setdefault(t, []).append(a)
    nav = "\n      ".join(
        f'<a href="#{tag_slug(t)}">#{html.escape(t)}</a>' for t in sorted(by_tag)
    )
    sections = []
    for t in sorted(by_tag):
        lis = []
        for a in by_tag[t]:
            cat_html = CATEGORIES.get(a["category"], ("zoshiki", a["category"]))[1]
            lis.append(f"""          <li><span class="date">{fmt_date(a['date'])}</span>
            <span>[{cat_html}] <a href="{a['stem']}.html">{html.escape(a['title'])}</a></span></li>""")
        sections.append(f"""      <section id="{tag_slug(t)}">
        <h2>#{html.escape(t)}</h2>
        <ul class="tag-posts">
{chr(10).join(lis)}
        </ul>
      </section>""")
    return head(f"タグ索引 — {SITE_NAME}", f"{SITE_NAME}のタグ索引。", "tags.html") + f"""  <style>{CSS_COMMON}
    header {{ margin-bottom: 48px; text-align: center; }}
    .site-title {{ font-size: 16px; letter-spacing: 0.2em; margin: 0 0 8px; font-weight: 400; }}
    .site-title a {{ text-decoration: none; }}
    .page-label {{ font-size: 13px; color: var(--muted); letter-spacing: 0.15em; margin: 0; }}
    .tag-index {{ display: flex; flex-wrap: wrap; gap: 12px 18px; justify-content: center;
                  margin-bottom: 56px; font-size: 14px; }}
    .tag-index a {{ color: var(--ink-2); text-decoration: none; border-bottom: 1px solid var(--line-2); }}
    section {{ margin-bottom: 48px; scroll-margin-top: 32px; }}
    h2 {{ font-size: 15px; font-weight: 400; letter-spacing: 0.1em;
          border-bottom: 1px solid var(--line); padding-bottom: 6px; margin: 0 0 16px; }}
    .tag-posts {{ list-style: none; padding: 0; margin: 0; font-size: 14px; }}
    .tag-posts li {{ display: flex; gap: 16px; margin-bottom: 10px; }}
    .date {{ color: var(--muted); white-space: nowrap; font-size: 13px; }}
    .tag-posts a {{ text-decoration: none; border-bottom: 1px solid var(--line-2); }}
    .back-link {{ margin-top: 56px; text-align: center; font-size: 14px; }}
    .back-link a {{ color: var(--ink-2); text-decoration: none; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <p class="site-title"><a href="./">{SITE_NAME}</a></p>
      <p class="page-label">タグ索引</p>
    </header>
    <nav class="tag-index" aria-label="タグ一覧">
      {nav}
    </nav>
    <main>
{chr(10).join(sections)}
      <p class="back-link"><a href="./">← 記憶へ戻る</a></p>
    </main>
    <p class="site-icon"><a href="#" aria-label="一番上へ戻る"><img src="icon-512.png" alt=""></a></p>
    <p class="x-link"><a href="https://x.com/matebashii_toji" target="_blank" rel="noopener" aria-label="X（旧Twitter）"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg></a></p>
    <footer>&copy; {YEAR} トージ</footer>
  </div>
</body>
</html>
"""


def parse_movies(path):
    """movies.md を読む。形式: ## 年 の見出しの下に
    - 見た日(YYYY-MM-DD、省略可) | タイトル | 一言感想(省略可)
      説明文（次の行に2文字下げ、省略可）"""
    by_year = {}
    if not path.exists():
        return by_year
    year = None
    last_entry = None
    for raw in path.read_text(encoding="utf-8").splitlines():
        # 映画の行の次の行に2文字下げて書かれた説明文
        if last_entry is not None and re.match(r"^\s{2,}\S", raw):
            desc = raw.strip()
            last_entry["desc"] = (last_entry["desc"] + desc) if last_entry["desc"] else desc
            continue
        line = raw.strip()
        m = re.match(r"^##\s*(\d{4})", line)
        if m:
            year = m.group(1)
            last_entry = None
            continue
        m = re.match(r"^[-*]\s+(.*)", line)
        if not m:
            continue
        parts = [p.strip() for p in m.group(1).split("|")]
        date_str = ""
        if parts and re.fullmatch(r"\d{4}-\d{2}-\d{2}", parts[0]):
            date_str = parts.pop(0)
        if not parts or not parts[0]:
            continue
        title = parts[0]
        note = " | ".join(parts[1:])
        y = date_str[:4] if date_str else year
        if not y:
            continue
        last_entry = {"date": date_str, "title": title, "note": note, "desc": ""}
        by_year.setdefault(y, []).append(last_entry)
    for entries in by_year.values():
        entries.sort(key=lambda e: e["date"], reverse=True)
    return by_year


def movies_page(by_year):
    sections = []
    for y in sorted(by_year, reverse=True):
        entries = by_year[y]
        lis = []
        for e in entries:
            date_html = fmt_date(e["date"]) if e["date"] else "—"
            note_html = (f'\n            <span class="movie-note">{html.escape(e["note"])}</span>'
                         if e["note"] else "")
            desc_html = (f'\n            <p class="movie-desc">{html.escape(e.get("desc", ""))}</p>'
                         if e.get("desc") else "")
            lis.append(f"""          <li><span class="date">{date_html}</span>
            <span class="movie-title">{html.escape(e['title'])}</span>{desc_html}{note_html}</li>""")
        sections.append(f"""      <section id="movies-{y}">
        <h2>{y}年（{len(entries)}本）</h2>
        <ul class="movie-list">
{chr(10).join(lis)}
        </ul>
      </section>""")
    body = "\n".join(sections) if sections else \
        '      <p class="empty-msg">まだ記録はありません。</p>'
    return head(f"映画の記録 — {SITE_NAME}",
                f"{SITE_NAME}の映画の記録。見た映画と、その作品についての記録。",
                "movies.html") + f"""  <style>{CSS_COMMON}
    html, body {{ background-color: var(--bg-movies); }}
    header {{ margin-bottom: 48px; text-align: center; }}
    .site-title {{ font-size: 16px; letter-spacing: 0.2em; margin: 0 0 8px; font-weight: 400; }}
    .site-title a {{ text-decoration: none; }}
    .page-label {{ font-size: 13px; color: var(--muted); letter-spacing: 0.15em; margin: 0; }}
    .intro {{ font-size: 15px; margin: 0 0 48px; }}
    section {{ margin-bottom: 48px; scroll-margin-top: 32px; }}
    h2 {{ font-size: 15px; font-weight: 400; letter-spacing: 0.1em;
          border-bottom: 1px solid var(--line); padding-bottom: 6px; margin: 0 0 16px; }}
    .movie-list {{ list-style: none; padding: 0; margin: 0; font-size: 15px; }}
    .movie-list li {{ display: flex; flex-wrap: wrap; gap: 2px 16px; margin-bottom: 18px; }}
    .movie-list .date {{ color: var(--muted); white-space: nowrap; font-size: 13px;
                          flex: 0 0 76px; padding-top: 3px; }}
    .movie-title {{ flex: 1 1 200px; }}
    .movie-desc {{ flex: 1 1 100%; margin: 2px 0 0 92px; font-size: 14px; line-height: 1.9; color: var(--ink); }}
    .movie-note {{ flex: 1 1 100%; margin-left: 92px; font-size: 13px; color: var(--ink-2); }}
    @media (max-width: 420px) {{
      .movie-desc, .movie-note {{ margin-left: 0; }}
    }}
    .empty-msg {{ color: var(--muted); font-size: 14px; }}
    .back-link {{ margin-top: 56px; text-align: center; font-size: 14px; }}
    .back-link a {{ color: var(--ink-2); text-decoration: none; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <p class="site-title"><a href="./">{SITE_NAME}</a></p>
      <p class="page-label">映画の記録</p>
    </header>
    <main>
      <p class="intro">見た映画と、その作品についての記録。</p>
{body}
      <p class="back-link"><a href="./">← 記憶へ戻る</a></p>
    </main>
    <p class="site-icon"><a href="#" aria-label="一番上へ戻る"><picture><source media="(prefers-color-scheme: dark)" srcset="icon-512.png"><img src="icon-greige.png" alt=""></picture></a></p>
    <p class="x-link"><a href="https://x.com/matebashii_toji" target="_blank" rel="noopener" aria-label="X（旧Twitter）"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg></a></p>
    <footer>&copy; {YEAR} トージ</footer>
  </div>
</body>
</html>
"""


def parse_heroes(path):
    """heroes.md を読む。形式:
    - 置いた日(YYYY-MM-DD) | 画像ファイル名 | 一言(省略可)
    新しい順に並べ、一番新しいものが現在のトップ画像になる。"""
    heroes = []
    if not path.exists():
        return heroes
    for raw in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^[-*]\s+(.*)", raw.strip())
        if not m:
            continue
        parts = [p.strip() for p in m.group(1).split("|")]
        date_str = ""
        if parts and re.fullmatch(r"\d{4}-\d{2}-\d{2}", parts[0]):
            date_str = parts.pop(0)
        if not parts or not parts[0]:
            continue
        heroes.append({"date": date_str, "file": parts[0],
                       "note": " | ".join(parts[1:])})
    heroes.sort(key=lambda e: e["date"], reverse=True)
    return heroes


def heroes_page(heroes):
    figures = []
    for idx, e in enumerate(heroes):
        caption_parts = []
        if e["date"]:
            start = e["date"][:7].replace("-", ".")
            if idx == 0:
                caption_parts.append(f"{start} — 現在")
            else:
                end = heroes[idx - 1]["date"][:7].replace("-", ".")
                caption_parts.append(f"{start} — {end}")
        if e["note"]:
            caption_parts.append(e["note"])
        caption = "　".join(caption_parts)
        caption_html = (f'\n          <figcaption>{html.escape(caption)}</figcaption>'
                        if caption else "")
        figures.append(f"""        <figure class="hero-archive-item">
          <img src="{html.escape(e['file'], quote=True)}" alt="{html.escape(e['note'] or 'トップ画像', quote=True)}">{caption_html}
        </figure>""")
    body = "\n".join(figures) if figures else \
        '      <p class="empty-msg">まだ記録はありません。</p>'
    return head(f"これまでのトップ画像 — {SITE_NAME}",
                f"{SITE_NAME}のトップページに置いてきた画像の記録。",
                "heroes.html") + f"""  <style>{CSS_COMMON}
    header {{ margin-bottom: 48px; text-align: center; }}
    .site-title {{ font-size: 16px; letter-spacing: 0.2em; margin: 0 0 8px; font-weight: 400; }}
    .site-title a {{ text-decoration: none; }}
    .page-label {{ font-size: 13px; color: var(--muted); letter-spacing: 0.15em; margin: 0; }}
    .hero-archive-item {{ margin: 0 0 48px; }}
    .hero-archive-item img {{ display: block; width: 100%; height: auto; }}
    .hero-archive-item figcaption {{ font-size: 13px; color: var(--muted); margin-top: 8px; }}
    .empty-msg {{ color: var(--muted); font-size: 14px; }}
    .back-link {{ margin-top: 56px; text-align: center; font-size: 14px; }}
    .back-link a {{ color: var(--ink-2); text-decoration: none; }}
  </style>
</head>
<body>
  <div class="container">
    <header>
      <p class="site-title"><a href="./">{SITE_NAME}</a></p>
      <p class="page-label">これまでのトップ画像</p>
    </header>
    <main>
{body}
      <p class="back-link"><a href="./">← 記憶へ戻る</a></p>
    </main>
    <p class="site-icon"><a href="#" aria-label="一番上へ戻る"><img src="icon-512.png" alt=""></a></p>
    <p class="x-link"><a href="https://x.com/matebashii_toji" target="_blank" rel="noopener" aria-label="X（旧Twitter）"><svg viewBox="0 0 24 24" width="20" height="20" fill="currentColor" aria-hidden="true"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg></a></p>
    <footer>&copy; {YEAR} トージ</footer>
  </div>
</body>
</html>
"""


def feed_xml(articles):
    items = []
    for a in articles:
        d = datetime.fromisoformat(a["date"]).replace(tzinfo=timezone.utc)
        desc = a["description"] or plain_excerpt(a["body"])
        items.append(f"""    <item>
      <title>{html.escape(a['title'])}</title>
      <link>{SITE_URL}{a['stem']}.html</link>
      <guid>{SITE_URL}{a['stem']}.html</guid>
      <pubDate>{format_datetime(d)}</pubDate>
      <description>{html.escape(desc)}</description>
    </item>""")
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>{SITE_NAME}</title>
    <link>{SITE_URL}</link>
    <description>{html.escape(SITE_DESC)}</description>
    <language>ja</language>
{chr(10).join(items)}
  </channel>
</rss>
"""


def main():
    articles = [parse_article(p) for p in sorted(ARTICLES_DIR.glob("*.md"))]
    articles.sort(key=lambda a: (a["date"], a["order"]), reverse=True)
    for idx, a in enumerate(articles):
        next_a = articles[idx - 1] if idx > 0 else None      # 新しい記事
        prev_a = articles[idx + 1] if idx + 1 < len(articles) else None  # 古い記事
        (ROOT / f"{a['stem']}.html").write_text(article_page(a, prev_a, next_a), encoding="utf-8")
    movies = parse_movies(MOVIES_FILE)
    heroes = parse_heroes(HEROES_FILE)
    (ROOT / "index.html").write_text(index_page(articles, movies, heroes), encoding="utf-8")
    (ROOT / "tags.html").write_text(tags_page(articles), encoding="utf-8")
    (ROOT / "movies.html").write_text(movies_page(movies), encoding="utf-8")
    (ROOT / "heroes.html").write_text(heroes_page(heroes), encoding="utf-8")
    (ROOT / "feed.xml").write_text(feed_xml(articles), encoding="utf-8")
    movie_count = sum(len(v) for v in movies.values())
    print(f"生成完了: 記事{len(articles)}件 / 映画{movie_count}本 / "
          f"トップ画像{len(heroes)}枚 / "
          "index.html / tags.html / movies.html / heroes.html / feed.xml")


if __name__ == "__main__":
    main()
