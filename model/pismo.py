"""Ćirilica i latinica: preslovljavanje i poređenje bez obzira na pismo.

"Нови Сад", "Novi Sad" i "novi sad" daju isti ključ pretrage ("novi sad"),
pa pretraga, filtriranje i spisak opština rade isto u oba pisma.
"""

from __future__ import annotations

import re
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
    izlaz = []
    for i, c in enumerate(tekst):
        lat = _CIR_U_LAT.get(c, c)
        if len(lat) == 2 and c.isupper():
            # Љ, Њ, Џ u reči pisanoj velikim slovima: ЉУБОВИЈА → LJUBOVIJA
            susedi = tekst[i + 1:i + 2] + tekst[i - 1:i] if i else tekst[i + 1:i + 2]
            if any(x.isalpha() and x.isupper() for x in susedi):
                lat = lat.upper()
        izlaz.append(lat)
    return "".join(izlaz)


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


_RIMSKI = re.compile(r"^[IVXLCDM]+$")
_REC = re.compile(r"[^\W\d_]+", re.UNICODE)
_STRANA_SLOVA = set("qwxyQWXY")


def _rec_u_cirilicu(rec: str) -> str:
    # Rimski brojevi (Petra I, XII) i strane reči (Max, Wels) ostaju kako jesu
    if _RIMSKI.match(rec) or _STRANA_SLOVA & set(rec):
        return rec
    return u_cirilicu(rec)


def preslovi(tekst: str, na_cirilicu: bool) -> str:
    """Preslovljava tekst na ćirilicu ili latinicu.

    Na ćirilicu: rimski brojevi i reči sa q, w, x, y ostaju na latinici.
    Latinica bez kvačica ("Sabac") se preslovljava doslovno ("Сабац").
    """
    if not tekst:
        return tekst
    if not na_cirilicu:
        return u_latinicu(tekst)
    return _REC.sub(lambda m: _rec_u_cirilicu(m.group(0)), tekst)


def ima_latinicu_bez_kvacica(tekst: str) -> bool:
    """Latinični tekst bez ijednog č/ć/š/ž/đ — možda je pisan "ošišanom" latinicom."""
    if not tekst or je_cirilica(tekst):
        return False
    if set("čćšžđČĆŠŽĐ") & set(tekst):
        return False
    t = tekst.lower()
    return any(x in t for x in ("c", "s", "z", "dj"))
