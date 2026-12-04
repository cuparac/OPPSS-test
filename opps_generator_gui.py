"""OPPS Generator v17 — ulazna tačka (GUI)."""

from __future__ import annotations

import logging
import sys

if "--samotest" in sys.argv:
    # Samoprovera spakovanog .exe (koristi je GitHub build) — radi u
    # privremenom folderu i ne dira podatke pored programa.
    import samotest
    sys.exit(samotest.pokreni(samotest.putanja_izlaza(sys.argv)))

from model.putanje import putanja_loga

_handleri: list = [logging.FileHandler(putanja_loga(), encoding="utf-8")]
if sys.stderr:  # .exe bez konzole (--windowed) nema stderr
    _handleri.append(logging.StreamHandler())
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    handlers=_handleri,
)


def main() -> None:
    from model.database import Database
    from view.main_window import MainWindow
    from controller import Controller

    from model import azuriranje
    from model.verzija import VERZIJA
    logging.info("OPPS Generator %s pokrenut (%s)", VERZIJA, azuriranje.vrsta_programa())
    azuriranje.pocisti_staru_verziju()
    db = Database()
    view = MainWindow()
    controller = Controller(db, view)
    view.set_controller(controller)
    try:
        view.mainloop()
    finally:
        if db.bilo_izmena:
            db.backup("zatvaranje")   # i u OneDrive/Google Drive, ako je izabran
        db.zatvori()
        azuriranje.izvrsi_posle_zatvaranja()   # automatsko ažuriranje: pokreni novu verziju


if __name__ == "__main__":
    try:
        main()
    except Exception as e:  # greška pri pokretanju — prikaži je, ne nestaj tiho
        logging.exception("Program nije mogao da se pokrene")
        try:
            from tkinter import messagebox
            messagebox.showerror("OPPS Generator", "Program nije mogao da se pokrene:\n\n%s\n\nLog: %s"
                                 % (e, putanja_loga()))
        except Exception:
            pass
        sys.exit(1)
