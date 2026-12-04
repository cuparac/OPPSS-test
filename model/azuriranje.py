"""Provera nove verzije i automatsko ažuriranje programa.

Čita javnu adresu GitHub API-ja za poslednje izdanje (Release). Ne šalje
nikakve podatke iz programa. Bez interneta vraća None.

Ažuriranje (od 17.7):

- skida se fajl za ISTU vrstu programa koja je pokrenuta (portable .exe iste
  arhitekture, installer, ili Mac aplikacija) i proverava njegov SHA-256
  (sa GitHub-a ili iz ``SHA256SUMS.txt`` u izdanju) — pokvaren ili podmetnut
  fajl se ne pokreće
- portable .exe: stari se preimenuje u ``*.stari`` (Windows dozvoljava
  preimenovanje programa koji radi), novi dobija TAČNO ISTO ime, program se
  zatvori i pokrene novi; ``*.stari`` se briše pri sledećem pokretanju
- instalirana verzija: tiho pokretanje novog installer-a, koji posle sam
  ponovo pokrene program
- Mac: pomoćna skripta sačeka da se program zatvori, zameni aplikaciju
  (isto ime, isto mesto) i pokrene je

Spakovana aplikacija (.exe/.app) nema sistemske sertifikate za https koje
Python inače koristi, pa se uz nju pakuje ``certifi`` (spisak sertifikata).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import ssl
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from typing import Any, Callable, Dict, List, Optional, Tuple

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


def najnovije_izdanje(timeout: float = 6.0) -> Optional[Dict[str, Any]]:
    """Podaci o poslednjem izdanju ili None (razlog u ``poslednja_greska``).

    Vraća rečnik: ``oznaka``, ``adresa`` (stranica izdanja), ``beleske``
    (tekst „Šta je novo“) i ``fajlovi`` {ime: {"url", "velicina", "sha256"}}.
    """
    global poslednja_greska
    poslednja_greska = ""
    try:
        zahtev = urllib.request.Request(
            ADRESA_API, headers={"Accept": "application/vnd.github+json",
                                 "User-Agent": "OPPS-Generator"})
        with urllib.request.urlopen(zahtev, timeout=timeout, context=ssl_kontekst()) as odg:
            podaci = json.loads(odg.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001 — bez interneta, ograničenje, loš odgovor
        poslednja_greska = _opis_greske(e)
        return None
    oznaka = str(podaci.get("tag_name") or "")
    adresa = str(podaci.get("html_url") or ADRESA_IZDANJA)
    if not adresa.startswith("https://github.com/"):
        adresa = ADRESA_IZDANJA
    if not oznaka:
        poslednja_greska = "GitHub nije vratio oznaku verzije."
        return None
    fajlovi: Dict[str, Dict[str, Any]] = {}
    for a in podaci.get("assets") or []:
        ime, url = str(a.get("name") or ""), str(a.get("browser_download_url") or "")
        if not ime or not url.startswith(_PREFIKS_PREUZIMANJA):
            continue
        digest = str(a.get("digest") or "")
        fajlovi[ime] = {"url": url, "velicina": int(a.get("size") or 0),
                        "sha256": digest[7:].lower() if digest.startswith("sha256:") else ""}
    return {"oznaka": oznaka, "adresa": adresa, "fajlovi": fajlovi,
            "beleske": sta_je_novo(str(podaci.get("body") or ""))}


def najnovija_verzija(timeout: float = 6.0) -> Optional[Tuple[str, str]]:
    """(oznaka, adresa stranice) poslednjeg izdanja, ili None (razlog u poslednja_greska)."""
    izdanje = najnovije_izdanje(timeout)
    return (izdanje["oznaka"], izdanje["adresa"]) if izdanje else None


# ---------------------------------------------------------------------------
# Automatsko ažuriranje
# ---------------------------------------------------------------------------
_PREFIKS_PREUZIMANJA = "https://github.com/%s/releases/download/" % GITHUB_REPO
SUME = "SHA256SUMS.txt"
NASTAVAK_STAROG = ".stari"


def sta_je_novo(telo: str) -> str:
    """Iz opisa izdanja uzima samo deo „Šta je novo“ (bez tabela za preuzimanje)."""
    linije = telo.replace("\r\n", "\n").split("\n")
    izlaz: List[str] = []
    for linija in linije:
        if linija.startswith("## OPPS Generator"):
            break
        if linija.startswith("## Šta je novo"):
            continue
        linija = re.sub(r"\*\*(.+?)\*\*", r"\1", linija)
        linija = re.sub(r"`([^`]*)`", r"\1", linija).replace("### ", "")
        izlaz.append(linija)
    return "\n".join(izlaz).strip()


def vrsta_programa() -> str:
    """"izvorni" (Python), "portable" (.exe), "instaliran" (installer) ili "mac" (.app)."""
    from .putanje import _mac_aplikacija, instalirana_verzija
    if not getattr(sys, "frozen", False):
        return "izvorni"
    if _mac_aplikacija():
        return "mac"
    if sys.platform == "win32":
        return "instaliran" if instalirana_verzija() else "portable"
    return "izvorni"


def _windows_arhitektura() -> str:
    import struct
    import sysconfig
    if struct.calcsize("P") == 4:
        return "32bit"
    return "ARM64" if "arm64" in sysconfig.get_platform().lower() else "64bit"


def ime_fajla_izdanja(vrsta: Optional[str] = None) -> Optional[str]:
    """Ime fajla u izdanju koji odgovara ovom programu (ista vrsta i arhitektura)."""
    vrsta = vrsta or vrsta_programa()
    if vrsta == "portable":
        return "OPPS_Generator_v17_Windows_%s.exe" % _windows_arhitektura()
    if vrsta == "instaliran":
        return "OPPS_Generator_v17_Windows_Setup_%s.exe" % _windows_arhitektura()
    if vrsta == "mac":
        import platform
        return "OPPS_Generator_v17_Mac_%s.zip" % ("arm64" if platform.machine() == "arm64" else "Intel")
    return None


def _otvori(url: str, timeout: float = 30.0) -> Any:
    if not url.startswith(_PREFIKS_PREUZIMANJA):
        raise ValueError("Neočekivana adresa za preuzimanje: %s" % url)
    zahtev = urllib.request.Request(url, headers={"User-Agent": "OPPS-Generator"})
    return urllib.request.urlopen(zahtev, timeout=timeout, context=ssl_kontekst())


def ocekivani_sha256(izdanje: Dict[str, Any], ime: str) -> str:
    """SHA-256 fajla: iz podataka GitHub-a, a ako ih nema — iz SHA256SUMS.txt."""
    fajl = izdanje["fajlovi"].get(ime) or {}
    if fajl.get("sha256"):
        return fajl["sha256"]
    sume = izdanje["fajlovi"].get(SUME)
    if not sume:
        return ""
    with _otvori(sume["url"]) as odg:
        tekst = odg.read(100_000).decode("utf-8", "replace")
    return procitaj_sume(tekst).get(ime, "")


def procitaj_sume(tekst: str) -> Dict[str, str]:
    """Format ``sha256sum``: "<64 heks. cifre>  ime_fajla"."""
    sume: Dict[str, str] = {}
    for linija in tekst.splitlines():
        m = re.match(r"^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$", linija)
        if m:
            sume[m.group(2)] = m.group(1).lower()
    return sume


def preuzmi(url: str, odrediste: str, sha256: str, velicina: int = 0,
            napredak: Optional[Callable[[int, int], None]] = None,
            otkazano: Optional[Callable[[], bool]] = None) -> None:
    """Skida fajl u ``odrediste`` i proverava SHA-256. Kod greške fajla nema.

    Raises:
        ValueError: SHA-256 se ne slaže, ili nije poznat (ne rizikujemo).
        InterruptedError: korisnik je otkazao.
    """
    if not re.fullmatch(r"[0-9a-f]{64}", sha256 or ""):
        raise ValueError("Izdanje nema kontrolnu sumu (SHA-256) — ažuriranje je prekinuto "
                         "radi sigurnosti. Skinite novu verziju ručno sa GitHub-a.")
    h = hashlib.sha256()
    privremeni = odrediste + ".preuzimanje"
    skinuto = 0
    try:
        with _otvori(url) as odg, open(privremeni, "wb") as f:
            ukupno = int(odg.headers.get("Content-Length") or velicina or 0)
            while True:
                if otkazano and otkazano():
                    raise InterruptedError("Preuzimanje je otkazano.")
                deo = odg.read(256 * 1024)
                if not deo:
                    break
                f.write(deo)
                h.update(deo)
                skinuto += len(deo)
                if napredak:
                    napredak(skinuto, ukupno)
        if h.hexdigest() != sha256:
            raise ValueError("Skinuti fajl nije ispravan (SHA-256 se ne slaže). "
                             "Pokušajte ponovo kasnije.")
        os.replace(privremeni, odrediste)
    finally:
        if os.path.exists(privremeni):
            try:
                os.remove(privremeni)
            except OSError:
                pass


def _okruzenje_za_novi_program() -> Dict[str, str]:
    """Okruženje za pokretanje nove verzije.

    Spakovani program (PyInstaller) postavlja svoje promenljive; nova verzija
    ih ne sme naslediti (inače bi tražila fajlove stare verzije).
    """
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("_PYI", "_MEIPASS")) and k not in ("TCL_LIBRARY", "TK_LIBRARY")}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return env


def _pokreni_odvojeno(argumenti: List[str]) -> None:
    kwargs: Dict[str, Any] = {"env": _okruzenje_za_novi_program(), "close_fds": True,
                              "stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL,
                              "stderr": subprocess.DEVNULL}
    if sys.platform == "win32":
        kwargs["creationflags"] = 0x00000008 | 0x00000200  # DETACHED_PROCESS | NEW_PROCESS_GROUP
    else:
        kwargs["start_new_session"] = True
    subprocess.Popen(argumenti, **kwargs)


# Šta da se uradi kad se program zatvori (baza je tada već zatvorena)
_posle_zatvaranja: List[Callable[[], None]] = []


def izvrsi_posle_zatvaranja() -> None:
    while _posle_zatvaranja:
        _posle_zatvaranja.pop(0)()


def zameni_exe(trenutni: str, novi: str) -> str:
    """Portable: ``trenutni`` → ``trenutni.stari``, ``novi`` → ``trenutni``.

    Vraća putanju starog fajla. Ako bilo šta ne uspe, vraća sve kako je bilo.
    """
    stari = trenutni + NASTAVAK_STAROG
    if os.path.exists(stari):
        os.remove(stari)
    os.replace(trenutni, stari)
    try:
        os.replace(novi, trenutni)
    except OSError:
        os.replace(stari, trenutni)
        raise
    return stari


def pocisti_staru_verziju(pokusaja: int = 30) -> None:
    """Briše ``*.stari`` od prethodnog ažuriranja (u pozadini, dok se stari ne ugasi)."""
    if vrsta_programa() != "portable":
        return
    stari = os.path.abspath(sys.executable) + NASTAVAK_STAROG
    if not os.path.exists(stari):
        return
    import threading
    import time

    def brisi() -> None:
        for _ in range(pokusaja):
            try:
                os.remove(stari)
                return
            except FileNotFoundError:
                return
            except OSError:
                time.sleep(1)

    threading.Thread(target=brisi, daemon=True).start()


def folder_za_preuzimanje(vrsta: str) -> str:
    """Portable: pored .exe (ista particija, da zamena bude trenutna). Ostalo: temp."""
    if vrsta == "portable":
        return os.path.dirname(os.path.abspath(sys.executable))
    return tempfile.mkdtemp(prefix="opps_azuriranje_")


def mac_aplikacija_putanja() -> str:
    """…/OPPS Generator.app (iz …/OPPS Generator.app/Contents/MacOS/OPPS Generator)."""
    p = os.path.abspath(sys.executable)
    return p[:p.index(".app/Contents/") + 4]


def mac_skripta(stara_app: str, nova_app: str, pid: int) -> str:
    """Shell skripta: sačeka da se program zatvori, zameni .app i pokrene je."""
    import shlex
    s, n = shlex.quote(stara_app), shlex.quote(nova_app)
    return ("#!/bin/sh\n"
            "while kill -0 %d 2>/dev/null; do sleep 0.5; done\n"
            "rm -rf %s.stari\n"
            "mv %s %s.stari && mv %s %s || { mv %s.stari %s; open %s; exit 1; }\n"
            "rm -rf %s.stari\n"
            "xattr -dr com.apple.quarantine %s 2>/dev/null\n"
            "open %s\n" % (pid, s, s, s, n, s, s, s, s, s, s, s))


def pripremi(izdanje: Dict[str, Any], putanja: str, vrsta: str) -> None:
    """Posle uspešnog preuzimanja: zameni/zakaži pokretanje nove verzije.

    Program posle ovoga treba odmah zatvoriti (``izvrsi_posle_zatvaranja``
    se poziva kad je baza zatvorena).
    """
    if vrsta == "portable":
        trenutni = os.path.abspath(sys.executable)
        zameni_exe(trenutni, putanja)
        _posle_zatvaranja.append(lambda: _pokreni_odvojeno([trenutni, "--azurirano"]))
    elif vrsta == "instaliran":
        _posle_zatvaranja.append(lambda: _pokreni_odvojeno(
            [putanja, "/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART",
             "/CLOSEAPPLICATIONS", "/CURRENTUSER"]))
    elif vrsta == "mac":
        folder = os.path.dirname(putanja)
        raspakovano = os.path.join(folder, "nova")
        subprocess.run(["ditto", "-x", "-k", putanja, raspakovano], check=True,
                       capture_output=True, timeout=300)
        nova = os.path.join(raspakovano, "OPPS Generator.app")
        if not os.path.isdir(nova):
            raise ValueError("U skinutom fajlu nema aplikacije OPPS Generator.app.")
        skripta = os.path.join(folder, "zameni.sh")
        with open(skripta, "w", encoding="utf-8") as f:
            f.write(mac_skripta(mac_aplikacija_putanja(), nova, os.getpid()))
        os.chmod(skripta, 0o755)
        _posle_zatvaranja.append(lambda: _pokreni_odvojeno(["/bin/sh", skripta]))
    else:
        raise ValueError("Ova vrsta programa se ne ažurira automatski.")


def moze_da_pise(vrsta: str) -> Optional[str]:
    """None ako zamena može; inače objašnjenje zašto ne."""
    if vrsta == "portable":
        folder = os.path.dirname(os.path.abspath(sys.executable))
    elif vrsta == "mac":
        folder = os.path.dirname(mac_aplikacija_putanja())
    else:
        return None
    if not os.access(folder, os.W_OK):
        return ("Program nema dozvolu da piše u folder:\n%s\n\nPremestite program u svoj "
                "folder (npr. Dokumenti) ili skinite novu verziju ručno." % folder)
    return None
