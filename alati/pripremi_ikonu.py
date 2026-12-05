"""Pravi ikonice programa iz slike ``ikone/izvor.png`` (autor: Milan Janković).

Izvorna slika ima crnu pozadinu oko zaobljenog kvadrata. Skripta tu pozadinu
pretvara u providnu (meka ivica), iseče sliku na kvadrat i napravi:

- ``ikone/ikona_1024.png``  — velika (README)
- ``ikone/ikona.png``       — 256 px, ikonica prozora (spakuje se uz program)
- ``ikone/ikona_96.png``    — 96 px, sličica u prozoru „O aplikaciji“ (spakuje se uz program)
- ``ikone/ikona.ico``       — Windows .exe i installer (16–256 px)
- ``ikone/ikona.icns``      — Mac aplikacija (samo na Mac-u, preko iconutil)

Pokretanje:  python alati/pripremi_ikonu.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageChops, ImageDraw, ImageFilter

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FOLDER = os.path.join(KOREN, "ikone")


def providna_pozadina(slika: Image.Image, prag: int = 28) -> Image.Image:
    """Crna pozadina povezana sa uglovima slike → providno (meka ivica)."""
    rgb = slika.convert("RGB")
    w, h = rgb.size
    # tamni pikseli (svi kanali ispod praga) = kandidati za pozadinu
    tamno = rgb.point(lambda v: 255 if v < prag else 0).convert("L")
    r, g, b = tamno.split() if tamno.mode == "RGB" else (tamno, tamno, tamno)
    tamno = ImageChops.multiply(ImageChops.multiply(r, g), b) if tamno.mode == "RGB" else tamno
    # samo tamno što je spojeno sa uglovima (unutrašnje tamne površine ostaju)
    maska = tamno.copy()
    for ugao in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
        if maska.getpixel(ugao) == 255:
            ImageDraw.floodfill(maska, ugao, 128)
    pozadina = maska.point(lambda v: 255 if v == 128 else 0)
    alfa = ImageChops.invert(pozadina).filter(ImageFilter.GaussianBlur(1.2))
    izlaz = rgb.convert("RGBA")
    izlaz.putalpha(alfa)
    return izlaz


def kvadrat(slika: Image.Image, margina: float = 0.02) -> Image.Image:
    okvir = slika.getchannel("A").point(lambda v: 255 if v > 10 else 0).getbbox()
    slika = slika.crop(okvir)
    strana = int(max(slika.size) * (1 + 2 * margina))
    platno = Image.new("RGBA", (strana, strana), (0, 0, 0, 0))
    platno.alpha_composite(slika, ((strana - slika.width) // 2, (strana - slika.height) // 2))
    return platno


def main() -> None:
    izvor = kvadrat(providna_pozadina(Image.open(os.path.join(FOLDER, "izvor.png"))))
    velika = izvor.resize((1024, 1024), Image.LANCZOS)
    velika.save(os.path.join(FOLDER, "ikona_1024.png"), optimize=True)
    velika.resize((256, 256), Image.LANCZOS).save(os.path.join(FOLDER, "ikona.png"), optimize=True)
    velika.resize((96, 96), Image.LANCZOS).save(os.path.join(FOLDER, "ikona_96.png"), optimize=True)
    velika.save(os.path.join(FOLDER, "ikona.ico"),
                sizes=[(16, 16), (20, 20), (24, 24), (32, 32), (40, 40), (48, 48),
                       (64, 64), (128, 128), (256, 256)])
    if sys.platform == "darwin" and shutil.which("iconutil"):
        tmp = tempfile.mkdtemp()
        iconset = os.path.join(tmp, "ikona.iconset")
        os.makedirs(iconset)
        for s in (16, 32, 128, 256, 512):
            velika.resize((s, s), Image.LANCZOS).save(os.path.join(iconset, "icon_%dx%d.png" % (s, s)))
            velika.resize((2 * s, 2 * s), Image.LANCZOS).save(
                os.path.join(iconset, "icon_%dx%d@2x.png" % (s, s)))
        subprocess.run(["iconutil", "-c", "icns", iconset, "-o", os.path.join(FOLDER, "ikona.icns")],
                       check=True)
        shutil.rmtree(tmp)
    print("Ikonice su u", FOLDER, sorted(os.listdir(FOLDER)))


if __name__ == "__main__":
    main()
