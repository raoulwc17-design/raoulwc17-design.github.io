"""Render an Instagram carousel (1080x1350 JPEG slides, 4:5).

Usage: python3 tools/make_ig.py spec.json out_dir
spec.json = {"title": "Christmas gifts she'll actually use",
             "kicker": "Gift guide",            # small line above the title
             "products": [<product objects from products.json>, ...]}   # 3-8 items
Writes out_dir/01.jpg (cover), 02.jpg... (one per product), and a last
"link in bio" slide. Prints the slide paths.
"""
from PIL import Image, ImageDraw, ImageFont
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = "/usr/share/fonts/truetype/google-fonts/"
W, H = 1080, 1350
YEL, INK, ACC = "#FFD84D", "#141414", "#E8432E"
PAL = {"Skincare": ("#F6E3DC", "#C9786A"), "Makeup": ("#F3DDE6", "#B5577C"), "Hair": ("#EFE4D3", "#9C7046"),
       "Nails": ("#F4E1E4", "#B04A68"), "Home": ("#E3ECE6", "#4F7A62"), "Wellness": ("#E4E6F3", "#5B64A8"),
       "Self-care": ("#F1E6F2", "#8C5A93"), "Fashion": ("#F4EBDD", "#A3713A"), "Gift ideas": ("#F6E4E0", "#B5473C"),
       "Deals": ("#FBE7D6", "#D13A26")}


def lora(sz, w=650):
    f = ImageFont.truetype(G + "Lora-Variable.ttf", sz)
    try:
        f.set_variation_by_axes([w])
    except Exception:
        pass
    return f


pop = lambda sz, w="Medium": ImageFont.truetype(G + f"Poppins-{w}.ttf", sz)
slug = lambda c: re.sub(r"[^a-z0-9]+", "-", c.lower().replace("&", "and")).strip("-")


def wrap(d, text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=font) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return [l for l in lines if l]


def fit_title(d, text, maxw, sizes, max_lines):
    for s in sizes:
        f = lora(s)
        lines = wrap(d, text, f, maxw)
        if len(lines) <= max_lines:
            return f, lines
    return f, lines[:max_lines]


def cover(spec, n):
    im = Image.new("RGB", (W, H), YEL)
    d = ImageDraw.Draw(im)
    d.text((90, 110), "DEAL CART DAILY", font=pop(34, "Bold"), fill=INK)
    d.text((90, 330), spec.get("kicker", "Gift guide"), font=pop(42, "Medium"), fill=ACC)
    f, lines = fit_title(d, spec["title"], 900, [118, 104, 92, 80], 5)
    y = 410
    for ln in lines:
        d.text((90, y), ln, font=f, fill=INK)
        y += f.size + 18
    d.text((90, y + 40), f"{n} finds  ·  swipe to see them", font=pop(44, "Medium"), fill=INK)
    d.rounded_rectangle((90, H - 200, 520, H - 110), radius=45, fill=INK)
    d.text((305, H - 155), "Links in bio", font=pop(38, "Bold"), fill=YEL, anchor="mm")
    d.text((W - 90, H - 155), "#ad", font=pop(32, "Medium"), fill=INK, anchor="rm")
    return im


def product(p, i, n):
    bg, acc = PAL.get(p.get("category"), ("#F6E4E0", ACC))
    im = Image.new("RGB", (W, H), bg)
    cv_path = os.path.join(ROOT, "covers", slug(p.get("category", "gift-ideas")) + ".jpg")
    if not os.path.exists(cv_path):
        cv_path = os.path.join(ROOT, "covers", "gift-ideas.jpg")
    im.paste(Image.open(cv_path).convert("RGB").resize((W, 620)), (0, 0))
    d = ImageDraw.Draw(im)
    tag = f"{i} / {n}"
    tw = d.textlength(tag, font=pop(34, "Bold"))
    d.rounded_rectangle((60, 60, 60 + tw + 52, 124), radius=32, fill="white")
    d.text((86, 92), tag, font=pop(34, "Bold"), fill=acc, anchor="lm")
    y = 680
    d.text((90, y), p.get("category", "").upper(), font=pop(32, "Bold"), fill=acc)
    y += 66
    f, lines = fit_title(d, p["title"], 900, [80, 70, 60], 3)
    for ln in lines:
        d.text((90, y), ln, font=f, fill="#2B2326")
        y += f.size + 14
    y += 20
    bf = pop(38, "Regular")
    for ln in wrap(d, p.get("blurb", ""), bf, 900)[:4]:
        d.text((90, y), ln, font=bf, fill="#4A3F43")
        y += 54
    d.rounded_rectangle((90, H - 170, 560, H - 80), radius=45, fill=acc)
    d.text((325, H - 125), "Link in bio", font=pop(38, "Bold"), fill="white", anchor="mm")
    d.text((W - 90, H - 125), "#ad", font=pop(30, "Medium"), fill="#6B5E62", anchor="rm")
    return im


def outro():
    im = Image.new("RGB", (W, H), INK)
    d = ImageDraw.Draw(im)
    d.text((90, 120), "DEAL CART DAILY", font=pop(34, "Bold"), fill=YEL)
    f, lines = fit_title(d, "Shop every find in this post", 900, [104, 92], 4)
    y = 420
    for ln in lines:
        d.text((90, y), ln, font=f, fill="white")
        y += f.size + 18
    d.text((90, y + 40), "Tap the link in my bio", font=pop(46, "Medium"), fill=YEL)
    d.text((90, y + 120), "dealcartdaily.com", font=pop(46, "Bold"), fill="white")
    d.text((90, H - 170), "Save this for later  ·  Follow for daily finds", font=pop(36, "Medium"), fill="#CFCFCF")
    d.text((90, H - 110), "As an Amazon Associate I earn from qualifying purchases.", font=pop(26, "Regular"), fill="#9A9A9A")
    return im


def main():
    spec = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    prods = spec["products"]
    slides = [cover(spec, len(prods))] + [product(p, i + 1, len(prods)) for i, p in enumerate(prods)] + [outro()]
    for k, im in enumerate(slides, 1):
        path = os.path.join(out, f"{k:02d}.jpg")
        im.save(path, "JPEG", quality=88)
        print(path)


if __name__ == "__main__":
    main()
