"""Render an Instagram carousel (1080x1350 JPEG slides, 4:5).

Usage: python3 tools/make_ig.py spec.json out_dir
   or: python3 tools/make_ig.py --story '<product json>' "<label>" <item number> "<post title>" out.jpg  (1080x1920 Story)
spec.json = {"title": "Christmas gifts she'll actually use",
             "hook": "Gifts she'll *actually* use",      # optional cover headline; *word* gets a highlight box
             "kicker": "Gift guide",            # small line above the title
             "products": [<product objects from products.json>, ...]}   # 3-8 items
Optional per product: "photo" (path to a product photo, shown instead of the
category illustration) and "price" (e.g. "$24.00", drawn as a price tag with
"price_note", e.g. "Price on Dec 13; may change"; add "price_was" (e.g. "$44.57") to show a struck-through list price and an ON SALE badge).
Set env IG_FONTS to a folder holding Lora-Variable.ttf and Poppins-*.ttf.
Writes out_dir/01.jpg (cover), 02.jpg... (one per product), and a last
"link in bio" slide. Prints the slide paths.
"""
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
G = os.environ.get("IG_FONTS", "/usr/share/fonts/truetype/google-fonts/").rstrip("/") + "/"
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


def plain_cover(spec, n):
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


# ---- scroll-stopping cover: bold headline + a pile of the real product photos ----
# (gradient top, gradient bottom, headline, highlight box, highlight text)
LOOKS = [("#FF5C8A", "#C2185B", "#FFFFFF", "#FFD84D", "#141414"),
         ("#6A2BD9", "#35107E", "#FFFFFF", "#FF9BC8", "#2A0B63"),
         ("#FF7A3D", "#D93A1C", "#FFFFFF", "#FFE27A", "#141414"),
         ("#0F7B62", "#053F33", "#FFFFFF", "#FFC9DC", "#053F33"),
         ("#FFDD55", "#FFC21F", "#141414", "#E0245E", "#FFFFFF"),
         ("#2457E6", "#0D2A86", "#FFFFFF", "#FFD84D", "#141414")]


def trim_white(im):
    """Crop the white border around a product photo."""
    bb = im.convert("L").point(lambda v: 255 if v < 240 else 0).filter(ImageFilter.MedianFilter(5)).getbbox()
    return im.crop(bb) if bb else im


def photo_from_slide(path):
    """Recover the product photo from a rendered product slide (None if it used an illustration)."""
    im = Image.open(path).convert("RGB")
    if im.getpixel((60, 330)) < (250, 250, 250):
        return None
    im = im.crop((78, 68, 1002, 562))  # inside the card's rounded corners
    ImageDraw.Draw(im).rectangle((0, 0, 170, 62), fill="white")  # the "1 / 5" badge
    return trim_white(im)


def photo_card(src, size, angle):
    """White rounded card with the photo, tilted, on a transparent layer with a soft shadow."""
    k, pad = 2, 40
    c = Image.new("RGBA", ((size + 2 * pad) * k,) * 2, (0, 0, 0, 0))
    ImageDraw.Draw(c).rounded_rectangle((pad * k, pad * k, (pad + size) * k, (pad + size) * k), radius=44 * k, fill="white")
    room = int(size * 0.86) * k
    sc = min(room / src.width, room / src.height)
    s = src.resize((max(1, int(src.width * sc)), max(1, int(src.height * sc))), Image.LANCZOS)
    c.paste(s, ((c.width - s.width) // 2, (c.height - s.height) // 2))
    c = c.rotate(angle, Image.BICUBIC, expand=True)
    c = c.resize((c.width // k, c.height // k), Image.LANCZOS)
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
    sh.putalpha(c.getchannel("A").point(lambda a: a * 95 // 255).filter(ImageFilter.GaussianBlur(16)))
    return c, sh


def headline(d, text, x, y, maxw, maxh, look):
    """Heavy headline; a phrase between *asterisks* sits on a highlight box, kept on one line."""
    units = []
    for k, part in enumerate(text.split("*")):
        units += [(part.strip(), True)] if k % 2 and part.strip() else [(w, False) for w in part.split()]
    for sz in (136, 126, 116, 106, 96, 88, 80, 72, 64):
        f = pop(sz, "Bold")
        sp, lines, cur, cw = d.textlength("n", font=f) * 0.5, [], [], 0
        for u in units:
            wl = d.textlength(u[0], font=f)
            if cur and cw + sp + wl > maxw:
                lines.append(cur)
                cur, cw = [], 0
            cw += wl + (sp if cur else 0)
            cur.append(u)
        lines.append(cur)
        lh = int(sz * 1.2)
        if len(lines) * lh <= maxh and all(d.textlength(u[0], font=f) <= maxw for u in units):
            break
    for ln in lines:
        cx = x
        for t, on in ln:
            tw = d.textlength(t, font=f)
            if on:
                d.rounded_rectangle((cx - 16, y + 2, cx + tw + 16, y + lh - 4), radius=20, fill=look[3])
            d.text((cx, y + lh / 2), t, font=f, fill=look[4] if on else look[2], anchor="lm")
            cx += tw + sp
        y += lh
    return y


def look_index():
    """Rotate colors post by post; the carousel and Reel of one post match. COVER_LOOK=0-5 overrides."""
    if os.environ.get("COVER_LOOK"):
        return int(os.environ["COVER_LOOK"])
    try:
        return len(json.load(open(os.path.join(ROOT, "ig", "posted.json"))))
    except Exception:
        return 0


def hook_cover(text, photos, size=(W, H), kicker="", n=5, cta="SWIPE"):
    """Cover for a carousel (4:5) or Reel (9:16). photos = PIL images of the products."""
    cw, ch = size
    tall = ch > 1500
    look = LOOKS[look_index() % len(LOOKS)]
    g = Image.linear_gradient("L").resize((cw, ch))
    im = Image.composite(Image.new("RGB", size, look[1]), Image.new("RGB", size, look[0]), g)
    d = ImageDraw.Draw(im)
    top = 270 if tall else 70  # Reels: stay inside the 3:4 profile-grid crop
    d.text((80, top), "DEAL CART DAILY", font=pop(32, "Bold"), fill=look[2])
    d.text((cw - 80, top), "#ad", font=pop(32, "Medium"), fill=look[2], anchor="ra")
    y = headline(d, text, 80, top + 76, cw - 160, 500 if tall else 400, look)
    bottom = 1600 if tall else ch - 150
    cy = (y + 30 + bottom) // 2
    hero = min(580, int((bottom - y - 50) / 1.5))  # the whole pile is about 1.5 heroes tall
    small = int(hero * 0.72)
    off = int(hero * 0.36)
    spots = [(185, cy - off, small, 11), (cw - 185, cy - off, small, -10),
             (200, cy + off, small, -8), (cw - 200, cy + off, small, 9)]
    items = [(p, *s) for p, s in zip(photos[1:5], spots)] + [(photos[0], cw // 2, cy, hero, -3)]
    for src, x, yy, sz, ang in items:
        c, sh = photo_card(src.convert("RGB"), sz, ang)
        px, py = int(x - c.width / 2), int(yy - c.height / 2)
        im.paste(sh, (px, py + 14), sh)
        im.paste(c, (px, py), c)
    d = ImageDraw.Draw(im)
    label = f"{cta}  ·  {n} FINDS" if cta else f"{n} FINDS"
    f = pop(40, "Bold")
    tw = d.textlength(label, font=f)
    by = bottom + (20 if tall else 28)
    d.rounded_rectangle((cw / 2 - tw / 2 - 44, by, cw / 2 + tw / 2 + 44, by + 84), radius=42, fill=look[3])
    d.text((cw / 2, by + 43), label, font=f, fill=look[4], anchor="mm")
    return im


def cover(spec, n):
    """Photo cover when at least 3 products have photos, otherwise the plain text cover.
    spec["hook"] (optional) is the cover headline; *word* highlights it."""
    photos = [trim_white(Image.open(p["photo"]).convert("RGB")) for p in spec["products"]
              if p.get("photo") and os.path.exists(p["photo"])]
    if len(photos) < 3:
        return plain_cover(spec, n)
    return hook_cover(spec.get("hook") or spec["title"], photos, n=n)


def visual(im, p, box, acc):
    """Fill box (x0, y0, x1, y1) with the product photo on a white card, or the category illustration."""
    x0, y0, x1, y1 = box
    bw, bh = x1 - x0, y1 - y0
    ph = p.get("photo")
    if ph and os.path.exists(ph):
        d = ImageDraw.Draw(im)
        d.rounded_rectangle((x0 + 40, y0 + 30, x1 - 40, y1 - 20), radius=36, fill="white")
        src = Image.open(ph).convert("RGB")
        mw, mh = bw - 160, bh - 110
        sc = min(mw / src.width, mh / src.height)
        src = src.resize((max(1, int(src.width * sc)), max(1, int(src.height * sc))), Image.LANCZOS)
        im.paste(src, (x0 + (bw - src.width) // 2, y0 + 30 + (bh - 50 - src.height) // 2))
    else:
        cv_path = os.path.join(ROOT, "covers", slug(p.get("category", "gift-ideas")) + ".jpg")
        if not os.path.exists(cv_path):
            cv_path = os.path.join(ROOT, "covers", "gift-ideas.jpg")
        im.paste(Image.open(cv_path).convert("RGB").resize((bw, bh)), (x0, y0))
    if p.get("price"):
        d = ImageDraw.Draw(im)
        pf = pop(54, "Bold")
        tw = d.textlength(p["price"], font=pf)
        px1, py1 = x1 - 70, y1 - 50
        d.rounded_rectangle((px1 - tw - 70, py1 - 96, px1, py1), radius=48, fill=acc)
        d.text((px1 - 35 - tw / 2, py1 - 48), p["price"], font=pf, fill="white", anchor="mm")
        if p.get("price_was"):
            wf = pop(36, "Medium")
            was = p["price_was"]
            ww = d.textlength(was, font=wf)
            wx1, wy = px1 - tw - 90, py1 - 48
            d.text((wx1, wy), was, font=wf, fill="#6B5E62", anchor="rm")
            d.line((wx1 - ww - 4, wy, wx1 + 4, wy), fill="#6B5E62", width=4)
            d.rounded_rectangle((x1 - 270, y0 + 55, x1 - 70, y0 + 117), radius=31, fill="#E8432E")
            d.text((x1 - 170, y0 + 86), "ON SALE", font=pop(32, "Bold"), fill="white", anchor="mm")
        if p.get("price_note"):
            d.text((px1, py1 + 8), p["price_note"], font=pop(24, "Medium"), fill="#6B5E62", anchor="ra")


def product(p, i, n):
    bg, acc = PAL.get(p.get("category"), ("#F6E4E0", ACC))
    im = Image.new("RGB", (W, H), bg)
    visual(im, p, (0, 0, W, 620), acc)
    d = ImageDraw.Draw(im)
    tag = f"{i} / {n}"
    tw = d.textlength(tag, font=pop(34, "Bold"))
    photo = bool(p.get("photo") and os.path.exists(p["photo"]))
    d.rounded_rectangle((60, 60, 60 + tw + 52, 124), radius=32, fill=acc if photo else "white")
    d.text((86, 92), tag, font=pop(34, "Bold"), fill="white" if photo else acc, anchor="lm")
    y = 680
    d.text((90, y), p.get("category", "").upper(), font=pop(32, "Bold"), fill=acc)
    y += 66
    bf = pop(38, "Regular")
    blines = wrap(d, p.get("blurb", ""), bf, 900)[:4]
    limit = H - 190  # keep text clear of the "Link in bio" button
    for sizes in ([80, 70, 60], [70, 60], [60], [54]):
        f, lines = fit_title(d, p["title"], 900, sizes, 3)
        if y + len(lines) * (f.size + 14) + 20 + len(blines) * 54 <= limit:
            break
    for ln in lines:
        d.text((90, y), ln, font=f, fill="#2B2326")
        y += f.size + 14
    y += 20
    room = max(0, (limit - y) // 54)
    if len(blines) > room:
        blines = blines[:room]
        if blines:
            blines[-1] = blines[-1].rstrip(" ,.;") + "…"
    for ln in blines:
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


def story(p, label, n, post_title):
    """9:16 Story slide (1080x1920) for one product from today's carousel."""
    SW, SH = 1080, 1920
    bg, acc = PAL.get(p.get("category"), ("#F6E4E0", ACC))
    im = Image.new("RGB", (SW, SH), bg)
    visual(im, p, (0, 250, SW, 980), acc)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, SW, 250), fill=YEL)
    d.text((90, 125), "DEAL CART DAILY", font=pop(40, "Bold"), fill=INK, anchor="lm")
    lw = d.textlength(label, font=pop(40, "Bold"))
    d.rounded_rectangle((90, 1030, 90 + lw + 60, 1106), radius=38, fill=acc)
    d.text((120, 1068), label, font=pop(40, "Bold"), fill="white", anchor="lm")
    y = 1150
    limit = SH - 500  # keep text clear of the "Link in bio" button
    bf = pop(40, "Regular")
    blines = wrap(d, p.get("blurb", ""), bf, 900)[:3]
    for sizes in ([88, 76, 64], [76, 64], [64], [56]):
        f, lines = fit_title(d, p["title"], 900, sizes, 3)
        if y + len(lines) * (f.size + 14) + 16 + len(blines) * 56 <= limit:
            break
    for ln in lines:
        d.text((90, y), ln, font=f, fill="#2B2326")
        y += f.size + 14
    y += 16
    room = max(0, (limit - y) // 56)
    if len(blines) > room:
        blines = blines[:room]
        if blines:
            blines[-1] = blines[-1].rstrip(" ,.;") + "…"
    for ln in blines:
        d.text((90, y), ln, font=bf, fill="#4A3F43")
        y += 56
    d.rounded_rectangle((90, SH - 470, SW - 90, SH - 340), radius=65, fill=INK)
    d.text((SW // 2, SH - 405), f"Link in bio  ·  item #{n}", font=pop(46, "Bold"), fill=YEL, anchor="mm")
    d.text((SW // 2, SH - 280), f"From today's post: {post_title}"[:60], font=pop(32, "Medium"), fill="#4A3F43", anchor="mm")
    d.text((SW // 2, SH - 225), "#ad  As an Amazon Associate I earn from qualifying purchases.", font=pop(26, "Regular"), fill="#6B5E62", anchor="mm")
    return im


def main():
    if sys.argv[1] == "--story":
        # python3 tools/make_ig.py --story '<product json>' "<label>" <item number> "<post title>" out.jpg
        p = json.loads(sys.argv[2])
        story(p, sys.argv[3], sys.argv[4], sys.argv[5]).save(sys.argv[6], "JPEG", quality=88)
        print(sys.argv[6])
        return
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
