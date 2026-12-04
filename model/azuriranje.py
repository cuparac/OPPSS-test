"""Provera da li na GitHub-u postoji novija verzija programa.

Čita javnu adresu GitHub API-ja za poslednje izdanje (Release). Ne šalje
nikakve podatke iz programa. Bez interneta vraća None.

Spakovana aplikacija (.exe/.app) nema sistemske sertifikate za https koje
Python inače koristi, pa se uz nju pakuje ``certifi`` (spisak sertifikata).
"""

from __future__ import annotations

import json
import re
import ssl
import urllib.error
import urllib.request
from typing import Optional, Tuple

from .verzija import GITHUB_REPO

ADRESA_API = "https://api.github.com/repos/%s/releases/latest" % GITHUB_REPO
ADRESA_IZDANJA = "https://github.com/%s/releases/latest" % GITHUB_REPO

# Razlog poslednje neuspele provere (za poruku pri ručnoj proveri)
poslednja_greska = ""


def _brojevi(oznaka: str) -> Tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", oznaka or ""))


def novija_od(oznaka: str, trenutna: str) -> bool:
    """"v17.4" > "17.3" ?"""
    a, b = _brojevi(oznaka), _brojevi(trenutna)
    return bool(a) and a > b


def ssl_kontekst() -> ssl.SSLContext:
    """Sistemski sertifikati, plus certifi ako postoji (spakovana aplikacija)."""
    kontekst = ssl.create_default_context()
    try:
        import certifi
        kontekst.load_verify_locations(cafile=certifi.where())
    except (ImportError, OSError):
        pass
    return kontekst


def _opis_greske(e: Exception) -> str:
    if isinstance(e, urllib.error.HTTPError):
        if e.code == 403:
            return "GitHub privremeno ograničava broj provera (pokušajte za sat vremena)."
        if e.code == 404:
            return "Na GitHub-u nema objavljenog izdanja (ili je repozitorijum privatan)."
        return "GitHub je odgovorio greškom %s." % e.code
    razlog = getattr(e, "reason", e)
    if isinstance(razlog, ssl.SSLError) or "CERTIFICATE" in str(razlog).upper():
        return "Sigurna veza (https) nije uspela: sertifikat nije mogao da se proveri (%s)." % razlog
    if "timed out" in str(razlog).lower() or isinstance(razlog, TimeoutError):
        return "GitHub nije odgovorio na vreme (spora ili nedostupna veza)."
    return "Nema veze sa GitHub-om: %s" % razlog


def najnovija_verzija(timeout: float = 6.0) -> Optional[Tuple[str, str]]:
    """(oznaka, adresa stranice) poslednjeg izdanja, ili None (razlog u poslednja_greska)."""
    global poslednja_greska
    poslednja_greska = ""
    try:
        zahtev = urllib.request.Request(
            ADRESA_API, headers={"Accept": "application/vnd.github+json",
                                 "User-Agent": "OPPS-Generator"})
        with urllib.request.urlopen(zahtev, timeout=timeout, context=ssl_kontekst()) as odg:
            podaci = json.loads(odg.read().decode("utf-8"))
        oznaka = str(podaci.get("tag_name") or "")
        adresa = str(podaci.get("html_url") or ADRESA_IZDANJA)
        if not adresa.startswith("https://github.com/"):
            adresa = ADRESA_IZDANJA
        if not oznaka:
            poslednja_greska = "GitHub nije vratio oznaku verzije."
            return None
        return oznaka, adresa
    except Exception as e:  # noqa: BLE001 — bez interneta, ograničenje, loš odgovor
        poslednja_greska = _opis_greske(e)
        return None
