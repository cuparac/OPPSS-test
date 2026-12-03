"""OPPS Generator v17 — ulazna tačka (GUI)."""

from __future__ import annotations

import logging
import sys

from model.putanje import putanja_loga

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
    handlers=[logging.FileHandler(putanja_loga(), encoding="utf-8"), logging.StreamHandler()],
)


def main() -> None:
    from model.database import Database
    from view.main_window import MainWindow
    from controller import Controller

    logging.info("OPPS Generator v17 pokrenut")
    db = Database()
    view = MainWindow()
    controller = Controller(db, view)
    view.set_controller(controller)
    try:
        view.mainloop()
    finally:
        db.zatvori()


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
