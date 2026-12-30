"""
Generates the MorphKit app icon (icon.ico + logo.png) in the Alter Industries
brand gradient. Re-run this if you want to tweak the look:  python generate_icon.py
The committed icon.ico is what the build uses; this script is just provenance.
"""
from PIL import Image, ImageDraw, ImageFont

SIZE = 1024
TOP = (37, 99, 235)      # #2563eb
BOT = (88, 101, 242)     # #5865F2  (Discord blurple)


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _rounded_mask(size, radius):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=radius, fill=255)
    return m


def _load_font(px):
    for name in ("DejaVuSans-Bold.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                 "arialbd.ttf", "Arial Bold.ttf"):
        try:
            return ImageFont.truetype(name, px)
        except Exception:
            continue
    return ImageFont.load_default()


def build(size=SIZE):
    # Vertical gradient background
    grad = Image.new("RGB", (size, size))
    px = grad.load()
    for y in range(size):
        c = _lerp(TOP, BOT, y / (size - 1))
        for x in range(size):
            px[x, y] = c

    # Soft diagonal highlight for a bit of depth
    hi = Image.new("L", (size, size), 0)
    hd = ImageDraw.Draw(hi)
    hd.ellipse([-size * 0.3, -size * 0.5, size * 0.9, size * 0.6], fill=60)
    grad = Image.composite(Image.new("RGB", (size, size), (255, 255, 255)),
                           grad, hi.point(lambda v: int(v * 0.25)))

    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    img.paste(grad, (0, 0), _rounded_mask(size, int(size * 0.22)))

    # White "M"
    draw = ImageDraw.Draw(img)
    font = _load_font(int(size * 0.62))
    text = "M"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(((size - tw) / 2 - bbox[0], (size - th) / 2 - bbox[1] - size * 0.02),
              text, font=font, fill=(255, 255, 255, 255))

    return img


def main():
    img = build()
    img.save("logo.png")
    sizes = [(s, s) for s in (16, 32, 48, 64, 128, 256)]
    img.save("icon.ico", sizes=sizes)
    written = ["logo.png", "icon.ico"]
    try:
        img.save("icon.icns")        # macOS app icon
        written.append("icon.icns")
    except Exception as e:
        print(f"(skipped icon.icns: {e})")
    print("Wrote " + ", ".join(written))


if __name__ == "__main__":
    main()
