"""Uvoz iz Excel-a (.xlsx, .xls) i CSV-a, izvoz u Excel i prazan šablon.

Excel pravi tipične probleme koje ovde ispravljamo:

- JMBG/PIB/telefon upisan kao BROJ gubi nulu na početku
  (0101990710008 → 101990710008, 0601234567 → 601234567)
- datumi su prave Excel datumske vrednosti, ne tekst
- iznos je decimalni broj (1500.0)

Zaglavlja kolona mogu biti tehnička (``identifikator``) ili čitljiva
(``JMBG/PIB/EBS``, ``Ime i prezime / Naziv``...), sa ili bez naših slova.
"""

from __future__ import annotations

import datetime
import os
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

from .pismo import u_latinicu
from .validacije import DUZINA_IDENTIFIKATORA, VRSTE_IDENTIFIKATORA, VRSTE_PROMETA

KOLONE: List[Tuple[str, str]] = [
    ("vrsta_prometa", "Vrsta prometa (1 = poljoprivreda, 2 = sekundarne sirovine)"),
    ("vrsta_identifikatora", "Vrsta identifikatora (JMBG, PIB ili EBS)"),
    ("identifikator", "JMBG / PIB / EBS"),
    ("ime_naziv", "Ime i prezime / Naziv"),
    ("opstina", "Opština"),
    ("adresa", "Adresa"),
    ("email_osobe", "E-pošta (nije obavezno)"),
    ("telefon", "Telefon"),
    ("broj_gazdinstva", "Broj gazdinstva (nije obavezno)"),
    ("naziv_gazdinstva", "Naziv gazdinstva (nije obavezno)"),
    ("datum", "Datum od"),
    ("datum_do", "Datum do"),
    ("iznos_prometa", "Iznos (RSD, ceo broj)"),
]

_ALIJASI: Dict[str, List[str]] = {
    "vrsta_prometa": ["vrsta prometa"],
    "vrsta_identifikatora": ["vrsta identifikatora", "tip identifikatora", "vrsta id"],
    "identifikator": ["jmbg / pib / ebs", "jmbg/pib/ebs", "jmbg pib ebs", "jmbg", "pib",
                      "identifikator izvrsioca"],
    "ime_naziv": ["ime i prezime / naziv", "ime i prezime/naziv", "ime i prezime", "ime / naziv",
                  "ime/naziv", "naziv", "ime"],
    "opstina": ["opstina prebivalista", "opstina"],
    "adresa": ["adresa"],
    "email_osobe": ["e-posta", "eposta", "email", "e-mail", "elektronska adresa", "email osobe"],
    "telefon": ["telefon", "broj telefona", "tel"],
    "broj_gazdinstva": ["broj gazdinstva", "broj poljoprivrednog gazdinstva", "bpg"],
    "naziv_gazdinstva": ["naziv gazdinstva", "naziv poljoprivrednog gazdinstva"],
    "datum": ["datum od", "datum_od", "datumod", "od"],
    "datum_do": ["datum do", "datumdo", "do"],
    "iznos_prometa": ["iznos prometa", "iznos", "iznos rsd"],
}

NEOBAVEZNE = ("email_osobe", "broj_gazdinstva", "naziv_gazdinstva")


def _bez_kvacica(t: str) -> str:
    t = u_latinicu(t).replace("đ", "dj").replace("Đ", "Dj")
    return "".join(c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c))


def _kljuc_zaglavlja(naslov: Any) -> Optional[str]:
    """Naslov kolone → interni ključ (None ako kolona nije poznata)."""
    if naslov is None:
        return None
    t = _bez_kvacica(str(naslov)).strip().lower()
    t = t.split("(")[0].strip().replace("_", " ")
    t = " ".join(t.split())
    for kljuc, alijasi in _ALIJASI.items():
        if t == kljuc.replace("_", " ") or t in alijasi:
            return kljuc
    return None


def mapiraj_zaglavlje(naslovi: List[Any]) -> Tuple[Dict[int, str], List[str]]:
    """Vraća ({indeks_kolone: ključ}, [obavezne kolone koje nedostaju])."""
    mapa: Dict[int, str] = {}
    for i, n in enumerate(naslovi):
        k = _kljuc_zaglavlja(n)
        if k and k not in mapa.values():
            mapa[i] = k
    nedostaju = [k for k, _ in KOLONE if k not in mapa.values() and k not in NEOBAVEZNE]
    return mapa, nedostaju


def _broj_bez_decimala(v: float) -> Optional[str]:
    return str(int(v)) if float(v).is_integer() else None


def normalizuj_red(red: Dict[str, Any], brojcane: Optional[set] = None) -> Dict[str, Any]:
    """Pretvara vrednosti iz tabele u oblik koji očekuje provera unosa.

    ``brojcane`` = ključevi čija je ćelija u Excel-u bila BROJ (tu je nula na
    početku možda izgubljena).
    """
    brojcane = brojcane or set()
    r: Dict[str, Any] = {}
    for k, v in red.items():
        if isinstance(v, (datetime.datetime, datetime.date)):
            v = v.strftime("%d.%m.%Y")
        elif isinstance(v, float):
            v = _broj_bez_decimala(v) or repr(v).replace(".", ",")
        elif v is None:
            v = ""
        r[k] = str(v).strip()

    # Vrsta prometa i identifikatora mogu biti i rečima
    vp = _bez_kvacica(r.get("vrsta_prometa", "")).lower()
    if vp and vp not in VRSTE_PROMETA:
        if vp.startswith("polj"):
            r["vrsta_prometa"] = "1"
        elif vp.startswith("sek") or "sirovin" in vp:
            r["vrsta_prometa"] = "2"
    vi = u_latinicu(r.get("vrsta_identifikatora", "")).upper()
    if vi and vi not in VRSTE_IDENTIFIKATORA:
        obrnuto = {v.upper(): k for k, v in VRSTE_IDENTIFIKATORA.items()}
        if vi in obrnuto:
            r["vrsta_identifikatora"] = obrnuto[vi]

    # Nula na početku koju je Excel obrisao
    ident = r.get("identifikator", "")
    duzina = DUZINA_IDENTIFIKATORA.get(r.get("vrsta_identifikatora", ""))
    if "identifikator" in brojcane and duzina and ident.isdigit() and len(ident) < duzina:
        r["identifikator"] = ident.zfill(duzina)
    tel = r.get("telefon", "")
    if "telefon" in brojcane and tel.isdigit() and not tel.startswith(("0", "381")):
        r["telefon"] = "0" + tel
    return r


def _redovi_xlsx(putanja: str) -> List[Tuple[int, List[Any], List[bool]]]:
    from openpyxl import load_workbook
    wb = load_workbook(putanja, read_only=True, data_only=True)
    try:
        ws = wb.worksheets[0]
        izlaz = []
        for i, red in enumerate(ws.iter_rows(), start=1):
            vrednosti = [c.value for c in red]
            brojevi = [isinstance(c.value, (int, float)) and not isinstance(c.value, bool)
                       for c in red]
            izlaz.append((i, vrednosti, brojevi))
        return izlaz
    finally:
        wb.close()


def _redovi_xls(putanja: str) -> List[Tuple[int, List[Any], List[bool]]]:
    import xlrd
    wb = xlrd.open_workbook(putanja)
    ws = wb.sheet_by_index(0)
    izlaz = []
    for i in range(ws.nrows):
        vrednosti, brojevi = [], []
        for c in ws.row(i):
            if c.ctype == xlrd.XL_CELL_DATE:
                vrednosti.append(xlrd.xldate_as_datetime(c.value, wb.datemode))
                brojevi.append(False)
            elif c.ctype == xlrd.XL_CELL_NUMBER:
                vrednosti.append(float(c.value))
                brojevi.append(True)
            elif c.ctype in (xlrd.XL_CELL_EMPTY, xlrd.XL_CELL_BLANK):
                vrednosti.append(None)
                brojevi.append(False)
            else:
                vrednosti.append(c.value)
                brojevi.append(False)
        izlaz.append((i + 1, vrednosti, brojevi))
    return izlaz


class GreskaTabele(Exception):
    """Fajl nema ispravno zaglavlje."""


def procitaj_excel(putanja: str) -> List[Tuple[str, Dict[str, Any]]]:
    """Čita prvi list .xlsx/.xls fajla u listu (oznaka_reda, podaci).

    Zaglavlje je prvi red koji ima poznate kolone (iznad njega sme biti naslov).
    Prazni redovi se preskaču.
    """
    ext = os.path.splitext(putanja)[1].lower()
    redovi = _redovi_xls(putanja) if ext == ".xls" else _redovi_xlsx(putanja)
    mapa: Dict[int, str] = {}
    nedostaju: List[str] = []
    pocetak = None
    for idx, (_, vrednosti, _) in enumerate(redovi[:10]):
        m, n = mapiraj_zaglavlje(vrednosti)
        if len(m) >= 5:
            mapa, nedostaju, pocetak = m, n, idx + 1
            break
    if pocetak is None:
        raise GreskaTabele("U prvih 10 redova nije pronađeno zaglavlje sa nazivima kolona "
                           "(npr. „JMBG / PIB / EBS“, „Ime i prezime / Naziv“, „Datum od“...). "
                           "Napravite fajl iz šablona: Datoteka → Prazan Excel šablon za uvoz.")
    if nedostaju:
        nazivi = dict(KOLONE)
        raise GreskaTabele("Nedostaju obavezne kolone: " + ", ".join(nazivi[k] for k in nedostaju))
    rezultat = []
    for broj_reda, vrednosti, brojevi in redovi[pocetak:]:
        if all(v is None or str(v).strip() == "" for v in vrednosti):
            continue
        red = {k: (vrednosti[i] if i < len(vrednosti) else None) for i, k in mapa.items()}
        brojcane = {k for i, k in mapa.items() if i < len(brojevi) and brojevi[i]}
        for k in NEOBAVEZNE:
            red.setdefault(k, "")
        rezultat.append(("Red %d" % broj_reda, normalizuj_red(red, brojcane)))
    return rezultat


# ---------------------------------------------------------------------------
# Izvoz u Excel i prazan šablon
# ---------------------------------------------------------------------------
def _nova_sveska(redovi: List[Dict[str, Any]], naslov_lista: str):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = naslov_lista
    ws.append([naziv for _, naziv in KOLONE])
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDEBF7")
        c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.row_dimensions[1].height = 45
    ws.freeze_panes = "A2"
    sirine = [16, 18, 16, 26, 16, 24, 22, 14, 16, 22, 12, 12, 14]
    tekst_kolone = {"identifikator", "telefon", "broj_gazdinstva", "vrsta_prometa",
                    "vrsta_identifikatora"}
    for i, ((k, _), s) in enumerate(zip(KOLONE, sirine), start=1):
        slovo = ws.cell(row=1, column=i).column_letter
        ws.column_dimensions[slovo].width = s
    for o in redovi:
        red = []
        for k, _ in KOLONE:
            v = o.get(k, "")
            if k in ("datum", "datum_do") and v:
                v = datetime.date.fromisoformat(v)
            elif k == "vrsta_identifikatora":
                v = VRSTE_IDENTIFIKATORA.get(str(v), v)
            red.append(v)
        ws.append(red)
    # Tekstualni format da Excel ne briše nulu na početku (i za nove redove)
    poslednji = max(ws.max_row, 1000)
    for i, (k, _) in enumerate(KOLONE, start=1):
        for r in range(2, poslednji + 1):
            c = ws.cell(row=r, column=i)
            if k in tekst_kolone:
                c.number_format = "@"
                if c.value is not None:
                    c.value = str(c.value)
            elif k in ("datum", "datum_do"):
                c.number_format = "DD.MM.YYYY"
            elif k == "iznos_prometa":
                c.number_format = "#,##0"
    return wb


def izvezi_xlsx(redovi: List[Dict[str, Any]], putanja: str) -> int:
    """Izvoz unosa u .xlsx (može ponovo da se uveze)."""
    wb = _nova_sveska(redovi, "Unosi")
    wb.save(putanja)
    return len(redovi)


def napravi_sablon_xlsx(putanja: str) -> None:
    """Prazan šablon za uvoz + list sa uputstvom i primerom."""
    wb = _nova_sveska([], "Unosi")
    up = wb.create_sheet("Uputstvo")
    linije = [
        "Kako se popunjava",
        "",
        "Popunjavajte list „Unosi“, od 2. reda naniže. Ne menjajte prvi red (nazive kolona).",
        "Vrsta prometa: 1 = poljoprivredni proizvodi/usluge, 2 = sekundarne sirovine.",
        "Vrsta identifikatora: JMBG, PIB ili EBS.",
        "JMBG ima 13 cifara, PIB 9. Kolona je tekstualna, pa se nula na početku ne gubi.",
        "Datumi: npr. 01.05.2026 — moraju biti u godini prijave.",
        "Iznos: ceo broj u dinarima, bez decimala.",
        "E-pošta i podaci o gazdinstvu nisu obavezni.",
        "",
        "Primer jednog reda:",
    ]
    for t in linije:
        up.append([t])
    up.append([n for _, n in KOLONE])
    up.append(["1", "JMBG", "0101990710008", "Petar Petrović", "Novi Sad", "Glavna 1", "",
               "0601234567", "", "", "01.05.2026", "02.05.2026", 15000])
    up.column_dimensions["A"].width = 60
    wb.save(putanja)


def izvezi_pregled_osoba(osobe: List[Dict[str, Any]], putanja: str) -> int:
    """Pregled po osobi (po JMBG/PIB/EBS) u .xlsx."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Po osobi"
    ws.append(["JMBG / PIB / EBS", "Vrsta", "Ime i prezime / naziv", "Opština", "Broj unosa",
               "Ukupan iznos (RSD)", "Prvi datum", "Poslednji datum", "Napomena"])
    for c in ws[1]:
        c.font = Font(bold=True)
        c.fill = PatternFill("solid", fgColor="DDEBF7")
    ws.freeze_panes = "A2"
    for o in osobe:
        napomena = ("Različita imena: " + ", ".join(o["imena"])) if len(o["imena"]) > 1 else ""
        ws.append([o["identifikator"], VRSTE_IDENTIFIKATORA.get(str(o["vrsta_identifikatora"]), ""),
                   o["ime_naziv"], o["opstina"], o["broj"], o["iznos"],
                   datetime.date.fromisoformat(o["prvi"]) if o["prvi"] else None,
                   datetime.date.fromisoformat(o["poslednji"]) if o["poslednji"] else None,
                   napomena])
    for red in ws.iter_rows(min_row=2):
        red[0].number_format = "@"
        red[5].number_format = "#,##0"
        red[6].number_format = red[7].number_format = "DD.MM.YYYY"
    for slovo, sirina in zip("ABCDEFGHI", (18, 8, 30, 18, 11, 18, 12, 14, 40)):
        ws.column_dimensions[slovo].width = sirina
    wb.save(putanja)
    return len(osobe)
