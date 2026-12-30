<p align="center">
  <img src="logo.png" alt="MorphKit" width="120">
</p>

# MorphKit

**A free, 100% local file converter + QR code generator.** No ads, no uploads,
no sketchy websites — everything runs on your own computer.

Made by **[Alter Industries](https://alterindustries.dev)** ·
[Website](https://alterindustries.dev) ·
[GitHub](https://github.com/Alter1987/free-file-converter-and-qr-code-generator) ·
[Discord](https://discord.gg/9ZGD5FzkKk)

---

- **Convert** images, video, and audio between formats
- **QR Generator** with colors, gradients, shapes, logos, and PNG/SVG export
- Ships ffmpeg inside the app, so there's nothing else to install

---

## Quick start (try it without building)

1. Install Python 3.10+ from https://www.python.org/downloads/ — tick
   **"Add Python to PATH"** during install.
2. Double-click **`run.bat`**. The first run installs the libraries, then the
   app opens. Future runs open instantly.

## Build the standalone .exe

1. Double-click **`build.bat`**.
2. Wait a couple of minutes. When it finishes you'll have:

   ```
   dist\MorphKit.exe
   ```

3. That single `.exe` is self-contained — copy it anywhere (Desktop, USB stick,
   another PC) and double-click to run. No Python needed on that machine.

---

## Converting files

1. Go to the **Convert** tab.
2. Pick a **Category** (Image / Video / Audio) and the format to **Convert to**.
3. Click **+ Add Files** (you can add many at once — batch conversion).
4. Adjust options:
   - *Images:* quality + optional max width (keeps aspect ratio).
   - *Video:* output resolution + audio bitrate.
   - *Audio:* bitrate (lossless formats ignore it).
5. Optionally set an **Output folder** (default: next to each source file).
6. Click **Convert**.

Supported out of the box:
- **Images:** PNG, JPG, WEBP, BMP, GIF, TIFF, ICO, HEIC
- **Video:** MP4, MKV, MOV, AVI, WEBM, and video → animated GIF
- **Audio:** MP3, WAV, FLAC, AAC, OGG, M4A (incl. extracting audio from video)

## Making QR codes

1. Go to the **QR Generator** tab.
2. Choose a **Data type** — URL, Text, WiFi, Contact (vCard), Email, Phone, SMS —
   and fill in the fields.
3. Style it: foreground/background colors, module shape (square, rounded, dots,
   bars...), optional gradient, and a center logo.
4. Click **Preview**, then **Save PNG** or **Save SVG**.

Tips:
- Adding a logo automatically bumps error-correction to **H** so the code still
  scans.
- **SVG** export is a crisp vector (great for print) with solid colors; fancy
  module shapes, gradients, and logos apply to **PNG**.
- Always test your QR with a phone before printing a batch.

---

## Notes

- Converted files are written next to the originals (or to your chosen output
  folder) — originals are never modified.
- Everything is offline. Nothing is uploaded anywhere.

---

## Community & support

- 🌐 Website: https://alterindustries.dev
- 💬 Discord: https://discord.gg/9ZGD5FzkKk
- 🐙 GitHub: https://github.com/Alter1987/free-file-converter-and-qr-code-generator

## License

Released under the [MIT License](LICENSE) — free to use, modify, and share.

© 2026 Alter Industries.
