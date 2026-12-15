"""Build crawlable gift-guide pages from products.json.

Run from the repo root:  python3 tools/build_guides.py
Writes guides/<slug>.html, guides/index.html and sitemap.xml.
Pinterest pins should link to these pages (not straight to Amazon):
they rank in Google, show real content to Pinterest's crawler, and
let one pin click lead to several possible purchases.
"""
import json, os, re, html, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://dealcartdaily.com"
MAX_ITEMS = 60
YEAR = datetime.date.today().year
TODAY = datetime.date.today().isoformat()

# category -> (slug, page title, h1, intro, cover)
GUIDES = {
    "Gift ideas": ("christmas-gift-ideas-for-her", f"Christmas Gift Ideas for Her {YEAR} (Amazon Finds)",
                   "Christmas gift ideas for her",
                   "Easy, well-loved gifts for moms, sisters, best friends and coworkers. Cozy picks, beauty sets and little luxuries, all a tap away on Amazon.", "gift-ideas"),
    "Skincare": ("drugstore-skincare-finds", f"Best Drugstore Skincare Finds on Amazon ({YEAR})",
                 "Drugstore skincare favorites",
                 "Cleansers, moisturizers, serums and sunscreens that people repurchase again and again, from brands you already know.", "skincare"),
    "Makeup": ("makeup-finds", f"Viral Makeup Finds on Amazon ({YEAR})",
               "Makeup finds worth trying",
               "Concealers, primers, mascaras and glow products that show up in everyone's makeup bag.", "makeup"),
    "Hair": ("hair-care-and-tools", f"Hair Tools & Hair Care Favorites on Amazon ({YEAR})",
             "Hair tools and hair care",
             "Dryers, brushes, styling tools and treatments for good hair days at home.", "hair"),
    "Nails": ("at-home-nail-finds", f"At-Home Nail Kits & Nail Care Finds ({YEAR})",
              "At-home nail finds",
              "Gel kits, press-ons and nail care for salon-style nails without the salon.", "nails"),
    "Self-care": ("self-care-gift-ideas", f"Self-Care Gift Ideas & Pamper Night Finds ({YEAR})",
                  "Self-care and pamper night finds",
                  "Bath soaks, sleep helpers and cozy extras for a slow night in, or a gift for someone who needs one.", "self-care"),
    "Wellness": ("wellness-and-fitness-finds", f"Wellness & At-Home Fitness Finds on Amazon ({YEAR})",
                 "Wellness and at-home fitness",
                 "Yoga mats, bands, trackers and everyday wellness gear for building better habits.", "wellness"),
    "Home": ("cozy-home-finds", f"Cozy Home Finds on Amazon ({YEAR})",
             "Cozy home finds",
             "Blankets, candles, lighting and little kitchen helpers that make home feel warmer.", "home"),
    "Fashion": ("cozy-winter-fashion-finds", f"Cozy Winter Fashion Finds on Amazon ({YEAR})",
                "Cozy winter fashion",
                "Puffers, fleece, leggings, slippers and everyday bags for cold-weather outfits.", "fashion"),
    "Deals": ("amazon-deals-today", "Amazon Deals Worth Checking Today",
              "Amazon deals worth checking",
              "Quick links to Amazon's sale pages and discounted picks. Prices change often, so check the current price on Amazon.", "deals"),
    "Gaming": ("gaming-gift-ideas", f"Gaming Gift Ideas {YEAR}: Controllers, Headsets & Setup Gear",
               "Gaming gift ideas",
               "Controllers, headsets, chairs and setup upgrades for console and PC players.", "controllers"),
    "Headphones & Audio": ("headphones-and-earbuds", f"Headphones & Earbuds Picks on Amazon ({YEAR})",
                           "Headphones and earbuds",
                           "Wireless earbuds, over-ear headphones and speakers for every budget.", "headsets"),
    "Tech": ("tech-gadget-gift-ideas", f"Tech Gadget Gift Ideas on Amazon ({YEAR})",
             "Tech gadget gift ideas",
             "Chargers, smart home helpers and handy gadgets that make great stocking stuffers and gifts.", "pc-gear"),
}

esc = lambda s: html.escape(str(s or ""), quote=True)
slugify = lambda s: re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")

CSS = """
:root{color-scheme:light dark;--bg:light-dark(#fff,#121212);--ink:light-dark(#141414,#f3f1ec);--soft:light-dark(#5d5d5d,#b2afa8);--line:light-dark(#e7e4dd,#2c2c2c);--card:light-dark(#fff,#1b1b1b);--sun:light-dark(#ffd84d,#3a3110);--sunink:light-dark(#141414,#ffe58a);--acc:#e8432e}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif}
h1,h2,h3{font-family:Archivo,Inter,sans-serif;margin:0;text-wrap:balance}
.wrap{max-width:1160px;margin:0 auto;padding-inline:max(5vw,16px)}
.top{background:var(--sun);color:var(--sunink);padding-block:28px 30px}
.top a.home{color:inherit;font:800 15px Archivo,sans-serif;text-decoration:none}
.top h1{font-size:clamp(30px,5.5vw,48px);line-height:1.08;margin:18px 0 10px}
.top p{margin:0;max-width:60ch;font-size:17px}.disc{font-size:13px;margin-top:14px!important;opacity:.85}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,240px),1fr));gap:18px;padding-block:26px 40px}
html{scroll-padding-top:16px}.card:target{outline:3px solid var(--acc)}
.card{background:var(--card);border:1.5px solid var(--line);border-radius:18px;overflow:hidden;display:flex;flex-direction:column}
.card img{display:block;width:100%;height:auto;aspect-ratio:3/2;object-fit:cover;object-position:top}
.card img.amz{object-fit:contain;background:#fff;padding:10px;box-sizing:border-box}
.body{padding:14px 16px 16px;display:flex;flex-direction:column;gap:8px;flex:1}
.card h2{font-size:18px;line-height:1.2}.card p{margin:0;font-size:15px;color:var(--soft);flex:1}
.badge{align-self:flex-start;background:var(--acc);color:#fff;font-size:12px;font-weight:700;padding:3px 10px;border-radius:999px}
.buy{display:flex;align-items:center;justify-content:center;height:46px;border-radius:12px;background:var(--acc);color:#fff;text-decoration:none;font-weight:700}
.more{border-top:1.5px solid var(--line);padding-block:26px}.more h2{font-size:20px;margin-bottom:12px}
.links{display:flex;flex-wrap:wrap;gap:8px}.links a{padding:9px 16px;border:1.5px solid var(--line);border-radius:999px;color:var(--ink);text-decoration:none;font-weight:600;font-size:15px}
footer{border-top:1.5px solid var(--line);padding-block:24px 40px;color:var(--soft);font-size:14px}
"""

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link href="https://fonts.googleapis.com/css2?family=Archivo:wght@700;800&family=Inter:wght@400;600&display=swap" rel="stylesheet">')


def head(title, desc, url, image):
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="article">
<meta property="og:site_name" content="Deal Cart Daily">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{esc(image)}">
<meta name="twitter:card" content="summary_large_image">
{FONTS}
<style>{CSS}</style>
</head>
<body>
"""


def nav_links(exclude=None):
    return "".join(f'<a href="{g[0]}.html">{esc(g[2][0].upper() + g[2][1:])}</a>'
                   for c, g in GUIDES.items() if c != exclude)


def footer():
    return f"""<section class="wrap more"><h2>More gift guides</h2><div class="links">{{links}}</div></section>
<footer><div class="wrap"><p><strong>Disclosure:</strong> As an Amazon Associate I earn from qualifying purchases. Links on this page are affiliate links, which means I may earn a small commission at no extra cost to you. Prices and availability are shown on Amazon and may change.</p>
<p>© {YEAR} <a href="../" style="color:inherit">Deal Cart Daily</a> · Updated {TODAY}</p></div></footer>
</body></html>
"""


# Homepage "Best sellers" row: every product with "direct": true (the user's own
# SiteStripe links), in this order first, then any others.
BEST_ORDER = ["Laneige Lip Sleeping Mask", "Stanley Quencher Tumbler", "Sol de Janeiro Brazilian Bum Bum Cream",
    "UGG Tasman Slipper", "CeraVe Moisturizing Cream", "Owala FreeSip Water Bottle", "COSRX Snail Mucin Essence",
    "Burt's Bees Gift Set", "Tree Hut Shea Sugar Scrub", "e.l.f. Power Grip Primer", "Revlon One-Step Volumizer",
    "Maybelline Sky High Mascara", "Summer Fridays Lip Butter Balm", "Kitsch Satin Pillowcase", "Bissell Little Green Cleaner",
    "Mielle Rosemary Mint Hair Oil", "medicube Zero Pore Pads", "Aquaphor Healing Ointment", "Wet Brush Original Detangler",
    "Yankee Candle Large Jar"]


def amz_img(p, fb, cls="amz", prefix=""):
    """<img> that loads the real Amazon product photo by ASIN, falling back to the local picture."""
    a = p.get("asin", "")
    if not re.fullmatch(r"[A-Z0-9]{10}", a or ""):
        return None
    sw = "this.src=this.dataset.fb;this.className='cv'"
    return (f'<img class="{cls}" src="https://m.media-amazon.com/images/P/{a}.jpg" alt="{esc(p["title"])}" loading="lazy" '
            f'referrerpolicy="no-referrer" data-fb="{esc(fb)}" width="600" height="400" '
            f'onload="if(this.naturalWidth&lt;20){{{sw}}}" onerror="this.onerror=null;{sw}">').replace("&lt;", "<")


def build_best(products, pins):
    best = [p for p in products if p.get("direct") and str(p.get("url", "")).startswith("https://")]
    rank = {t: i for i, t in enumerate(BEST_ORDER)}
    best.sort(key=lambda p: (rank.get(p["title"], 999), products.index(p)))
    rows = []
    for p in best:
        s = slugify(p["title"])
        img = next((f"pins/{s}{e}" for e in (".jpg", ".png") if s + e in pins), None)
        if not img:
            cover = next((g[4] for c, g in GUIDES.items() if c == p.get("category")), "gift-ideas")
            img = f"covers/{cover}.jpg"
        pic = amz_img(p, img, cls="amz") or f'<img src="{esc(img)}" alt="{esc(p["title"])}" loading="lazy" width="600" height="400">'
        rows.append(f'<article class="bcard"><div class="bimg">{pic}<span class="bb">Best seller</span></div>'
                    f'<div class="bt"><h3>{esc(p["title"])}</h3><a href="{esc(p["url"])}" target="_blank" rel="nofollow sponsored noopener">See it on Amazon →</a></div></article>')
    path = os.path.join(ROOT, "index.html")
    html_ = open(path).read()
    a, b = "<!--BESTSELLERS:START-->", "<!--BESTSELLERS:END-->"
    if a in html_ and b in html_:
        pre, rest = html_.split(a, 1)
        _, post = rest.split(b, 1)
        open(path, "w").write(pre + a + "\n" + "\n".join(rows) + "\n" + b + post)
    return len(rows)


def build_ig_page(products):
    """ig/index.html: the 'link in bio' page. Newest Instagram post first, each item tappable."""
    path = os.path.join(ROOT, "ig", "posted.json")
    if not os.path.exists(path):
        return 0
    posts = [x for x in json.load(open(path)) if x.get("media_id") or x.get("reel_only") or x.get("fb_post_id") or x.get("pending")]
    posts.sort(key=lambda x: x.get("date", ""), reverse=True)
    byt = {p["title"]: p for p in products}
    out = [head("Shop my Instagram posts | Deal Cart Daily",
                "Tap any item from a Deal Cart Daily Instagram post to see it on Amazon.",
                f"{SITE}/ig/", f"{SITE}/covers/gift-ideas.jpg")]
    out.append('''<style>.post{display:grid;grid-template-columns:80px 1fr;gap:16px;padding:18px 0;border-bottom:1.5px solid var(--line)}
.post>img{width:80px;aspect-ratio:4/5;object-fit:cover;border-radius:12px}.post h2{font-size:19px;margin:2px 0 10px}
.post .date{font-size:13px;color:var(--soft)}.items{display:flex;flex-direction:column;gap:8px}
.items a{display:flex;align-items:center;gap:10px;padding:10px 12px;border:1.5px solid var(--line);border-radius:12px;color:var(--ink);text-decoration:none;font-weight:600;font-size:15px}
.items a b{display:inline-grid;place-items:center;min-width:26px;height:26px;border-radius:50%;background:var(--acc);color:#fff;font-size:13px}
.items a img.th{width:44px;height:44px;object-fit:contain;background:#fff;border-radius:8px}.items a span{flex:1}.items a i{font-style:normal;color:var(--acc);font-weight:700}</style>''')
    out.append(f"""<header class="top"><div class="wrap"><a class="home" href="../">← Deal Cart Daily</a>
<h1>Shop my Instagram posts</h1><p>Find the post you saw, then tap the number of the item you want.</p>
<p class="disc">As an Amazon Associate I earn from qualifying purchases.</p></div></header><main class="wrap">""")
    for x in posts:
        rows = []
        for i, t in enumerate(x.get("products", []), 1):
            p = byt.get(t)
            if p and str(p.get("url", "")).startswith("https://"):
                thumb = ""
                if re.fullmatch(r"[A-Z0-9]{10}", p.get("asin", "") or ""):
                    thumb = f'<img class="th" src="https://m.media-amazon.com/images/P/{p["asin"]}.jpg" alt="" loading="lazy" referrerpolicy="no-referrer" onload="if(this.naturalWidth<20)this.remove()" onerror="this.remove()">'
                rows.append(f'<a href="{esc(p["url"])}" target="_blank" rel="nofollow sponsored noopener"><b>{i}</b>{thumb}<span>{esc(t)}</span><i>Shop →</i></a>')
        if not rows:
            continue
        out.append(f'''<section class="post" id="{esc(x["slug"])}"><img src="{esc(x["slug"])}/01.jpg" alt="" loading="lazy">
<div><span class="date">{esc(x.get("date",""))}</span><h2>{esc(x.get("title",""))}</h2><div class="items">{"".join(rows)}</div></div></section>''')
    out.append(f'''</main><section class="wrap more"><h2>Browse more</h2><div class="links"><a href="../">Full store</a>{"".join(f'<a href="../guides/{g[0]}.html">{esc(g[2][0].upper()+g[2][1:])}</a>' for g in list(GUIDES.values())[:6])}</div></section>
<footer><div class="wrap"><p><strong>Disclosure:</strong> As an Amazon Associate I earn from qualifying purchases. Prices and availability are shown on Amazon and may change.</p></div></footer></body></html>''')
    open(os.path.join(ROOT, "ig", "index.html"), "w").write("\n".join(out))
    return len(posts)


def main():
    products = json.load(open(os.path.join(ROOT, "products.json")))
    pins = set(os.listdir(os.path.join(ROOT, "pins")))
    os.makedirs(os.path.join(ROOT, "guides"), exist_ok=True)
    built = []
    for cat, (slug, title, h1, intro, cover) in GUIDES.items():
        items = [p for p in products if p.get("category") == cat and str(p.get("url", "")).startswith("https://")]
        if not items:
            continue

        def img_for(p):
            s = slugify(p["title"])
            for ext in (".jpg", ".png"):
                if s + ext in pins:
                    return f"../pins/{s}{ext}", ""
            return f"../covers/{cover}.jpg", "cv"
        # pins with real pin images first, then featured, then newest
        items.sort(key=lambda p: (img_for(p)[1] != "", not p.get("featured"), -products.index(p)))
        pinned_n = sum(1 for p in items if img_for(p)[1] == "")
        items = items[:max(MAX_ITEMS, pinned_n)]  # every pinned product always gets a spot
        url = f"{SITE}/guides/{slug}.html"
        desc = f"{intro} {len(items)} hand-picked {h1.lower()}."[:300]
        out = [head(title, desc, url, f"{SITE}/covers/{cover}.jpg")]
        out.append(f"""<header class="top"><div class="wrap">
<a class="home" href="../">← Deal Cart Daily</a>
<h1>{esc(h1[0].upper() + h1[1:])}</h1>
<p>{esc(intro)}</p>
<p class="disc">As an Amazon Associate I earn from qualifying purchases.</p>
</div></header>
<main class="wrap"><div class="grid">""")
        for p in items:
            src, cls = img_for(p)
            badge = f'<span class="badge">{esc(p["badge"])}</span>' if p.get("badge") else ""
            pic = amz_img(p, src) or f'<img class="{cls}" src="{esc(src)}" alt="{esc(p['title'])}" loading="lazy" width="600" height="400">'
            out.append(f"""<article class="card" id="{slugify(p['title'])}">{pic}
<div class="body">{badge}<h2>{esc(p['title'])}</h2><p>{esc(p.get('blurb'))}</p>
<a class="buy" href="{esc(p['url'])}" target="_blank" rel="nofollow sponsored noopener">See it on Amazon →</a></div></article>""")
        out.append("</div></main>")
        out.append(footer().replace("{links}", nav_links(cat)))
        open(os.path.join(ROOT, "guides", slug + ".html"), "w").write("\n".join(out))
        built.append((slug, h1, len(items)))

    # guides index
    idx = [head("Gift Guides & Amazon Finds | Deal Cart Daily",
                "Gift guides for her, cozy home, skincare, makeup, gaming and tech, with picks you can shop on Amazon.",
                f"{SITE}/guides/", f"{SITE}/covers/gift-ideas.jpg")]
    idx.append(f"""<header class="top"><div class="wrap"><a class="home" href="../">← Deal Cart Daily</a>
<h1>Gift guides</h1><p>Pick a guide to browse hand-picked finds.</p></div></header>
<main class="wrap"><div class="grid">""")
    for c, g in GUIDES.items():
        if any(b[0] == g[0] for b in built):
            idx.append(f'<article class="card"><img class="cv" src="../covers/{g[4]}.jpg" alt="" loading="lazy"><div class="body"><h2>{esc(g[2][0].upper()+g[2][1:])}</h2><p>{esc(g[3])}</p><a class="buy" href="{g[0]}.html">Open guide →</a></div></article>')
    idx.append("</div></main>")
    idx.append(footer().replace("{links}", nav_links()))
    open(os.path.join(ROOT, "guides", "index.html"), "w").write("\n".join(idx))

    urls = [f"{SITE}/", f"{SITE}/gaming.html", f"{SITE}/guides/", f"{SITE}/ig/"] + [f"{SITE}/guides/{b[0]}.html" for b in built]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>" for u in urls]
    sm.append("</urlset>")
    open(os.path.join(ROOT, "sitemap.xml"), "w").write("\n".join(sm) + "\n")
    print("best sellers:", build_best(products, pins))
    print("ig posts:", build_ig_page(products))
    for b in built:
        print(b)


if __name__ == "__main__":
    main()
