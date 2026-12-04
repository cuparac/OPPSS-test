"""Provera da li na GitHub-u postoji novija verzija programa.

Čita javnu adresu GitHub API-ja za poslednje izdanje (Release). Ne šalje
nikakve podatke iz programa. Bez interneta vraća None.
"""

from __future__ import annotations

import json
import re
import urllib.request
from typing import Optional, Tuple

from .verzija import GITHUB_REPO

ADRESA_API = "https://api.github.com/repos/%s/releases/latest" % GITHUB_REPO
ADRESA_IZDANJA = "https://github.com/%s/releases/latest" % GITHUB_REPO


def _brojevi(oznaka: str) -> Tuple[int, ...]:
    return tuple(int(x) for x in re.findall(r"\d+", oznaka or ""))


def novija_od(oznaka: str, trenutna: str) -> bool:
    """"v17.4" > "17.3" ?"""
    a, b = _brojevi(oznaka), _brojevi(trenutna)
    return bool(a) and a > b


def najnovija_verzija(timeout: float = 4.0) -> Optional[Tuple[str, str]]:
    """(oznaka, adresa stranice) poslednjeg izdanja, ili None."""
    try:
        zahtev = urllib.request.Request(
            ADRESA_API, headers={"Accept": "application/vnd.github+json",
                                 "User-Agent": "OPPS-Generator"})
        with urllib.request.urlopen(zahtev, timeout=timeout) as odg:
            podaci = json.loads(odg.read().decode("utf-8"))
        oznaka = str(podaci.get("tag_name") or "")
        adresa = str(podaci.get("html_url") or ADRESA_IZDANJA)
        if not adresa.startswith("https://github.com/"):
            adresa = ADRESA_IZDANJA
        return (oznaka, adresa) if oznaka else None
    except Exception:  # noqa: BLE001 — bez interneta, ograničenje, loš odgovor
        return None
