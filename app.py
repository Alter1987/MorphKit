"""
MorphKit - a free, local, no-ads file converter + QR code generator.
Made by Alter Industries - https://alterindustries.dev

Run:   python app.py
Build: build.bat   (produces dist/MorphKit.exe)
"""
import os
import sys
import json
import threading
import webbrowser
import tkinter as tk
from tkinter import filedialog, colorchooser, messagebox

import customtkinter as ctk

import converters as C

# Optional drag-and-drop support (tkinterdnd2). The app works fine without it.
try:
    from tkinterdnd2 import TkinterDnD, DND_FILES
    _DND = True
except Exception:
    _DND = False


def resource_path(name):
    """Path to a bundled resource, working both from source and inside the
    PyInstaller one-file .exe (which unpacks data to sys._MEIPASS)."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, name)


# --- Persistent settings (remember the user's last choices) -----------------
CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".morphkit")
CONFIG_PATH = os.path.join(CONFIG_DIR, "settings.json")


def load_settings():
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_settings(data):
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
    except Exception:
        pass  # never let a settings write crash the app


# --- Footer icon glyphs (drawn with Pillow; no emoji-font dependency) -------
def _glyph_image(kind, px=18):
    """Return a crisp white line-icon as a CTkImage, drawn at 4x then scaled."""
    from PIL import Image, ImageDraw
    S = px * 4
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    w = max(2, int(S * 0.07))
    white = (255, 255, 255, 255)
    m = int(S * 0.16)                 # margin
    a, b = m, S - m                   # icon bounds

    if kind == "Website":             # globe
        d.ellipse([a, a, b, b], outline=white, width=w)
        cx = S // 2
        d.line([cx, a, cx, b], fill=white, width=w)
        d.line([a, cx, b, cx], fill=white, width=w)
        d.ellipse([a + (b - a) * 0.28, a, b - (b - a) * 0.28, b],
                  outline=white, width=w)
    elif kind == "GitHub":            # code brackets  </>
        d.line([(S * 0.36, a), (S * 0.20, S / 2), (S * 0.36, b)],
               fill=white, width=w, joint="curve")
        d.line([(S * 0.64, a), (S * 0.80, S / 2), (S * 0.64, b)],
               fill=white, width=w, joint="curve")
        d.line([(S * 0.56, a), (S * 0.44, b)], fill=white, width=w)
    elif kind == "Discord":           # speech / community bubble
        d.rounded_rectangle([a, a, b, S * 0.72], radius=int(S * 0.18),
                            outline=white, width=w)
        d.polygon([(S * 0.33, S * 0.72), (S * 0.33, S * 0.9),
                   (S * 0.52, S * 0.72)], fill=white)
        r = int(S * 0.045)
        for fx in (0.37, 0.5, 0.63):
            cx = S * fx
            cy = S * 0.42
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=white)
    elif kind == "Support":           # heart
        top = S * 0.30
        rad = (b - a) / 4.0
        lx, rx = a + rad, b - rad
        d.ellipse([a, top - rad, a + 2 * rad, top + rad], fill=white)
        d.ellipse([b - 2 * rad, top - rad, b, top + rad], fill=white)
        d.polygon([(a, top), (b, top), (S / 2, b)], fill=white)
    else:
        d.ellipse([a, a, b, b], outline=white, width=w)

    im = im.resize((px, px), Image.LANCZOS)
    return ctk.CTkImage(light_image=im, dark_image=im, size=(px, px))


def _footer_icon(name, px=18):
    """Official brand logo if we have one bundled, else a drawn glyph."""
    rel = BRAND_ICON_FILES.get(name)
    if rel:
        p = resource_path(rel)
        if os.path.isfile(p):
            try:
                from PIL import Image
                im = Image.open(p).convert("RGBA").resize((px, px), Image.LANCZOS)
                return ctk.CTkImage(light_image=im, dark_image=im, size=(px, px))
            except Exception:
                pass
    return _glyph_image(name, px)


class _Tooltip:
    """A tiny hover tooltip for a widget."""
    def __init__(self, widget, text):
        self.widget, self.text, self.tip = widget, text, None
        widget.bind("<Enter>", self._show, add="+")
        widget.bind("<Leave>", self._hide, add="+")

    def _show(self, _=None):
        if self.tip or not self.text:
            return
        try:
            x = self.widget.winfo_rootx() + self.widget.winfo_width() // 2
            y = self.widget.winfo_rooty() - 28
        except Exception:
            return
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x - 24}+{y}")
        tk.Label(self.tip, text=self.text, bg="#0b0d10", fg="white",
                 padx=8, pady=3, font=("", 9)).pack()

    def _hide(self, _=None):
        if self.tip:
            self.tip.destroy()
            self.tip = None

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

APP_NAME = "MorphKit"
APP_VERSION = "1.1.0"
COMPANY = "Alter Industries"
APP_TITLE = f"{APP_NAME} - by {COMPANY}"

LINKS = {
    "Website": "https://alterindustries.dev",
    "GitHub": "https://github.com/Alter1987/MorphKit",
    "Discord": "https://discord.gg/9ZGD5FzkKk",
    # Support (donate) button -> Ko-fi.
    "Support": "https://ko-fi.com/Alter1987",
}

# Brand-ish accent colors for the footer icon buttons (normal, hover)
LINK_COLORS = {
    "Website": ("#2563eb", "#1d4ed8"),
    "GitHub":  ("#444c56", "#2d333b"),
    "Discord": ("#5865F2", "#4752c4"),
    "Support": ("#e5484d", "#c93c40"),
}

# Footer button order and the tooltip/label for each.
FOOTER_ITEMS = ["Website", "GitHub", "Discord", "Support"]

# Official brand logos (white, from the simple-icons set) for the footer.
# Website has no single brand mark, so it uses a drawn globe glyph.
BRAND_ICON_FILES = {
    "GitHub": "assets/github.png",
    "Discord": "assets/discord.png",
    "Support": "assets/kofi.png",
}
FOOTER_TOOLTIP = {"Website": "Website", "GitHub": "GitHub",
                  "Discord": "Discord", "Support": "Support on Ko-fi"}


# Base class gains drag-and-drop mixin only when tkinterdnd2 is available.
_AppBase = type(
    "_AppBase",
    (ctk.CTk, TkinterDnD.DnDWrapper) if _DND else (ctk.CTk,),
    {},
)


class App(_AppBase):
    def __init__(self):
        super().__init__()
        if _DND:
            try:
                self.TkdndVersion = TkinterDnD._require(self)
            except Exception:
                pass
        self.settings = load_settings()
        self.title(APP_TITLE)
        self.geometry("920x720")
        self.minsize(860, 660)
        self._set_app_icon()

        # Footer first so it stays pinned to the bottom under the tabs.
        self._build_footer()

        self.tabs = ctk.CTkTabview(self)
        self.tabs.pack(fill="both", expand=True, padx=12, pady=(12, 4))
        self.tabs.add("Convert")
        self.tabs.add("QR Generator")

        self._build_convert_tab(self.tabs.tab("Convert"))
        self._build_qr_tab(self.tabs.tab("QR Generator"))

        # Save settings when the window closes.
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self):
        try:
            self._save_settings()
        finally:
            self.destroy()

    def _save_settings(self):
        s = dict(self.settings)
        # Convert tab
        s["category"] = self.category.get()
        s["formats"] = self.fmt_map
        s["out_dir"] = self.out_dir.get().strip()
        if hasattr(self, "quality"):
            s["quality"] = int(self.quality.get())
        if hasattr(self, "vres"):
            s["vres"] = self.vres.get()
        if hasattr(self, "abr"):
            s["abr"] = self.abr.get()
        # QR tab
        s["qr"] = {
            "type": self.qr_type.get(),
            "shape": self.qr_shape.get(),
            "fg": self.qr_fg, "bg": self.qr_bg,
            "grad2": self.qr_grad2, "grad_type": self.qr_grad_type.get(),
            "ec": self.qr_ec.get(), "size": self.qr_size.get(),
        }
        self.settings = s
        save_settings(s)

    def _set_app_icon(self):
        """Set the title-bar / taskbar icon. .ico works on Windows; fall back
        to a PNG via iconphoto elsewhere. Never crash if the file is missing."""
        try:
            ico = resource_path("icon.ico")
            if os.name == "nt" and os.path.isfile(ico):
                self.iconbitmap(ico)
                return
        except Exception:
            pass
        try:
            png = resource_path("logo.png")
            if os.path.isfile(png):
                self.iconphoto(True, tk.PhotoImage(file=png))
        except Exception:
            pass

    # ==================================================================
    # BRANDING FOOTER
    # ==================================================================
    def _build_footer(self):
        footer = ctk.CTkFrame(self, height=46, corner_radius=0,
                              fg_color=("#e5e7eb", "#15171c"))
        footer.pack(side="bottom", fill="x")
        footer.pack_propagate(False)

        # Left: brand + made-by credit
        left = ctk.CTkFrame(footer, fg_color="transparent")
        left.pack(side="left", padx=14)
        ctk.CTkLabel(left, text=APP_NAME, font=("", 15, "bold")).pack(side="left")
        ctk.CTkLabel(left, text=f"  v{APP_VERSION}",
                     text_color=("gray45", "gray55"),
                     font=("", 11)).pack(side="left")
        credit = ctk.CTkLabel(left, text=f"   Made by {COMPANY}",
                              text_color=("gray40", "gray60"), font=("", 12))
        credit.pack(side="left")
        credit.bind("<Button-1>", lambda e: webbrowser.open(LINKS["Website"]))
        credit.configure(cursor="hand2")

        # Right: compact icon buttons (icon only, label on hover)
        self._footer_icons = {}  # keep refs so images aren't garbage-collected
        right = ctk.CTkFrame(footer, fg_color="transparent")
        right.pack(side="right", padx=10)
        for name in FOOTER_ITEMS:
            fg, hover = LINK_COLORS[name]
            img = _footer_icon(name)
            self._footer_icons[name] = img
            btn = ctk.CTkButton(
                right, text="", image=img, width=36, height=32,
                fg_color=fg, hover_color=hover,
                command=lambda u=LINKS[name]: webbrowser.open(u),
            )
            btn.pack(side="left", padx=4)
            _Tooltip(btn, FOOTER_TOOLTIP.get(name, name))

    # ==================================================================
    # CONVERT TAB
    # ==================================================================
    _EMPTY_LIST_HINT = ("No files added yet.\n\n"
                        "Drag & drop files here, or click \"+ Add Files\".\n")

    def _register_drop_targets(self, root):
        """Accept files dropped anywhere on the Convert tab or the file list."""
        if not _DND:
            return
        for widget in (self.file_box, root):
            try:
                widget.drop_target_register(DND_FILES)
                widget.dnd_bind("<<Drop>>", self._on_drop)
            except Exception:
                pass

    def _on_drop(self, event):
        paths = self.tk.splitlist(event.data)
        added, first_cat = 0, None
        for p in paths:
            p = p.strip().strip("{}")
            if not p or os.path.isdir(p) or p in self.files:
                continue
            cat = C.detect_category(p)
            if not cat:
                continue
            self.files.append(p)
            added += 1
            first_cat = first_cat or cat
        if added:
            # Jump the category selector to match what was dropped, for convenience
            if first_cat and self.category.get() != first_cat:
                self.category.set(first_cat)
                self._on_category_change()
            self._refresh_file_box()
        return event.action

    def _build_convert_tab(self, root):
        self.files = []
        # Remembered target format per category.
        self.fmt_map = {"Image": "PNG", "Video": "MP4", "Audio": "MP3"}
        self.fmt_map.update(self.settings.get("formats", {}))

        top = ctk.CTkFrame(root)
        top.pack(fill="x", padx=10, pady=(10, 6))

        ctk.CTkLabel(top, text="Category:").pack(side="left", padx=(8, 4))
        self.category = ctk.CTkOptionMenu(
            top, values=["Image", "Video", "Audio"],
            command=self._on_category_change, width=120)
        self.category.pack(side="left", padx=4)

        ctk.CTkLabel(top, text="Convert to:").pack(side="left", padx=(16, 4))
        self.out_format = ctk.CTkOptionMenu(
            top, values=C.IMAGE_FORMATS, width=110,
            command=self._on_format_change)
        self.out_format.pack(side="left", padx=4)

        ctk.CTkButton(top, text="+ Add Files", command=self._add_files,
                      width=110).pack(side="right", padx=8)
        ctk.CTkButton(top, text="Clear", command=self._clear_files,
                      width=70, fg_color="gray30").pack(side="right")

        # File list (also a drag-and-drop zone)
        self.file_box = ctk.CTkTextbox(root, height=180)
        self.file_box.pack(fill="both", expand=True, padx=10, pady=6)
        self.file_box.insert("1.0", self._EMPTY_LIST_HINT)
        self.file_box.configure(state="disabled")
        self._register_drop_targets(root)

        # Options row (dynamic)
        self.opt_frame = ctk.CTkFrame(root)
        self.opt_frame.pack(fill="x", padx=10, pady=6)
        self._build_image_options()

        # Output folder
        outf = ctk.CTkFrame(root)
        outf.pack(fill="x", padx=10, pady=6)
        ctk.CTkLabel(outf, text="Output folder:").pack(side="left", padx=(8, 4))
        self.out_dir = ctk.CTkEntry(outf, placeholder_text="(same as source file)")
        self.out_dir.pack(side="left", fill="x", expand=True, padx=4)
        ctk.CTkButton(outf, text="Browse", width=80,
                      command=self._pick_out_dir).pack(side="left", padx=6)

        # Convert + progress
        bottom = ctk.CTkFrame(root)
        bottom.pack(fill="x", padx=10, pady=(6, 10))
        self.convert_btn = ctk.CTkButton(bottom, text="Convert",
                                         command=self._start_convert, height=40)
        self.convert_btn.pack(side="left", padx=8, pady=8)
        self.progress = ctk.CTkProgressBar(bottom)
        self.progress.set(0)
        self.progress.pack(side="left", fill="x", expand=True, padx=8)
        self.status = ctk.CTkLabel(bottom, text="Ready", width=160, anchor="w")
        self.status.pack(side="left", padx=8)

        # Restore the user's last-used choices.
        saved_dir = self.settings.get("out_dir")
        if saved_dir:
            self.out_dir.insert(0, saved_dir)
        saved_cat = self.settings.get("category")
        if saved_cat in ("Image", "Video", "Audio"):
            self.category.set(saved_cat)
        self._on_category_change()

    def _build_image_options(self):
        for w in self.opt_frame.winfo_children():
            w.destroy()
        cat = self.category.get()
        if cat == "Image":
            ctk.CTkLabel(self.opt_frame, text="Quality:").pack(side="left", padx=(8, 4))
            self.quality = ctk.CTkSlider(self.opt_frame, from_=10, to=100, width=160)
            self.quality.set(int(self.settings.get("quality", 90)))
            self.quality.pack(side="left", padx=4)
            self.quality_lbl = ctk.CTkLabel(
                self.opt_frame, text=str(int(self.quality.get())))
            self.quality_lbl.pack(side="left")
            self.quality.configure(command=lambda v: self.quality_lbl.configure(
                text=str(int(v))))
            ctk.CTkLabel(self.opt_frame, text="Max width (px, optional):").pack(
                side="left", padx=(16, 4))
            self.resize_w = ctk.CTkEntry(self.opt_frame, width=80,
                                         placeholder_text="auto")
            self.resize_w.pack(side="left", padx=4)
        elif cat == "Video":
            ctk.CTkLabel(self.opt_frame, text="Resolution:").pack(side="left", padx=(8, 4))
            self.vres = ctk.CTkOptionMenu(
                self.opt_frame,
                values=["Original", "1080p", "720p", "480p", "360p"], width=120)
            self.vres.set(self.settings.get("vres", "Original"))
            self.vres.pack(side="left", padx=4)
            ctk.CTkLabel(self.opt_frame, text="Audio bitrate:").pack(side="left", padx=(16, 4))
            self.abr = ctk.CTkOptionMenu(
                self.opt_frame, values=["128k", "192k", "256k", "320k"], width=100)
            self.abr.set(self.settings.get("abr", "192k"))
            self.abr.pack(side="left", padx=4)
        elif cat == "Audio":
            ctk.CTkLabel(self.opt_frame, text="Bitrate:").pack(side="left", padx=(8, 4))
            self.abr = ctk.CTkOptionMenu(
                self.opt_frame, values=["128k", "192k", "256k", "320k"], width=100)
            self.abr.set(self.settings.get("abr", "192k"))
            self.abr.pack(side="left", padx=4)
            ctk.CTkLabel(self.opt_frame,
                         text="(Lossless formats ignore bitrate)").pack(
                side="left", padx=10)

    def _on_format_change(self, value):
        self.fmt_map[self.category.get()] = value

    def _on_category_change(self, _=None):
        mapping = {"Image": C.IMAGE_FORMATS, "Video": C.VIDEO_FORMATS,
                   "Audio": C.AUDIO_FORMATS}
        cat = self.category.get()
        vals = mapping[cat]
        self.out_format.configure(values=vals)
        self.out_format.set(self.fmt_map.get(cat, vals[0]))
        self._build_image_options()

    def _add_files(self):
        paths = filedialog.askopenfilenames(title="Select files to convert")
        if not paths:
            return
        for p in paths:
            if p not in self.files:
                self.files.append(p)
        self._refresh_file_box()

    def _clear_files(self):
        self.files = []
        self._refresh_file_box()

    def _refresh_file_box(self):
        self.file_box.configure(state="normal")
        self.file_box.delete("1.0", "end")
        if not self.files:
            self.file_box.insert("1.0", self._EMPTY_LIST_HINT)
        else:
            for p in self.files:
                cat = C.detect_category(p) or "?"
                self.file_box.insert("end", f"[{cat}]  {p}\n")
        self.file_box.configure(state="disabled")

    def _pick_out_dir(self):
        d = filedialog.askdirectory()
        if d:
            self.out_dir.delete(0, "end")
            self.out_dir.insert(0, d)

    def _start_convert(self):
        if not self.files:
            messagebox.showwarning(APP_NAME, "Add some files first.")
            return
        self._save_settings()  # remember formats / output folder / options
        self.convert_btn.configure(state="disabled")
        threading.Thread(target=self._convert_worker, daemon=True).start()

    def _set_status(self, text, prog=None):
        self.status.configure(text=text)
        if prog is not None:
            self.progress.set(prog)

    def _convert_worker(self):
        cat = self.category.get()
        out_format = self.out_format.get()
        out_dir = self.out_dir.get().strip() or None
        total = len(self.files)
        done = 0
        errors = []

        # Gather options on the UI thread values (already simple vars)
        resize = None
        quality = 90
        video_height = None
        audio_bitrate = "192k"
        if cat == "Image":
            quality = int(self.quality.get())
            w = self.resize_w.get().strip()
            if w.isdigit():
                resize = ("width", int(w))
        elif cat == "Video":
            res = getattr(self, "vres", None)
            if res and res.get() != "Original":
                video_height = int(res.get().replace("p", ""))
            audio_bitrate = self.abr.get()
        elif cat == "Audio":
            audio_bitrate = self.abr.get()

        skipped = []
        for i, src in enumerate(self.files):
            name = os.path.basename(src)
            self.after(0, self._set_status,
                       f"Converting {i + 1}/{total}: {name}...", i / total)

            # Only convert files that match the selected type; skip the rest
            # cleanly instead of failing the whole batch.
            if C.detect_category(src) != cat:
                skipped.append(name)
                continue
            try:
                base = os.path.splitext(os.path.basename(src))[0]
                folder = out_dir or os.path.dirname(src)
                os.makedirs(folder, exist_ok=True)
                ext = out_format.lower()
                dst = os.path.join(folder, f"{base}.{ext}")
                if os.path.abspath(dst) == os.path.abspath(src):
                    dst = os.path.join(folder, f"{base}_converted.{ext}")

                if cat == "Image":
                    rs = None
                    if resize:
                        from PIL import Image
                        iw, ih = Image.open(src).size
                        tw = resize[1]
                        rs = (tw, max(1, round(ih * tw / iw)))
                    C.convert_image(src, dst, out_format, quality=quality, resize=rs)
                else:
                    args = C.build_ffmpeg_args(cat, out_format, src,
                                               video_height=video_height,
                                               audio_bitrate=audio_bitrate)
                    C.convert_media(src, dst, args)
                done += 1
            except Exception as e:
                errors.append(f"{name}: {e}")

        summary = f"Done: {done}/{total} converted"
        if skipped:
            summary += f", {len(skipped)} skipped"
        self.after(0, self._set_status, summary, 1.0)
        self.after(0, lambda: self.convert_btn.configure(state="normal"))

        if errors:
            msg = "Some files failed:\n\n" + "\n".join(errors[:10])
            self.after(0, lambda m=msg: messagebox.showerror(APP_NAME, m))
        elif done:
            extra = ""
            if skipped:
                extra = (f"\n\nSkipped {len(skipped)} file(s) that aren't "
                         f"{cat.lower()}s — switch the Category to convert those.")
            self.after(0, lambda e=extra: messagebox.showinfo(
                APP_NAME, f"Converted {done} file(s) successfully.{e}"))
        elif skipped:
            self.after(0, lambda: messagebox.showwarning(
                APP_NAME, f"Nothing converted: none of the files are "
                          f"{cat.lower()}s. Set the Category to match your files."))

    # ==================================================================
    # QR TAB
    # ==================================================================
    def _build_qr_tab(self, root):
        qr = self.settings.get("qr", {})
        self.qr_fg = qr.get("fg", "#000000")
        self.qr_bg = qr.get("bg", "#ffffff")
        self.qr_grad2 = qr.get("grad2", "#4444ff")
        self.qr_logo = None
        self.qr_field_widgets = {}
        self._qr_preview_img = None

        left = ctk.CTkScrollableFrame(root, width=440)
        left.pack(side="left", fill="both", expand=False, padx=(10, 6), pady=10)
        right = ctk.CTkFrame(root)
        right.pack(side="right", fill="both", expand=True, padx=(6, 10), pady=10)

        # --- Data type ---
        ctk.CTkLabel(left, text="Data type", font=("", 14, "bold")).pack(
            anchor="w", pady=(4, 2))
        self.qr_type = ctk.CTkOptionMenu(
            left, values=["URL", "Text", "WiFi", "Contact (vCard)",
                          "Email", "Phone", "SMS"],
            command=lambda _: self._build_qr_fields(), width=200)
        self.qr_type.pack(anchor="w", pady=(0, 6))

        self.qr_fields_frame = ctk.CTkFrame(left)
        self.qr_fields_frame.pack(fill="x", pady=4)
        self._build_qr_fields()

        # --- Styling ---
        ctk.CTkLabel(left, text="Styling", font=("", 14, "bold")).pack(
            anchor="w", pady=(10, 2))

        row = ctk.CTkFrame(left)
        row.pack(fill="x", pady=2)
        self.fg_btn = ctk.CTkButton(row, text="Foreground", width=130,
                                    command=lambda: self._pick_color("fg"))
        self.fg_btn.pack(side="left", padx=4)
        self.bg_btn = ctk.CTkButton(row, text="Background", width=130,
                                    command=lambda: self._pick_color("bg"))
        self.bg_btn.pack(side="left", padx=4)
        self._refresh_color_btns()

        ctk.CTkLabel(left, text="Module shape").pack(anchor="w", pady=(8, 0))
        self.qr_shape = ctk.CTkOptionMenu(
            left, values=["square", "rounded", "dots", "gapped",
                          "vertical bars", "horizontal bars"], width=200)
        self.qr_shape.pack(anchor="w", pady=2)

        # Gradient
        self.grad_on = ctk.CTkCheckBox(left, text="Gradient fill",
                                       command=self._toggle_grad)
        self.grad_on.pack(anchor="w", pady=(8, 2))
        self.grad_row = ctk.CTkFrame(left)
        self.qr_grad_type = ctk.CTkOptionMenu(
            self.grad_row, values=["radial", "square", "horizontal", "vertical"],
            width=120)
        self.qr_grad_type.pack(side="left", padx=4)
        self.grad2_btn = ctk.CTkButton(self.grad_row, text="2nd color", width=110,
                                       command=lambda: self._pick_color("grad2"))
        self.grad2_btn.pack(side="left", padx=4)

        ctk.CTkLabel(left, text="Error correction (higher = more robust, denser)").pack(
            anchor="w", pady=(8, 0))
        self.qr_ec = ctk.CTkOptionMenu(left, values=["L", "M", "Q", "H"], width=100)
        self.qr_ec.set("M")
        self.qr_ec.pack(anchor="w", pady=2)

        # Logo
        logo_row = ctk.CTkFrame(left)
        logo_row.pack(fill="x", pady=(8, 2))
        ctk.CTkButton(logo_row, text="Add logo", width=100,
                      command=self._pick_logo).pack(side="left", padx=4)
        ctk.CTkButton(logo_row, text="Remove", width=80, fg_color="gray30",
                      command=self._remove_logo).pack(side="left", padx=4)
        self.logo_lbl = ctk.CTkLabel(logo_row, text="none", anchor="w")
        self.logo_lbl.pack(side="left", padx=6)

        # Export options
        ctk.CTkLabel(left, text="Export", font=("", 14, "bold")).pack(
            anchor="w", pady=(10, 2))
        exp = ctk.CTkFrame(left)
        exp.pack(fill="x", pady=2)
        ctk.CTkLabel(exp, text="Size").pack(side="left", padx=(4, 2))
        self.qr_size = ctk.CTkOptionMenu(
            exp, values=["512", "768", "1024", "2048"], width=90)
        self.qr_size.set("1024")
        self.qr_size.pack(side="left", padx=4)
        self.qr_transparent = ctk.CTkCheckBox(exp, text="Transparent bg")
        self.qr_transparent.pack(side="left", padx=8)

        btns = ctk.CTkFrame(left)
        btns.pack(fill="x", pady=10)
        ctk.CTkButton(btns, text="Preview", command=self._qr_preview,
                      width=120).pack(side="left", padx=4)
        ctk.CTkButton(btns, text="Save PNG", command=lambda: self._qr_save("png"),
                      width=120).pack(side="left", padx=4)
        ctk.CTkButton(btns, text="Save SVG", command=lambda: self._qr_save("svg"),
                      width=120).pack(side="left", padx=4)

        # Preview canvas (also a drop zone for a logo image)
        self.qr_preview_lbl = ctk.CTkLabel(
            right, text="Preview appears here\n\n(tip: drop a logo image here)",
            width=360, height=360)
        self.qr_preview_lbl.pack(expand=True)
        if _DND:
            try:
                self.qr_preview_lbl.drop_target_register(DND_FILES)
                self.qr_preview_lbl.dnd_bind("<<Drop>>", self._on_logo_drop)
            except Exception:
                pass

        # Restore saved QR styling choices.
        try:
            if qr.get("type") in dict(self._QR_FIELDS):
                self.qr_type.set(qr["type"]); self._build_qr_fields()
            if qr.get("shape"):
                self.qr_shape.set(qr["shape"])
            if qr.get("grad_type"):
                self.qr_grad_type.set(qr["grad_type"])
            if qr.get("ec"):
                self.qr_ec.set(qr["ec"])
            if qr.get("size"):
                self.qr_size.set(qr["size"])
        except Exception:
            pass

    def _on_logo_drop(self, event):
        for p in self.tk.splitlist(event.data):
            p = p.strip().strip("{}")
            if os.path.isfile(p) and os.path.splitext(p)[1].lower() in (
                    ".png", ".jpg", ".jpeg", ".webp", ".bmp"):
                self.qr_logo = p
                self.logo_lbl.configure(text=os.path.basename(p))
                self._qr_preview()
                break
        return event.action

    _QR_FIELDS = {
        "URL": [("url", "Website URL")],
        "Text": [("text", "Text")],
        "WiFi": [("ssid", "Network name (SSID)"), ("password", "Password"),
                 ("security", "Security: WPA / WEP / nopass")],
        "Contact (vCard)": [("first", "First name"), ("last", "Last name"),
                            ("org", "Organization"), ("phone", "Phone"),
                            ("email", "Email"), ("url", "Website")],
        "Email": [("email", "To address"), ("subject", "Subject"),
                  ("body", "Body")],
        "Phone": [("phone", "Phone number")],
        "SMS": [("phone", "Phone number"), ("message", "Message")],
    }

    def _build_qr_fields(self):
        for w in self.qr_fields_frame.winfo_children():
            w.destroy()
        self.qr_field_widgets = {}
        for key, label in self._QR_FIELDS[self.qr_type.get()]:
            ctk.CTkLabel(self.qr_fields_frame, text=label).pack(anchor="w", padx=4)
            e = ctk.CTkEntry(self.qr_fields_frame, width=390)
            e.pack(anchor="w", padx=4, pady=(0, 4))
            if key == "security":
                e.insert(0, "WPA")
            self.qr_field_widgets[key] = e

    def _collect_qr_fields(self):
        f = {k: w.get() for k, w in self.qr_field_widgets.items()}
        if "hidden" not in f:
            f["hidden"] = False
        if "security" in f:
            f["security"] = f["security"].strip() or "WPA"
        return f

    def _pick_color(self, which):
        start = {"fg": self.qr_fg, "bg": self.qr_bg, "grad2": self.qr_grad2}[which]
        c = colorchooser.askcolor(color=start, title="Pick a color")
        if c and c[1]:
            setattr(self, {"fg": "qr_fg", "bg": "qr_bg",
                           "grad2": "qr_grad2"}[which], c[1])
            self._refresh_color_btns()

    def _refresh_color_btns(self):
        self.fg_btn.configure(fg_color=self.qr_fg,
                              text_color=self._contrast(self.qr_fg))
        self.bg_btn.configure(fg_color=self.qr_bg,
                              text_color=self._contrast(self.qr_bg))
        if hasattr(self, "grad2_btn"):
            self.grad2_btn.configure(fg_color=self.qr_grad2,
                                     text_color=self._contrast(self.qr_grad2))

    @staticmethod
    def _contrast(hexcolor):
        h = hexcolor.lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return "#000000" if (r * 299 + g * 587 + b * 114) / 1000 > 140 else "#ffffff"

    def _toggle_grad(self):
        if self.grad_on.get():
            self.grad_row.pack(fill="x", pady=2)
        else:
            self.grad_row.pack_forget()

    def _pick_logo(self):
        p = filedialog.askopenfilename(
            title="Choose a logo image",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.webp *.bmp")])
        if p:
            self.qr_logo = p
            self.logo_lbl.configure(text=os.path.basename(p))

    def _remove_logo(self):
        self.qr_logo = None
        self.logo_lbl.configure(text="none")

    def _gather_qr(self):
        data = C.format_qr_payload(self.qr_type.get(), self._collect_qr_fields())
        if not data.strip():
            raise ValueError("Please fill in the content for the QR code.")
        gradient = {"enabled": bool(self.grad_on.get()),
                    "color2": self.qr_grad2,
                    "type": self.qr_grad_type.get()}
        # Logos need high error correction to stay scannable.
        ec = self.qr_ec.get()
        if self.qr_logo and ec in ("L", "M"):
            ec = "H"
        return data, gradient, ec

    def _qr_preview(self):
        try:
            data, gradient, ec = self._gather_qr()
            img = C.make_qr_image(
                data, fg=self.qr_fg, bg=self.qr_bg,
                module_style=self.qr_shape.get(), gradient=gradient,
                error=ec, box_size=10, border=4, logo_path=self.qr_logo,
                transparent=bool(self.qr_transparent.get()))
            disp = img.copy()
            disp.thumbnail((360, 360))
            self._qr_preview_img = ctk.CTkImage(light_image=disp, dark_image=disp,
                                                size=disp.size)
            self.qr_preview_lbl.configure(image=self._qr_preview_img, text="")
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e))

    def _qr_save(self, kind):
        try:
            data, gradient, ec = self._gather_qr()
            if kind == "png":
                path = filedialog.asksaveasfilename(
                    defaultextension=".png",
                    filetypes=[("PNG image", "*.png")])
                if not path:
                    return
                size = int(self.qr_size.get())
                img = C.make_qr_image(
                    data, fg=self.qr_fg, bg=self.qr_bg,
                    module_style=self.qr_shape.get(), gradient=gradient,
                    error=ec, box_size=16, border=4, logo_path=self.qr_logo,
                    transparent=bool(self.qr_transparent.get()))
                img = img.resize((size, size))
                img.save(path)
            else:
                path = filedialog.asksaveasfilename(
                    defaultextension=".svg",
                    filetypes=[("SVG vector", "*.svg")])
                if not path:
                    return
                C.save_qr_svg(data, path, fg=self.qr_fg, bg=self.qr_bg,
                              error=ec, border=4,
                              transparent=bool(self.qr_transparent.get()))
            messagebox.showinfo(APP_NAME, f"Saved:\n{path}")
            self._qr_preview()
        except Exception as e:
            messagebox.showerror(APP_NAME, str(e))


if __name__ == "__main__":
    App().mainloop()
