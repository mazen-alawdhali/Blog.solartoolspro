#!/usr/bin/env python3
"""
Static SEO Page & Sitemap Generator for Blog.SolarToolsPro
Reads index.html (for exact CSS/design) and articles.json, then generates:
  - articles/<id>.html (standalone, indexable HTML pages matching 100% of index.html design)
  - sitemap.xml (clean sitemap with homepage, static pages, and all article URLs)
"""

import html
import json
import os
import re
from datetime import datetime, timezone

BASE_URL = "https://blog.solartoolspro.com"
INDEX_HTML = "index.html"
ARTICLES_JSON = "articles.json"
ARTICLES_DIR = "articles"
SITEMAP_FILE = "sitemap.xml"

ARABIC_MONTHS = [
    "يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
    "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"
]


def strip_html(text: str) -> str:
    return re.sub(r"<[^>]+>", " ", text or "").strip()


def estimate_read_time(body_html: str) -> int:
    words = len(strip_html(body_html).split())
    return max(1, round(words / 200))


def format_article_date(art_id) -> str:
    try:
        num = int(str(art_id).strip())
        if num > 1_000_000_000_000:
            dt = datetime.fromtimestamp(num / 1000.0, tz=timezone.utc)
            return f"{dt.day} {ARABIC_MONTHS[dt.month - 1]} {dt.year}"
    except Exception:
        pass
    return ""


def extract_index_style(index_path: str) -> str:
    raw = open(index_path, encoding="utf-8", errors="replace").read()
    m = re.search(r"<style>(.*?)</style>", raw, re.DOTALL | re.IGNORECASE)
    css = m.group(1) if m else ""
    css = css.replace("url('images/", "url('/images/")
    css = css.replace('url("images/', 'url("/images/')
    css += """
        .article-body { display: block !important; }
        .blog-nav {
            display: flex;
            justify-content: center;
            align-items: center;
            gap: 10px;
            flex-wrap: wrap;
            margin: 0 auto 18px;
        }
        .blog-nav a {
            display: inline-flex;
            align-items: center;
            gap: 6px;
            background-color: #1e293b;
            border: 1px solid #334155;
            color: #e2e8f0;
            padding: 8px 16px;
            border-radius: 10px;
            text-decoration: none;
            font-size: 13.5px;
            font-weight: 600;
            transition: all 0.2s ease;
        }
        .blog-nav svg, .btn-browse-all svg {
            width: 16px;
            height: 16px;
            fill: currentColor;
            flex-shrink: 0;
        }
        .blog-nav a.nav-home {
            border-color: #38bdf8;
            color: #38bdf8;
            background-color: rgba(56, 189, 248, 0.1);
        }
    """
    return css


def extract_og_image(article: dict) -> str:
    body = article.get("body", "") or ""
    m = re.search(r'<img[^>]+src=["\']([^"\']+)["\']', body, re.IGNORECASE)
    if m and m.group(1):
        src = m.group(1).strip()
        if src.startswith("http"):
            return src
        if src.startswith("/"):
            return f"{BASE_URL}{src}"
        return f"{BASE_URL}/{src}"
    return f"{BASE_URL}/images/header_balanced_sky_600w.webp"


def fix_body_assets(body_html: str, title: str) -> str:
    if not body_html:
        return ""
    # Make relative images root-relative so they load from /articles/<id>.html
    fixed = re.sub(r'src=["\']images/', 'src="/images/', body_html, flags=re.IGNORECASE)
    # Add alt attribute if missing on img tags
    safe_alt = html.escape(title, quote=True)
    fixed = re.sub(r'<img(?![^>]*\balt=)([^>]*)>', rf'<img alt="{safe_alt}"\1>', fixed, flags=re.IGNORECASE)
    return fixed


def build_article_html(article: dict, base_css: str) -> str:
    art_id = str(article["id"]).strip()
    raw_title = article.get("title", "مقال تقني")
    raw_desc = article.get("description", "")
    title = html.escape(raw_title)
    desc = html.escape(raw_desc)
    body = fix_body_assets(article.get("body", ""), raw_title)
    read_time = estimate_read_time(body)
    article_date = format_article_date(art_id)
    date_html = f"<span>📅 {article_date}</span>" if article_date else ""

    raw_cat = article.get("category") or "عام"
    cats = [c.strip() for c in str(raw_cat).split("|") if c.strip()]
    tags_html = "".join(f'<span class="article-category-tag">{html.escape(c)}</span>' for c in cats)

    canonical_url = f"{BASE_URL}/{ARTICLES_DIR}/{art_id}.html"
    og_image = extract_og_image(article)

    schema_data = {
        "@context": "https://schema.org",
        "@type": "BlogPosting",
        "headline": raw_title,
        "description": raw_desc,
        "image": og_image,
        "mainEntityOfPage": {
            "@type": "WebPage",
            "@id": canonical_url,
        },
        "publisher": {
            "@type": "Organization",
            "name": "SolarToolsPro",
            "url": BASE_URL,
        },
    }
    schema_json = json.dumps(schema_data, ensure_ascii=False, indent=2)

    return f"""<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no">
    <meta name="theme-color" content="#0f172a">
    <meta name="apple-mobile-web-app-capable" content="yes">
    <meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
    <meta name="apple-mobile-web-app-title" content="مدونة الطاقة">

    <link rel="icon" type="image/png" href="/favicon-96x96.png?v=3" sizes="96x96" />
    <link rel="icon" type="image/svg+xml" href="/favicon.svg?v=3" />
    <link rel="shortcut icon" href="/favicon.ico?v=3" />
    <link rel="apple-touch-icon" sizes="180x180" href="/apple-touch-icon.png?v=3" />
    <link rel="manifest" href="/site.webmanifest" />

    <title>{title} | مدونة أدوات الطاقة الشمسية والتقنية</title>
    <meta name="description" content="{desc}">
    <link rel="canonical" href="{canonical_url}">
    <meta property="og:type" content="article">
    <meta property="og:url" content="{canonical_url}">
    <meta property="og:title" content="{title}">
    <meta property="og:description" content="{desc}">
    <meta property="og:image" content="{html.escape(og_image, quote=True)}">
    <script type="application/ld+json">
{schema_json}
    </script>
    <style>
{base_css}
    </style>
    <meta name="google-adsense-account" content="ca-pub-9780551626385647">
    <script async src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-9780551626385647" crossorigin="anonymous"></script>
</head>
<body>
    <header>
        <div class="hero-banner">
            <h1>مدونة أدوات الطاقة الشمسية والتقنية - SolarToolsPro</h1>
            <p class="subtitle">أحدث المقالات التقنية، أنظمة الطاقة، الهواتف الذكية، والحواسيب</p>
        </div>
    </header>

    <nav class="blog-nav" aria-label="التنقل الرئيسي">
        <a href="/" class="nav-home">
            <svg viewBox="0 0 24 24"><path d="M10 20v-6h4v6h5v-8h3L12 3 2 12h3v8z"/></svg>
            الرئيسية
        </a>
        <a href="/about.html">
            <svg viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z"/></svg>
            نبذة عنا
        </a>
        <a href="/contact.html">
            <svg viewBox="0 0 24 24"><path d="M20 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V6c0-1.1-.9-2-2-2zm0 4l-8 5-8-5V6l8 5 8-5v2z"/></svg>
            اتصل بنا
        </a>
    </nav>

    <main>
        <article class="article-card" id="card-{art_id}">
            <div class="article-meta">
                <span class="views-badge" id="views-{art_id}">👣 --</span>
                {date_html}
                <div style="display: flex; gap: 4px; flex-wrap: wrap; justify-content: flex-end;">
                    {tags_html}
                </div>
            </div>
            <h2 style="font-size:21px;">{title}</h2>
            <p>{desc}</p>

            <div class="article-body" id="body-{art_id}">
                {body}

                <div style="margin-top: 22px; padding-top: 15px; border-top: 1px dashed #334155; text-align: center; line-height: 1.6;">
                    <div style="color: #facc15; font-size: 14px; font-weight: bold; margin-bottom: 6px;">
                        💛 فضلاً .. شارك المنشور ليستفيد غيرك.
                    </div>
                    <div style="color: #94a3b8; font-size: 13px;">
                        للمزيد من المقالات التقنية حول عالم الطاقة والتقنية تابعنا دائماً على مدونة أدوات الطاقة والتقنية.
                    </div>
                </div>

                <div class="share-section">
                    <a href="https://www.facebook.com/profile.php?id=61595054055544" target="_blank" class="main-action-btn btn-fb-follow" title="تابعنا على فيسبوك">
                        <svg viewBox="0 0 24 24"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>
                        تابعنا
                    </a>

                    <div style="flex: 1; position: relative;">
                        <button class="main-action-btn btn-share-menu-toggle" onclick="toggleShareBubble()" style="width: 100%;">
                            مشاركة
                            <svg viewBox="0 0 24 24"><path d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.81 1.66 0 3-1.34 3-3s-1.34-3-3-3-3 1.34-3 3c0 .24.04.47.09.7L8.04 9.81C7.5 9.31 6.79 9 6 9c-1.66 0-3 1.34-3 3s1.34 3 3 3c.79 0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65 0 1.61 1.31 2.92 2.92 2.92s2.92-1.31 2.92-2.92c0-1.61-1.31-2.92-2.92-2.92z"/></svg>
                        </button>

                        <div class="modern-share-bubble" id="shareBubble-{art_id}">
                            <button class="circle-icon-btn circle-wa" onclick="shareToWhatsApp()" title="واتساب">
                                <svg viewBox="0 0 24 24"><path d="M12.012 2c-5.506 0-9.989 4.478-9.99 9.984 0 1.764.459 3.487 1.332 5.006l-1.417 5.176 5.297-1.388c1.464.798 3.112 1.218 4.773 1.219h.005c5.507 0 9.99-4.478 9.99-9.985 0-2.667-1.038-5.174-2.925-7.062a9.92 9.92 0 0 0-7.059-2.952zm5.72 13.911c-.237.667-1.378 1.275-1.928 1.331-.502.053-1.156.076-3.342-.828-2.793-1.154-4.595-4.004-4.735-4.189-.138-.186-1.134-1.509-1.134-2.879 0-1.37.718-2.044.973-2.321.255-.278.556-.347.741-.347.185 0 .37.002.532.01.173.008.405-.066.635.486.237.568.81 1.972.88 2.112.07.139.116.301.023.486-.093.185-.139.301-.278.463-.139.162-.292.361-.417.486-.139.139-.283.295-.122.572.162.277.718 1.184 1.542 1.918 1.058.942 1.95 1.233 2.228 1.372.278.139.44.116.602-.07.162-.185.695-.81.88-1.088.185-.278.37-.231.625-.139.255.093 1.62.764 1.898.903.278.139.463.208.532.324.07.116.07.671-.167 1.338z"/></svg>
                            </button>
                            <button class="circle-icon-btn circle-tg" onclick="shareToTelegram()" title="تلجرام">
                                <svg viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69a.2.2 0 0 0-.05-.18c-.06-.05-.14-.03-.21-.02-.09.02-1.49.95-4.22 2.79-.4.27-.76.41-1.08.4-.36-.01-1.04-.2-1.55-.37-.63-.2-1.12-.31-1.08-.66.02-.18.27-.36.74-.55 2.92-1.27 4.86-2.11 5.83-2.51 2.78-1.16 3.35-1.36 3.73-1.36.08 0 .27.02.39.12.1.08.13.19.14.27-.01.06.01.24 0 .38z"/></svg>
                            </button>
                            <button class="circle-icon-btn circle-fb" onclick="shareToFacebook()" title="مشاركة على فيسبوك">
                                <svg viewBox="0 0 24 24"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>
                            </button>
                            <button class="circle-icon-btn circle-tw" onclick="shareToTwitter()" title="تويتر / X">
                                <svg viewBox="0 0 24 24"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                            </button>
                        </div>
                    </div>

                    <button class="main-action-btn btn-copy-main" id="copyBtn-{art_id}" onclick="copyArticleLink()">
                        <svg viewBox="0 0 24 24"><path d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"/></svg>
                        نسخ
                        <span class="copy-tooltip" id="tooltip-{art_id}">تم النسخ ✓</span>
                    </button>
                </div>

                <a href="/" class="toggle-btn btn-browse-all" style="display:flex; justify-content:center; align-items:center; gap:8px; text-decoration:none; margin-top:16px;"><svg viewBox="0 0 24 24"><path d="M4 11h5V5H4v6zm0 7h5v-6H4v6zm6 0h5v-6h-5v6zm6 0h5v-6h-5v6zm-6-7h5V5h-5v6zm6-6v6h5V5h-5z"/></svg> تصفح جميع المقالات</a>
            </div>
        </article>
    </main>

    <footer>
        <div class="footer-nav">
            <a href="/privacy.html">سياسة الخصوصية</a> |
            <a href="/about.html">نبذة عنا</a> |
            <a href="/contact.html">اتصل بنا</a>
        </div>
        <p>جميع الحقوق محفوظة &copy; 2026 لمدونة أدوات الطاقة والتقنية</p>
        <div class="footer-links">
            <a href="https://calc.solartoolspro.com" target="_blank" rel="noopener">الحاسبة الذكية</a> |
            <a href="https://panels.solartoolspro.com" target="_blank" rel="noopener">حاسبة الألواح</a> |
            <a href="https://battery.solartoolspro.com" target="_blank" rel="noopener">حاسبة البطارية</a>
        </div>
    </footer>

    <script>
        const ARTICLE_ID = "{art_id}";
        const ARTICLE_URL = "{canonical_url}";
        const ARTICLE_TITLE = {json.dumps(raw_title, ensure_ascii=False)};
        const ARTICLE_DESC = {json.dumps(raw_desc, ensure_ascii=False)};
        const COUNTER_API_URL = "https://blog.solartoolspro.com/api/counter";

        const isOwner = localStorage.getItem("ignore_my_views") === "1";
        const artKey = `blog_art_${{ARTICLE_ID}}`;
        const seen = sessionStorage.getItem(artKey);
        const mode = (!isOwner && !seen) ? "hit" : "get";
        fetch(`${{COUNTER_API_URL}}?key=${{encodeURIComponent(artKey)}}&mode=${{mode}}`)
            .then(r => r.json())
            .then(data => {{
                const el = document.getElementById(`views-${{ARTICLE_ID}}`);
                if (el && data && typeof data.count === "number") {{
                    el.textContent = "👣 " + data.count.toLocaleString("en-US");
                    if (mode === "hit") sessionStorage.setItem(artKey, "1");
                }}
            }}).catch(() => {{}});

        if (!isOwner && !sessionStorage.getItem("blog_total_hit")) {{
            fetch(`${{COUNTER_API_URL}}?key=blog_total&mode=hit`)
                .then(r => {{ if (r.ok) sessionStorage.setItem("blog_total_hit", "1"); }})
                .catch(() => {{}});
        }}

        function toggleShareBubble() {{
            const b = document.getElementById(`shareBubble-${{ARTICLE_ID}}`);
            if (b) b.classList.toggle("show");
        }}
        document.addEventListener("click", (e) => {{
            if (!e.target.closest(".btn-share-menu-toggle") && !e.target.closest(".modern-share-bubble")) {{
                const b = document.getElementById(`shareBubble-${{ARTICLE_ID}}`);
                if (b) b.classList.remove("show");
            }}
        }});
        function shareToWhatsApp() {{
            const text = `📌 ${{ARTICLE_TITLE}}\\n\\n${{ARTICLE_DESC}}\\n\\nاقرأ المقال كاملاً:\\n${{ARTICLE_URL}}`;
            window.open(`https://api.whatsapp.com/send?text=${{encodeURIComponent(text)}}`, "_blank");
        }}
        function shareToTelegram() {{
            const text = `📌 ${{ARTICLE_TITLE}}\\n\\n${{ARTICLE_DESC}}`;
            window.open(`https://t.me/share/url?url=${{encodeURIComponent(ARTICLE_URL)}}&text=${{encodeURIComponent(text)}}`, "_blank");
        }}
        function shareToFacebook() {{
            const isMobile = /Android|iPhone|iPad|iPod/i.test(navigator.userAgent);
            const fullPostText = `📌 ${{ARTICLE_TITLE}}\n\n${{ARTICLE_DESC}}\n\nاقرأ المقال كاملاً:\n${{ARTICLE_URL}}`;
            if (navigator.clipboard) {{
                navigator.clipboard.writeText(fullPostText).catch(() => {{}});
            }}
            if (isMobile && navigator.share) {{
                navigator.share({{
                    title: ARTICLE_TITLE,
                    text: `📌 ${{ARTICLE_TITLE}}\n\n${{ARTICLE_DESC}}`,
                    url: ARTICLE_URL
                }}).catch((err) => {{
                    if (err && err.name !== "AbortError") {{
                        window.open(`https://www.facebook.com/sharer/sharer.php?u=${{encodeURIComponent(ARTICLE_URL)}}`, "_blank");
                    }}
                }});
            }} else {{
                window.open(`https://www.facebook.com/sharer/sharer.php?u=${{encodeURIComponent(ARTICLE_URL)}}`, "_blank");
            }}
        }}
        function shareToTwitter() {{
            const text = `📌 ${{ARTICLE_TITLE}}\\n\\n${{ARTICLE_DESC}}`;
            window.open(`https://twitter.com/intent/tweet?text=${{encodeURIComponent(text)}}&url=${{encodeURIComponent(ARTICLE_URL)}}`, "_blank");
        }}
        function copyArticleLink() {{
            navigator.clipboard.writeText(ARTICLE_URL).then(() => {{
                const tt = document.getElementById(`tooltip-${{ARTICLE_ID}}`);
                if (tt) {{
                    tt.classList.add("show");
                    setTimeout(() => tt.classList.remove("show"), 2000);
                }}
            }}).catch(() => {{}});
        }}
    </script>
</body>
</html>
"""



def format_home_date(art) -> str:
    if art.get("date"):
        return str(art["date"])
    try:
        num = int(str(art.get("id", "")).strip())
        if num > 1_000_000_000_000:
            dt = datetime.fromtimestamp(num / 1000.0, tz=timezone.utc)
            return f"{dt.day} {ARABIC_MONTHS[dt.month - 1]} {dt.year}"
    except Exception:
        pass
    return ""


def render_home_cards(articles: list, limit: int = 5) -> str:
    cards_html = []
    for art in articles[:limit]:
        art_id = str(art["id"]).strip()
        raw_title = art.get("title", "مقال تقني")
        raw_desc = art.get("description", "")
        title = html.escape(raw_title)
        desc = html.escape(raw_desc)
        body = fix_body_assets(art.get("body", ""), raw_title)
        read_time = estimate_read_time(body)
        article_date = format_home_date(art)
        date_span = f"<span>📅 {html.escape(article_date)}</span>" if article_date else ""

        raw_cat = art.get("category") or "عام"
        cats = [c.strip() for c in str(raw_cat).split("|") if c.strip()]
        tags_list = []
        for c in cats:
            if c in ("☀️ الطاقة الشمسية", "الطاقة الشمسية"):
                c = "☀️ الطاقة الشمسية والبديلة"
            elif "أدوات" in c or "⚙️" in c:
                c = "💡 أدوات ذكية"
            tags_list.append(f'<span class="article-category-tag">{html.escape(c)}</span>')
        tags_html = " ".join(tags_list)

        cards_html.append(f"""
                    <div class="article-card" id="card-{art_id}">
                        <div class="article-meta">
                            <span class="views-badge" id="views-{art_id}">👁️ --</span>
                            {date_span}
                            <div style="display: flex; gap: 4px; flex-wrap: wrap; justify-content: flex-end;">
                                {tags_html}
                            </div>
                        </div>
                        <h2><a href="articles/{art_id}.html" style="color: inherit; text-decoration: none;">{title}</a></h2>
                        <p>{desc}</p>
                        <div class="article-body" id="body-{art_id}">
                            {body}
                            <div style="margin-top: 22px; padding-top: 15px; border-top: 1px dashed #334155; text-align: center; line-height: 1.6;">
                                <div style="color: #facc15; font-size: 14px; font-weight: bold; margin-bottom: 6px;">
                                    💛 فضلاً .. شارك المنشور ليستفيد غيرك.
                                </div>
                                <div style="color: #94a3b8; font-size: 13px;">
                                    للمزيد من المقالات التقنية حول عالم الطاقة والتقنية تابعنا دائماً على مدونة أدوات الطاقة والتقنية.
                                </div>
                            </div>
                            <div class="share-section">
                                <a href="https://www.facebook.com/profile.php?id=61595054055544" target="_blank" class="main-action-btn btn-fb-follow" title="تابعنا على فيسبوك">
                                    <svg viewBox="0 0 24 24"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>
                                    تابعنا
                                </a>
                                <div style="flex: 1; position: relative;">
                                    <button class="main-action-btn btn-share-menu-toggle" onclick="toggleShareBubble({art_id})" style="width: 100%;">
                                        مشاركة
                                        <svg viewBox="0 0 24 24"><path d="M18 16.08c-.76 0-1.44.3-1.96.77L8.91 12.7c.05-.23.09-.46.09-.7s-.04-.47-.09-.7l7.05-4.11c.54.5 1.25.81 2.04.81 1.66 0 3-1.34 3-3s-1.34-3-3-3-3 1.34-3 3c0 .24.04.47.09.7L8.04 9.81C7.5 9.31 6.79 9 6 9c-1.66 0-3 1.34-3 3s1.34 3 3 3c.79 0 1.5-.31 2.04-.81l7.12 4.16c-.05.21-.08.43-.08.65 0 1.61 1.31 2.92 2.92 2.92s2.92-1.31 2.92-2.92c0-1.61-1.31-2.92-2.92-2.92z"/></svg>
                                    </button>
                                    <div class="modern-share-bubble" id="shareBubble-{art_id}">
                                        <button class="circle-icon-btn circle-wa" onclick="shareToWhatsApp({art_id})" title="واتساب">
                                            <svg viewBox="0 0 24 24"><path d="M12.012 2c-5.506 0-9.989 4.478-9.99 9.984 0 1.764.459 3.487 1.332 5.006l-1.417 5.176 5.297-1.388c1.464.798 3.112 1.218 4.773 1.219h.005c5.507 0 9.99-4.478 9.99-9.985 0-2.667-1.038-5.174-2.925-7.062a9.92 9.92 0 0 0-7.059-2.952zm5.72 13.911c-.237.667-1.378 1.275-1.928 1.331-.502.053-1.156.076-3.342-.828-2.793-1.154-4.595-4.004-4.735-4.189-.138-.186-1.134-1.509-1.134-2.879 0-1.37.718-2.044.973-2.321.255-.278.556-.347.741-.347.185 0 .37.002.532.01.173.008.405-.066.635.486.237.568.81 1.972.88 2.112.07.139.116.301.023.486-.093.185-.139.301-.278.463-.139.162-.292.361-.417.486-.139.139-.283.295-.122.572.162.277.718 1.184 1.542 1.918 1.058.942 1.95 1.233 2.228 1.372.278.139.44.116.602-.07.162-.185.695-.81.88-1.088.185-.278.37-.231.625-.139.255.093 1.62.764 1.898.903.278.139.463.208.532.324.07.116.07.671-.167 1.338z"/></svg>
                                        </button>
                                        <button class="circle-icon-btn circle-tg" onclick="shareToTelegram({art_id})" title="تلجرام">
                                            <svg viewBox="0 0 24 24"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69a.2.2 0 0 0-.05-.18c-.06-.05-.14-.03-.21-.02-.09.02-1.49.95-4.22 2.79-.4.27-.76.41-1.08.4-.36-.01-1.04-.2-1.55-.37-.63-.2-1.12-.31-1.08-.66.02-.18.27-.36.74-.55 2.92-1.27 4.86-2.11 5.83-2.51 2.78-1.16 3.35-1.36 3.73-1.36.08 0 .27.02.39.12.1.08.13.19.14.27-.01.06.01.24 0 .38z"/></svg>
                                        </button>
                                        <button class="circle-icon-btn circle-fb" onclick="shareToFacebook({art_id})" title="مشاركة على فيسبوك">
                                            <svg viewBox="0 0 24 24"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>
                                        </button>
                                        <button class="circle-icon-btn circle-tw" onclick="shareToTwitter({art_id})" title="تويتر / X">
                                            <svg viewBox="0 0 24 24"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
                                        </button>
                                    </div>
                                </div>
                                <button class="main-action-btn btn-copy-main" id="copyBtn-{art_id}" onclick="copyArticleLink({art_id}, this)">
                                    <svg viewBox="0 0 24 24"><path d="M16 1H4c-1.1 0-2 .9-2 2v14h2V3h12V1zm3 4H8c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h11c1.1 0 2-.9 2-2V7c0-1.1-.9-2-2-2zm0 16H8V7h11v14z"/></svg>
                                    نسخ
                                    <span class="copy-tooltip" id="tooltip-{art_id}">تم النسخ ✓</span>
                                </button>
                            </div>
                        </div>
                        <button class="toggle-btn" id="btn-{art_id}" onclick="toggleArticle({art_id})">قراءة المقال كاملاً 📖</button>
                    </div>""")
    return "\n".join(cards_html)


def update_index_static_cards(index_path: str, articles: list) -> None:
    raw = open(index_path, encoding="utf-8").read()
    pattern = r"(<!-- ARTICLES_STATIC_START -->)(.*?)(<!-- ARTICLES_STATIC_END -->)"
    if not re.search(pattern, raw, re.DOTALL):
        return
    cards = render_home_cards(articles, limit=5)
    updated = re.sub(
        pattern,
        lambda m: f"{m.group(1)}\n{cards}\n        {m.group(3)}",
        raw,
        count=1,
        flags=re.DOTALL,
    )
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(updated)


def build_sitemap(urls: list[str]) -> str:
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    static_pages = [
        (f"{BASE_URL}/", "daily", "1.0"),
        (f"{BASE_URL}/about.html", "monthly", "0.6"),
        (f"{BASE_URL}/contact.html", "monthly", "0.5"),
        (f"{BASE_URL}/privacy.html", "monthly", "0.3"),
    ]
    entries = []
    for loc, freq, prio in static_pages:
        entries.append(
            f"""  <url>
    <loc>{loc}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>{freq}</changefreq>
    <priority>{prio}</priority>
  </url>"""
        )
    for u in urls:
        entries.append(
            f"""  <url>
    <loc>{u}</loc>
    <lastmod>{today}</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>"""
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )


def main(articles_path: str = ARTICLES_JSON, index_path: str = INDEX_HTML, out_root: str = ".") -> None:
    with open(articles_path, encoding="utf-8") as f:
        articles = json.load(f)

    base_css = extract_index_style(index_path)
    articles_out = os.path.join(out_root, ARTICLES_DIR)
    os.makedirs(articles_out, exist_ok=True)

    article_urls = []
    for art in articles:
        art_id = str(art["id"]).strip()
        filename = f"{art_id}.html"
        out_path = os.path.join(articles_out, filename)
        with open(out_path, "w", encoding="utf-8") as out_f:
            out_f.write(build_article_html(art, base_css))
        article_urls.append(f"{BASE_URL}/{ARTICLES_DIR}/{filename}")

    sitemap_path = os.path.join(out_root, SITEMAP_FILE)
    with open(sitemap_path, "w", encoding="utf-8") as sm_f:
        sm_f.write(build_sitemap(article_urls))

    update_index_static_cards(index_path, articles)
    print(f"Generated {len(article_urls)} article pages + {sitemap_path} + updated {index_path}")


if __name__ == "__main__":
    import sys
    a_path = sys.argv[1] if len(sys.argv) > 1 else ARTICLES_JSON
    i_path = sys.argv[2] if len(sys.argv) > 2 else INDEX_HTML
    o_root = sys.argv[3] if len(sys.argv) > 3 else "."
    main(a_path, i_path, o_root)