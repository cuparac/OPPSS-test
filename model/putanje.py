"""Putanje do foldera sa podacima, backup-om i zvaničnom XSD šemom.

Ranije su se baza, backup i log tražili u *trenutnom* folderu (CWD). Kad se
program pokrene iz prečice ili iz drugog foldera, otvarala se nova prazna baza
i izgledalo je kao da su podaci nestali. Sada su sve putanje vezane za folder
u kom se nalazi sam program (ili .exe).
"""

from __future__ import annotations

import os
import sys

# Za testove: folder sa podacima može da se zada spolja.
_ENV_PODACI = "OPPS_PODACI"


def _mac_aplikacija() -> bool:
    """True kad program radi kao spakovana Mac aplikacija (.app)."""
    return (getattr(sys, "frozen", False) and sys.platform == "darwin"
            and ".app/Contents/" in os.path.abspath(sys.executable))


def _prenesi_iz_documents(novi: str) -> None:
    """v17.2 je na Mac-u čuvao podatke u ~/Documents/OPPS Generator.

    Prvi put kad se pokrene novija verzija, podaci se KOPIRAJU u novi folder.
    Stari folder ostaje netaknut (uz belešku), da ništa ne može da se izgubi.
    """
    import shutil
    stari = os.path.join(os.path.expanduser("~"), "Documents", "OPPS Generator")
    if not os.path.isfile(os.path.join(stari, "podaci", "opps.db")):
        return
    try:
        shutil.copytree(stari, novi)
        with open(os.path.join(stari, "PROCITAJ - podaci su preneti.txt"), "w",
                  encoding="utf-8") as f:
            f.write("OPPS Generator od verzije 17.3 čuva podatke u:\n%s\n\n"
                    "Ovaj folder je stara kopija. Kad proverite da je sve na mestu,\n"
                    "možete ga obrisati.\n" % novi)
    except OSError:
        shutil.rmtree(novi, ignore_errors=True)


def folder_programa() -> str:
    """Folder "programa": tu su ``podaci``, ``prijave`` i eventualna nova ``opps.xsd``.

    - Windows .exe: folder u kome je .exe
    - Windows instalirana verzija: ``Dokumenti\\OPPS Generator``
    - Mac aplikacija (.app): ``~/Library/Application Support/OPPS Generator``
      — skriveni sistemski folder za podatke aplikacija. U samu aplikaciju se
      ne piše: kvari potpis (macOS je onda ne pokreće) i podaci bi nestali
      pri zameni aplikacije novom verzijom.
    - izvorni kod: folder projekta
    """
    if _mac_aplikacija():
        putanja = os.path.join(os.path.expanduser("~"), "Library", "Application Support",
                               "OPPS Generator")
        if not os.path.isdir(putanja):
            _prenesi_iz_documents(putanja)
        os.makedirs(putanja, exist_ok=True)
        return putanja
    if instalirana_verzija():
        putanja = os.path.join(folder_dokumenata(), "OPPS Generator")
        os.makedirs(putanja, exist_ok=True)
        return putanja
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


# Installer (Inno Setup) stavlja ovaj fajl pored .exe. Portable .exe ga nema.
OZNAKA_INSTALACIJE = "instalirano.txt"


def folder_exe() -> str:
    """Folder u kome je pokrenuti program (.exe ili izvorni kod)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def instalirana_verzija() -> bool:
    """True za Windows verziju instaliranu preko installer-a.

    Instalirani program je u ``AppData\\Local\\Programs`` i tamo se ne drže
    podaci (installer pri ažuriranju/deinstalaciji menja taj folder), pa
    podaci idu u ``Dokumenti\\OPPS Generator``.
    """
    return (getattr(sys, "frozen", False) and sys.platform == "win32"
            and os.path.isfile(os.path.join(folder_exe(), OZNAKA_INSTALACIJE)))


def folder_dokumenata() -> str:
    """Pravi folder „Dokumenti“ (i kad ga je OneDrive premestio)."""
    if sys.platform == "win32":
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            # CSIDL_PERSONAL = 5 (Moji dokumenti)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:
                return buf.value
        except Exception:  # noqa: BLE001
            pass
    return os.path.join(os.path.expanduser("~"), "Documents")


def putanja_ikone(ime: str = "ikona.png") -> str:
    """PNG ikonica (spakovana uz program ili iz ``ikone/`` u projektu).

    ``ikona.png`` (256 px) je ikonica prozora, ``ikona_96.png`` sličica u „O aplikaciji“.
    """
    baza = getattr(sys, "_MEIPASS", None)
    if baza and os.path.isfile(os.path.join(baza, ime)):
        return os.path.join(baza, ime)
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "ikone", ime)


def folder_podataka() -> str:
    """Folder sa bazom (``<program>/podaci``); kreira se ako ne postoji."""
    putanja = os.environ.get(_ENV_PODACI) or os.path.join(folder_programa(), "podaci")
    os.makedirs(putanja, exist_ok=True)
    return putanja


def folder_backupa() -> str:
    """Folder sa automatskim backup-ovima (``podaci/backup``)."""
    putanja = os.path.join(folder_podataka(), "backup")
    os.makedirs(putanja, exist_ok=True)
    return putanja


def putanja_baze() -> str:
    """Putanja do jedine baze ``opps.db``."""
    return os.path.join(folder_podataka(), "opps.db")


def putanja_loga() -> str:
    """Putanja do log fajla."""
    return os.path.join(folder_podataka(), "opps_generator.log")


def putanja_xsd() -> str:
    """Putanja do zvanične XSD šeme ``opps.xsd``.

    U .exe verziji (PyInstaller) šema je spakovana uz program
    (``--add-data opps.xsd``) i nalazi se u ``sys._MEIPASS``. Ako pored .exe
    postoji novija ``opps.xsd``, ona ima prednost (lako se zameni kad Poreska
    uprava objavi novu verziju).
    """
    pored_programa = os.path.join(folder_programa(), "opps.xsd")
    if os.path.exists(pored_programa):
        return pored_programa
    spakovana = os.path.join(getattr(sys, "_MEIPASS", folder_programa()), "opps.xsd")
    return spakovana
