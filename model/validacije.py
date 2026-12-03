"""Validacije za OPPSS Generator.

Pravila su usklađena sa zvaničnom šemom ``opps.xsd`` (Poreska uprava) i sa
pravilima koja važe pri ručnom unosu na portalu ePorezi:

- e-pošta izvršioca prometa NIJE obavezna (ako je uneta, mora biti ispravna)
- broj i naziv poljoprivrednog gazdinstva NISU obavezni
- e-pošta PODNOSIOCA je obavezna (šema: ``EPostaPodnosioca`` minOccurs=1)
- glavni slučaj su fizička lica (JMBG); PIB i EBS su podržani kao rezerva

Funkcije ``proveri_unos`` i ``proveri_podnosioca`` vraćaju dve liste:
``greske`` (unos se ne može sačuvati / XML se ne može napraviti) i
``upozorenja`` (korisnik može svesno da potvrdi, npr. JMBG sa neispravnom
kontrolnom cifrom).
"""

from __future__ import annotations

import datetime
import re
from typing import Any, Dict, List, Optional, Tuple

from lxml import etree

from .putanje import putanja_xsd

# ---------------------------------------------------------------------------
# Šifarnici (iz opps.xsd)
# ---------------------------------------------------------------------------
VRSTE_PROMETA = {"1": "Poljoprivredni proizvodi/usluge", "2": "Sekundarne sirovine"}
VRSTE_IDENTIFIKATORA = {"1": "JMBG", "0": "PIB", "5": "EBS"}
DUZINA_IDENTIFIKATORA = {"1": 13, "0": 9, "5": 9}

# Dužine polja iz šeme
MAX_STRING = 255            # String255Type
MAX_NAZIV_GAZDINSTVA = 2000  # String2000Type
MAX_EMAIL = 512

# Šablon e-pošte iz zvanične šeme (eMailAdresaType). XSD šabloni su uvek
# "ceo string", pa se ovde koristi fullmatch.
EMAIL_SABLON = re.compile(
    r"[A-Za-z0-9_]+([-+.'][A-Za-z0-9_]+)*@[A-Za-z0-9_]+([-.][A-Za-z0-9_]+)*"
    r"\.[A-Za-z0-9_]+([-.][A-Za-z0-9_]+)*")

# Telefon: u bazu i XML idu samo cifre.
TELEFON_MIN_CIFARA = 6
TELEFON_MAX_CIFARA = 15
TELEFON_DOZVOLJENI_ZNAKOVI = "0123456789 +-/"


# ---------------------------------------------------------------------------
# Pojedinačne provere
# ---------------------------------------------------------------------------
def validan_jmbg(jmbg: str) -> bool:
    """Proverava JMBG (13 cifara, ispravan datum rođenja i kontrolna cifra).

    Za bilo šta što nije 13 cifara vraća False (ranije je bacao izuzetak koji
    niko nije hvatao, pa je čuvanje podnosioca tiho pucalo).
    """
    jmbg = (jmbg or "").strip()
    if len(jmbg) != 13 or not jmbg.isdigit():
        return False

    dan = int(jmbg[0:2])
    mesec = int(jmbg[2:4])
    godina3 = int(jmbg[4:7])
    # 9xx -> 1900-te, 0xx -> 2000-te
    godina = 1000 + godina3 if godina3 >= 800 else 2000 + godina3
    try:
        datetime.date(godina, mesec, dan)
    except ValueError:
        return False

    tezine = [7, 6, 5, 4, 3, 2, 7, 6, 5, 4, 3, 2]
    zbir = sum(int(c) * t for c, t in zip(jmbg[:12], tezine))
    kontrolna = 11 - (zbir % 11)
    if kontrolna > 9:
        kontrolna = 0
    return kontrolna == int(jmbg[12])


def validan_pib(pib: str) -> bool:
    """Proverava PIB (9 cifara, kontrolna cifra po ISO 7064 MOD 11,10)."""
    pib = (pib or "").strip()
    if len(pib) != 9 or not pib.isdigit():
        return False
    ostatak = 10
    for c in pib[:8]:
        ostatak = (ostatak + int(c)) % 10
        if ostatak == 0:
            ostatak = 10
        ostatak = (ostatak * 2) % 11
    kontrolna = (11 - ostatak) % 10
    return kontrolna == int(pib[8])


def validan_ebs(ebs: str) -> bool:
    """EBS: 9 cifara (kontrolni algoritam nije javno definisan)."""
    ebs = (ebs or "").strip()
    return len(ebs) == 9 and ebs.isdigit()


def validan_email(email: str) -> bool:
    """Proverava e-poštu po šablonu iz zvanične šeme."""
    email = (email or "").strip()
    return 3 <= len(email) <= MAX_EMAIL and EMAIL_SABLON.fullmatch(email) is not None


def telefon_cifre(telefon: Any) -> str:
    """Vraća samo cifre iz unetog broja telefona."""
    return "".join(c for c in str(telefon or "") if c in "0123456789")


def telefon_greska(telefon: str) -> Optional[str]:
    """Poruka o grešci za broj telefona, ili None ako je ispravan."""
    cifre = telefon_cifre(telefon)
    if not cifre:
        return "Broj telefona mora sadržati cifre."
    if not TELEFON_MIN_CIFARA <= len(cifre) <= TELEFON_MAX_CIFARA:
        return ("Broj telefona mora imati između %d i %d cifara (uneto: %d)."
                % (TELEFON_MIN_CIFARA, TELEFON_MAX_CIFARA, len(cifre)))
    return None


_HILJADE = re.compile(r"^\d{1,3}([. ]\d{3})+$")


def iznos_u_broj(vrednost: Any) -> Optional[int]:
    """Iznos kao ceo broj ili None.

    Prihvata i zapis sa razdvajanjem hiljada kako ga snima Excel:
    ``1.000``, ``1 000``, ``12.345.678`` (tačka/razmak + tačno tri cifre).
    Decimale (``1000,50``) se NE prihvataju — iznos mora biti ceo broj.
    """
    t = "" if vrednost is None else str(vrednost).strip().replace("\u00a0", " ")
    if _HILJADE.match(t):
        t = t.replace(".", "").replace(" ", "")
    if not t.isdigit():
        return None
    return int(t)


def parsiraj_datum(tekst: str) -> Optional[datetime.date]:
    """Pretvara datum iz bilo kog podržanog formata u ``date``.

    Podržano: ``DD/MM/YYYY``, ``DDMMYYYY``, ``DD.MM.YYYY``, ``DD.MM.YYYY.``, ``YYYY-MM-DD``.
    Vraća None za nemoguć datum (npr. 31/02/2026) ili nepoznat format.
    """
    t = (tekst or "").strip().rstrip(".")
    if len(t) == 8 and t.isdigit():
        t = "%s/%s/%s" % (t[:2], t[2:4], t[4:])   # 01052025 -> 01/05/2025
    for fmt in ("%d/%m/%Y", "%d.%m.%Y", "%Y-%m-%d"):
        try:
            return datetime.datetime.strptime(t, fmt).date()
        except ValueError:
            continue
    return None


def datum_u_iso(tekst: str) -> Optional[str]:
    """Datum u ISO formatu (YYYY-MM-DD) ili None ako nije ispravan."""
    d = parsiraj_datum(tekst)
    return d.isoformat() if d else None


def datum_za_prikaz(iso: str) -> str:
    """ISO datum -> DD/MM/YYYY (za prikaz). Neispravan datum se vraća kakav je."""
    d = parsiraj_datum(iso)
    return d.strftime("%d/%m/%Y") if d else (iso or "")


def konvertuj_datum(t: str) -> str:
    """Zadržano radi kompatibilnosti: ISO <-> DD/MM/YYYY, uz proveru datuma.

    Raises:
        ValueError: ako datum nije ispravan.
    """
    d = parsiraj_datum(t)
    if d is None:
        raise ValueError("Neispravan datum: %s" % t)
    if "-" in t:
        return d.strftime("%d/%m/%Y")
    return d.isoformat()


# ---------------------------------------------------------------------------
# Provera celog unosa i podnosioca
# ---------------------------------------------------------------------------
def _tekst(podaci: Dict[str, Any], kljuc: str) -> str:
    v = podaci.get(kljuc)
    return "" if v is None else str(v).strip()


def proveri_unos(podaci: Dict[str, Any], godina: Optional[str] = None
                 ) -> Tuple[List[str], List[str]]:
    """Proverava jedan unos prometa po pravilima zvanične šeme.

    Args:
        podaci: Rečnik unosa (ključevi kao u bazi; datumi u ISO formatu).
        godina: Ako je zadata, oba datuma moraju biti u toj godini.

    Returns:
        (greske, upozorenja)
    """
    greske: List[str] = []
    upozorenja: List[str] = []

    vrsta = _tekst(podaci, "vrsta_prometa")
    if vrsta not in VRSTE_PROMETA:
        greske.append("Vrsta prometa mora biti 1 ili 2 (uneto: „%s“)." % vrsta)

    vrsta_id = _tekst(podaci, "vrsta_identifikatora")
    ident = _tekst(podaci, "identifikator")
    if vrsta_id not in VRSTE_IDENTIFIKATORA:
        greske.append("Vrsta identifikatora mora biti JMBG, PIB ili EBS.")
    else:
        naziv = VRSTE_IDENTIFIKATORA[vrsta_id]
        duzina = DUZINA_IDENTIFIKATORA[vrsta_id]
        if not ident.isdigit() or len(ident) != duzina:
            poruka = "%s mora imati tačno %d cifara (uneto: „%s“)." % (naziv, duzina, ident)
            if vrsta_id == "1" and ident.isdigit() and len(ident) == 12:
                poruka += " Verovatno je Excel obrisao nulu na početku — u Excel-u kolonu formatirajte kao Text."
            greske.append(poruka)
        elif vrsta_id == "1" and not validan_jmbg(ident):
            upozorenja.append("JMBG %s ne prolazi proveru (datum rođenja ili kontrolna cifra)." % ident)
        elif vrsta_id == "0" and not validan_pib(ident):
            upozorenja.append("PIB %s ne prolazi proveru kontrolne cifre." % ident)

    for kljuc, naziv in (("ime_naziv", "Ime i prezime / naziv"),
                         ("opstina", "Opština"), ("adresa", "Adresa")):
        v = _tekst(podaci, kljuc)
        if not v:
            greske.append("%s je obavezno polje." % naziv)
        elif len(v) > MAX_STRING:
            greske.append("%s može imati najviše %d znakova (uneto %d)." % (naziv, MAX_STRING, len(v)))

    email = _tekst(podaci, "email_osobe")
    if email and not validan_email(email):
        greske.append("E-pošta „%s“ nije ispravna (polje nije obavezno — ostavite ga prazno "
                      "ili unesite ispravnu adresu, bez naših slova i razmaka)." % email)

    tel_greska = telefon_greska(_tekst(podaci, "telefon"))
    if tel_greska:
        greske.append(tel_greska)

    if len(_tekst(podaci, "broj_gazdinstva")) > MAX_STRING:
        greske.append("Broj gazdinstva može imati najviše %d znakova." % MAX_STRING)
    if len(_tekst(podaci, "naziv_gazdinstva")) > MAX_NAZIV_GAZDINSTVA:
        greske.append("Naziv gazdinstva može imati najviše %d znakova." % MAX_NAZIV_GAZDINSTVA)

    d_od = parsiraj_datum(_tekst(podaci, "datum"))
    d_do = parsiraj_datum(_tekst(podaci, "datum_do"))
    if d_od is None:
        greske.append("Datum OD nije ispravan („%s“)." % _tekst(podaci, "datum"))
    if d_do is None:
        greske.append("Datum DO nije ispravan („%s“)." % _tekst(podaci, "datum_do"))
    if d_od and d_do:
        if d_do < d_od:
            greske.append("Datum DO ne može biti pre datuma OD.")
        if godina and (str(d_od.year) != str(godina) or str(d_do.year) != str(godina)):
            greske.append("Datumi moraju biti u %s. godini (uneto: %s – %s)."
                          % (godina, d_od.strftime("%d/%m/%Y"), d_do.strftime("%d/%m/%Y")))

    iznos = podaci.get("iznos_prometa")
    iznos_int = iznos_u_broj(iznos)
    if not iznos_int:
        greske.append("Iznos prometa mora biti pozitivan ceo broj (uneto: „%s“)." % ("" if iznos is None else iznos))

    return greske, upozorenja


def proveri_podnosioca(p: Dict[str, Any]) -> Tuple[List[str], List[str]]:
    """Proverava podatke o podnosiocu (sva polja su obavezna po šemi)."""
    greske: List[str] = []
    upozorenja: List[str] = []

    if not _tekst(p, "naziv"):
        greske.append("Naziv podnosioca je obavezan.")

    pib_jmbg = _tekst(p, "pib_jmbg")
    if not (pib_jmbg.isdigit() and len(pib_jmbg) in (9, 13)):
        greske.append("PIB/JMBG podnosioca mora imati tačno 9 cifara (PIB) ili 13 cifara (JMBG).")
    elif len(pib_jmbg) == 13 and not validan_jmbg(pib_jmbg):
        upozorenja.append("JMBG u polju PIB/JMBG (%s) ne prolazi proveru." % pib_jmbg)
    elif len(pib_jmbg) == 9 and not validan_pib(pib_jmbg):
        upozorenja.append("PIB podnosioca (%s) ne prolazi proveru kontrolne cifre." % pib_jmbg)

    email = _tekst(p, "email")
    if not email:
        greske.append("E-pošta podnosioca je obavezna.")
    elif not validan_email(email):
        greske.append("E-pošta podnosioca „%s“ nije ispravna." % email)

    tel_greska = telefon_greska(_tekst(p, "telefon"))
    if tel_greska:
        greske.append("Telefon podnosioca: " + tel_greska)

    jmbg = _tekst(p, "jmbg")
    if not (jmbg.isdigit() and len(jmbg) == 13):
        greske.append("JMBG podnosioca mora imati tačno 13 cifara.")
    elif not validan_jmbg(jmbg):
        upozorenja.append("JMBG podnosioca (%s) ne prolazi proveru." % jmbg)

    return greske, upozorenja


# ---------------------------------------------------------------------------
# Zvanična XSD šema
# ---------------------------------------------------------------------------
_xsd_cache: Dict[str, etree.XMLSchema] = {}


def get_xsd_schema() -> etree.XMLSchema:
    """Učitava zvaničnu šemu ``opps.xsd``.

    Raises:
        FileNotFoundError: ako šema ne postoji (XML se tada NE pravi — bolje
            nego da se napravi fajl koji portal odbije).
    """
    putanja = putanja_xsd()
    if putanja not in _xsd_cache:
        if not __import__("os").path.exists(putanja):
            raise FileNotFoundError(
                "Nije pronađena zvanična šema opps.xsd.\nOčekivana putanja: %s" % putanja)
        _xsd_cache[putanja] = etree.XMLSchema(etree.parse(putanja))
    return _xsd_cache[putanja]


def resetuj_xsd_cache() -> None:
    """Briše keš šeme (za testove)."""
    _xsd_cache.clear()
