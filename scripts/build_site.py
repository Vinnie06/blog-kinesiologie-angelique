#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Générateur statique autonome pour le blog d'Angélique Massin (Kinésiologue & Magnétiseuse).
Transforme content/articles/*.md (draft: false uniquement) en un site statique SEO complet :
  - dist/index.html (page d'accueil avec filtres par catégorie + recherche)
  - dist/articles/<slug>/index.html (pages articles SEO + JSON-LD + CTA Résalib)
  - dist/widget.html (mini-widget embarquable dans Webador : 3 derniers articles)
  - dist/rss.xml (flux RSS 2.0 prêt pour future diffusion Facebook / Instagram)
  - dist/sitemap.xml, dist/robots.txt, dist/articles.json
  - dist/admin/ (Sveltia CMS en français pour permettre à Angélique de tout modifier)
"""

from __future__ import annotations

import html
import json
import os
import re
import shutil
import unicodedata
from datetime import datetime
from email.utils import format_datetime
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parent.parent
CONTENT_DIR = ROOT / "content" / "articles"
ASSETS_DIR = ROOT / "assets"
ADMIN_DIR = ROOT / "admin"
DIST_DIR = ROOT / "dist"

SITE_URL = os.getenv("BLOG_BASE_URL", "https://blog.kinesiologue-levaudreuil-louviers.fr").rstrip("/")
MAIN_SITE_URL = "https://www.kinesiologue-levaudreuil-louviers.fr"
RESALIB_URL = "https://www.resalib.fr/p/121925"
FACEBOOK_URL = "https://www.facebook.com/Angelique%20Massin%20kinesiologue"
INSTAGRAM_URL = "https://www.instagram.com/angelique.massin.kinesiologue"

MONTHS_FR = [
    "", "janvier", "février", "mars", "avril", "mai", "juin",
    "juillet", "août", "septembre", "octobre", "novembre", "décembre",
]

WELLNESS_DISCLAIMER = (
    "<strong>Information bien-être :</strong> La kinésiologie et le magnétisme sont des pratiques "
    "d'accompagnement au bien-être. Ils ne remplacent en aucun cas un avis, un diagnostic ou un traitement médical."
)


def slugify(text: str) -> str:
    norm = unicodedata.normalize("NFD", str(text or "")).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-z0-9]+", "-", norm.lower()).strip("-")
    return s[:72] or "article"


def format_date_fr(date_str: str) -> str:
    try:
        dt = datetime.strptime(str(date_str)[:10], "%Y-%m-%d")
        return f"{dt.day} {MONTHS_FR[dt.month]} {dt.year}"
    except Exception:
        return str(date_str)


def parse_markdown_article(md_path: Path) -> dict | None:
    raw = md_path.read_text(encoding="utf-8")
    if not raw.startswith("---"):
        return None
    parts = raw.split("---", 2)
    if len(parts) < 3:
        return None
    meta = yaml.safe_load(parts[1]) or {}
    body_md = parts[2].strip()

    is_draft = meta.get("draft", False)
    if isinstance(is_draft, str):
        is_draft = is_draft.strip().lower() in ("true", "1", "yes", "oui")
    if is_draft:
        return None

    title = str(meta.get("title") or md_path.stem).strip()
    date_val = str(meta.get("date") or datetime.now().strftime("%Y-%m-%d"))[:10]
    category = str(meta.get("category") or "Kinésiologie").strip()
    summary = str(meta.get("summary") or "").strip()
    author = str(meta.get("author") or "Angélique Massin").strip()
    keywords = str(meta.get("keywords") or "kinésiologie, Le Vaudreuil, Louviers, Évreux, bien-être").strip()
    reading_time = int(meta.get("reading_time") or max(2, round(len(body_md.split()) / 190)))

    # Slug propre sans préfixe date si possible
    stem_clean = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", md_path.stem)
    slug = slugify(stem_clean or title)

    image = str(meta.get("image") or "").strip()
    if image and not image.startswith(("http://", "https://", "/")):
        image = "/" + image

    body_html = markdown.markdown(
        body_md,
        extensions=["extra", "sane_lists", "nl2br"],
    )

    if not summary:
        plain = re.sub(r"<[^>]+>", " ", body_html)
        plain = re.sub(r"\s+", " ", plain).strip()
        summary = (plain[:175].rsplit(" ", 1)[0] + "…") if len(plain) > 180 else plain

    return {
        "slug": slug,
        "title": title,
        "date": date_val,
        "date_fr": format_date_fr(date_val),
        "category": category,
        "summary": summary,
        "author": author,
        "keywords": keywords,
        "reading_time": reading_time,
        "image": image,
        "body_html": body_html,
        "url": f"{SITE_URL}/articles/{slug}/",
        "rel_url": f"articles/{slug}/",
    }


def render_header(prefix: str = "", active_blog: bool = True) -> str:
    return f"""
  <header class="site-header">
    <div class="container header-inner">
      <a class="brand" href="{prefix}index.html" aria-label="Accueil du blog Angélique Massin">
        <img src="{prefix}assets/images/logo.png" alt="Logo Angélique Massin Kinésiologue" />
        <div class="brand-text">
          <span class="brand-name">Angélique Massin</span>
          <span class="brand-sub">Kinésiologie &amp; Magnétisme · Le Vaudreuil</span>
        </div>
      </a>
      <nav class="nav-links" aria-label="Navigation principale">
        <a href="{MAIN_SITE_URL}/">Site principal</a>
        <a href="{MAIN_SITE_URL}/decouvrir-la-kinesiologie">Kinésiologie</a>
        <a href="{MAIN_SITE_URL}/magnetisme">Magnétisme</a>
        <a href="{MAIN_SITE_URL}/tarifs-des-seances">Tarifs</a>
        <a href="{prefix}index.html" class="{'active' if active_blog else ''}">Blog</a>
        <a class="btn-resalib" href="{RESALIB_URL}" target="_blank" rel="noopener">Prendre RDV</a>
      </nav>
    </div>
  </header>
"""


def render_footer(prefix: str = "") -> str:
    year = datetime.now().year
    return f"""
  <footer class="site-footer">
    <div class="container">
      <div class="footer-grid">
        <div>
          <h4>Cabinet · Massin Angélique</h4>
          <p>Rez-de-chaussée<br />3 bis rue Edmond Mailoux<br />27100 Le Vaudreuil</p>
          <p>Agglo Seine-Eure : Le Vaudreuil, Louviers, Évreux, Acquigny, Pinterville</p>
        </div>
        <div>
          <h4>Horaires (sur rendez-vous)</h4>
          <p>Lundi : 13h00 – 19h00</p>
          <p>Mardi au vendredi : 10h30 – 12h00 &amp; 13h30 – 19h00</p>
          <p>Samedi : 10h30 – 12h00 &amp; 13h30 – 17h30</p>
        </div>
        <div>
          <h4>Contact &amp; Réseaux</h4>
          <ul>
            <li>📞 <a href="tel:+33659798056">06 59 79 80 56</a></li>
            <li>✉️ <a href="mailto:angemiel.kinesiologue@gmail.com">angemiel.kinesiologue@gmail.com</a></li>
            <li>📅 <a href="{RESALIB_URL}" target="_blank" rel="noopener">Réserver une séance sur Résalib</a></li>
            <li>🌿 <a href="{INSTAGRAM_URL}" target="_blank" rel="noopener">Instagram</a> · <a href="{FACEBOOK_URL}" target="_blank" rel="noopener">Facebook</a></li>
          </ul>
        </div>
      </div>
      <div class="footer-bottom">
        <span>&copy; {year} Angélique Massin — Kinésiologue &amp; Magnétiseuse</span>
        <span>
          <a href="{prefix}rss.xml">Flux RSS</a> ·
          <a href="{MAIN_SITE_URL}/">Retour au site principal</a> ·
          <a href="{prefix}admin/">Espace rédaction</a>
        </span>
      </div>
    </div>
  </footer>
"""


def render_card(art: dict, prefix: str = "") -> str:
    img_src = art["image"]
    if img_src.startswith("/"):
        img_src = prefix + img_src.lstrip("/")
    cover_html = (
        f'<img src="{html.escape(img_src)}" alt="{html.escape(art["title"])}" loading="lazy" />'
        if img_src
        else f'<div style="width:100%;height:100%;display:flex;align-items:center;justify-content:center;color:#1c604c;font-weight:700;font-size:1.1rem;padding:20px;text-align:center;">🌿 {html.escape(art["category"])}</div>'
    )
    return f"""
      <article class="article-card" data-category="{html.escape(art['category'])}" data-search="{html.escape((art['title'] + ' ' + art['summary'] + ' ' + art['category']).lower())}">
        <a class="card-cover" href="{prefix}{art['rel_url']}">
          {cover_html}
          <span class="card-cat">{html.escape(art['category'])}</span>
        </a>
        <div class="card-body">
          <div class="card-meta">{html.escape(art['date_fr'])} · {art['reading_time']} min de lecture</div>
          <h2 class="card-title"><a href="{prefix}{art['rel_url']}">{html.escape(art['title'])}</a></h2>
          <p class="card-summary">{html.escape(art['summary'])}</p>
          <a class="card-more" href="{prefix}{art['rel_url']}">Lire l'article →</a>
        </div>
      </article>
"""


def build_index(articles: list[dict]) -> str:
    categories = []
    for a in articles:
        if a["category"] not in categories:
            categories.append(a["category"])

    pills_html = '<button class="cat-pill active" data-cat="all">Tous les articles</button>\n'
    for cat in categories:
        pills_html += f'        <button class="cat-pill" data-cat="{html.escape(cat)}">{html.escape(cat)}</button>\n'

    cards_html = "\n".join(render_card(a, prefix="") for a in articles)
    if not cards_html:
        cards_html = (
            '<div style="grid-column:1/-1;background:#fff;padding:34px;border-radius:16px;text-align:center;border:1px solid #dfeae5;">'
            '<h3>Les premiers articles arrivent très bientôt 🌿</h3>'
            '<p>Retrouvez bientôt ici les conseils d\'Angélique Massin en kinésiologie et magnétisme au Vaudreuil.</p>'
            '</div>'
        )

    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Blog Bien-être, Kinésiologie &amp; Magnétisme — Angélique Massin (Le Vaudreuil · Louviers)</title>
  <meta name="description" content="Articles et conseils bien-être d'Angélique Massin, kinésiologue et magnétiseuse au Vaudreuil (Louviers, Évreux) : gestion du stress, sommeil, bébés, enfants, adultes et animaux." />
  <link rel="canonical" href="{SITE_URL}/" />
  <link rel="alternate" type="application/rss+xml" title="Blog Angélique Massin Kinésiologue" href="{SITE_URL}/rss.xml" />
  <link rel="icon" type="image/png" href="assets/images/logo.png" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;500;600;700&family=Roboto:wght@500;700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="assets/css/style.css" />
</head>
<body>
{render_header(prefix="", active_blog=True)}
  <section class="hero">
    <div class="container">
      <div class="hero-badge">🌿 Le Journal Bien-être · Massin Angélique</div>
      <h1>Conseils en kinésiologie, équilibre émotionnel &amp; magnétisme</h1>
      <p>
        Retrouvez les articles d'<strong>Angélique Massin</strong> pour mieux comprendre la kinésiologie
        (bébés, enfants, adolescents, adultes), apaiser le stress du quotidien et découvrir le magnétisme
        au Vaudreuil, près de Louviers et Évreux.
      </p>
      <div class="hero-actions">
        <a class="btn-resalib" href="{RESALIB_URL}" target="_blank" rel="noopener">Réserver votre séance sur Résalib</a>
        <a class="btn-secondary" href="{MAIN_SITE_URL}/decouvrir-la-kinesiologie">Découvrir la kinésiologie</a>
      </div>
    </div>
  </section>

  <main class="container">
    <div class="filters-bar">
      <div class="cat-pills" id="catPills">
        {pills_html}
      </div>
      <div class="search-box">
        <input type="search" id="searchInput" placeholder="Rechercher un thème (stress, sommeil…)" aria-label="Rechercher un article" />
      </div>
    </div>

    <section class="articles-grid" id="articlesGrid">
      {cards_html}
    </section>
  </main>

{render_footer(prefix="")}

  <script>
    (function () {{
      const pills = document.querySelectorAll('.cat-pill');
      const cards = document.querySelectorAll('.article-card');
      const searchInput = document.getElementById('searchInput');
      let currentCat = 'all';

      function applyFilters() {{
        const q = (searchInput.value || '').trim().toLowerCase();
        cards.forEach((card) => {{
          const c = card.getAttribute('data-category');
          const txt = card.getAttribute('data-search') || '';
          const matchCat = (currentCat === 'all' || c === currentCat);
          const matchQ = (!q || txt.includes(q));
          card.style.display = (matchCat && matchQ) ? '' : 'none';
        }});
      }}

      pills.forEach((pill) => {{
        pill.addEventListener('click', () => {{
          pills.forEach((p) => p.classList.remove('active'));
          pill.classList.add('active');
          currentCat = pill.getAttribute('data-cat');
          applyFilters();
        }});
      }});
      searchInput.addEventListener('input', applyFilters);
    }})();
  </script>
</body>
</html>
"""


def build_article_page(art: dict, all_articles: list[dict]) -> str:
    prefix = "../../"
    img_abs = art["image"]
    if img_abs and img_abs.startswith("/"):
        og_img = SITE_URL + img_abs
        img_rel = prefix + img_abs.lstrip("/")
    else:
        og_img = img_abs or (SITE_URL + "/assets/images/logo.png")
        img_rel = img_abs

    cover_block = (
        f'<figure class="article-cover"><img src="{html.escape(img_rel)}" alt="{html.escape(art["title"])}" /></figure>'
        if img_rel
        else ""
    )

    related = [a for a in all_articles if a["slug"] != art["slug"]][:2]
    related_html = ""
    if related:
        cards = "\n".join(render_card(r, prefix=prefix) for r in related)
        related_html = f"""
    <section style="margin-top:46px;">
      <h2 style="font-size:1.35rem;margin-bottom:18px;">Poursuivre votre lecture</h2>
      <div class="articles-grid" style="margin-bottom:0;">
        {cards}
      </div>
    </section>
"""

    json_ld = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": art["title"],
        "description": art["summary"],
        "datePublished": art["date"],
        "image": og_img,
        "author": {
            "@type": "Person",
            "name": art["author"],
            "url": MAIN_SITE_URL,
        },
        "publisher": {
            "@type": "Organization",
            "name": "Angélique Massin — Kinésiologue & Magnétiseuse",
            "logo": {"@type": "ImageObject", "url": f"{SITE_URL}/assets/images/logo.png"},
        },
        "mainEntityOfPage": art["url"],
    }

    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{html.escape(art['title'])} — Angélique Massin Kinésiologue</title>
  <meta name="description" content="{html.escape(art['summary'])}" />
  <meta name="keywords" content="{html.escape(art['keywords'])}" />
  <link rel="canonical" href="{html.escape(art['url'])}" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{html.escape(art['title'])}" />
  <meta property="og:description" content="{html.escape(art['summary'])}" />
  <meta property="og:url" content="{html.escape(art['url'])}" />
  <meta property="og:image" content="{html.escape(og_img)}" />
  <meta property="og:locale" content="fr_FR" />
  <link rel="icon" type="image/png" href="{prefix}assets/images/logo.png" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;500;600;700&family=Roboto:wght@500;700&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="{prefix}assets/css/style.css" />
  <script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>
</head>
<body>
{render_header(prefix=prefix, active_blog=True)}
  <main class="article-wrap">
    <nav class="breadcrumb" aria-label="Fil d'Ariane">
      <a href="{prefix}index.html">← Retour au blog</a> · <span>{html.escape(art['category'])}</span>
    </nav>

    <header class="article-header">
      <span class="pill-cat">{html.escape(art['category'])}</span>
      <h1>{html.escape(art['title'])}</h1>
      <div class="article-meta">
        <span>Par <strong>{html.escape(art['author'])}</strong></span>
        <span>Publié le {html.escape(art['date_fr'])}</span>
        <span>{art['reading_time']} min de lecture</span>
      </div>
    </header>

    {cover_block}

    <article class="article-content">
      {art['body_html']}
      <div class="wellness-disclaimer">{WELLNESS_DISCLAIMER}</div>
    </article>

    <section class="cta-box">
      <div>
        <h3>Envie d'être accompagné(e) en douceur ?</h3>
        <p>Massin Angélique vous accueille sur rendez-vous au Vaudreuil (près de Louviers et Évreux) pour une séance de kinésiologie ou de magnétisme.</p>
      </div>
      <a class="btn-light" href="{RESALIB_URL}" target="_blank" rel="noopener">Réserver sur Résalib →</a>
    </section>

    {related_html}
  </main>

{render_footer(prefix=prefix)}
</body>
</html>
"""


def build_webador_widget(articles: list[dict]) -> str:
    """Mini-widget 100 % autonome prêt à coller en iframe dans Webador (3 derniers articles)."""
    latest = articles[:3]
    cards = ""
    for a in latest:
        img_src = a["image"]
        if img_src.startswith("/"):
            img_src = img_src.lstrip("/")
        img_block = (
            f'<img src="{html.escape(img_src)}" alt="{html.escape(a["title"])}" loading="lazy" />'
            if img_src
            else '<div class="ph">🌿</div>'
        )
        cards += f"""
      <a class="w-card" href="{html.escape(a['url'])}" target="_top">
        <div class="w-img">{img_block}<span class="w-cat">{html.escape(a['category'])}</span></div>
        <div class="w-body">
          <div class="w-date">{html.escape(a['date_fr'])}</div>
          <h3>{html.escape(a['title'])}</h3>
          <p>{html.escape(a['summary'][:120])}{'…' if len(a['summary']) > 120 else ''}</p>
          <span class="w-more">Lire l'article →</span>
        </div>
      </a>
"""
    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Derniers articles — Angélique Massin Kinésiologue</title>
  <link href="https://fonts.googleapis.com/css2?family=Open+Sans:wght@400;600&family=Roboto:wght@700&display=swap" rel="stylesheet" />
  <style>
    * {{ box-sizing: border-box; }}
    body {{ margin: 0; padding: 8px; font-family: "Open Sans", sans-serif; background: transparent; color: #3d4341; }}
    .w-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 18px; }}
    .w-card {{ display: flex; flex-direction: column; text-decoration: none; color: inherit; background: #fff; border: 1px solid #dfeae5; border-radius: 14px; overflow: hidden; box-shadow: 0 6px 20px rgba(28,96,76,.07); transition: transform .2s ease; }}
    .w-card:hover {{ transform: translateY(-3px); }}
    .w-img {{ position: relative; aspect-ratio: 16/10; background: #e9f6f1; overflow: hidden; }}
    .w-img img {{ width: 100%; height: 100%; object-fit: cover; display: block; }}
    .w-img .ph {{ width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; font-size: 2rem; }}
    .w-cat {{ position: absolute; top: 10px; left: 10px; background: rgba(255,255,255,.94); color: #1c604c; font-size: .72rem; font-weight: 700; padding: 4px 10px; border-radius: 999px; }}
    .w-body {{ padding: 16px; display: flex; flex-direction: column; flex: 1; }}
    .w-date {{ font-size: .76rem; color: #6e7774; margin-bottom: 6px; }}
    .w-body h3 {{ margin: 0 0 8px; font-family: "Roboto", sans-serif; font-size: 1.02rem; color: #1c604c; line-height: 1.3; }}
    .w-body p {{ margin: 0 0 12px; font-size: .86rem; color: #636363; flex: 1; line-height: 1.5; }}
    .w-more {{ font-size: .84rem; font-weight: 700; color: #1c604c; }}
    .w-all {{ text-align: center; margin-top: 18px; }}
    .w-all a {{ display: inline-block; background: #1c604c; color: #fff; text-decoration: none; padding: 10px 22px; border-radius: 999px; font-weight: 600; font-size: .9rem; }}
  </style>
</head>
<body>
  <div class="w-grid">{cards}</div>
  <div class="w-all"><a href="{SITE_URL}/" target="_top">Voir tous les articles du blog →</a></div>
</body>
</html>
"""


def build_rss(articles: list[dict]) -> str:
    items = []
    for a in articles[:20]:
        try:
            dt = datetime.strptime(a["date"], "%Y-%m-%d")
            pub_date = format_datetime(dt)
        except Exception:
            pub_date = format_datetime(datetime.now())
        items.append(
            f"""    <item>
      <title>{html.escape(a['title'])}</title>
      <link>{html.escape(a['url'])}</link>
      <guid>{html.escape(a['url'])}</guid>
      <pubDate>{pub_date}</pubDate>
      <category>{html.escape(a['category'])}</category>
      <description>{html.escape(a['summary'])}</description>
    </item>"""
        )
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0">
  <channel>
    <title>Blog Bien-être — Angélique Massin Kinésiologue</title>
    <link>{SITE_URL}/</link>
    <description>Articles de kinésiologie, gestion du stress et magnétisme au Vaudreuil (Louviers, Évreux).</description>
    <language>fr-FR</language>
{chr(10).join(items)}
  </channel>
</rss>
"""


def build_sitemap(articles: list[dict]) -> str:
    urls = [f"  <url><loc>{SITE_URL}/</loc><priority>1.0</priority></url>"]
    for a in articles:
        urls.append(f"  <url><loc>{html.escape(a['url'])}</loc><lastmod>{a['date']}</lastmod><priority>0.8</priority></url>")
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls)
        + "\n</urlset>\n"
    )


def main() -> None:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    # Copier assets & espace /admin
    shutil.copytree(ASSETS_DIR, DIST_DIR / "assets")
    shutil.copytree(ADMIN_DIR, DIST_DIR / "admin")

    # Charger uniquement les articles publiés (draft: false)
    articles: list[dict] = []
    if CONTENT_DIR.exists():
        for md_file in sorted(CONTENT_DIR.glob("*.md")):
            parsed = parse_markdown_article(md_file)
            if parsed:
                articles.append(parsed)

    articles.sort(key=lambda x: (x["date"], x["slug"]), reverse=True)

    # Page d'accueil
    (DIST_DIR / "index.html").write_text(build_index(articles), encoding="utf-8")

    # Pages individuelles
    for art in articles:
        art_dir = DIST_DIR / "articles" / art["slug"]
        art_dir.mkdir(parents=True, exist_ok=True)
        (art_dir / "index.html").write_text(build_article_page(art, articles), encoding="utf-8")

    # Widget Webador + RSS + Sitemap + JSON API (pour futurs réseaux sociaux)
    (DIST_DIR / "widget.html").write_text(build_webador_widget(articles), encoding="utf-8")
    (DIST_DIR / "rss.xml").write_text(build_rss(articles), encoding="utf-8")
    (DIST_DIR / "sitemap.xml").write_text(build_sitemap(articles), encoding="utf-8")
    (DIST_DIR / "robots.txt").write_text(
        f"User-agent: *\nAllow: /\nDisallow: /admin/\nSitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )
    export_json = [
        {k: v for k, v in a.items() if k != "body_html"}
        for a in articles
    ]
    (DIST_DIR / "articles.json").write_text(
        json.dumps(export_json, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Copier CNAME s'il existe à la racine (pour domaine personnalisé GitHub Pages)
    cname_file = ROOT / "CNAME"
    if cname_file.exists() and cname_file.read_text(encoding="utf-8").strip():
        shutil.copy2(cname_file, DIST_DIR / "CNAME")

    print(f"[BUILD OK] {len(articles)} article(s) publié(s) généré(s) dans {DIST_DIR}")


if __name__ == "__main__":
    main()
