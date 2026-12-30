"""
Backend conversion + QR logic for FreeConverter.
Kept separate from the GUI so it can be unit-tested without a display.
"""
import os
import subprocess

# ---------------------------------------------------------------------------
# ffmpeg location (bundled via imageio-ffmpeg so the .exe is self-contained)
# ---------------------------------------------------------------------------
def get_ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def _no_window_kwargs():
    """Hide the flashing console window when calling ffmpeg on Windows."""
    kw = {}
    if os.name == "nt":
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        kw["startupinfo"] = si
        kw["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
    return kw


# ---------------------------------------------------------------------------
# Format tables
# ---------------------------------------------------------------------------
IMAGE_FORMATS = ["PNG", "JPG", "WEBP", "BMP", "GIF", "TIFF", "ICO", "HEIC"]
VIDEO_FORMATS = ["MP4", "MKV", "MOV", "AVI", "WEBM", "GIF"]
AUDIO_FORMATS = ["MP3", "WAV", "FLAC", "AAC", "OGG", "M4A"]

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tiff", ".tif",
              ".ico", ".heic", ".heif"}
VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".flv", ".wmv", ".m4v", ".mpg", ".mpeg"}
AUDIO_EXTS = {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a", ".wma", ".opus"}


def detect_category(path):
    ext = os.path.splitext(path)[1].lower()
    if ext in IMAGE_EXTS:
        return "Image"
    if ext in VIDEO_EXTS:
        return "Video"
    if ext in AUDIO_EXTS:
        return "Audio"
    return None


# ---------------------------------------------------------------------------
# Image conversion (Pillow + pillow-heif for HEIC)
# ---------------------------------------------------------------------------
def convert_image(src, dst, out_format, quality=90, resize=None):
    from PIL import Image
    try:
        import pillow_heif
        pillow_heif.register_heif_opener()
    except Exception:
        pass

    fmt = out_format.upper()
    save_fmt = {"JPG": "JPEG", "HEIC": "HEIF"}.get(fmt, fmt)

    img = Image.open(src)

    # Formats without alpha need a flattened background.
    if save_fmt in ("JPEG",):
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGBA")
            bg = Image.new("RGB", img.size, (255, 255, 255))
            bg.paste(img, mask=img.split()[-1])
            img = bg
        else:
            img = img.convert("RGB")
    elif save_fmt in ("BMP",):
        img = img.convert("RGB")

    if resize:
        img = img.resize(resize, Image.LANCZOS)

    kwargs = {}
    if save_fmt in ("JPEG", "WEBP"):
        kwargs["quality"] = int(quality)
    if save_fmt == "HEIF":
        kwargs["quality"] = int(quality)

    img.save(dst, save_fmt, **kwargs)
    return dst


# ---------------------------------------------------------------------------
# Video / audio conversion via ffmpeg
# ---------------------------------------------------------------------------
def build_ffmpeg_args(category, out_format, src, video_height=None,
                      audio_bitrate="192k", gif_fps=12):
    """Return the list of ffmpeg args (excluding exe, -i, src, and dst)."""
    fmt = out_format.upper()
    args = []

    if category == "Video":
        if fmt == "GIF":
            scale = f"scale=480:-1:flags=lanczos" if not video_height else \
                    f"scale=-1:{video_height}:flags=lanczos"
            args += ["-vf", f"fps={gif_fps},{scale}"]
        else:
            vf = []
            if video_height:
                vf.append(f"scale=-2:{video_height}")
            if vf:
                args += ["-vf", ",".join(vf)]
            # Sensible codec defaults per container
            if fmt in ("MP4", "MOV", "MKV"):
                args += ["-c:v", "libx264", "-crf", "23", "-preset", "medium",
                         "-c:a", "aac", "-b:a", audio_bitrate]
            elif fmt == "WEBM":
                args += ["-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0",
                         "-c:a", "libopus"]
            elif fmt == "AVI":
                args += ["-c:v", "mpeg4", "-qscale:v", "4", "-c:a", "libmp3lame"]
    elif category == "Audio":
        args += ["-vn"]  # drop any video stream
        codec = {
            "MP3": ["-c:a", "libmp3lame", "-b:a", audio_bitrate],
            "AAC": ["-c:a", "aac", "-b:a", audio_bitrate],
            "M4A": ["-c:a", "aac", "-b:a", audio_bitrate],
            "OGG": ["-c:a", "libvorbis", "-b:a", audio_bitrate],
            "FLAC": ["-c:a", "flac"],
            "WAV": ["-c:a", "pcm_s16le"],
        }.get(fmt, ["-b:a", audio_bitrate])
        args += codec
    return args


def convert_media(src, dst, args, log=None):
    cmd = [get_ffmpeg(), "-y", "-i", src] + args + [dst]
    proc = subprocess.run(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, **_no_window_kwargs()
    )
    if proc.returncode != 0:
        tail = "\n".join((proc.stdout or "").strip().splitlines()[-6:])
        raise RuntimeError(f"ffmpeg failed:\n{tail}")
    return dst


# ---------------------------------------------------------------------------
# QR code building
# ---------------------------------------------------------------------------
def format_qr_payload(data_type, fields):
    """Turn the chosen data type + field values into the raw QR string."""
    dt = data_type.lower()
    if dt == "url":
        url = fields.get("url", "").strip()
        if url and not url.lower().startswith(("http://", "https://")):
            url = "https://" + url
        return url
    if dt == "text":
        return fields.get("text", "")
    if dt == "email":
        addr = fields.get("email", "").strip()
        subject = fields.get("subject", "").strip()
        body = fields.get("body", "").strip()
        q = []
        if subject:
            q.append("subject=" + subject)
        if body:
            q.append("body=" + body)
        return "mailto:" + addr + (("?" + "&".join(q)) if q else "")
    if dt == "phone":
        return "tel:" + fields.get("phone", "").strip()
    if dt == "sms":
        return "SMSTO:%s:%s" % (fields.get("phone", "").strip(),
                                fields.get("message", "").strip())
    if dt == "wifi":
        enc = fields.get("security", "WPA")
        ssid = fields.get("ssid", "")
        pwd = fields.get("password", "")
        hidden = "true" if fields.get("hidden") else "false"
        if enc == "nopass":
            return f"WIFI:T:nopass;S:{ssid};;"
        return f"WIFI:T:{enc};S:{ssid};P:{pwd};H:{hidden};;"
    if dt == "contact (vcard)":
        return (
            "BEGIN:VCARD\nVERSION:3.0\n"
            f"N:{fields.get('last','')};{fields.get('first','')}\n"
            f"FN:{fields.get('first','')} {fields.get('last','')}\n"
            + (f"ORG:{fields.get('org','')}\n" if fields.get('org') else "")
            + (f"TEL:{fields.get('phone','')}\n" if fields.get('phone') else "")
            + (f"EMAIL:{fields.get('email','')}\n" if fields.get('email') else "")
            + (f"URL:{fields.get('url','')}\n" if fields.get('url') else "")
            + "END:VCARD"
        )
    return fields.get("text", "")


_EC_MAP = {"L": "ERROR_CORRECT_L", "M": "ERROR_CORRECT_M",
           "Q": "ERROR_CORRECT_Q", "H": "ERROR_CORRECT_H"}


def make_qr_image(data, fg="#000000", bg="#ffffff", module_style="square",
                  gradient=None, error="M", box_size=12, border=4,
                  logo_path=None, transparent=False):
    """Return a PIL image of a styled QR code."""
    import qrcode
    from qrcode.image.styledpil import StyledPilImage
    from qrcode.image.styles.moduledrawers.pil import (
        SquareModuleDrawer, GappedSquareModuleDrawer, CircleModuleDrawer,
        RoundedModuleDrawer, VerticalBarsDrawer, HorizontalBarsDrawer,
    )
    from qrcode.image.styles.colormasks import (
        SolidFillColorMask, RadialGradiantColorMask, SquareGradiantColorMask,
        HorizontalGradiantColorMask, VerticalGradiantColorMask,
    )
    from PIL import ImageColor

    drawers = {
        "square": SquareModuleDrawer(),
        "gapped": GappedSquareModuleDrawer(),
        "dots": CircleModuleDrawer(),
        "rounded": RoundedModuleDrawer(),
        "vertical bars": VerticalBarsDrawer(),
        "horizontal bars": HorizontalBarsDrawer(),
    }
    drawer = drawers.get(module_style, SquareModuleDrawer())

    fg_rgb = ImageColor.getrgb(fg)
    bg_rgb = ImageColor.getrgb(bg)

    if gradient and gradient.get("enabled"):
        c2 = ImageColor.getrgb(gradient.get("color2", fg))
        gtype = gradient.get("type", "radial")
        mask_cls = {
            "radial": RadialGradiantColorMask,
            "square": SquareGradiantColorMask,
            "horizontal": HorizontalGradiantColorMask,
            "vertical": VerticalGradiantColorMask,
        }.get(gtype, RadialGradiantColorMask)
        if gtype in ("horizontal", "vertical"):
            color_mask = mask_cls(back_color=bg_rgb, left_color=fg_rgb, right_color=c2) \
                if gtype == "horizontal" else \
                mask_cls(back_color=bg_rgb, top_color=fg_rgb, bottom_color=c2)
        else:
            color_mask = mask_cls(back_color=bg_rgb, center_color=fg_rgb, edge_color=c2)
    else:
        color_mask = SolidFillColorMask(back_color=bg_rgb, front_color=fg_rgb)

    qr = qrcode.QRCode(
        error_correction=getattr(qrcode.constants, _EC_MAP.get(error, "ERROR_CORRECT_M")),
        box_size=int(box_size),
        border=int(border),
    )
    qr.add_data(data)
    qr.make(fit=True)

    kwargs = dict(image_factory=StyledPilImage, module_drawer=drawer,
                  color_mask=color_mask)
    if logo_path and os.path.isfile(logo_path):
        kwargs["embeded_image_path"] = logo_path

    img = qr.make_image(**kwargs).convert("RGBA")

    if transparent:
        datas = img.getdata()
        new = []
        for px in datas:
            if px[0:3] == bg_rgb:
                new.append((px[0], px[1], px[2], 0))
            else:
                new.append(px)
        img.putdata(new)
    return img


def save_qr_svg(data, path, fg="#000000", bg="#ffffff", error="M",
                scale=10, border=4, transparent=False):
    import segno
    qr = segno.make(data, error=error.lower())
    qr.save(path, scale=scale, border=border, dark=fg,
            light=None if transparent else bg)
    return path
