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
from view import tema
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
        # Uže od ovoga bi sakrilo kolonu Iznos i zbir ispod tabele
        self.najmanje = (min(1060, self.winfo_screenwidth()), min(560, self.winfo_screenheight()))
        self.minsize(*self.najmanje)
        self._postavi_ikonu()
        self.dark_theme = tema.sistem_je_taman(self)
        self.boje = tema.primeni(self, self.dark_theme)

        # Baza dolazi iz Controller-a (set_controller)
        self.db: Any = None
        # Aktivni filter tabele (funkcija red -> bool) ili None
        self.filter: Any = None
        self._odlozena_pretraga: Optional[str] = None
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
        self.bind("<Control-f>", lambda e: self.u_pretragu())
        self.bind("<Command-f>", lambda e: self.u_pretragu())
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
        alat_meni.add_command(label="Detaljna pretraga...", command=self.pretraga)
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
        alat_meni.add_separator()
        self.theme_menu_item = alat_meni.add_command(label=self._naziv_teme(), command=self.promeni_temu)

        # Izbor podnosioca i godine
        traka = ttk.Frame(self, padding=(10, 10, 10, 0))
        traka.pack(fill="x")
        ttk.Label(traka, text="Podnosilac", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.podnosilac_var = tk.StringVar()
        self.podnosilac_combo = ttk.Combobox(traka, textvariable=self.podnosilac_var,
                                             state="readonly", width=34)
        self.podnosilac_combo.pack(side="left", padx=(6, 18))
        self.podnosilac_combo.bind("<<ComboboxSelected>>", lambda e: self._izabran_podnosilac())
        ttk.Label(traka, text="Godina", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.godina_var = tk.StringVar()
        self.godina_combo = ttk.Combobox(traka, textvariable=self.godina_var, state="readonly", width=8)
        self.godina_combo.pack(side="left", padx=6)
        self.godina_combo.bind("<<ComboboxSelected>>", lambda e: self._izabrana_godina())
        ttk.Button(traka, text="+ Nova godina", command=self.nova_godina).pack(side="left", padx=4)
        ttk.Button(traka, text="Podnosioci...", command=self.otvori_podnosioca).pack(side="right")

        # Upozorenje (nepotpun podnosilac, uključen filter) — vidi se samo kad ga ima
        self.traka_poruka = ttk.Frame(self, padding=(12, 6, 12, 0))
        self.info_podnosioc = ttk.Label(self.traka_poruka, font=("Segoe UI", 10))
        self.info_podnosioc.pack(side="left")
        self.filter_label = ttk.Label(self.traka_poruka, text="", font=("Segoe UI", 9, "bold"))
        self.filter_label.pack(side="right")

        # Rad sa unosima i brza pretraga
        self.traka_unosa = ttk.Frame(self, padding=(10, 10, 10, 4))
        self.traka_unosa.pack(fill="x")
        ttk.Button(self.traka_unosa, text="+ Dodaj unos", style="Glavno.TButton",
                   command=self.dodaj_osobu).pack(side="left")
        self.btn_izmeni = ttk.Button(self.traka_unosa, text="Izmeni", command=self.izmeni_osobu)
        self.btn_izmeni.pack(side="left", padx=(8, 0))
        ttk.Button(self.traka_unosa, text="Obriši", command=self.obrisi_osobu).pack(side="left", padx=8)
        ttk.Button(self.traka_unosa, text="Filteri", command=self.otvori_filtere).pack(side="right")
        self.btn_ocisti = ttk.Button(self.traka_unosa, text="✕", width=2, command=self.ocisti_pretragu)
        self.btn_ocisti.pack(side="right", padx=(4, 8))
        self.brza_var = tk.StringVar()
        self.brza_polje = ttk.Entry(self.traka_unosa, textvariable=self.brza_var, width=24)
        self.brza_polje.pack(side="right")
        self.brza_polje.bind("<Escape>", lambda e: self.ocisti_pretragu())
        ttk.Label(self.traka_unosa, text="Pretraži ime, JMBG ili opštinu").pack(side="right", padx=(12, 6))
        self.brza_var.trace_add("write", lambda *a: self._zakazi_pretragu())

        # Notebook sa tabovima
        # Notebook se pakuje tek POSLE donjih traka (vidi kraj __init__), da
        # tabela/grafikoni ne bi izgurali dugmad van prozora.
        notebook = self.notebook = ttk.Notebook(self)

        # Tab 1: Svi unosi
        tab_svi = ttk.Frame(notebook)
        notebook.add(tab_svi, text="Svi unosi")
        kolone = ("rb", "tip", "identifikator", "ime_naziv", "opstina", "adresa", "telefon", "datum", "iznos")
        naslovi = {"rb": "R.br", "tip": "Vrsta prometa", "identifikator": "JMBG/PIB/EBS",
                   "ime_naziv": "Ime / Naziv", "opstina": "Opština", "adresa": "Adresa",
                   "telefon": "Telefon", "datum": "Datum", "iznos": "Iznos (RSD)"}
        sirine = {"rb": 45, "tip": 110, "identifikator": 115, "ime_naziv": 150,
                  "opstina": 115, "adresa": 105, "telefon": 100, "datum": 160, "iznos": 90}
        self.tree = ttk.Treeview(tab_svi, columns=kolone, show="headings", height=12)
        for k in kolone:
            strana = "e" if k in ("rb", "iznos") else "w"
            self.tree.heading(k, text=naslovi[k], anchor=strana, command=lambda c=k: self.sort_by(c))
            self.tree.column(k, width=sirine[k], anchor=strana)
        self._boje_redova()
        self.tree.pack(side="left", fill="both", expand=True)

        # Dvoklik na red u tabeli za izmenu
        self.tree.bind("<Double-1>", lambda e: self.izmeni_osobu())

        # Kontekstni meni
        self.context_menu_row = tk.Menu(self, tearoff=0)
        self.context_menu_empty = tk.Menu(self, tearoff=0)
        self.context_menu_empty.add_command(label="Dodaj unos", command=self.dodaj_osobu)
        self.context_menu_empty.add_command(label="Prikaži sve unose", command=self.ocisti_pretragu)

        self.tree.bind("<Button-3>", self.prikazi_kontekstni_meni)
        self.tree.bind("<Button-2>", self.prikazi_kontekstni_meni)  # macOS

        sb = ttk.Scrollbar(tab_svi, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y", before=self.tree)
        self.tree.configure(yscrollcommand=sb.set)

        # Strane: dugmad se vide samo kad ima više od jedne strane (100 unosa)
        self.page_size = 100
        self.current_page = 0
        self.total_pages = 0
        self.paginacija_frame = ttk.Frame(tab_svi)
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
            strana = "e" if k in ("broj", "iznos") else "w"
            self.tree_opstine.heading(k, text=self.NASLOVI_TABOVA[k], anchor=strana)
            self.tree_opstine.column(k, width=150, anchor=strana)
        self.tree_opstine.pack(side="left", fill="both", expand=True)
        sb_opstine = ttk.Scrollbar(tab_opstine, orient="vertical", command=self.tree_opstine.yview)
        sb_opstine.pack(side="right", fill="y", before=self.tree_opstine)
        self.tree_opstine.configure(yscrollcommand=sb_opstine.set)

        # Tab 3: Po vrsti prometa
        tab_vrste = ttk.Frame(notebook)
        notebook.add(tab_vrste, text="Po vrsti prometa")
        kolone_vrste = ("vrsta", "broj", "iznos")
        self.tree_vrste = ttk.Treeview(tab_vrste, columns=kolone_vrste, show="headings", height=12)
        for k in kolone_vrste:
            strana = "e" if k in ("broj", "iznos") else "w"
            self.tree_vrste.heading(k, text=self.NASLOVI_TABOVA[k], anchor=strana)
            self.tree_vrste.column(k, width=150, anchor=strana)
        self.tree_vrste.pack(side="left", fill="both", expand=True)
        sb_vrste = ttk.Scrollbar(tab_vrste, orient="vertical", command=self.tree_vrste.yview)
        sb_vrste.pack(side="right", fill="y", before=self.tree_vrste)
        self.tree_vrste.configure(yscrollcommand=sb_vrste.set)

        # Tab 4: Po datumu
        tab_datumi = ttk.Frame(notebook)
        notebook.add(tab_datumi, text="Po datumu")
        kolone_datumi = ("datum", "broj", "iznos")
        self.tree_datumi = ttk.Treeview(tab_datumi, columns=kolone_datumi, show="headings", height=12)
        for k in kolone_datumi:
            strana = "e" if k in ("broj", "iznos") else "w"
            self.tree_datumi.heading(k, text=self.NASLOVI_TABOVA[k], anchor=strana)
            self.tree_datumi.column(k, width=150, anchor=strana)
        self.tree_datumi.pack(side="left", fill="both", expand=True)
        sb_datumi = ttk.Scrollbar(tab_datumi, orient="vertical", command=self.tree_datumi.yview)
        sb_datumi.pack(side="right", fill="y", before=self.tree_datumi)
        self.tree_datumi.configure(yscrollcommand=sb_datumi.set)

        # Tab 5: Grafikoni
        tab_grafikoni = ttk.Frame(notebook)
        notebook.add(tab_grafikoni, text="Grafikoni")
        self.grafikoni_frame = ttk.Frame(tab_grafikoni)
        self.grafikoni_frame.pack(fill="both", expand=True)

        # Status bar (najdonji red)
        status_bar = ttk.Frame(self)
        status_bar.pack(fill="x", side="bottom")
        self.status_label = ttk.Label(status_bar, text="Ctrl+N novi unos  ·  dvoklik izmena  ·  "
                                      "desni klik više komandi  ·  Ctrl+F pretraga  ·  Ctrl+Z poništi",
                                      font=("Segoe UI", 9), foreground=self.boje["sivo"])
        self.status_label.pack(side="left", padx=12, pady=(0, 4))

        # „Obriši SVE“ je namerno samo u meniju Unos (da se ne klikne greškom)
        btns = ttk.Frame(self, padding=(10, 2, 10, 8))
        btns.pack(fill="x", side="bottom")
        for i, (tekst, komanda) in enumerate((("Statistika", self.statistika),
                                              ("Po osobi", self.pregled_po_osobi),
                                              ("Izvoz u Excel", self.export_xlsx),
                                              ("Izveštaj", self.export_html))):
            ttk.Button(btns, text=tekst, command=komanda).pack(side="left", padx=(0 if i == 0 else 8, 0))
        ttk.Button(btns, text="Napravi XML prijavu", style="Glavno.TButton",
                   command=self.generisi).pack(side="right")
        self.ukupno_label = ttk.Label(btns, font=("Segoe UI", 11, "bold"))
        self.ukupno_label.pack(side="right", padx=16)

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
        sacuvana = self.db.meta("tema", "")
        if sacuvana and (sacuvana == "tamna") != self.dark_theme:
            self.promeni_temu(sacuvaj=False)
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
                w, h = max(self.najmanje[0], min(w, sw)), max(self.najmanje[1], min(h, sh))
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

    # --- Desni klik na red ------------------------------------------------------
    def _izabrani_unos(self) -> Optional[Dict[str, Any]]:
        """Izabrani unos iz BAZE (tabela brojeve pretvara i gubi nulu na početku)."""
        sel = self.tree.selection()
        return self.db.ucitaj_unos(int(sel[0])) if sel and self.db else None

    def napuni_meni_reda(self, o: Dict[str, Any]) -> None:
        """Komande desnog klika za unos ``o``."""
        m = self.context_menu_row
        m.delete(0, "end")
        tip = VRSTE_IDENTIFIKATORA.get(str(o["vrsta_identifikatora"]), "broj")
        samo_on = self.brza_var.get().strip() == o["identifikator"]
        m.add_command(label="Izmeni unos", command=self.izmeni_osobu)
        m.add_command(label="Novi unos za ovu osobu", command=self.novi_za_osobu)
        m.add_command(label="Dupliraj unos", command=self.dupliraj_unos)
        m.add_separator()
        m.add_command(label="Svi unosi ove osobe...", command=self.svi_unosi_osobe)
        if samo_on:
            m.add_command(label="Prikaži sve unose", command=self.ocisti_pretragu)
        else:
            m.add_command(label="Prikaži samo ovu osobu",
                          command=lambda: self.pretrazi_odmah(o["identifikator"]))
        m.add_separator()
        m.add_command(label="Kopiraj %s" % tip, command=self.kopiraj_id)
        m.add_command(label="Kopiraj ceo red (za Excel)", command=self.kopiraj_red)
        m.add_separator()
        m.add_command(label="Obriši unos...", command=self.obrisi_osobu)

    def prikazi_kontekstni_meni(self, event: tk.Event) -> None:
        """Desni klik: komande za red, ili za praznu površinu tabele."""
        meni = self.context_menu_empty
        item = self.tree.identify_row(event.y)
        if item:
            self.tree.selection_set(item)
            o = self._izabrani_unos()
            if o:
                self.napuni_meni_reda(o)
                meni = self.context_menu_row
        try:
            meni.tk_popup(event.x_root, event.y_root)
        finally:
            meni.grab_release()

    # Podaci osobe koji se prenose u nov unos (bez vrste prometa, datuma i iznosa ne može)
    _POLJA_OSOBE = ("vrsta_prometa", "vrsta_identifikatora", "identifikator", "ime_naziv", "opstina",
                    "adresa", "email_osobe", "telefon", "broj_gazdinstva", "naziv_gazdinstva")

    def novi_za_osobu(self) -> None:
        """Nov unos sa popunjenim podacima osobe; ostaju datum i iznos."""
        o = self._izabrani_unos()
        if o:
            self.forma_osobe({k: o[k] for k in self._POLJA_OSOBE})

    def dupliraj_unos(self) -> None:
        """Nov unos sa svim podacima izabranog (i datumom i iznosom)."""
        o = self._izabrani_unos()
        if o:
            self.forma_osobe({k: v for k, v in o.items() if k != "id"})

    def svi_unosi_osobe(self) -> None:
        o = self._izabrani_unos()
        if o and self.controller:
            self.controller.pregled_po_osobi(o["identifikator"])

    def kopiraj_id(self) -> None:
        """Kopira JMBG/PIB/EBS izabranog unosa (sa nulom na početku)."""
        o = self._izabrani_unos()
        if o:
            self.clipboard_clear()
            self.clipboard_append(o["identifikator"])
            self.status("Kopirano: %s" % o["identifikator"])

    def kopiraj_red(self) -> None:
        """Kopira red za lepljenje u Excel. JMBG i telefon idu kao ="..." jer
        bi ih Excel inače pretvorio u broj i obrisao nulu na početku."""
        o = self._izabrani_unos()
        if not o:
            return
        def tekst(v: Any) -> str:
            t = " ".join(str(v or "").split())
            return "'" + t if t[:1] in ("=", "+", "-", "@") else t
        polja = [tekst(VRSTE_PROMETA.get(str(o["vrsta_prometa"]), "")),
                 '="%s"' % o["identifikator"], tekst(o["ime_naziv"]), tekst(o["opstina"]),
                 tekst(o["adresa"]), '="%s"' % o["telefon"], datum_za_prikaz(o["datum"]),
                 datum_za_prikaz(o["datum_do"]), str(o["iznos_prometa"])]
        self.clipboard_clear()
        self.clipboard_append("\t".join(polja))
        self.status("Red je kopiran — nalepite ga u Excel (Ctrl+V)")

    # --- Brza pretraga iznad tabele ---------------------------------------------
    def u_pretragu(self) -> str:
        self.notebook.select(0)
        self.brza_polje.focus_set()
        self.brza_polje.select_range(0, "end")
        return "break"

    def _zakazi_pretragu(self) -> None:
        """Tabela se osvežava kad kucanje zastane (200 ms), ne na svaki taster."""
        if self._odlozena_pretraga:
            self.after_cancel(self._odlozena_pretraga)
        self._odlozena_pretraga = self.after(200, self._primeni_pretragu)

    def _primeni_pretragu(self) -> None:
        if self._odlozena_pretraga:
            self.after_cancel(self._odlozena_pretraga)
            self._odlozena_pretraga = None
        self.current_page = 0
        self.osvezi_tabelu()

    def pretrazi_odmah(self, tekst: str) -> None:
        self.brza_var.set(tekst)
        self._primeni_pretragu()

    def ocisti_pretragu(self) -> None:
        self.pretrazi_odmah("")

    def _odgovara_pretrazi(self, o: Dict[str, Any], kljuc: str) -> bool:
        from model.pismo import kljuc_pretrage
        return (kljuc in o["identifikator"] or kljuc in kljuc_pretrage(o["ime_naziv"])
                or kljuc in kljuc_pretrage(o["opstina"]))

    def status(self, tekst: str) -> None:
        """Kratka poruka u statusnoj traci (umesto iskačućeg prozora)."""
        self.status_label.config(text=tekst, foreground=self.boje["ok"])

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
                                       foreground=self.boje["greska"])
            self._prikazi_traku_poruka()
            return
        if not self.db.godina:
            self.info_podnosioc.config(text="[!] Podnosilac „%s“ nema nijednu godinu — kliknite „+ Nova godina“"
                                       % p["naziv"], foreground=self.boje["greska"])
            self._prikazi_traku_poruka()
            return
        greske, _ = proveri_podnosioca(p)
        if greske:
            self.info_podnosioc.config(text="[!] Podaci podnosioca nisu potpuni (%s) — XML se ne može napraviti"
                                       % greske[0], foreground=self.boje["greska"])
        else:
            self.info_podnosioc.config(text="")
        self._prikazi_traku_poruka()

    def _prikazi_traku_poruka(self) -> None:
        if self.info_podnosioc.cget("text") or self.filter_label.cget("text"):
            self.traka_poruka.pack(fill="x", before=self.traka_unosa)
        else:
            self.traka_poruka.pack_forget()

    NASLOVI_TABOVA = {"opstina": "Opština", "vrsta": "Vrsta prometa", "datum": "Datum",
                      "broj": "Broj unosa", "iznos": "Iznos (RSD)"}

    NASLOVI_KOLONA = {"rb": "R.br", "tip": "Vrsta prometa", "identifikator": "JMBG/PIB/EBS",
                      "ime_naziv": "Ime / Naziv", "opstina": "Opština", "adresa": "Adresa",
                      "telefon": "Telefon", "datum": "Datum", "iznos": "Iznos (RSD)"}

    def osvezi_naslove_kolona(self) -> None:
        for k, tekst in self.NASLOVI_KOLONA.items():
            if k == self.sort_column:
                tekst += " ▼" if self.sort_reverse else " ▲"
            self.tree.heading(k, text=tekst)

    def osvezi_tabelu(self) -> None:
        """Tabela: filter i sortiranje važe za SVE unose, pa tek onda strane.

        Ranije se sortirala samo trenutna strana od 100 unosa. R.br je redni broj
        unosa (isti kao RedniBroj u XML-u), bez obzira na sortiranje.
        """
        self.tree.delete(*self.tree.get_children())
        svi = [(rb, o) for rb, o in enumerate(self.db.ucitaj_ljude(), start=1)] if self.db else []
        redovi = [(rb, o) for rb, o in svi if self.filter is None or self.filter(o)]
        from model.pismo import kljuc_pretrage
        trazi = kljuc_pretrage(self.brza_var.get().strip())
        if trazi:
            redovi = [(rb, o) for rb, o in redovi if self._odgovara_pretrazi(o, trazi)]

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
        for i, (rb, o) in enumerate(redovi[pocetak:pocetak + self.page_size]):
            od, do = datum_za_prikaz(o["datum"]), datum_za_prikaz(o["datum_do"])
            self.tree.insert("", "end", iid=str(o["id"]), tags=("paran",) if i % 2 else (), values=(
                rb, {"1": "Poljoprivreda", "2": "Sek. sirovine"}.get(o["vrsta_prometa"], "?"), o["identifikator"],
                o["ime_naziv"], o["opstina"], o["adresa"], o["telefon"],
                od if od == do else "%s – %s" % (od, do),
                format(o["iznos_prometa"], ",").replace(",", ".")))

        fmt = lambda n: format(n, ",").replace(",", ".")
        ukupno = sum(o["iznos_prometa"] for _, o in redovi)
        if self.filter is not None or trazi:
            self.ukupno_label.config(text="Prikazano %d od %d  |  %s RSD" % (len(redovi), len(svi), fmt(ukupno)))
        else:
            self.ukupno_label.config(text="%d unosa  |  Ukupno: %s RSD" % (len(svi), fmt(ukupno)))
        self.filter_label.config(foreground=self.boje["upozorenje"], text="" if self.filter is None
                                 else "FILTER JE UKLJUČEN (Filteri → Očisti filter)")
        self._prikazi_traku_poruka()
        self.btn_ocisti.state(["!disabled"] if self.brza_var.get() else ["disabled"])
        self.page_label.config(text="Strana %d/%d" % (self.current_page + 1, self.total_pages))
        if self.total_pages > 1:
            self.paginacija_frame.pack(side="bottom", fill="x", padx=8, pady=6, before=self.tree)
        else:
            self.paginacija_frame.pack_forget()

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

    def _naziv_teme(self) -> str:
        return "Svetla tema" if self.dark_theme else "Tamna tema"

    def _boje_redova(self) -> None:
        self.tree.tag_configure("paran", background=self.boje["red2"])

    def promeni_temu(self, sacuvaj: bool = True) -> None:
        """Menja svetlu i tamnu temu; izbor se pamti za sledeće pokretanje."""
        self.dark_theme = not self.dark_theme
        self.boje = tema.primeni(self, self.dark_theme)
        self._boje_redova()
        self.status_label.config(foreground=self.boje["sivo"])
        self.alat_meni.entryconfigure(self.alat_meni.index("end"), label=self._naziv_teme())
        if self.db is not None:
            if sacuvaj:
                self.db.postavi_meta("tema", "tamna" if self.dark_theme else "svetla")
            self.osvezi_tabelu()
            self.osvezi_info()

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
            podrazumevano: Podaci kojima se forma popunjava (izmena, dupliranje,
                novi unos za istu osobu). Datumi koji nedostaju ostaju današnji.
            indeks_izmene: ID unosa koji se menja; None = snima se NOV unos.

        Returns:
            Toplevel prozor forme (za testove i programsko zatvaranje).
        """
        win = tk.Toplevel(self)
        je_izmena = indeks_izmene is not None
        win.title("Izmena unosa" if je_izmena else "Novi unos")
        win.grab_set(); win.resizable(False, False)
        okvir = ttk.Frame(win, padding=(16, 12, 16, 14))
        okvir.pack(fill="both", expand=True)

        vrste_pr = {"Poljoprivredni proizvodi/usluge": "1", "Sekundarne sirovine": "2"}
        vrste_id = {"JMBG": "1", "PIB": "0", "EBS": "5"}
        entries: Dict[str, Any] = {}
        self._poslednja_forma = entries  # za testove
        # Jedna kolona, tri grupe. Redosled ovde = redosled za Enter i Tab.
        grupe = [
            ("Osoba", [
                ("id_tip", "Identifikator", list(vrste_id.keys())),
                ("identifikator", "Broj (JMBG / PIB / EBS)", None),
                ("ime_naziv", "Ime i prezime / Naziv", None),
                ("opstina", "Opština", None),
                ("adresa", "Adresa", None),
                ("telefon", "Broj telefona", None),
                ("email_osobe", "E-pošta (nije obavezno)", None)]),
            ("Promet", [
                ("vrsta_tip", "Vrsta prometa", list(vrste_pr.keys())),
                ("datum_unos", "Datum od", None),
                ("datum_do", "Datum do", None),
                ("iznos_prometa", "Iznos (RSD, ceo broj)", None)]),
            ("Gazdinstvo", [
                ("broj_gazdinstva", "Broj gazdinstva", None),
                ("naziv_gazdinstva", "Naziv gazdinstva", None)]),
        ]
        redovi = [polje for _, polja in grupe for polje in polja]
        boje = self.boje
        kalendari: Dict[str, ttk.Button] = {}
        for naziv, polja in grupe:
            if naziv == "Gazdinstvo":
                # Sklopljeno: retko treba, a produžava formu
                dugme_gazd = ttk.Button(okvir, style="Grupa.TButton", takefocus=False)
                dugme_gazd.pack(fill="x")
                grupa: Any = ttk.Frame(okvir, padding=(12, 2, 12, 4))
            else:
                grupa = ttk.LabelFrame(okvir, text=naziv, padding=(12, 4, 12, 8))
                grupa.pack(fill="x", pady=(0, 8))
            grupa.columnconfigure(0, minsize=190)
            grupa.columnconfigure(1, weight=1)
            red = 0
            for key, label, opcije in polja:
                ttk.Label(grupa, text=label).grid(row=red, column=0, sticky="w", pady=3)
                if opcije:
                    w: Any = ttk.Combobox(grupa, values=opcije, state="readonly", width=38)
                    # Podrazumevano za novi unos: sekundarne sirovine, JMBG
                    w.current(1 if key == "vrsta_tip" else 0)
                    self._strelice_menjaju_izbor(w)
                elif key in ("datum_unos", "datum_do"):
                    w = DatumEntry(grupa, width=34)
                    w.configure(justify="left")
                    kalendari[key] = ttk.Button(grupa, text="\U0001F4C5", width=3, takefocus=False)
                    kalendari[key].grid(row=red, column=2, padx=(6, 0))
                elif key == "opstina":
                    w = self._polje_opstine(grupa)
                else:
                    w = ttk.Entry(grupa, width=40)
                w.grid(row=red, column=1, sticky="ew", pady=3,
                       columnspan=1 if key in ("datum_unos", "datum_do") else 2)
                entries[key] = w
                red += 1
                if key == "identifikator":
                    # Poruke o broju stoje ispod polja, u uvek istom prostoru
                    poruke = ttk.Frame(grupa)
                    poruke.grid(row=red, column=1, columnspan=2, sticky="w")
                    red += 1
                elif key == "datum_do":
                    ttk.Label(grupa, text="datum kucajte samo ciframa, npr. 01052026",
                              foreground=boje["sivo"], font=("Segoe UI", 9)).grid(
                                  row=red, column=1, columnspan=2, sticky="w")
                    red += 1
        okvir_gazd = grupa

        # Gazdinstvo se samo otvara za poljoprivredu ili kad ima podataka;
        # klik na naslov ga otvara i zatvara ručno.
        gazd = {"otvoreno": False}

        def prikazi_gazdinstvo(otvori: bool) -> None:
            gazd["otvoreno"] = otvori
            ima = any(entries[k].get().strip() for k in ("broj_gazdinstva", "naziv_gazdinstva"))
            dugme_gazd.config(text="%s Gazdinstvo  (%s)" % (
                "▾" if otvori else "▸", "popunjeno" if ima and not otvori else "nije obavezno"))
            if otvori:
                okvir_gazd.pack(fill="x", after=dugme_gazd)
            else:
                okvir_gazd.pack_forget()

        def osvezi_gazdinstvo() -> None:
            prikazi_gazdinstvo(vrste_pr.get(entries["vrsta_tip"].get()) == "1" or any(
                entries[k].get().strip() for k in ("broj_gazdinstva", "naziv_gazdinstva")))

        dugme_gazd.configure(command=lambda: prikazi_gazdinstvo(not gazd["otvoreno"]))
        entries["vrsta_tip"].bind("<<ComboboxSelected>>", lambda e: osvezi_gazdinstvo())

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

        napomena_id = ttk.Label(poruke, text="", font=("Segoe UI", 9))
        napomena_id.pack(side="left")

        def limit_za_tip() -> int:
            return DUZINA_IDENTIFIKATORA.get(vrste_id.get(entries["id_tip"].get(), "1"), 13)

        def proveri_identifikator() -> None:
            try:
                v = entries["identifikator"].get().strip()
                lim = limit_za_tip()
                if not v:
                    napomena_id.config(text="(%d cifara)" % lim, foreground=boje["sivo"])
                elif len(v) > lim:
                    napomena_id.config(text="[X] %d cifara, a %s ima %d — proverite tip"
                                       % (len(v), entries["id_tip"].get(), lim), foreground=boje["greska"])
                elif len(v) < lim:
                    napomena_id.config(text="(uneseno %d/%d)" % (len(v), lim), foreground=boje["sivo"])
                elif entries["id_tip"].get() == "JMBG":
                    if validan_jmbg(v):
                        napomena_id.config(text="[OK] ispravan JMBG", foreground=boje["ok"])
                    else:
                        napomena_id.config(text="[X] NEISPRAVAN JMBG!", foreground=boje["greska"])
                elif entries["id_tip"].get() == "EBS":
                    if validan_ebs(v):
                        napomena_id.config(text="[OK] ispravan EBS", foreground=boje["ok"])
                    else:
                        napomena_id.config(text="[X] NEISPRAVAN EBS!", foreground=boje["greska"])
                elif validan_pib(v):
                    napomena_id.config(text="[OK] ispravan PIB", foreground=boje["ok"])
                else:
                    napomena_id.config(text="[X] NEISPRAVAN PIB!", foreground=boje["greska"])
            except Exception as e:
                napomena_id.config(text="GRESKA: " + str(e), foreground=boje["greska"])

        def azuriraj_limit() -> None:
            # Promena tipa (npr. JMBG → PIB) NE briše cifre: broj se samo
            # označi kao neispravan, pa se lako vrati tip ili ispravi broj.
            duzina_pre["n"] = len(entries["identifikator"].get())
            proveri_identifikator()

        info_dupli = ttk.Label(poruke, text="", font=("Segoe UI", 9))
        info_dupli.pack(side="left", padx=(8, 0))

        # Broj za koji su podaci već prepisani — da se ne prepisuju ponovo
        # (i ne pregaze ručne izmene) na svaki sledeći taster.
        # U izmeni i dupliranju podaci su već popunjeni: prolazak kroz polje ne sme
        # da ih zameni podacima iz nekog drugog unosa iste osobe.
        prepisano_za: Dict[str, Optional[str]] = {
            "broj": (podrazumevano or {}).get("identifikator")}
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
                        osvezi_gazdinstvo()
                        info_dupli.config(
                            text="↻ podaci prepisani, unesite datum i iznos",
                            foreground=boje["ok"])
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
                info_dupli.config(text="GRESKA: " + str(e), foreground=boje["greska"])

        entries["identifikator"].bind("<KeyRelease>", na_kucanje)
        # Nalepljen broj (Cmd/Ctrl+V, desni klik) ne daje KeyRelease za svaku cifru
        entries["identifikator"].bind("<<Paste>>", lambda e: win.after_idle(na_kucanje))
        entries["identifikator"].bind("<FocusOut>", lambda e: na_kucanje())
        entries["id_tip"].bind("<<ComboboxSelected>>", lambda e: azuriraj_limit())
        proveri_identifikator()

        def otvori_kalendar(key: str) -> None:
            Kalendar(entries[key], entries[key].winfo_rootx(),
                     entries[key].winfo_rooty() + entries[key].winfo_height() + 2)

        for key, dugme in kalendari.items():
            dugme.configure(command=lambda k=key: otvori_kalendar(k))

        if podrazumevano:
            mapa = {"vrsta_tip": next((k for k, v in vrste_pr.items()
                                       if v == podrazumevano.get("vrsta_prometa")), list(vrste_pr)[0]),
                    "id_tip": next((k for k, v in vrste_id.items()
                                    if v == podrazumevano.get("vrsta_identifikatora")), list(vrste_id)[0])}
            for key, w in entries.items():
                if key in ("datum_unos", "datum_do"):
                    datum_key = "datum" if key == "datum_unos" else "datum_do"
                    if datum_key not in podrazumevano:
                        continue   # novi unos za istu osobu: ostaje današnji datum
                    w.delete(0, "end")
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
        osvezi_gazdinstvo()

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
                        osvezi_gazdinstvo()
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
            osvezi_gazdinstvo()
            potvrda.config(text="✓ Sačuvano: %s  (ukupno %d)"
                           % (snimljeno_ime, brojac["n"]))
            duzina_pre["n"] = 0
            prepisano_za["broj"] = None
            entries["identifikator"].focus_set()

        brojac = {"n": 0}
        dugmad = ttk.Frame(okvir)
        dugmad.pack(fill="x", side="bottom", pady=(8, 0))
        btn_sacuvaj = ttk.Button(dugmad, text="Sačuvaj izmene" if je_izmena else "Sačuvaj i unesi sledeću",
                                 style="Glavno.TButton", command=sacuvaj)
        btn_sacuvaj.pack(side="right")
        ttk.Button(dugmad, text="Zatvori", command=win.destroy).pack(side="right", padx=8)
        potvrda = ttk.Label(okvir, text="", foreground=boje["ok"], font=("Segoe UI", 10, "bold"),
                            wraplength=540)
        potvrda.pack(fill="x", side="bottom")

        def redosled() -> list:
            """Polja redom kako stoje na ekranu; sklopljeno gazdinstvo se preskače."""
            return [entries[k] for k, _, _ in redovi if gazd["otvoreno"] or
                    k not in ("broj_gazdinstva", "naziv_gazdinstva")] + [btn_sacuvaj]

        def tab_napred(ev: tk.Event) -> str:
            redosled_tab = redosled()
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
            redosled_tab = redosled()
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

        for w in entries.values():
            w.bind("<Tab>", tab_napred)
            w.bind("<Shift-Tab>", tab_nazad)
            w.bind("<Return>", enter_napred)
        # Snimanje samo na dugme: Enter ili Space kad je dugme u fokusu.
        btn_sacuvaj.bind("<Return>", enter_sacuvaj)
        btn_sacuvaj.bind("<space>", enter_sacuvaj)
        prvo = "datum_unos" if podrazumevano and not je_izmena else "identifikator"
        entries[prvo].focus_set()
        entries[prvo].select_range(0, "end")
        return win
