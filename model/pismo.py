"""Ćirilica i latinica: preslovljavanje i poređenje bez obzira na pismo.

"Нови Сад", "Novi Sad" i "novi sad" daju isti ključ pretrage ("novi sad"),
pa pretraga, filtriranje i spisak opština rade isto u oba pisma.
"""

from __future__ import annotations

import unicodedata

_CIR = "абвгдђежзијклљмнњопрстћуфхцчџшАБВГДЂЕЖЗИЈКЛЉМНЊОПРСТЋУФХЦЧЏШ"
_LAT = ["a", "b", "v", "g", "d", "đ", "e", "ž", "z", "i", "j", "k", "l", "lj", "m", "n", "nj",
        "o", "p", "r", "s", "t", "ć", "u", "f", "h", "c", "č", "dž", "š"]
_CIR_U_LAT = {c: l for c, l in zip(_CIR, _LAT + [x.capitalize() for x in _LAT])}

# latinica → ćirilica: prvo dvoslovi (lj, nj, dž), pa pojedinačna slova
_DVOSLOVI = {"lj": "љ", "nj": "њ", "dž": "џ", "Lj": "Љ", "LJ": "Љ", "Nj": "Њ", "NJ": "Њ",
             "Dž": "Џ", "DŽ": "Џ"}
_SLOVA = {l: c for c, l in _CIR_U_LAT.items() if len(l) == 1}


def je_cirilica(tekst: str) -> bool:
    """True ako tekst ima više ćiriličnih nego latiničnih slova."""
    cir = sum(1 for c in tekst if c in _CIR_U_LAT)
    lat = sum(1 for c in tekst if c.isalpha() and c not in _CIR_U_LAT)
    return cir > lat


def u_latinicu(tekst: str) -> str:
    return "".join(_CIR_U_LAT.get(c, c) for c in tekst)


def u_cirilicu(tekst: str) -> str:
    izlaz = []
    i = 0
    while i < len(tekst):
        dva = tekst[i:i + 2]
        if dva in _DVOSLOVI:
            izlaz.append(_DVOSLOVI[dva])
            i += 2
            continue
        izlaz.append(_SLOVA.get(tekst[i], tekst[i]))
        i += 1
    return "".join(izlaz)


def kljuc_pretrage(tekst: object) -> str:
    """Isti ključ za "Šabac", "Sabac", "Шабац", "ŠABAC" → "sabac"."""
    t = u_latinicu(str(tekst or "")).replace("đ", "dj").replace("Đ", "Dj")
    t = "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))
    return " ".join(t.casefold().split())
