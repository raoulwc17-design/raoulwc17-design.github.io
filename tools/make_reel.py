"""Turn a rendered carousel folder into a 9:16 Instagram Reel (MP4, 1080x1920, 30 fps).

Usage: python3 tools/make_reel.py ig/<slug> "<hook text>" [audio.mp3]
Reads ig/<slug>/01.jpg ... (the carousel slides, not story-*.jpg) and writes
ig/<slug>/reel.mp4 and ig/<slug>/reel-cover.jpg.

Words between *asterisks* in the hook are highlighted on the cover.
Layout: a photo cover with the hook for the first seconds (big text, readable with sound off),
then each slide on a 9:16 canvas with a slow push-in and a quick slide-in
transition, ending on the "link in bio" slide. Without an audio file a silent
track is added (add trending audio in the Instagram app for more reach).
"""
import glob, os, subprocess, sys
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from make_ig import YEL, INK, hook_cover, lora, photo_from_slide, pop, wrap  # noqa: E402

SW, SH, FPS = 1080, 1920, 30
HOOK_S, SLIDE_S, LAST_S, TRANS_S = 2.2, 2.4, 3.0, 0.3


def hook_card(text):
    im = Image.new("RGB", (SW, SH), YEL)
    d = ImageDraw.Draw(im)
    d.text((90, 200), "DEAL CART DAILY", font=pop(44, "Bold"), fill=INK)
    for sz in (128, 112, 96, 84):
        f = lora(sz)
        lines = wrap(d, text, f, SW - 180)
        if len(lines) <= 5:
            break
    y = (SH - len(lines) * (f.size + 18)) // 2 - 60
    for ln in lines:
        d.text((90, y), ln, font=f, fill=INK)
        y += f.size + 18
    d.rounded_rectangle((90, y + 50, 500, y + 150), radius=50, fill=INK)
    d.text((295, y + 100), "keep watching", font=pop(40, "Bold"), fill=YEL, anchor="mm")
    d.text((SW // 2, SH - 200), "#ad", font=pop(34, "Medium"), fill=INK, anchor="mm")
    return im


def canvas(slide, n, total, scale):
    """Place a 1080x1350 slide on a 9:16 canvas, zoomed by `scale` (>=1)."""
    im = Image.new("RGB", (SW, SH), YEL)
    d = ImageDraw.Draw(im)
    d.text((SW // 2, 150), "DEAL CART DAILY", font=pop(40, "Bold"), fill=INK, anchor="mm")
    if n:
        d.text((SW // 2, 230), f"{n} of {total}", font=pop(34, "Medium"), fill=INK, anchor="mm")
    w, h = int(1000 * scale), int(1250 * scale)
    s = slide.resize((w, h), Image.LANCZOS)
    box = (1000, 1250)  # visible window keeps the frame steady while the slide pushes in
    left, top = (w - box[0]) // 2, (h - box[1]) // 2
    im.paste(s.crop((left, top, left + box[0], top + box[1])), (40, 300))
    d.rounded_rectangle((140, 1585, SW - 140, 1695), radius=55, fill=INK)  # above the Reels caption overlay
    label = f"Link in bio  ·  item #{n}" if n else "Link in bio"
    d.text((SW // 2, 1640), label, font=pop(44, "Bold"), fill=YEL, anchor="mm")
    return im


def main():
    folder, hook = sys.argv[1], sys.argv[2]
    audio = sys.argv[3] if len(sys.argv) > 3 else None
    slides = sorted(p for p in glob.glob(os.path.join(folder, "[0-9][0-9].jpg")))
    imgs = [Image.open(p).convert("RGB") for p in slides]
    total = len(imgs) - 2  # cover and outro are not products
    photos = [p for p in map(photo_from_slide, slides[1:-1]) if p]
    if len(photos) >= 3:  # photo cover, built from the product slides
        card = hook_cover(hook, photos, (SW, SH), n=total, cta="")
    else:
        card = hook_card(hook.replace("*", ""))
    # scenes: (render(t in 0..1) -> Image, seconds)
    scenes = [(lambda t, im=card: im, HOOK_S)]
    for i, im in enumerate(imgs[1:], 1):  # skip the carousel cover; the hook replaces it
        n = i if i <= total else 0
        secs = LAST_S if n == 0 else SLIDE_S
        scenes.append((lambda t, im=im, n=n: canvas(im, n, total, 1.0 + 0.06 * t), secs))

    out = os.path.join(folder, "reel.mp4")
    dur = sum(s for _, s in scenes)
    cmd = [os.environ.get("FFMPEG", "ffmpeg"), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", f"{SW}x{SH}", "-r", str(FPS), "-i", "-"]
    cmd += ["-i", audio] if audio else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    cmd += ["-map", "0:v", "-map", "1:a", "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-pix_fmt", "yuv420p", "-profile:v", "high", "-c:a", "aac", "-b:a", "128k",
            "-af", f"afade=t=out:st={dur - 1:.2f}:d=1", "-movflags", "+faststart", "-shortest", out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    prev = None
    for k, (render, secs) in enumerate(scenes):
        frames = int(secs * FPS)
        tf = int(TRANS_S * FPS) if prev is not None else 0
        for f in range(frames):
            cur = render(f / frames)
            if f < tf:  # slide the new scene in from the right over the previous one
                x = int(SW * (1 - (f + 1) / tf) ** 2)
                fr = prev.copy()
                fr.paste(cur.crop((0, 0, SW - x, SH)), (x, 0))
                cur = fr
            ff.stdin.write(cur.tobytes())
            last = cur
        prev = last
    ff.stdin.close()
    if ff.wait():
        sys.exit("ffmpeg failed")
    card.save(os.path.join(folder, "reel-cover.jpg"), "JPEG", quality=88)
    print(out)


if __name__ == "__main__":
    main()
