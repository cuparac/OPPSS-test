"""Crta ikonicu programa i pravi ikone/ikona.png, .ico (Windows) i .icns (Mac).

Motiv: zeleni zaobljeni kvadrat, beli list (prijava) sa zlatnim klasom žita
i zelenom oznakom „ispravno“ (XML prolazi zvaničnu šemu).

    python alati/napravi_ikonu.py
"""

import os
import shutil
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IZLAZ = os.path.join(KOREN, "ikone")
S = 2048            # crta se u dvostrukoj veličini, pa umanjuje (glatke ivice)
K = S / 1024


def k(v):
    return int(round(v * K))


def gradijent(w, h, gore, dole):
    slika = Image.new("RGB", (w, h))
    px = slika.load()
    for y in range(h):
        t = y / (h - 1)
        boja = tuple(int(gore[i] + (dole[i] - gore[i]) * t) for i in range(3))
        for x in range(w):
            px[x, y] = boja
    return slika


def zrno(slika, cx, cy, duzina, sirina, ugao, boja):
    """Zrno klasa: elipsa zarotirana za ugao (stepeni)."""
    sloj = Image.new("RGBA", slika.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(sloj)
    d.ellipse([cx - sirina / 2, cy - duzina / 2, cx + sirina / 2, cy + duzina / 2], fill=boja)
    sloj = sloj.rotate(ugao, center=(cx, cy), resample=Image.BICUBIC)
    slika.alpha_composite(sloj)


def oblik_lista(x0, y0, x1, y1, ugao, r):
    """Maska lista: zaobljeni pravougaonik bez gornjeg desnog ugla (presavijen)."""
    m = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=255)
    d.polygon([(x1 - ugao, y0 - 2), (x1 + 2, y0 - 2), (x1 + 2, y0 + ugao)], fill=0)
    return m


def nacrtaj():
    slika = Image.new("RGBA", (S, S), (0, 0, 0, 0))

    # 1) Pozadina: zaobljeni kvadrat sa zelenim prelivom
    maska = Image.new("L", (S, S), 0)
    ImageDraw.Draw(maska).rounded_rectangle([k(40), k(40), k(984), k(984)], radius=k(220), fill=255)
    slika.paste(gradijent(S, S, (52, 190, 116), (9, 100, 60)).convert("RGBA"), (0, 0), maska)

    # 2) List (prijava) sa presavijenim uglom i mekom senkom
    x0, y0, x1, y1, ugao, r = k(262), k(176), k(702), k(812), k(140), k(54)
    senka = Image.new("RGBA", (S, S), (0, 50, 25, 0))
    senka.putalpha(oblik_lista(x0 + k(18), y0 + k(24), x1 + k(18), y1 + k(24), ugao, r).point(
        lambda v: v * 60 // 255))
    from PIL import ImageFilter
    senka = senka.filter(ImageFilter.GaussianBlur(k(14)))
    slika.alpha_composite(senka)
    beli = Image.new("RGBA", (S, S), (255, 255, 255, 255))
    slika.paste(beli, (0, 0), oblik_lista(x0, y0, x1, y1, ugao, r))
    d = ImageDraw.Draw(slika)
    # presavijeni deo: svetlozeleni trougao
    d.polygon([(x1 - ugao, y0), (x1, y0 + ugao), (x1 - ugao + k(26), y0 + ugao)],
              fill=(200, 228, 212, 255))
    d.polygon([(x1 - ugao, y0), (x1 - ugao + k(26), y0 + ugao), (x1 - ugao, y0 + ugao - k(26))],
              fill=(200, 228, 212, 255))

    # dve linije „teksta“
    for i, duz in enumerate((260, 200)):
        y = k(268 + i * 60)
        d.rounded_rectangle([k(318), y, k(318 + duz), y + k(28)], radius=k(14),
                            fill=(196, 222, 207, 255))

    # 3) Zlatni klas žita
    zlato, tamno_zlato = (244, 180, 36, 255), (206, 132, 14, 255)
    cx = k(452)
    d.line([(cx, k(760)), (cx, k(500))], fill=tamno_zlato, width=k(20))
    for i in range(3):
        cy = k(700 - i * 64)
        zrno(slika, cx - k(42), cy, k(96), k(50), 35, zlato)
        zrno(slika, cx + k(42), cy, k(96), k(50), -35, zlato)
    zrno(slika, cx, k(488), k(104), k(52), 0, zlato)

    # 4) Oznaka „ispravno“: zeleni krug sa belim belegom
    ox, oy, r = k(716), k(764), k(152)
    d = ImageDraw.Draw(slika)
    d.ellipse([ox - r - k(18), oy - r - k(18), ox + r + k(18), oy + r + k(18)],
              fill=(255, 255, 255, 255))
    d.ellipse([ox - r, oy - r, ox + r, oy + r], fill=(14, 122, 70, 255))
    tacke = [(ox - k(70), oy + k(4)), (ox - k(18), oy + k(58)), (ox + k(78), oy - k(52))]
    d.line(tacke, fill=(255, 255, 255, 255), width=k(40), joint="curve")
    for tx, ty in (tacke[0], tacke[2]):
        d.ellipse([tx - k(20), ty - k(20), tx + k(20), ty + k(20)], fill=(255, 255, 255, 255))

    return slika.resize((1024, 1024), Image.LANCZOS)


def main():
    os.makedirs(IZLAZ, exist_ok=True)
    ikona = nacrtaj()
    ikona.save(os.path.join(IZLAZ, "ikona_1024.png"))
    ikona.resize((256, 256), Image.LANCZOS).save(os.path.join(IZLAZ, "ikona.png"))
    ikona.save(os.path.join(IZLAZ, "ikona.ico"),
               sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    if sys.platform == "darwin" and shutil.which("iconutil"):
        with tempfile.TemporaryDirectory() as tmp:
            skup = os.path.join(tmp, "ikona.iconset")
            os.makedirs(skup)
            for velicina in (16, 32, 128, 256, 512):
                ikona.resize((velicina, velicina), Image.LANCZOS).save(
                    os.path.join(skup, "icon_%dx%d.png" % (velicina, velicina)))
                ikona.resize((velicina * 2, velicina * 2), Image.LANCZOS).save(
                    os.path.join(skup, "icon_%dx%d@2x.png" % (velicina, velicina)))
            subprocess.run(["iconutil", "-c", "icns", skup, "-o",
                            os.path.join(IZLAZ, "ikona.icns")], check=True)
    print("Ikonice su u", IZLAZ, sorted(os.listdir(IZLAZ)))


if __name__ == "__main__":
    main()
