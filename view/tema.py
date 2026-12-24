"""Izgled programa: svetla i tamna tema (iste na Windows-u i Mac-u).

Osnova je ttk tema „clam“, jer sistemske teme (vista, aqua) ne dozvoljavaju
boju dugmadi. Glavno dugme u prozoru koristi stil ``Glavno.TButton``.
"""

from __future__ import annotations

import sys
import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk
from typing import Dict

SVETLA: Dict[str, str] = {
    "pozadina": "#f6f8fa", "polje": "#ffffff", "tekst": "#1c2733", "sivo": "#5a6877",
    "ivica": "#b4bec9", "dugme": "#ffffff", "dugme_iznad": "#e8eef5", "zaglavlje": "#e3e9ef",
    "red2": "#f1f5f8", "izbor": "#cfe2f8", "izbor_tekst": "#10202f",
    "glavno": "#1463c4", "glavno_iznad": "#0f519f", "neaktivno": "#98a3ae",
    "ok": "#0a6b0a", "greska": "#c0221b", "upozorenje": "#a85500",
}
TAMNA: Dict[str, str] = {
    "pozadina": "#23272c", "polje": "#2d3238", "tekst": "#eef1f4", "sivo": "#a3adb8",
    "ivica": "#505963", "dugme": "#383f47", "dugme_iznad": "#47505a", "zaglavlje": "#3a424b",
    "red2": "#333940", "izbor": "#2b5a92", "izbor_tekst": "#ffffff",
    "glavno": "#2a74d4", "glavno_iznad": "#3d86e4", "neaktivno": "#7c8792",
    "ok": "#6fd08c", "greska": "#ff8f87", "upozorenje": "#ffbd66",
}


def sistem_je_taman(root: tk.Misc) -> bool:
    """Mac: da li je uključen tamni izgled sistema. Drugde: ne."""
    if sys.platform != "darwin":
        return False
    try:
        return bool(root.tk.getboolean(
            root.tk.call("::tk::unsupported::MacWindowStyle", "isdark", root)))
    except (tk.TclError, ValueError):
        return False


def primeni(root: tk.Tk, tamna: bool) -> Dict[str, str]:
    """Postavlja boje svih ttk stilova i običnih tk elemenata; vraća boje teme."""
    b = TAMNA if tamna else SVETLA
    s = ttk.Style(root)
    s.theme_use("clam")
    s.configure(".", background=b["pozadina"], foreground=b["tekst"], fieldbackground=b["polje"],
                bordercolor=b["ivica"], lightcolor=b["pozadina"], darkcolor=b["pozadina"],
                troughcolor=b["pozadina"], insertcolor=b["tekst"], arrowcolor=b["tekst"],
                selectbackground=b["glavno"], selectforeground="#ffffff",
                focuscolor=b["glavno"])
    s.map(".", foreground=[("disabled", b["neaktivno"])])

    s.configure("TButton", background=b["dugme"], lightcolor=b["dugme"], darkcolor=b["dugme"],
                padding=(10, 5), relief="raised", borderwidth=1)
    s.map("TButton", background=[("disabled", b["pozadina"]), ("active", b["dugme_iznad"])],
          lightcolor=[("active", b["dugme_iznad"])], darkcolor=[("active", b["dugme_iznad"])],
          bordercolor=[("focus", b["glavno"])])
    s.configure("Glavno.TButton", background=b["glavno"], foreground="#ffffff",
                bordercolor=b["glavno"], lightcolor=b["glavno"], darkcolor=b["glavno"],
                focuscolor="#ffffff", font=("Segoe UI", 10, "bold"))
    s.map("Glavno.TButton", background=[("active", b["glavno_iznad"])],
          lightcolor=[("active", b["glavno_iznad"])], darkcolor=[("active", b["glavno_iznad"])],
          foreground=[("disabled", b["neaktivno"])])
    # naslov sklopive grupe: dugme bez okvira
    s.configure("Grupa.TButton", background=b["pozadina"], bordercolor=b["pozadina"],
                lightcolor=b["pozadina"], darkcolor=b["pozadina"], anchor="w", padding=(2, 3), relief="flat",
                font=("Segoe UI", 10, "bold"))

    for polje in ("TEntry", "TCombobox", "TSpinbox"):
        s.configure(polje, fieldbackground=b["polje"], foreground=b["tekst"],
                    background=b["dugme"], lightcolor=b["polje"], darkcolor=b["polje"], padding=4)
        s.map(polje, bordercolor=[("focus", b["glavno"])], lightcolor=[("focus", b["glavno"])],
              fieldbackground=[("disabled", b["pozadina"]), ("readonly", b["polje"])],
              foreground=[("disabled", b["neaktivno"]), ("readonly", b["tekst"])],
              selectbackground=[("readonly", b["polje"])],
              selectforeground=[("readonly", b["tekst"])])

    visina = tkfont.nametofont("TkDefaultFont", root=root).metrics("linespace") + 9
    s.configure("Treeview", background=b["polje"], fieldbackground=b["polje"],
                foreground=b["tekst"], rowheight=visina, borderwidth=0)
    s.map("Treeview", background=[("selected", b["izbor"])],
          foreground=[("selected", b["izbor_tekst"])])
    s.configure("Treeview.Heading", background=b["zaglavlje"], foreground=b["tekst"],
                lightcolor=b["zaglavlje"], darkcolor=b["zaglavlje"], relief="flat", padding=(4, 5))
    s.map("Treeview.Heading", background=[("active", b["dugme_iznad"])])

    s.configure("TNotebook", background=b["pozadina"], bordercolor=b["ivica"])
    s.configure("TNotebook.Tab", background=b["pozadina"], foreground=b["sivo"], padding=(12, 5),
                lightcolor=b["pozadina"], bordercolor=b["pozadina"])
    s.map("TNotebook.Tab", background=[("selected", b["polje"])],
          foreground=[("selected", b["tekst"])], lightcolor=[("selected", b["polje"])],
          bordercolor=[("selected", b["ivica"])])
    s.configure("TLabelframe", background=b["pozadina"], bordercolor=b["ivica"])
    s.configure("TLabelframe.Label", background=b["pozadina"], foreground=b["tekst"],
                font=("Segoe UI", 10, "bold"))
    s.configure("TScrollbar", background=b["dugme_iznad"], troughcolor=b["pozadina"],
                bordercolor=b["pozadina"], lightcolor=b["dugme_iznad"], darkcolor=b["dugme_iznad"])
    s.map("TScrollbar", background=[("active", b["ivica"]), ("disabled", b["pozadina"])])
    for izbor in ("TRadiobutton", "TCheckbutton"):
        s.configure(izbor, indicatorbackground=b["polje"], indicatorforeground=b["glavno"])
        s.map(izbor, background=[("active", b["pozadina"])],
              indicatorbackground=[("selected", b["polje"])])
    s.configure("TProgressbar", background=b["glavno"], troughcolor=b["zaglavlje"])

    # Obični tk elementi (prozori, liste, tekst) — važi za one koji se tek otvore
    for sablon, vrednost in (
            ("*Toplevel.background", b["pozadina"]), ("*Canvas.background", b["pozadina"]),
            ("*Text.background", b["polje"]), ("*Text.foreground", b["tekst"]),
            ("*Text.insertBackground", b["tekst"]),
            ("*Listbox.background", b["polje"]), ("*Listbox.foreground", b["tekst"]),
            ("*Listbox.selectBackground", b["glavno"]), ("*Listbox.selectForeground", "#ffffff"),
            ("*TCombobox*Listbox.background", b["polje"]),
            ("*TCombobox*Listbox.foreground", b["tekst"])):
        root.option_add(sablon, vrednost)
    root.configure(background=b["pozadina"])
    return b
