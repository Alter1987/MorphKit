"""
Regenerates the footer brand logos in assets/ as white PNGs from the
simple-icons set. Dev-only; the PNGs are committed so the build never needs
these packages.  Run:  pip install simpleicons cairosvg  &&  python generate_brand_icons.py
"""
import os
import cairosvg
from simpleicons.all import icons

BRANDS = {"github": "github", "discord": "discord", "kofi": "kofi"}


def main():
    os.makedirs("assets", exist_ok=True)
    for fname, slug in BRANDS.items():
        path = icons[slug].path
        svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
               f'<path fill="#ffffff" d="{path}"/></svg>')
        cairosvg.svg2png(bytestring=svg.encode(), write_to=f"assets/{fname}.png",
                         output_width=72, output_height=72)
        print(f"wrote assets/{fname}.png")


if __name__ == "__main__":
    main()
