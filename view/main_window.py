"""Glavni prozor OPPSS Generator aplikacije (View layer).

``MainWindow`` sadrži samo GUI (widget-e, tabele, menije). Poslovnu logiku
delegira na ``controller.Controller`` preko tankih metoda koje prosleđuju
korisničke akcije.
"""

from __future__ import annotations

import datetime
import logging
import os
import tkinter as tk
from tkinter import ttk, messagebox
from typing import Any, Dict, Optional

import traceback

from model.verzija import VERZIJA
from model import (DUZINA_IDENTIFIKATORA, VRSTE_IDENTIFIKATORA, VRSTE_PROMETA,
                   datum_za_prikaz, proveri_podnosioca, validan_ebs, validan_jmbg, validan_pib)
from view.widgets import DatumEntry, Kalendar, PoljeSaPredlozima, vezi_samo_cifre_telefon
from view.dialogs import ProzorDuplikata

logger = logging.getLogger(__name__)


class MainWindow(tk.Tk):
    """Glavna aplikacija OPPSS Generator (View).

    Attributes:
        godina: Trenutna godina.
        db: Database objekat (referentna kopija koju održava Controller).
        controller: Controller objekat (postavlja se preko set_controller).
    """

    def _postavi_ikonu(self) -> None:
        """Ikonica prozora (važi i za sve dijaloge). Bez ikonice program radi normalno."""
        try:
            from model.putanje import putanja_ikone
            putanja = putanja_ikone()
            if os.path.isfile(putanja):
                self._ikona = tk.PhotoImage(file=putanja)
                self.iconphoto(True, self._ikona)
        except Exception:  # noqa: BLE001
            logger.debug("Ikonica nije postavljena", exc_info=True)

    def __init__(self) -> None:
        """Inicijalizuje glavnu aplikaciju (samo GUI)."""
        super().__init__()
        self.title("OPPS Generator %s - ePorezi prijava" % VERZIJA)
        self.geometry("1100x720")
        self._postavi_ikonu()

        # Baza dolazi iz Controller-a (set_controller)
        self.db: Any = None
        # Aktivni filter tabele (funkcija red -> bool) ili None
        self.filter: Any = None
        self._podnosioci_lista: list = []

        # Controller se postavlja nakon kreiranja view-a
        self.controller: Optional[Any] = None

        # Sortiranje
        self.sort_column: Optional[str] = None
        self.sort_reverse = False

        self.bind("<Control-n>", lambda e: self.dodaj_osobu())
        self.bind("<Control-d>", lambda e: self.obrisi_osobu())
        self.bind("<Control-g>", lambda e: self.generisi())
        self.bind("<Control-p>", lambda e: self.otvori_podnosioca())
        self.bind("<Control-f>", lambda e: self.pretraga())
        self.bind("<Control-z>", lambda e: self.undo())
        self.bind("<Control-y>", lambda e: self.redo())
        # macOS: uobičajene prečice su Cmd+Z / Cmd+Shift+Z
        self.bind("<Command-z>", lambda e: self.undo())
        self.bind("<Command-Z>", lambda e: self.redo())
        self.bind("<Command-y>", lambda e: self.redo())
        self.bind("<F1>", lambda e: self.prikazi_about())

        # Meni
        meni = tk.Menu(self)
        self.config(menu=meni)

        datoteka_meni = tk.Menu(meni, tearoff=0)
        meni.add_cascade(label="Datoteka", menu=datoteka_meni)
        datoteka_meni.add_command(label="Podaci o podnosiocu (Ctrl+P)", command=self.otvori_podnosioca)
        datoteka_meni.add_separator()
        datoteka_meni.add_command(label="Napravi XML prijavu (Ctrl+G)", command=self.generisi)
        datoteka_meni.add_command(label="Uvezi XML prijavu...", command=self.import_xml)
        datoteka_meni.add_separator()
        datoteka_meni.add_command(label="Uvoz iz Excel-a ili CSV-a...", command=self.import_csv)
        datoteka_meni.add_command(label="Izvoz u Excel (.xlsx)...", command=self.export_xlsx)
        datoteka_meni.add_command(label="Izvoz CSV...", command=self.export_csv)
        datoteka_meni.add_command(label="Prazan Excel šablon za uvoz...", command=self.sablon_xlsx)
        datoteka_meni.add_separator()
        datoteka_meni.add_command(label="Izveštaj (HTML)", command=self.export_html)
        datoteka_meni.add_command(label="PDF izveštaj", command=self.export_pdf)
        datoteka_meni.add_separator()
        datoteka_meni.add_command(label="Gde se čuva backup (OneDrive, Google Drive...)...",
                                  command=self.podesi_backup)
        datoteka_meni.add_command(label="Backup u izabrani folder...", command=self.backup_baze)
        datoteka_meni.add_command(label="Vrati backup...", command=self.vrati_backup)
        datoteka_meni.add_separator()
        datoteka_meni.add_command(label="Izađi", command=self.zatvori_program)

        unos_meni = tk.Menu(meni, tearoff=0)
        meni.add_cascade(label="Unos", menu=unos_meni)
        unos_meni.add_command(label="Dodaj (Ctrl+N)", command=self.dodaj_osobu)
        unos_meni.add_command(label="Izmeni", command=self.izmeni_osobu)
        unos_meni.add_command(label="Obriši (Ctrl+D)", command=self.obrisi_osobu)
        unos_meni.add_separator()
        unos_meni.add_command(label="Obriši SVE", command=self.obrisi_sve)
        unos_meni.add_separator()
        unos_meni.add_command(label="Poništi (Ctrl+Z)", command=self.undo)
        unos_meni.add_command(label="Ponovi (Ctrl+Y)", command=self.redo)
        unos_meni.add_separator()
        unos_meni.add_command(label="Nova godina...", command=self.nova_godina)
        unos_meni.add_command(label="Ukloni praznu godinu", command=self.ukloni_godinu)

        alat_meni = tk.Menu(meni, tearoff=0)
        meni.add_cascade(label="Alat", menu=alat_meni)
        self.alat_meni = alat_meni
        alat_meni.add_command(label="Pretraga (Ctrl+F)", command=self.pretraga)
        alat_meni.add_command(label="Napredni filteri", command=self.otvori_filtere)
        alat_meni.add_command(label="Statistika", command=self.statistika)
        alat_meni.add_command(label="Pregled po osobi (JMBG)...", command=self.pregled_po_osobi)
        alat_meni.add_command(label="Preslovi unose (ćirilica / latinica)...",
                              command=self.preslovljavanje)
        alat_meni.add_separator()
        alat_meni.add_command(label="Prenesi staru bazu (baza_GGGG.db)...", command=self.prenesi_staru_bazu)
        alat_meni.add_command(label="Prenesi podatke iz portable verzije (opps.db)...",
                              command=lambda: self.controller and self.controller.prenesi_iz_portable())
        alat_meni.add_command(label="Otvori folder sa podacima", command=self.otvori_folder_podataka)

        pomoc_meni = tk.Menu(meni, tearoff=0)
        meni.add_cascade(label="Pomoć", menu=pomoc_meni)
        pomoc_meni.add_command(label="Proveri i ažuriraj program...", command=self.proveri_verziju)
        pomoc_meni.add_command(label="O aplikaciji (F1)", command=self.prikazi_about)

        # Dark theme toggle
        self.dark_theme = False
        alat_meni.add_separator()
        self.theme_menu_item = alat_meni.add_command(label="🌙 Dark theme", command=self.promeni_temu)

        # Izbor podnosioca i godine
        traka = ttk.Frame(self, padding=(10, 10, 10, 0))
        traka.pack(fill="x")
        ttk.Label(traka, text="Podnosilac:", font=("Segoe UI", 11, "bold")).pack(side="left")
        self.podnosilac_var = tk.StringVar()
        self.podnosilac_combo = ttk.Combobox(traka, textvariable=self.podnosilac_var,
                                             state="readonly", width=34)
        self.podnosilac_combo.pack(side="left", padx=(6, 18))
        self.podnosilac_combo.bind("<<ComboboxSelected>>", lambda e: self._izabran_podnosilac())
        ttk.Label(traka, text="Godina:", font=("Segoe UI", 11, "bold")).pack(side="left")
        self.godina_var = tk.StringVar()
        self.godina_combo = ttk.Combobox(traka, textvariable=self.godina_var, state="readonly", width=8)
        self.godina_combo.pack(side="left", padx=6)
        self.godina_combo.bind("<<ComboboxSelected>>", lambda e: self._izabrana_godina())
        ttk.Button(traka, text="+ Nova godina", command=self.nova_godina).pack(side="left", padx=4)
        ttk.Button(traka, text="Podnosioci...", command=self.otvori_podnosioca).pack(side="right")

        gore = ttk.LabelFrame(self, text=" Prijava ", padding=8)
        gore.pack(fill="x", padx=10, pady=5)
        self.info_podnosioc = ttk.Label(gore, font=("Segoe UI", 10))
        self.info_podnosioc.pack(side="left")
        self.filter_label = ttk.Label(gore, text="", foreground="#b35c00", font=("Segoe UI", 9, "bold"))
        self.filter_label.pack(side="right")

        # Notebook sa tabovima
        # Notebook se pakuje tek POSLE donjih traka (vidi kraj __init__), da
        # tabela/grafikoni ne bi izgurali dugmad van prozora.
        notebook = ttk.Notebook(self)

        # Tab 1: Svi unosi
        tab_svi = ttk.Frame(notebook)
        notebook.add(tab_svi, text="Svi unosi")
        kolone = ("rb", "tip", "identifikator", "ime_naziv", "opstina", "adresa", "telefon", "datum", "iznos")
        naslovi = {"rb": "R.br", "tip": "Vrsta prometa", "identifikator": "JMBG/PIB/EBS",
                   "ime_naziv": "Ime / Naziv", "opstina": "Opština", "adresa": "Adresa",
                   "telefon": "Telefon", "datum": "Datum (od/do)", "iznos": "Iznos (RSD)"}
        sirine = {"rb": 45, "tip": 110, "identifikator": 115, "ime_naziv": 150,
                  "opstina": 115, "adresa": 120, "telefon": 100, "datum": 170, "iznos": 90}
        self.tree = ttk.Treeview(tab_svi, columns=kolone, show="headings", height=12)
        for k in kolone:
            self.tree.heading(k, text=naslovi[k], command=lambda c=k: self.sort_by(c))
            self.tree.column(k, width=sirine[k])
        self.tree.pack(side="left", fill="both", expand=True)

        # Dvoklik na red u tabeli za izmenu
        self.tree.bind("<Double-1>", lambda e: self.izmeni_osobu())

        # Kontekstni meni
        self.context_menu_row = tk.Menu(self, tearoff=0)
        self.context_menu_row.add_command(label="✏️ Izmeni unos", command=self.izmeni_osobu)
        self.context_menu_row.add_command(label="🗑️ Obriši unos", command=self.obrisi_osobu)
        self.context_menu_row.add_separator()
        self.context_menu_row.add_command(label="📋 Kopiraj identifikator", command=self.kopiraj_id)
        self.context_menu_row.add_command(label="🔍 Pretraga po ID-ju", command=self.pretraga_po_id)

        self.context_menu_empty = tk.Menu(self, tearoff=0)
        self.context_menu_empty.add_command(label="➕ Dodaj novi", command=self.dodaj_osobu)
        self.context_menu_empty.add_command(label="🔄 Osveži", command=self.osvezi_sve)
        self.context_menu_empty.add_separator()
        self.context_menu_empty.add_command(label="📊 Statistika", command=self.statistika)

        self.tree.bind("<Button-3>", self.prikazi_kontekstni_meni)
        self.tree.bind("<Button-2>", self.prikazi_kontekstni_meni)  # macOS

        sb = ttk.Scrollbar(tab_svi, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=sb.set)

        # Status label za sortiranje
        self.sort_status = ttk.Label(tab_svi, text="", font=("Segoe UI", 9), foreground="gray")
        self.sort_status.pack(side="bottom", fill="x", padx=10, pady=(0, 5), before=self.tree)

        # Paginacija
        self.page_size = 100
        self.current_page = 0
        self.total_pages = 0
        self.paginacija_frame = ttk.Frame(tab_svi)
        self.paginacija_frame.pack(side="bottom", fill="x", padx=10, pady=(0, 5), before=self.sort_status)
        ttk.Button(self.paginacija_frame, text="<< Prva", command=self.prva_strana).pack(side="left", padx=2)
        ttk.Button(self.paginacija_frame, text="< Prethodna", command=self.prethodna_strana).pack(side="left", padx=2)
        self.page_label = ttk.Label(self.paginacija_frame, text="Strana 1/1", font=("Segoe UI", 9))
        self.page_label.pack(side="left", padx=10)
        ttk.Button(self.paginacija_frame, text="Sledeća >", command=self.sledeca_strana).pack(side="left", padx=2)
        ttk.Button(self.paginacija_frame, text="Poslednja >>", command=self.poslednja_strana).pack(side="left", padx=2)

        # Tab 2: Po opštini
        tab_opstine = ttk.Frame(notebook)
        notebook.add(tab_opstine, text="Po opštini")
        kolone_opstine = ("opstina", "broj", "iznos")
        self.tree_opstine = ttk.Treeview(tab_opstine, columns=kolone_opstine, show="headings", height=12)
        for k in kolone_opstine:
            self.tree_opstine.heading(k, text=k.capitalize())
            self.tree_opstine.column(k, width=150)
        self.tree_opstine.pack(side="left", fill="both", expand=True)
        sb_opstine = ttk.Scrollbar(tab_opstine, orient="vertical", command=self.tree_opstine.yview)
        sb_opstine.pack(side="right", fill="y")
        self.tree_opstine.configure(yscrollcommand=sb_opstine.set)

        # Tab 3: Po vrsti prometa
        tab_vrste = ttk.Frame(notebook)
        notebook.add(tab_vrste, text="Po vrsti prometa")
        kolone_vrste = ("vrsta", "broj", "iznos")
        self.tree_vrste = ttk.Treeview(tab_vrste, columns=kolone_vrste, show="headings", height=12)
        for k in kolone_vrste:
            self.tree_vrste.heading(k, text=k.capitalize())
            self.tree_vrste.column(k, width=150)
        self.tree_vrste.pack(side="left", fill="both", expand=True)
        sb_vrste = ttk.Scrollbar(tab_vrste, orient="vertical", command=self.tree_vrste.yview)
        sb_vrste.pack(side="right", fill="y")
        self.tree_vrste.configure(yscrollcommand=sb_vrste.set)

        # Tab 4: Po datumu
        tab_datumi = ttk.Frame(notebook)
        notebook.add(tab_datumi, text="Po datumu")
        kolone_datumi = ("datum", "broj", "iznos")
        self.tree_datumi = ttk.Treeview(tab_datumi, columns=kolone_datumi, show="headings", height=12)
        for k in kolone_datumi:
            self.tree_datumi.heading(k, text=k.capitalize())
            self.tree_datumi.column(k, width=150)
        self.tree_datumi.pack(side="left", fill="both", expand=True)
        sb_datumi = ttk.Scrollbar(tab_datumi, orient="vertical", command=self.tree_datumi.yview)
        sb_datumi.pack(side="right", fill="y")
        self.tree_datumi.configure(yscrollcommand=sb_datumi.set)

        # Tab 5: Grafikoni
        tab_grafikoni = ttk.Frame(notebook)
        notebook.add(tab_grafikoni, text="Grafikoni")
        self.grafikoni_frame = ttk.Frame(tab_grafikoni)
        self.grafikoni_frame.pack(fill="both", expand=True)

        # Status bar (najdonji red)
        status_bar = ttk.Frame(self)
        status_bar.pack(fill="x", side="bottom")
        self.status_label = ttk.Label(status_bar, text="Ctrl+N = Novi | Ctrl+D = Obriši | Ctrl+F = Pretraga | "
                                      "Ctrl+G = XML | Ctrl+P = Podnosioci | Ctrl+Z/Y = Poništi/Ponovi | Dvoklik = Izmeni",
                                      font=("Segoe UI", 8), foreground="gray")
        self.status_label.pack(side="left", padx=10)

        # Dugmad: dva reda, da sve stane i u užem prozoru
        btns2 = ttk.Frame(self)
        btns2.pack(fill="x", side="bottom", padx=10, pady=(0, 5))
        ttk.Button(btns2, text="Pretraga", command=self.pretraga).pack(side="left", padx=3)
        ttk.Button(btns2, text="Statistika", command=self.statistika).pack(side="left", padx=3)
        ttk.Button(btns2, text="Po osobi", command=self.pregled_po_osobi).pack(side="left", padx=3)
        ttk.Button(btns2, text="Izvoz CSV", command=self.export_csv).pack(side="left", padx=3)
        ttk.Button(btns2, text="Izveštaj", command=self.export_html).pack(side="left", padx=3)
        ttk.Button(btns2, text="Backup", command=self.backup_baze).pack(side="left", padx=3)

        btns = ttk.Frame(self)
        btns.pack(fill="x", side="bottom", padx=10, pady=5)
        ttk.Button(btns, text="+ Dodaj unos", command=self.dodaj_osobu).pack(side="left", padx=3)
        self.btn_izmeni = ttk.Button(btns, text="Izmeni", command=self.izmeni_osobu)
        self.btn_izmeni.pack(side="left", padx=3)
        ttk.Button(btns, text="Obriši", command=self.obrisi_osobu).pack(side="left", padx=3)
        ttk.Button(btns, text="Obriši SVE", command=self.obrisi_sve).pack(side="left", padx=3)
        ttk.Button(btns, text="NAPRAVI XML PRIJAVU", command=self.generisi).pack(side="right", padx=3)
        self.ukupno_label = ttk.Label(btns, font=("Segoe UI", 11, "bold"))
        self.ukupno_label.pack(side="right", padx=20)

        notebook.pack(fill="both", expand=True, padx=10, pady=5)

        # Ako je controller već postavljen, osveži prikaz
        if self.controller is not None:
            self.osvezi_sve()

    # ------------------------------------------------------------------
    # Controller wiring
    # ------------------------------------------------------------------
    def set_controller(self, controller: Any) -> None:
        """Povezuje Controller sa ovim View-om i osvežava prikaz.

        Args:
            controller: Controller objekat.
        """
        self.controller = controller
        self.db = controller.db
        self.vrati_raspored()
        self.protocol("WM_DELETE_WINDOW", self.zatvori_program)
        try:   # Mac: Cmd+Q i meni „Quit“ isto čuvaju raspored
            self.createcommand("::tk::mac::Quit", self.zatvori_program)
        except tk.TclError:
            pass
        self.after(50, controller.pokreni)

    # --- Pamćenje veličine/položaja prozora i širine kolona -------------------
    def vrati_raspored(self) -> None:
        """Vraća veličinu, položaj i širine kolona iz prošlog rada."""
        import json
        import re
        try:
            geo = self.db.meta("prozor_geometrija", "") or ""
            m = re.match(r"^(\d+)x(\d+)\+(-?\d+)\+(-?\d+)$", geo)
            if m:
                w, h, x, y = (int(v) for v in m.groups())
                sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
                w, h = max(700, min(w, sw)), max(450, min(h, sh))
                # Ako je prozor bio na monitoru koji više nije priključen — vrati ga na ekran
                if x < -50 or y < 0 or x > sw - 100 or y > sh - 100:
                    x, y = 40, 40
                geo = "%dx%d+%d+%d" % (w, h, x, y)
                self.geometry(geo)
                # macOS pre prikaza prozora zanemari položaj — postavi ga ponovo posle
                self.after(80, lambda: self.geometry(geo))
            if self.db.meta("prozor_uvecan", "") == "1":
                try:
                    self.state("zoomed")
                except tk.TclError:
                    pass
            sirine = json.loads(self.db.meta("kolone_tabele", "") or "{}")

            def kolone() -> None:
                # Tek kad prozor dobije konačnu veličinu (inače kolone koje se
                # rastežu preračunaju širinu)
                for kolona, sirina in sirine.items():
                    if (kolona in self.tree["columns"] and isinstance(sirina, int)
                            and 20 <= sirina <= 2000):
                        self.tree.column(kolona, width=sirina)
            self.update_idletasks()
            kolone()
            self.after(300, kolone)
        except Exception:  # noqa: BLE001 — raspored nikad ne sme da spreči pokretanje
            logger.debug("Raspored prozora nije vraćen", exc_info=True)

    def sacuvaj_raspored(self) -> None:
        import json
        try:
            uvecan = self.state() == "zoomed"
            self.db.postavi_meta("prozor_uvecan", "1" if uvecan else "0")
            if not uvecan:
                self.db.postavi_meta("prozor_geometrija", self.geometry())
            self.db.postavi_meta("kolone_tabele", json.dumps(
                {k: int(self.tree.column(k, "width")) for k in self.tree["columns"]}))
        except Exception:  # noqa: BLE001
            logger.debug("Raspored prozora nije sačuvan", exc_info=True)

    def zatvori_program(self) -> None:
        self.sacuvaj_raspored()
        self.destroy()

    def report_callback_exception(self, exc: Any, val: Any, tb: Any) -> None:
        """Svaka neočekivana greška se upisuje u log i PRIKAZUJE korisniku.

        Ranije su se ovakve greške samo ispisivale u konzolu, pa je u .exe
        verziji izgledalo kao da dugme ne radi.
        """
        logger.error("Neočekivana greška:\n%s", "".join(traceback.format_exception(exc, val, tb)))
        messagebox.showerror("Neočekivana greška",
                             "Došlo je do greške:\n\n%s\n\nDetalji su upisani u log "
                             "(Alat → Otvori folder sa podacima)." % val, parent=self)

    def _ctrl(self) -> Any:
        """Vraća Controller ili None ako još nije postavljen.

        Returns:
            Controller objekat ili None.
        """
        return self.controller

    # ------------------------------------------------------------------
    # Delegacije na Controller (korisničke akcije)
    # ------------------------------------------------------------------
    def dodaj_osobu(self) -> None:
        """Delegira dodavanje novog unosa Controller-u."""
        if self.controller:
            self.controller.dodaj_osobu()

    def izmeni_osobu(self) -> None:
        """Delegira izmenu unosa Controller-u."""
        if self.controller:
            self.controller.izmeni_osobu()

    def obrisi_osobu(self) -> None:
        """Delegira brisanje unosa Controller-u."""
        if self.controller:
            self.controller.obrisi_osobu()

    def obrisi_sve(self) -> None:
        """Delegira brisanje svih unosa Controller-u."""
        if self.controller:
            self.controller.obrisi_sve()

    def pretraga(self) -> None:
        """Delegira otvaranje pretrage Controller-u."""
        if self.controller:
            self.controller.pretraga()

    def pretraga_po_id(self) -> None:
        """Delegira pretragu po ID-ju Controller-u."""
        if self.controller:
            self.controller.pretraga_po_id()

    def statistika(self) -> None:
        """Delegira otvaranje statistike Controller-u."""
        if self.controller:
            self.controller.statistika()

    def otvori_podnosioca(self) -> None:
        """Delegira otvaranje prozora podnosioca Controller-u."""
        if self.controller:
            self.controller.otvori_podnosioca()

    def otvori_filtere(self) -> None:
        """Delegira otvaranje filtera Controller-u."""
        if self.controller:
            self.controller.otvori_filtere()

    def filtriraj_tabelu(self, vrsta: Optional[str] = None, opstina: Optional[str] = None,
                         min_iznos: str = "0", max_iznos: str = "",
                         datum_filter: Optional[str] = None) -> None:
        """Delegira filtriranje tabele Controller-u."""
        if self.controller:
            self.controller.filtriraj_tabelu(vrsta, opstina, min_iznos, max_iznos, datum_filter)

    def sort_by(self, col: str) -> None:
        """Delegira sortiranje tabele Controller-u."""
        if self.controller:
            self.controller.sort_by(col)

    def export_csv(self) -> None:
        """Delegira CSV export Controller-u."""
        if self.controller:
            self.controller.export_csv()

    def pregled_po_osobi(self) -> None:
        if self.controller:
            self.controller.pregled_po_osobi()

    def vrati_backup(self) -> None:
        if self.controller:
            self.controller.otvori_vracanje_backupa()

    def preslovljavanje(self) -> None:
        if self.controller:
            self.controller.preslovljavanje()

    def export_xlsx(self) -> None:
        if self.controller:
            self.controller.export_xlsx()

    def sablon_xlsx(self) -> None:
        if self.controller:
            self.controller.sablon_xlsx()

    def proveri_verziju(self) -> None:
        if self.controller:
            self.controller.proveri_novu_verziju(rucno=True)

    def import_csv(self) -> None:
        """Delegira CSV import Controller-u."""
        if self.controller:
            self.controller.import_csv()

    def export_html(self) -> None:
        """Delegira HTML izveštaj Controller-u."""
        if self.controller:
            self.controller.export_html()

    def export_pdf(self) -> None:
        """Delegira PDF izveštaj Controller-u."""
        if self.controller:
            self.controller.export_pdf()

    def export_xml(self) -> None:
        """Delegira XML izveštaj Controller-u."""
        if self.controller:
            self.controller.export_xml()

    def generisi(self) -> None:
        """Delegira generisanje XML-a Controller-u."""
        if self.controller:
            self.controller.generisi()

    def podesi_backup(self) -> None:
        if self.controller and self.db:
            from view.dialogs import ProzorBackupa
            ProzorBackupa(self, self.db)

    def backup_baze(self) -> None:
        """Delegira backup baze Controller-u."""
        if self.controller:
            self.controller.backup_baze()

    def undo(self) -> None:
        """Delegira undo Controller-u."""
        if self.controller:
            self.controller.undo()

    def redo(self) -> None:
        """Delegira redo Controller-u."""
        if self.controller:
            self.controller.redo()

    def _izabran_podnosilac(self) -> None:
        i = self.podnosilac_combo.current()
        if self.controller and 0 <= i < len(self._podnosioci_lista):
            self.controller.izaberi_podnosioca(self._podnosioci_lista[i]["id"])

    def _izabrana_godina(self) -> None:
        if self.controller and self.godina_var.get():
            self.controller.izaberi_godinu(self.godina_var.get())

    def nova_godina(self) -> None:
        if self.controller:
            self.controller.nova_godina()

    def ukloni_godinu(self) -> None:
        if self.controller:
            self.controller.ukloni_godinu()

    def import_xml(self) -> None:
        if self.controller:
            self.controller.import_xml()

    def prenesi_staru_bazu(self) -> None:
        if self.controller:
            self.controller.prenesi_staru_bazu()

    def otvori_folder_podataka(self) -> None:
        if self.controller:
            self.controller.otvori_folder_podataka()

    def prikazi_about(self) -> None:
        """Delegira prikaz 'O aplikaciji' Controller-u."""
        if self.controller:
            self.controller.prikazi_about()


    # ------------------------------------------------------------------
    # GUI: tabele, tabovi, grafikoni, info
    # ------------------------------------------------------------------
    def _proveri_razlike(self, entries: Dict[str, Any], identifikator: str,
                         parent: Any = None) -> None:
        """Prijavljuje ako se podaci istog identifikatora razlikuju između unosa.

        Ista osoba treba da ima iste podatke u svim unosima tokom godine. Ako se
        opština, adresa, ime ili telefon razlikuju, verovatno je negde pogrešno
        uneto — pa se prikazuje upozorenje sa svim pronađenim vrednostima.

        Args:
            entries: Rečnik widget-a forme (ključ -> widget).
            identifikator: JMBG/PIB/EBS.
            parent: Roditeljski prozor za dijalog.
        """
        try:
            razlike = self.db.razlike_po_identifikatoru(identifikator)
        except Exception:
            return
        if not razlike:
            return

        nazivi = {
            "ime_naziv": "Ime / Naziv", "opstina": "Opština", "adresa": "Adresa",
            "email_osobe": "E-pošta", "telefon": "Telefon",
            "broj_gazdinstva": "Broj gazdinstva", "naziv_gazdinstva": "Naziv gazdinstva",
            "vrsta_prometa": "Vrsta prometa", "vrsta_identifikatora": "Vrsta identifikatora",
        }
        vrste_pr = {"1": "Poljoprivredni proizvodi/usluge", "2": "Sekundarne sirovine"}
        vrste_id = {"1": "JMBG", "0": "PIB", "5": "EBS"}

        redovi = []
        for polje, vrednosti in razlike.items():
            delovi = []
            for vrednost, broj in vrednosti:
                prikaz = vrednost
                if polje == "vrsta_prometa":
                    prikaz = vrste_pr.get(str(vrednost), str(vrednost))
                elif polje == "vrsta_identifikatora":
                    prikaz = vrste_id.get(str(vrednost), str(vrednost))
                delovi.append("„%s\" (%d×)" % (prikaz, broj))
            redovi.append("• %s: %s" % (nazivi.get(polje, polje), ", ".join(delovi)))

        messagebox.showwarning(
            "Različiti podaci za isti identifikator",
            "Za identifikator %s postoje unosi sa RAZLIČITIM podacima:\n\n%s\n\n"
            "Ista osoba treba da ima iste podatke u svim unosima. Proverite koji je "
            "tačan i ispravite pogrešan unos u tabeli (dvoklik na red)."
            % (identifikator, "\n".join(redovi)),
            parent=parent)

    def _popuni_iz_duplikata(self, entries: Dict[str, Any], osoba: Dict[str, Any],
                             zadrzi_datume: bool = False) -> None:
        """Popunjava formu podacima postojećeg unosa iz baze.

        Koristi se u dva slučaja:
        - korisnik izabere "Ne snimaj" u prozoru za duplikat (isti JMBG i datum)
        - korisnik ukuca JMBG/PIB/EBS koji već postoji (prepis podataka za novi
          period) — tada se datumi i iznos NE prepisuju

        Args:
            entries: Rečnik widget-a forme (ključ -> widget).
            osoba: Dict sa postojećim unosom iz baze.
            zadrzi_datume: Ako je True, polja datuma i iznosa ostaju netaknuta.
        """
        vrste_pr = {"1": "Poljoprivredni proizvodi/usluge", "2": "Sekundarne sirovine"}
        vrste_id = {"1": "JMBG", "0": "PIB", "5": "EBS"}

        for key, w in entries.items():
            if key in ("datum_unos", "datum_do"):
                if zadrzi_datume:
                    continue
                datum_key = "datum" if key == "datum_unos" else "datum_do"
                w.delete(0, "end")
                vrednost = osoba.get(datum_key, "")
                if vrednost:
                    try:
                        w.insert(0, datetime.datetime.strptime(vrednost, "%Y-%m-%d").strftime("%d/%m/%Y"))
                    except ValueError:
                        w.insert(0, str(vrednost))
                continue

            if key == "iznos_prometa" and zadrzi_datume:
                continue

            if key == "vrsta_tip":
                vrednost = vrste_pr.get(str(osoba.get("vrsta_prometa", "")), "")
            elif key == "id_tip":
                vrednost = vrste_id.get(str(osoba.get("vrsta_identifikatora", "")), "")
            else:
                vrednost = osoba.get(key, "")

            if hasattr(w, "set"):
                if vrednost != "" and vrednost is not None:
                    w.set(str(vrednost))
            elif hasattr(w, "delete"):
                w.delete(0, "end")
                w.insert(0, str(vrednost if vrednost is not None else ""))

    def prikazi_kontekstni_meni(self, event: tk.Event) -> None:
        """Prikazuje kontekstni meni na osnovu pozicije klika.

        Args:
            event: Tkinter event objekat.
        """
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            self.context_menu_row.post(event.x_root, event.y_root)
        else:
            self.context_menu_empty.post(event.x_root, event.y_root)

    def kopiraj_id(self) -> None:
        """Kopira identifikator iz selektovanog reda u clipboard."""
        sel = self.tree.selection()
        if not sel:
            return
        values = self.tree.item(sel[0])['values']
        if len(values) > 2:
            identifikator = str(values[2])
            self.clipboard_clear()
            self.clipboard_append(identifikator)
            messagebox.showinfo("Kopirano", f"Identifikator '{identifikator}' je kopiran u clipboard.")

    def status(self, tekst: str) -> None:
        """Kratka poruka u statusnoj traci (umesto iskačućeg prozora)."""
        self.status_label.config(text=tekst, foreground="#0a6b0a")

    def osvezi_izbor(self) -> None:
        """Puni padajuće liste podnosilaca i godina prema izboru u bazi."""
        self._podnosioci_lista = self.db.ucitaj_sve_podnosioce()
        self.podnosilac_combo["values"] = ["%s  (%s)" % (p["naziv"], p["pib_jmbg"] or "bez PIB-a")
                                           for p in self._podnosioci_lista]
        idx = next((i for i, p in enumerate(self._podnosioci_lista) if p["id"] == self.db.podnosilac_id), -1)
        if idx >= 0:
            self.podnosilac_combo.current(idx)
        else:
            self.podnosilac_var.set("")
        godine = self.db.godine_podnosioca(self.db.podnosilac_id) if self.db.podnosilac_id else []
        self.godina_combo["values"] = godine
        self.godina_var.set(self.db.godina or "")

    def osvezi_info(self) -> None:
        """Info o izabranom podnosiocu i upozorenje ako podaci nisu potpuni."""
        p = self.db.ucitaj_podnosioca() if self.db else None
        if not p:
            self.info_podnosioc.config(text="[!] Nije izabran podnosilac — kliknite „Podnosioci...“",
                                       foreground="red")
            return
        if not self.db.godina:
            self.info_podnosioc.config(text="[!] Podnosilac „%s“ nema nijednu godinu — kliknite „+ Nova godina“"
                                       % p["naziv"], foreground="red")
            return
        greske, _ = proveri_podnosioca(p)
        if greske:
            self.info_podnosioc.config(text="[!] Podaci podnosioca nisu potpuni (%s) — XML se ne može napraviti"
                                       % greske[0], foreground="red")
        else:
            self.info_podnosioc.config(text="%s  |  PIB/JMBG: %s  |  %s  |  Godina: %s"
                                       % (p["naziv"], p["pib_jmbg"], p["email"], self.db.godina),
                                       foreground="")

    NASLOVI_KOLONA = {"rb": "R.br", "tip": "Vrsta prometa", "identifikator": "JMBG/PIB/EBS",
                      "ime_naziv": "Ime / Naziv", "opstina": "Opština", "adresa": "Adresa",
                      "telefon": "Telefon", "datum": "Datum (od - do)", "iznos": "Iznos (RSD)"}

    def osvezi_naslove_kolona(self) -> None:
        for k, tekst in self.NASLOVI_KOLONA.items():
            if k == self.sort_column:
                tekst += " ▼" if self.sort_reverse else " ▲"
            self.tree.heading(k, text=tekst)
        if self.sort_column:
            self.sort_status.config(text="Sortirano po: %s (%s)" % (
                self.NASLOVI_KOLONA[self.sort_column], "opadajuće" if self.sort_reverse else "rastuće"))
        else:
            self.sort_status.config(text="")

    def osvezi_tabelu(self) -> None:
        """Tabela: filter i sortiranje važe za SVE unose, pa tek onda strane.

        Ranije se sortirala samo trenutna strana od 100 unosa. R.br je redni broj
        unosa (isti kao RedniBroj u XML-u), bez obzira na sortiranje.
        """
        self.tree.delete(*self.tree.get_children())
        svi = [(rb, o) for rb, o in enumerate(self.db.ucitaj_ljude(), start=1)] if self.db else []
        redovi = [(rb, o) for rb, o in svi if self.filter is None or self.filter(o)]

        if self.sort_column and self.sort_column != "rb":
            kljuc = {"tip": "vrsta_prometa", "identifikator": "identifikator", "ime_naziv": "ime_naziv",
                     "opstina": "opstina", "adresa": "adresa", "telefon": "telefon",
                     "datum": "datum", "iznos": "iznos_prometa"}[self.sort_column]
            if kljuc == "iznos_prometa":
                redovi.sort(key=lambda t: t[1][kljuc] or 0, reverse=self.sort_reverse)
            else:
                redovi.sort(key=lambda t: str(t[1][kljuc] or "").casefold(), reverse=self.sort_reverse)
        elif self.sort_column == "rb" and self.sort_reverse:
            redovi.reverse()

        self.total_pages = max(1, (len(redovi) + self.page_size - 1) // self.page_size)
        self.current_page = min(max(self.current_page, 0), self.total_pages - 1)
        pocetak = self.current_page * self.page_size
        for rb, o in redovi[pocetak:pocetak + self.page_size]:
            self.tree.insert("", "end", iid=str(o["id"]), values=(
                rb, {"1": "Poljoprivreda", "2": "Sek. sirovine"}.get(o["vrsta_prometa"], "?"), o["identifikator"],
                o["ime_naziv"], o["opstina"], o["adresa"], o["telefon"],
                "%s - %s" % (datum_za_prikaz(o["datum"]), datum_za_prikaz(o["datum_do"])),
                format(o["iznos_prometa"], ",").replace(",", ".")))

        fmt = lambda n: format(n, ",").replace(",", ".")
        ukupno = sum(o["iznos_prometa"] for _, o in redovi)
        if self.filter is not None:
            self.ukupno_label.config(text="Filter: %d od %d unosa | Ukupno: %s RSD" % (len(redovi), len(svi), fmt(ukupno)))
            self.filter_label.config(text="FILTER JE UKLJUČEN (Alat → Napredni filteri → Očisti)")
        else:
            self.ukupno_label.config(text="%d unosa | Ukupno: %s RSD" % (len(svi), fmt(ukupno)))
            self.filter_label.config(text="")
        self.page_label.config(text="Strana %d/%d" % (self.current_page + 1, self.total_pages))

    def prva_strana(self) -> None:
        """Ide na prvu stranicu."""
        self.current_page = 0
        self.osvezi_tabelu()

    def prethodna_strana(self) -> None:
        """Ide na prethodnu stranicu."""
        if self.current_page > 0:
            self.current_page -= 1
            self.osvezi_tabelu()

    def sledeca_strana(self) -> None:
        """Ide na sledeću stranicu."""
        if self.current_page < self.total_pages - 1:
            self.current_page += 1
            self.osvezi_tabelu()

    def poslednja_strana(self) -> None:
        """Ide na poslednju stranicu."""
        self.current_page = self.total_pages - 1
        self.osvezi_tabelu()

    def osvezi_sve(self) -> None:
        """Osvežava sve komponente glavnog prozora."""
        if self.controller is None:
            return
        self.osvezi_tabelu()
        self.osvezi_tabove()
        self.osvezi_info()

    def osvezi_tabove(self) -> None:
        """Osvežava tabove (Po opštini, Po vrsti prometa, Po datumu, Grafikoni)."""
        ljudi = self.db.ucitaj_ljude()

        # Po opštini
        self.tree_opstine.delete(*self.tree_opstine.get_children())
        po_opstini: Dict[str, Dict[str, Any]] = {}
        for o in ljudi:
            opstina = o.get("opstina", "") or "Bez opštine"
            if opstina not in po_opstini:
                po_opstini[opstina] = {"broj": 0, "iznos": 0}
            po_opstini[opstina]["broj"] += 1
            po_opstini[opstina]["iznos"] += o.get("iznos_prometa", 0)
        for opstina, podaci in sorted(po_opstini.items()):
            self.tree_opstine.insert("", "end", values=(
                opstina, podaci["broj"], format(podaci["iznos"], ",").replace(",", ".")))

        # Po vrsti prometa
        self.tree_vrste.delete(*self.tree_vrste.get_children())
        tipovi = {"1": "Poljoprivredni proizvodi/usluge", "2": "Sekundarne sirovine"}
        po_vrsti: Dict[str, Dict[str, Any]] = {}
        for o in ljudi:
            vrsta = tipovi.get(o.get("vrsta_prometa", ""), "Ostalo")
            if vrsta not in po_vrsti:
                po_vrsti[vrsta] = {"broj": 0, "iznos": 0}
            po_vrsti[vrsta]["broj"] += 1
            po_vrsti[vrsta]["iznos"] += o.get("iznos_prometa", 0)
        for vrsta, podaci in sorted(po_vrsti.items()):
            self.tree_vrste.insert("", "end", values=(
                vrsta, podaci["broj"], format(podaci["iznos"], ",").replace(",", ".")))

        # Po datumu
        self.tree_datumi.delete(*self.tree_datumi.get_children())
        po_datumu: Dict[str, Dict[str, Any]] = {}
        for o in ljudi:
            datum = o.get("datum", "") or "Bez datuma"
            if datum not in po_datumu:
                po_datumu[datum] = {"broj": 0, "iznos": 0}
            po_datumu[datum]["broj"] += 1
            po_datumu[datum]["iznos"] += o.get("iznos_prometa", 0)
        for datum, podaci in sorted(po_datumu.items()):
            self.tree_datumi.insert("", "end", values=(
                datum, podaci["broj"], format(podaci["iznos"], ",").replace(",", ".")))

        # Grafikoni
        self.osvezi_grafikone(po_opstini, po_vrsti)

    def osvezi_grafikone(self, po_opstini: Dict[str, Dict[str, Any]], po_vrsti: Dict[str, Dict[str, Any]]) -> None:
        """Osvežava grafikone u tabu Grafikoni.

        Args:
            po_opstini: Dict sa podacima po opštini
            po_vrsti: Dict sa podacima po vrsti prometa
        """
        try:
            import matplotlib
            matplotlib.use("TkAgg")
            from matplotlib.figure import Figure
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
        except ImportError:
            # Matplotlib nije instaliran - prikazuje se poruka
            for widget in self.grafikoni_frame.winfo_children():
                widget.destroy()
            ttk.Label(self.grafikoni_frame, text="Matplotlib nije instaliran.\nInstalirajte: pip install matplotlib",
                      font=("Segoe UI", 12), foreground="gray").pack(expand=True)
            return

        # Obriši prethodne grafikone
        for widget in self.grafikoni_frame.winfo_children():
            widget.destroy()

        if not po_opstini and not po_vrsti:
            ttk.Label(self.grafikoni_frame, text="Nema podataka za grafikone.",
                      font=("Segoe UI", 12), foreground="gray").pack(expand=True)
            return

        # Kreiraj figure
        fig = Figure(figsize=(8, 5), dpi=100)

        # Grafikon 1: Bar chart po opštini (iznos)
        if po_opstini:
            ax1 = fig.add_subplot(221)
            opstine = list(po_opstini.keys())
            iznosi = [po_opstini[o]["iznos"] for o in opstine]
            ax1.barh(opstine, iznosi, color="#4a90d9")
            ax1.set_title("Iznos po opštini")
            ax1.set_xlabel("RSD")

        # Grafikon 2: Bar chart po vrsti prometa (iznos)
        if po_vrsti:
            ax2 = fig.add_subplot(222)
            vrste = list(po_vrsti.keys())
            iznosi_vrsta = [po_vrsti[v]["iznos"] for v in vrste]
            ax2.bar(vrste, iznosi_vrsta, color="#e74c3c")
            ax2.set_title("Iznos po vrsti prometa")
            ax2.set_ylabel("RSD")

        # Grafikon 3: Pie chart po vrsti prometa (broj)
        if po_vrsti:
            ax3 = fig.add_subplot(223)
            vrste = list(po_vrsti.keys())
            brojevi = [po_vrsti[v]["broj"] for v in vrste]
            ax3.pie(brojevi, labels=vrste, autopct="%1.1f%%", startangle=90)
            ax3.set_title("Broj po vrsti prometa")

        # Grafikon 4: Bar chart po opštini (broj)
        if po_opstini:
            ax4 = fig.add_subplot(224)
            opstine = list(po_opstini.keys())
            brojevi_opstina = [po_opstini[o]["broj"] for o in opstine]
            ax4.bar(opstine, brojevi_opstina, color="#2ecc71")
            ax4.set_title("Broj po opštini")
            ax4.set_ylabel("Broj")

        fig.tight_layout()

        # Prikazi u Tkinter
        canvas = FigureCanvasTkAgg(fig, master=self.grafikoni_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True)

    def promeni_temu(self) -> None:
        """Menja između svetle i tamne teme (čisto GUI)."""
        self.dark_theme = not self.dark_theme
        style = ttk.Style()

        # Ažuriraj tekst dugme u meniju
        theme_idx = self.alat_meni.index("end")
        if theme_idx is not None:
            self.alat_meni.entryconfigure(theme_idx, label="☀️ Light theme" if self.dark_theme else "🌙 Dark theme")

        if self.dark_theme:
            # Tamna tema
            style.theme_use("clam")
            style.configure(".", background="#2b2b2b", foreground="#ffffff")
            style.configure("TFrame", background="#2b2b2b")
            style.configure("TLabel", background="#2b2b2b", foreground="#ffffff")
            style.configure("TButton", background="#3c3c3c", foreground="#ffffff")
            style.configure("TEntry", fieldbackground="#3c3c3c", foreground="#ffffff")
            style.configure("TCombobox", fieldbackground="#3c3c3c", foreground="#ffffff")
            style.configure("Treeview", background="#3c3c3c", foreground="#ffffff", fieldbackground="#3c3c3c")
            style.configure("Treeview.Heading", background="#4a4a4a", foreground="#ffffff")
            style.configure("TNotebook", background="#2b2b2b")
            style.configure("TNotebook.Tab", background="#3c3c3c", foreground="#ffffff")
            style.configure("TLabelframe", background="#2b2b2b", foreground="#ffffff")
            style.configure("TLabelframe.Label", background="#2b2b2b", foreground="#ffffff")
            style.configure("TSeparator", background="#2b2b2b")
            style.configure("TScrollbar", background="#3c3c3c", troughcolor="#2b2b2b")
            style.configure("TRadiobutton", background="#2b2b2b", foreground="#ffffff")
            style.configure("TCheckbutton", background="#2b2b2b", foreground="#ffffff")
            style.configure("TMenu", background="#3c3c3c", foreground="#ffffff")
            self.configure(background="#2b2b2b")
            # Kontekstni meniji
            self.context_menu_row.configure(background="#3c3c3c", foreground="#ffffff")
            self.context_menu_empty.configure(background="#3c3c3c", foreground="#ffffff")
        else:
            # Svetla tema
            style.theme_use("clam")
            style.configure(".", background="#f0f0f0", foreground="#000000")
            style.configure("TFrame", background="#f0f0f0")
            style.configure("TLabel", background="#f0f0f0", foreground="#000000")
            style.configure("TButton", background="#e0e0e0", foreground="#000000")
            style.configure("TEntry", fieldbackground="#ffffff", foreground="#000000")
            style.configure("TCombobox", fieldbackground="#ffffff", foreground="#000000")
            style.configure("Treeview", background="#ffffff", foreground="#000000", fieldbackground="#ffffff")
            style.configure("Treeview.Heading", background="#e0e0e0", foreground="#000000")
            style.configure("TNotebook", background="#f0f0f0")
            style.configure("TNotebook.Tab", background="#e0e0e0", foreground="#000000")
            style.configure("TLabelframe", background="#f0f0f0", foreground="#000000")
            style.configure("TLabelframe.Label", background="#f0f0f0", foreground="#000000")
            style.configure("TSeparator", background="#f0f0f0")
            style.configure("TScrollbar", background="#e0e0e0", troughcolor="#f0f0f0")
            style.configure("TRadiobutton", background="#f0f0f0", foreground="#000000")
            style.configure("TCheckbutton", background="#f0f0f0", foreground="#000000")
            style.configure("TMenu", background="#e0e0e0", foreground="#000000")
            self.configure(background="#f0f0f0")
            # Kontekstni meniji
            self.context_menu_row.configure(background="#e0e0e0", foreground="#000000")
            self.context_menu_empty.configure(background="#e0e0e0", foreground="#000000")

    @property
    def godina(self) -> str:
        """Izabrana godina (iz baze/Controller-a)."""
        return (self.db.godina or "") if self.db else ""

    # ------------------------------------------------------------------
    # Forma za unos/izmenu osobe (GUI + delegacija validacije/snimanja)
    # ------------------------------------------------------------------
    @staticmethod
    def _strelice_menjaju_izbor(cb: ttk.Combobox) -> None:
        """Strelice gore/dole menjaju izbor bez otvaranja padajućeg menija."""
        def pomeri(korak: int) -> str:
            vrednosti = list(cb["values"])
            if vrednosti:
                i = vrednosti.index(cb.get()) if cb.get() in vrednosti else 0
                novi = max(0, min(len(vrednosti) - 1, i + korak))
                if novi != i:
                    cb.current(novi)
                    cb.event_generate("<<ComboboxSelected>>")
            return "break"
        cb.bind("<Down>", lambda e: pomeri(1))
        cb.bind("<Up>", lambda e: pomeri(-1))

    def _polje_opstine(self, roditelj: Any) -> "PoljeSaPredlozima":
        """Opština: kuca se slobodno, a ispod polja se sama otvara lista
        predloga (u pismu kojim se kuca). Na vrhu su već korišćene opštine."""
        from model.opstine import pretrazi
        from model.pismo import kljuc_pretrage
        koriscene: list = []
        if getattr(self, "db", None) is not None:
            try:
                koriscene = self.db.koriscene_opstine()
            except Exception:  # noqa: BLE001
                koriscene = []

        def izvor(tekst: str) -> list:
            t = kljuc_pretrage(tekst)
            svoje = [o for o in koriscene if t in kljuc_pretrage(o)] if t else list(koriscene)
            vec = {kljuc_pretrage(o) for o in svoje}
            ostale = [o for o in pretrazi(tekst) if kljuc_pretrage(o) not in vec] if t else []
            return svoje + ostale

        return PoljeSaPredlozima(roditelj, izvor, width=40)

    def forma_osobe(self, podrazumevano: Optional[Dict[str, Any]] = None, indeks_izmene: Optional[int] = None) -> tk.Toplevel:
        """Otvara formu za unos/izmenu osobe.

        Args:
            podrazumevano: Podrazumevani podaci za izmenu.
            indeks_izmene: ID unosa koji se menja.

        Returns:
            Toplevel prozor forme (za testove i programsko zatvaranje).
        """
        win = tk.Toplevel(self)
        je_izmena = podrazumevano is not None
        win.title("Izmena unosa" if je_izmena else "Novi unos")
        win.grab_set(); win.resizable(False, False)
        okvir = ttk.Frame(win, padding=20)
        okvir.pack(fill="both", expand=True)

        vrste_pr = {"Poljoprivredni proizvodi/usluge": "1", "Sekundarne sirovine": "2"}
        vrste_id = {"JMBG": "1", "PIB": "0", "EBS": "5"}
        entries: Dict[str, Any] = {}
        self._poslednja_forma = entries  # za testove
        redovi = [
            ("vrsta_tip", "VRSTA PROMETA:", list(vrste_pr.keys())),
            ("id_tip", "Identifikator:", list(vrste_id.keys())),
            ("identifikator", "JMBG / PIB / EBS broj:", None),
            ("ime_naziv", "Ime i prezime / Naziv:", None),
            ("opstina", "Opština:", None),
            ("adresa", "Adresa:", None),
            ("email_osobe", "E-pošta (nije obavezno):", None),
            ("telefon", "Broj telefona:", None),
            ("broj_gazdinstva", "Broj gazdinstva (nije obavezno):", None),
            ("naziv_gazdinstva", "Naziv gazdinstva (nije obavezno):", None),
            ("datum_unos", "Datum OD:", None),
            ("datum_do", "Datum DO:", None),
            ("iznos_prometa", "Iznos prometa (RSD, ceo broj):", None),
        ]
        for row, (key, label, opcije) in enumerate(redovi):
            ttk.Label(okvir, text=label).grid(row=row, column=0, sticky="w", pady=4)
            if opcije:
                cb = ttk.Combobox(okvir, values=opcije, state="readonly", width=38)
                # Podrazumevano za novi unos: sekundarne sirovine, JMBG
                cb.current(1 if key == "vrsta_tip" else 0)
                cb.grid(row=row, column=1, padx=10, pady=4)
                self._strelice_menjaju_izbor(cb)
                entries[key] = cb
            elif key in ("datum_unos", "datum_do"):
                de = DatumEntry(okvir, width=40)
                de.grid(row=row, column=1, padx=10, pady=4)
                entries[key] = de
            elif key == "opstina":
                entries[key] = self._polje_opstine(okvir)
                entries[key].grid(row=row, column=1, padx=10, pady=4)
            else:
                e = ttk.Entry(okvir, width=40)
                e.grid(row=row, column=1, padx=10, pady=4)
                entries[key] = e

        # Broj telefona: dozvoljeni su cifre, razmak, plus, minus i kosa crta
        # (radi lakšeg kucanja); sve ostalo se uklanja odmah. Pri snimanju se
        # zadržavaju samo cifre (vidi model.telefon_cifre).
        vezi_samo_cifre_telefon(entries["telefon"])

        # Podrazumevani datum: danas, ali samo ako se radi u tekućoj godini
        # (inače bi se lako snimio datum van izabrane godine).
        def podrazumevani_datum() -> str:
            danas = datetime.date.today()
            return danas.strftime("%d/%m/%Y") if str(danas.year) == self.godina else ""

        entries["datum_unos"].insert(0, podrazumevani_datum())
        entries["datum_do"].insert(0, podrazumevani_datum())

        napomena_id = ttk.Label(okvir, text="", foreground="gray", font=("Segoe UI", 9))
        napomena_id.grid(row=2, column=2, columnspan=2, sticky="w", padx=(5, 0))

        def limit_za_tip() -> int:
            return DUZINA_IDENTIFIKATORA.get(vrste_id.get(entries["id_tip"].get(), "1"), 13)

        def proveri_identifikator() -> None:
            try:
                v = entries["identifikator"].get().strip()
                lim = limit_za_tip()
                if not v:
                    napomena_id.config(text="(%d cifara)" % lim, foreground="gray")
                elif len(v) > lim:
                    napomena_id.config(text="[X] %d cifara, a %s ima %d — proverite tip"
                                       % (len(v), entries["id_tip"].get(), lim), foreground="red")
                elif len(v) < lim:
                    napomena_id.config(text="(uneseno %d/%d)" % (len(v), lim), foreground="gray")
                elif entries["id_tip"].get() == "JMBG":
                    if validan_jmbg(v):
                        napomena_id.config(text="[OK] ispravan JMBG", foreground="green")
                    else:
                        napomena_id.config(text="[X] NEISPRAVAN JMBG!", foreground="red")
                elif entries["id_tip"].get() == "EBS":
                    if validan_ebs(v):
                        napomena_id.config(text="[OK] ispravan EBS", foreground="green")
                    else:
                        napomena_id.config(text="[X] NEISPRAVAN EBS!", foreground="red")
                elif validan_pib(v):
                    napomena_id.config(text="[OK] ispravan PIB", foreground="green")
                else:
                    napomena_id.config(text="[X] NEISPRAVAN PIB!", foreground="red")
            except Exception as e:
                napomena_id.config(text="GRESKA: " + str(e), foreground="red")

        def azuriraj_limit() -> None:
            # Promena tipa (npr. JMBG → PIB) NE briše cifre: broj se samo
            # označi kao neispravan, pa se lako vrati tip ili ispravi broj.
            duzina_pre["n"] = len(entries["identifikator"].get())
            proveri_identifikator()

        info_dupli = ttk.Label(okvir, text="", foreground="blue", font=("Segoe UI", 9), wraplength=260)
        info_dupli.grid(row=3, column=2, columnspan=2, sticky="w", padx=(5, 0))

        # Broj za koji su podaci već prepisani — da se ne prepisuju ponovo
        # (i ne pregaze ručne izmene) na svaki sledeći taster.
        prepisano_za = {"broj": None}
        duzina_pre = {"n": 0}

        def na_kucanje(ev: Optional[tk.Event] = None) -> None:
            try:
                if ev is not None and ev.keysym in ("BackSpace", "Delete", "Left",
                                                    "Right", "Home", "End", "Tab", "Return"):
                    duzina_pre["n"] = len(entries["identifikator"].get())
                    proveri_identifikator()
                    return
                lim = limit_za_tip()
                c = "".join(x for x in entries["identifikator"].get() if x.isdigit())
                # Ne raste preko dužine za izabrani tip, ali ni ne seče već uneto
                # (npr. 13 cifara JMBG-a posle greškom izabranog PIB-a).
                c = c[:max(lim, duzina_pre["n"])]
                duzina_pre["n"] = len(c)
                if c != entries["identifikator"].get():
                    entries["identifikator"].delete(0, "end")
                    entries["identifikator"].insert(0, c)
                proveri_identifikator()

                broj = entries["identifikator"].get().strip()
                if len(broj) == lim and broj == prepisano_za["broj"]:
                    return
                prepisano_za["broj"] = None
                if len(broj) == lim:
                    prepisano_za["broj"] = broj
                    nadjen = self.db.pronadji_po_identifikatoru(broj)
                    if nadjen:
                        # Popuni podatke iz prethodnog unosa istog JMBG/PIB/EBS —
                        # datumi i iznos se NE prepisuju (novi period je različit).
                        self._popuni_iz_duplikata(entries, nadjen, zadrzi_datume=True)
                        info_dupli.config(
                            text="↻ Podaci prepisani iz prethodnog unosa — unesite datum/iznos",
                            foreground="#0a6b0a")
                        self._proveri_razlike(entries, broj, parent=win)
                        # Ostaje još samo datum i iznos — kursor odmah na Datum OD
                        # (samo ako je korisnik i dalje u polju za JMBG, da ne
                        # otme fokus ako je kliknuo negde drugde).
                        if win.focus_get() is entries["identifikator"]:
                            entries["datum_unos"].focus_set()
                            entries["datum_unos"].select_range(0, "end")
                    else:
                        info_dupli.config(text="")
                else:
                    info_dupli.config(text="")
            except Exception as e:
                info_dupli.config(text="GRESKA: " + str(e), foreground="red")

        entries["identifikator"].bind("<KeyRelease>", na_kucanje)
        # Nalepljen broj (Cmd/Ctrl+V, desni klik) ne daje KeyRelease za svaku cifru
        entries["identifikator"].bind("<<Paste>>", lambda e: win.after_idle(na_kucanje))
        entries["identifikator"].bind("<FocusOut>", lambda e: na_kucanje())
        entries["id_tip"].bind("<<ComboboxSelected>>", lambda e: azuriraj_limit())
        proveri_identifikator()

        btn_kal_od = ttk.Button(okvir, text="\U0001F4C5", width=3)
        btn_kal_od.grid(row=10, column=2, sticky="w", padx=(5, 0))
        def otvori_kalendar_od() -> None:
            Kalendar(entries["datum_unos"], win.winfo_rootx() + 350, win.winfo_rooty() + 250)
        btn_kal_od.configure(command=otvori_kalendar_od)

        btn_kal_do = ttk.Button(okvir, text="\U0001F4C5", width=3)
        btn_kal_do.grid(row=11, column=2, sticky="w", padx=(5, 0))
        def otvori_kalendar_do() -> None:
            Kalendar(entries["datum_do"], win.winfo_rootx() + 350, win.winfo_rooty() + 300)
        btn_kal_do.configure(command=otvori_kalendar_do)

        ttk.Label(okvir, text="kucajte samo cifre, npr. 01052025",
                  foreground="gray").grid(row=10, column=3, sticky="w", padx=(5, 0))

        if podrazumevano:
            mapa = {"vrsta_tip": next((k for k, v in vrste_pr.items()
                                       if v == podrazumevano.get("vrsta_prometa")), list(vrste_pr)[0]),
                    "id_tip": next((k for k, v in vrste_id.items()
                                    if v == podrazumevano.get("vrsta_identifikatora")), list(vrste_id)[0])}
            for key, w in entries.items():
                if key in ("datum_unos", "datum_do"):
                    w.delete(0, "end")
                    datum_key = "datum" if key == "datum_unos" else "datum_do"
                    if podrazumevano.get(datum_key):
                        try:
                            w.insert(0, datetime.datetime.strptime(
                                podrazumevano[datum_key], "%Y-%m-%d").strftime("%d/%m/%Y"))
                        except ValueError:
                            pass
                    continue
                if key in mapa:
                    w.set(mapa[key])
                    continue
                vrednost = podrazumevano.get(key, "")
                if hasattr(w, "set"):
                    w.set(vrednost)
                else:
                    w.insert(0, str(vrednost))
            azuriraj_limit()

        def sacuvaj() -> None:
            ok = False
            if self.controller:
                ishod = self.controller.sacuvaj_osobu(entries, indeks_izmene, parent=win)
                if ishod == "duplikat":
                    # Postoji unos sa istim identifikatorom i datumom - pokaži
                    # prozor sa tri jasne opcije (Dodaj kao novi / Zameni / Ne snimaj).
                    dlg = ProzorDuplikata(win, entries["identifikator"].get().strip(),
                                          self.controller._podaci_za_snimanje["datum"],
                                          self.controller._duplikat)
                    if dlg.rezultat == "zameni":
                        ok = self.controller.resi_duplikat("zameni")
                    elif dlg.rezultat == "dodaj":
                        ok = self.controller.resi_duplikat("dodaj")
                    else:
                        # "Ne snimaj" - popuni polja podacima postojećeg unosa
                        # da korisnik vidi šta je već u bazi i može da izmeni.
                        self._popuni_iz_duplikata(entries, dlg.podaci)
                        self.controller.resi_duplikat("preskoci")
                        return
                elif ishod == "snimljeno":
                    ok = True
            if not ok:
                return
            if je_izmena:
                # Izmena je gotova: forma se zatvara (ranije je ostajala otvorena,
                # pa bi nova osoba ukucana u nju prepisala izmenjeni unos).
                ime = entries["ime_naziv"].get().strip()
                win.destroy()
                self.status("Izmena sačuvana: %s" % ime)
                return
            snimljeno_ime = entries["ime_naziv"].get().strip()
            brojac["n"] += 1
            for key, w in entries.items():
                if key in ("datum_unos", "datum_do"):
                    w.delete(0, "end")
                    w.insert(0, podrazumevani_datum())
                elif not hasattr(w, "set"):
                    w.delete(0, "end")
            info_dupli.config(text="")
            proveri_identifikator()
            potvrda.config(text="✓ Sačuvano: %s   (u ovoj formi: %d)  —  unesite sledeću osobu"
                           % (snimljeno_ime, brojac["n"]))
            duzina_pre["n"] = 0
            prepisano_za["broj"] = None
            entries["identifikator"].focus_set()

        brojac = {"n": 0}
        potvrda = ttk.Label(okvir, text="", foreground="#0a6b0a", font=("Segoe UI", 10, "bold"))
        potvrda.grid(row=len(redovi), column=0, columnspan=4, sticky="w", pady=(8, 0))
        dugmad = ttk.Frame(okvir)
        dugmad.grid(row=len(redovi) + 1, column=0, columnspan=3, pady=15)
        tekst_dugmeta = "Sačuvaj izmene" if je_izmena else "Sačuvaj i unesi sledeću"
        btn_sacuvaj = ttk.Button(dugmad, text=tekst_dugmeta, command=sacuvaj)
        btn_sacuvaj.pack(side="left", padx=5)
        ttk.Button(dugmad, text="Zatvori", command=win.destroy).pack(side="left", padx=5)

        redosled_tab = [entries[k] for k, _, _ in redovi] + [btn_sacuvaj]

        def tab_napred(ev: tk.Event) -> str:
            try:
                idx = redosled_tab.index(win.focus_get())
            except ValueError:
                idx = -1
            sledeci = redosled_tab[(idx + 1) % len(redosled_tab)]
            sledeci.focus_set()
            if isinstance(sledeci, ttk.Entry):
                sledeci.select_range(0, "end")
            return "break"

        def tab_nazad(ev: tk.Event) -> str:
            try:
                idx = redosled_tab.index(win.focus_get())
            except ValueError:
                idx = 0
            prethodni = redosled_tab[(idx - 1) % len(redosled_tab)]
            prethodni.focus_set()
            if isinstance(prethodni, ttk.Entry):
                prethodni.select_range(0, "end")
            return "break"

        def enter_sacuvaj(ev: tk.Event) -> str:
            sacuvaj()
            return "break"

        def enter_napred(ev: tk.Event) -> str:
            # Enter prelazi na sledeće polje (kao Tab). Ranije je Enter odmah
            # snimao, pa je pritisnut na pola forme davao "Popunite sva obavezna
            # polja!" — korisnik je morao da koristi Tab da bi prošao kroz polja.
            return tab_napred(ev)

        for w in redosled_tab[:-1]:
            w.bind("<Tab>", tab_napred)
            w.bind("<Shift-Tab>", tab_nazad)
            w.bind("<Return>", enter_napred)
        # Snimanje samo na dugme: Enter ili Space kad je dugme u fokusu.
        btn_sacuvaj.bind("<Return>", enter_sacuvaj)
        btn_sacuvaj.bind("<space>", enter_sacuvaj)
        entries["vrsta_tip"].focus_set()
        return win
