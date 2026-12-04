"""Samoprovera spakovanog programa (.exe): ``OPPS_Generator_v17.exe --samotest``.

Proverava baš ono što može da se pokvari pri pakovanju, a ne vidi se u
testovima koji rade iz izvornog koda:

- da je zvanična šema ``opps.xsd`` spakovana i da se nalazi
- da rade lxml (XML i provera po šemi), sqlite, reportlab (PDF sa ćirilicom)
- da se otvara prozor programa (tkinter) i da se crta tabela
- da li je matplotlib spakovan (grafikoni) — samo informacija

Radi u privremenom folderu (ne pravi ``podaci`` pored .exe). Rezultat upisuje
u fajl (u .exe bez konzole nema ispisa): podrazumevano
``opps_samotest.txt`` u privremenom folderu sistema, ili putanja posle
``--samotest``. Izlazni kod: 0 = sve u redu, 1 = greška.
"""

from __future__ import annotations

import os
import sys
import tempfile
import traceback
from typing import Callable, List, Tuple


def pokreni(izlaz: str) -> int:
    folder = tempfile.mkdtemp(prefix="opps_samotest_")
    os.environ["OPPS_PODACI"] = folder
    rezultati: List[Tuple[str, bool, str]] = []

    def korak(naziv: str, fn: Callable[[], str]) -> None:
        try:
            rezultati.append((naziv, True, fn() or ""))
        except Exception:
            rezultati.append((naziv, False, traceback.format_exc()))

    stanje = {}

    def xsd() -> str:
        from model.putanje import putanja_xsd
        from model.validacije import get_xsd_schema
        p = putanja_xsd()
        if not os.path.exists(p):
            raise FileNotFoundError(p)
        get_xsd_schema()
        return p

    def baza() -> str:
        from model.database import Database
        db = Database(napravi_backup=False)
        pid = db.dodaj_podnosioca({"naziv": "Samotest", "pib_jmbg": "104052135",
                                   "email": "test@primer.rs", "telefon": "0111234567",
                                   "jmbg": "0101990710008"}, godina="2025")
        db.postavi_kontekst(pid, "2025")
        db.dodaj_osobu({"vrsta_prometa": "1", "vrsta_identifikatora": "1",
                        "identifikator": "0101990710008", "ime_naziv": "Đorđe Čučković & sin",
                        "opstina": "Šabac", "adresa": "Žička 5", "email_osobe": "",
                        "telefon": "0601234567", "broj_gazdinstva": "", "naziv_gazdinstva": "",
                        "datum": "01/05/2025", "datum_do": "02/05/2025", "iznos_prometa": "1500"})
        stanje["db"] = db
        return "1 unos"

    def xml() -> str:
        from model.xml_generator import generisi_xml
        x = generisi_xml(stanje["db"])
        if "Čučković".encode("utf-8") not in x:
            raise AssertionError("ćirilica/latinica nije u XML-u")
        return "%d bajtova, prolazi opps.xsd" % len(x)

    def pdf() -> str:
        from model.xml_generator import generisi_pdf_izvestaj
        f = os.path.join(folder, "izvestaj.pdf")
        generisi_pdf_izvestaj(stanje["db"], "2025", f)
        return "%d bajtova" % os.path.getsize(f)

    def prozor() -> str:
        from view.main_window import MainWindow
        from controller import Controller
        view = MainWindow()
        view.controller = Controller(stanje["db"], view)   # bez set_controller: nema dijaloga
        view.db = stanje["db"]
        view.osvezi_sve()
        view.update()
        broj = len(view.tree.get_children())
        view.destroy()
        if broj != 1:
            raise AssertionError("tabela ima %d redova umesto 1" % broj)
        return "tabela: %d red" % broj

    def excel() -> str:
        from model.excel import izvezi_xlsx, procitaj_excel
        import xlrd  # noqa: F401 — stari .xls
        f = os.path.join(folder, "proba.xlsx")
        izvezi_xlsx(stanje["db"].ucitaj_ljude(), f)
        n = len(procitaj_excel(f))
        if n != 1:
            raise AssertionError("pročitano %d redova umesto 1" % n)
        return "izvoz i uvoz .xlsx radi, xlrd spakovan"

    def mreza() -> str:
        # Bez interneta je ovo samo informacija; na GitHub-u (OPPS_SAMOTEST_MREZA=1)
        # mora da prođe — tako se proverava da su sertifikati za https spakovani.
        from model import azuriranje
        nadjena = azuriranje.najnovija_verzija()
        if nadjena:
            return "https radi, poslednja verzija na GitHub-u: %s" % nadjena[0]
        if os.environ.get("OPPS_SAMOTEST_MREZA") == "1":
            raise AssertionError(azuriranje.poslednja_greska)
        return "preskočeno (%s)" % azuriranje.poslednja_greska

    def ikonica() -> str:
        from model.putanje import putanja_ikone
        p = putanja_ikone()
        if not os.path.isfile(p):
            raise AssertionError("nema %s" % p)
        return "%d bajtova" % os.path.getsize(p)

    def grafikoni() -> str:
        try:
            import matplotlib  # noqa: F401
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg  # noqa: F401
            return "matplotlib spakovan"
        except ImportError:
            return "matplotlib NIJE spakovan (tab Grafikoni neće raditi — očekivano za 32-bit)"

    korak("Šema opps.xsd", xsd)
    korak("Ikonica programa", ikonica)
    korak("Baza (sqlite)", baza)
    if "db" in stanje:
        korak("XML prijava (lxml + šema)", xml)
        korak("PDF izveštaj (reportlab)", pdf)
        korak("Excel (openpyxl, xlrd)", excel)
        korak("Prozor programa (tkinter)", prozor)
        stanje["db"].zatvori()
    korak("Grafikoni (matplotlib)", grafikoni)
    korak("Provera nove verzije (https, certifi)", mreza)

    ok = all(r[1] for r in rezultati)
    linije = ["OPPS Generator v17 — samoprovera: %s" % ("SVE U REDU" if ok else "GREŠKA"),
              "Python %s, %d-bit, frozen=%s" % (sys.version.split()[0],
                                                 64 if sys.maxsize > 2**32 else 32,
                                                 getattr(sys, "frozen", False)), ""]
    for naziv, uspeh, info in rezultati:
        linije.append("[%s] %s: %s" % ("OK" if uspeh else "GREŠKA", naziv, info.strip()))
    tekst = "\n".join(linije) + "\n"
    with open(izlaz, "w", encoding="utf-8") as f:
        f.write(tekst)
    if sys.stdout:
        try:
            sys.stdout.write(tekst)
        except Exception:
            pass
    return 0 if ok else 1


def putanja_izlaza(argv: List[str]) -> str:
    i = argv.index("--samotest")
    if i + 1 < len(argv) and not argv[i + 1].startswith("-"):
        return os.path.abspath(argv[i + 1])
    return os.path.join(tempfile.gettempdir(), "opps_samotest.txt")
