"""XML (ePorezi), HTML i PDF izveštaji za OPPSS Generator.

XML se pravi tačno po zvaničnoj šemi ``opps.xsd`` (nazivi i redosled polja,
``RedniBroj``, izostavljena prazna neobavezna polja) i pre snimanja se proverava
protiv te šeme. Ako bilo šta ne valja, XML se NE pravi, a korisnik dobija spisak
grešaka sa rednim brojem i imenom unosa.
"""

from __future__ import annotations

import html
import logging
import os
from typing import Any, Dict, List, Optional, Tuple

from lxml import etree

from .database import Database, normalizuj_unos
from .validacije import (VRSTE_PROMETA, get_xsd_schema, proveri_podnosioca,
                         proveri_unos, datum_za_prikaz)

logger = logging.getLogger(__name__)

NS = "http://pid.purs.gov.rs"

# Redosled i nazivi elemenata u PodaciOPrometu (opps.xsd, P.8–P.20):
# (element, ključ u bazi, obavezan)
POLJA_PROMETA: List[Tuple[str, str, bool]] = [
    ("VrstaPrometa", "vrsta_prometa", True),
    ("VrstaIdentifikatora", "vrsta_identifikatora", True),
    ("IdentifikatorIzvrsiocaPrometa", "identifikator", True),
    ("ImePrezimeNaziv", "ime_naziv", True),
    ("OpstinaPrebivalista", "opstina", True),
    ("Adresa", "adresa", True),
    ("ElektronskaAdresa", "email_osobe", False),
    ("Telefon", "telefon", True),
    ("BrojPoljoprivrednogGazdinstva", "broj_gazdinstva", False),
    ("NazivPoljoprivrednogGazdinstva", "naziv_gazdinstva", False),
    ("IznosPrometa", "iznos_prometa", True),
    ("DatumOd", "datum", True),
    ("DatumDo", "datum_do", True),
]

# Nazivi elemenata kako ih vidi korisnik (za poruke o greškama)
NAZIVI_POLJA = {
    "PIBJMBG": "PIB/JMBG podnosioca", "EPostaPodnosioca": "e-pošta podnosioca",
    "TelefonPodnosioca": "telefon podnosioca", "JMBGPodnosioca": "JMBG podnosioca",
    "RedniBroj": "redni broj", "VrstaPrometa": "vrsta prometa",
    "VrstaIdentifikatora": "vrsta identifikatora",
    "IdentifikatorIzvrsiocaPrometa": "JMBG/PIB/EBS", "ImePrezimeNaziv": "ime i prezime / naziv",
    "OpstinaPrebivalista": "opština", "Adresa": "adresa", "ElektronskaAdresa": "e-pošta",
    "Telefon": "telefon", "BrojPoljoprivrednogGazdinstva": "broj gazdinstva",
    "NazivPoljoprivrednogGazdinstva": "naziv gazdinstva", "IznosPrometa": "iznos prometa",
    "DatumOd": "datum OD", "DatumDo": "datum DO",
}


class GreskaPrijave(Exception):
    """XML nije napravljen; ``greske`` je spisak poruka za korisnika."""

    def __init__(self, greske: List[str]) -> None:
        super().__init__("\n".join(greske))
        self.greske = greske


def _opis_unosa(rb: int, o: Dict[str, Any]) -> str:
    return "Unos br. %d (%s, %s)" % (rb, o.get("ime_naziv") or "bez imena", o.get("identifikator") or "?")


def _el(roditelj: etree._Element, ime: str, tekst: Any) -> etree._Element:
    e = etree.SubElement(roditelj, "{%s}%s" % (NS, ime))
    e.text = str(tekst)
    return e


def napravi_xml_stablo(podnosilac: Dict[str, Any], unosi: List[Dict[str, Any]],
                       godina: str) -> etree._Element:
    """Pravi XML stablo po zvaničnoj šemi (bez provere)."""
    root = etree.Element("{%s}PoreskaDeklaracija" % NS, nsmap={None: NS})
    prijava = etree.SubElement(root, "{%s}OPPPSSPrijava" % NS)
    podaci = etree.SubElement(prijava, "{%s}PodaciOPrijavi" % NS)

    obrazac = etree.SubElement(podaci, "{%s}PodaciOObrascu" % NS)
    _el(obrazac, "PoreskiPeriod", godina)

    pod = etree.SubElement(podaci, "{%s}PodaciOPodnosiocu" % NS)
    _el(pod, "PIBJMBG", (podnosilac.get("pib_jmbg") or "").strip())
    _el(pod, "EPostaPodnosioca", (podnosilac.get("email") or "").strip())
    _el(pod, "TelefonPodnosioca", (podnosilac.get("telefon") or "").strip())
    _el(pod, "JMBGPodnosioca", (podnosilac.get("jmbg") or "").strip())

    for rb, sirov in enumerate(unosi, start=1):
        o = normalizuj_unos(sirov)
        promet = etree.SubElement(podaci, "{%s}PodaciOPrometu" % NS)
        _el(promet, "RedniBroj", rb)
        for element, kljuc, obavezan in POLJA_PROMETA:
            vrednost = o.get(kljuc, "")
            if vrednost == "" and not obavezan:
                continue  # prazna neobavezna polja se izostavljaju (šema ne dozvoljava prazna)
            _el(promet, element, vrednost)
    return root


def _greske_seme(root: etree._Element, unosi: List[Dict[str, Any]]) -> List[str]:
    """Proverava stablo protiv opps.xsd i prevodi greške u razumljive poruke."""
    schema = get_xsd_schema()
    # Ponovno parsiranje daje brojeve linija, pa se greška vezuje za unos.
    tekst = etree.tostring(root, pretty_print=True)
    doc = etree.fromstring(tekst)
    if schema.validate(doc):
        return []

    prometi = doc.findall("{%s}OPPPSSPrijava/{%s}PodaciOPrijavi/{%s}PodaciOPrometu" % (NS, NS, NS))
    pocetci = [(p.sourceline, i) for i, p in enumerate(prometi)]
    poruke: List[str] = []
    for err in schema.error_log:
        indeks: Optional[int] = None
        for linija, i in pocetci:
            if linija <= err.line:
                indeks = i
        elem = err.path.rsplit("}", 1)[-1].split("[")[0] if err.path else ""
        polje = NAZIVI_POLJA.get(elem, elem)
        if indeks is not None and indeks < len(unosi):
            poruke.append("%s — polje „%s“ ne odgovara šemi: %s"
                          % (_opis_unosa(indeks + 1, unosi[indeks]), polje, err.message))
        else:
            poruke.append("Podaci prijave — polje „%s“ ne odgovara šemi: %s" % (polje, err.message))
    return poruke


def generisi_xml(db: Database, godina: Optional[str] = None) -> bytes:
    """Pravi XML prijavu za izabranog podnosioca i godinu.

    Returns:
        XML kao bajtovi (UTF-8, sa XML deklaracijom), spreman za snimanje.

    Raises:
        GreskaPrijave: sa spiskom svih grešaka (podnosilac, unosi, šema).
        FileNotFoundError: ako nema zvanične šeme opps.xsd.
    """
    godina = str(godina or db.godina or "")
    podnosilac = db.ucitaj_podnosioca()
    greske: List[str] = []
    if podnosilac is None or not godina:
        raise GreskaPrijave(["Nije izabran podnosilac i godina."])

    g, _ = proveri_podnosioca(podnosilac)
    greske += ["Podnosilac „%s“: %s" % (podnosilac.get("naziv", ""), x) for x in g]

    unosi = db.ucitaj_ljude()
    if not unosi:
        greske.append("Nema nijednog unosa za %s. godinu — prijava mora imati bar jedan promet." % godina)
    for rb, o in enumerate(unosi, start=1):
        g, _ = proveri_unos(o, godina)
        greske += ["%s: %s" % (_opis_unosa(rb, o), x) for x in g]
    if greske:
        raise GreskaPrijave(greske)

    root = napravi_xml_stablo(podnosilac, unosi, godina)
    greske = _greske_seme(root, unosi)
    if greske:
        raise GreskaPrijave(greske)
    return etree.tostring(root, pretty_print=True, xml_declaration=True, encoding="UTF-8")


# ---------------------------------------------------------------------------
# Uvoz XML prijave (zvanični format; prepoznaje i stari format iz v16)
# ---------------------------------------------------------------------------
_STARI_NAZIVI = {"Identifikator": "identifikator", "ImeNaziv": "ime_naziv", "Opstina": "opstina",
                 "EPosta": "email_osobe", "BrojGazdinstva": "broj_gazdinstva",
                 "NazivGazdinstva": "naziv_gazdinstva", "Datum": "datum"}


def procitaj_xml_prijavu(putanja: str) -> Dict[str, Any]:
    """Čita XML prijavu i vraća {"godina", "podnosilac", "unosi": [(oznaka, podaci)]}.

    Raises:
        ValueError: ako fajl nije OPPS prijava.
    """
    parser = etree.XMLParser(resolve_entities=False, no_network=True)
    root = etree.parse(putanja, parser).getroot()
    if root.tag != "{%s}PoreskaDeklaracija" % NS:
        raise ValueError("Fajl nije OPPS prijava (nema elementa PoreskaDeklaracija).")

    def tekst(el: Optional[etree._Element], ime: str) -> str:
        if el is None:
            return ""
        x = el.find("{%s}%s" % (NS, ime))
        return (x.text or "").strip() if x is not None else ""

    podaci = root.find("{%s}OPPPSSPrijava/{%s}PodaciOPrijavi" % (NS, NS))
    if podaci is None:
        raise ValueError("Fajl nema deo PodaciOPrijavi.")
    obrazac = podaci.find("{%s}PodaciOObrascu" % NS)
    pod = podaci.find("{%s}PodaciOPodnosiocu" % NS)
    rezultat: Dict[str, Any] = {
        "godina": tekst(obrazac, "PoreskiPeriod"),
        "podnosilac": {"pib_jmbg": tekst(pod, "PIBJMBG"), "email": tekst(pod, "EPostaPodnosioca"),
                       "telefon": tekst(pod, "TelefonPodnosioca"), "jmbg": tekst(pod, "JMBGPodnosioca")},
        "unosi": [],
    }
    for i, p in enumerate(podaci.findall("{%s}PodaciOPrometu" % NS), start=1):
        u = {kljuc: tekst(p, element) for element, kljuc, _ in POLJA_PROMETA}
        for stari, kljuc in _STARI_NAZIVI.items():
            if not u.get(kljuc):
                u[kljuc] = tekst(p, stari)
        rb = tekst(p, "RedniBroj") or str(i)
        rezultat["unosi"].append(("Unos br. %s" % rb, u))
    return rezultat


# ---------------------------------------------------------------------------
# HTML izveštaj
# ---------------------------------------------------------------------------
def generisi_html_izvestaj(app: Any, db: Database, godina: Optional[str] = None) -> str:
    """HTML izveštaj za štampu (izabrani podnosilac i godina)."""
    godina = str(godina or db.godina or "")
    ljudi = db.ucitaj_ljude()
    stat = db.statistika()
    p = db.ucitaj_podnosioca() or {}
    esc = lambda v: html.escape(str(v if v is not None else ""))
    fmt = lambda n: format(int(n or 0), ",").replace(",", ".")

    redovi = "".join(
        "<tr><td>%d</td><td>%s</td><td>%s</td><td>%s</td><td>%s</td><td>%s – %s</td>"
        "<td class='br'>%s</td></tr>\n" % (
            i, esc(VRSTE_PROMETA.get(o.get("vrsta_prometa"), "")), esc(o.get("identifikator")),
            esc(o.get("ime_naziv")), esc(o.get("opstina")), esc(datum_za_prikaz(o.get("datum", ""))),
            esc(datum_za_prikaz(o.get("datum_do", ""))), fmt(o.get("iznos_prometa")))
        for i, o in enumerate(ljudi, start=1))

    return """<!DOCTYPE html>
<html lang="sr"><head><meta charset="UTF-8">
<title>OPPS izveštaj %(god)s — %(naziv)s</title>
<style>
 body { font-family: Arial, sans-serif; margin: 20px; }
 table { border-collapse: collapse; width: 100%%; font-size: 13px; }
 th, td { border: 1px solid #ccc; padding: 5px 7px; text-align: left; }
 th { background: #eee; } td.br { text-align: right; }
</style></head><body>
<h1>OPPS izveštaj za %(god)s. godinu</h1>
<p><strong>Podnosilac:</strong> %(naziv)s (%(pib)s)</p>
<p><strong>Ukupno unosa:</strong> %(uk)s &nbsp; <strong>Ukupan iznos:</strong> %(iznos)s RSD</p>
<table><tr><th>R.br</th><th>Vrsta prometa</th><th>JMBG/PIB/EBS</th><th>Ime / naziv</th>
<th>Opština</th><th>Period</th><th>Iznos (RSD)</th></tr>
%(redovi)s</table></body></html>""" % {
        "god": esc(godina), "naziv": esc(p.get("naziv")), "pib": esc(p.get("pib_jmbg")),
        "uk": esc(stat["ukupno"]), "iznos": fmt(stat["ukupan_iznos"]), "redovi": redovi}


def _registruj_font_za_cirilicu() -> Tuple[str, str]:
    """Registruje TrueType font sa ćirilicom i vraća (običan, podebljan) naziv.

    ReportLab-ov ugrađeni ``Helvetica`` nema ćirilične glifove, pa se ćirilica
    ispisuje kao crni kvadratići. Zato se registruje sistemski font koji ima
    punu ćirilicu (DejaVu, Liberation, Noto na Linuxu; Arial/Tahoma/Verdana/
    Calibri na Windowsu; Arial na macOS-u).

    Ako nijedan font nije nađen, generisanje se NE prekida — vraća se
    ``Helvetica`` i ispisuje upozorenje (PDF je izveštaj za štampu, ne ide na
    ePorezi, pa je bolje dati fajl sa kvadratićima nego nikakav).

    Returns:
        Tuple (naziv običnog fonta, naziv podebljanog fonta) za ReportLab.
    """
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    kandidati = [
        # Linux
        ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
         "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
         "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"),
        ("/usr/share/fonts/truetype/freefont/FreeSans.ttf",
         "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"),
        # Windows
        ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf"),
        ("C:/Windows/Fonts/tahoma.ttf", "C:/Windows/Fonts/tahomabd.ttf"),
        ("C:/Windows/Fonts/verdana.ttf", "C:/Windows/Fonts/verdanab.ttf"),
        ("C:/Windows/Fonts/calibri.ttf", "C:/Windows/Fonts/calibrib.ttf"),
        # macOS
        ("/Library/Fonts/Arial.ttf", "/Library/Fonts/Arial Bold.ttf"),
        ("/System/Library/Fonts/Supplemental/Arial.ttf",
         "/System/Library/Fonts/Supplemental/Arial Bold.ttf"),
    ]

    for obican, bold in kandidati:
        if not (os.path.exists(obican) and os.path.exists(bold)):
            continue
        try:
            pdfmetrics.registerFont(TTFont("OPPSSFont", obican))
            pdfmetrics.registerFont(TTFont("OPPSSFont-Bold", bold))
            # Da <b> u Paragraph-u koristi podebljani rez.
            pdfmetrics.registerFontFamily(
                "OPPSSFont", normal="OPPSSFont",
                bold="OPPSSFont-Bold", italic="OPPSSFont", boldItalic="OPPSSFont-Bold")
            return "OPPSSFont", "OPPSSFont-Bold"
        except Exception:
            continue

    logger.warning(
        "Nijedan font sa ćirilicom nije nađen — PDF izveštaj koristi Helvetica "
        "i ćirilica će se prikazati kao kvadratići.")
    return "Helvetica", "Helvetica-Bold"


def generisi_pdf_izvestaj(db: Database, godina: Optional[str], fajl: str) -> None:
    """Generiše pravi PDF izveštaj koristeći ReportLab.

    Args:
        db: Database objekat
        godina: Godina za koju se generiše izveštaj
        fajl: Putanja do PDF fajla
    """
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    godina = str(godina or db.godina or "")
    ljudi = db.ucitaj_ljude()
    stat = db.statistika()
    podnosilac = db.ucitaj_podnosioca() or {}

    font_obican, font_bold = _registruj_font_za_cirilicu()

    doc = SimpleDocTemplate(fajl, pagesize=A4,
                            leftMargin=2*cm, rightMargin=2*cm,
                            topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    # ReportLab-ovi gotovi stilovi koriste Helvetica; prebaci ih na font sa
    # ćirilicom, inače naslov/statistika ostaju kvadratići.
    for naziv_stila in ("Title", "Normal"):
        styles[naziv_stila].fontName = font_obican
    elements = []

    # Naslov
    elements.append(Paragraph(f"OPPS izveštaj za {html.escape(godina)}. godinu", styles['Title']))
    elements.append(Paragraph("<b>Podnosilac:</b> %s (%s)" % (
        html.escape(podnosilac.get("naziv", "")), html.escape(podnosilac.get("pib_jmbg", ""))),
        styles['Normal']))
    elements.append(Spacer(1, 0.5*cm))

    # Statistika
    elements.append(Paragraph(f"<b>Ukupno unosa:</b> {stat['ukupno']}", styles['Normal']))
    elements.append(Paragraph(f"<b>Ukupan iznos:</b> {stat['ukupan_iznos']} RSD", styles['Normal']))
    elements.append(Spacer(1, 0.5*cm))

    # Tabela
    data = [["R.br", "Ime/Naziv", "Opština", "Datum OD", "Iznos"]]
    for rb, osoba in enumerate(ljudi, start=1):
        data.append([
            str(rb),
            str(osoba.get('ime_naziv', '')),
            str(osoba.get('opstina', '')),
            datum_za_prikaz(osoba.get('datum', '')),
            format(int(osoba.get('iznos_prometa') or 0), ",").replace(",", "."),
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4CAF50')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
        ('FONTNAME', (0, 0), (-1, 0), font_bold),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 8),
        ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f2f2f2')),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('FONTNAME', (0, 1), (-1, -1), font_obican),
        ('FONTSIZE', (0, 1), (-1, -1), 9),
        ('TOPPADDING', (0, 1), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 1), (-1, -1), 4),
    ]))
    elements.append(table)

    doc.build(elements)
