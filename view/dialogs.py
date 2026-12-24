"""Dialog (prozor) komponente za view layer.

Sadrži Toplevel dijaloge: ProzorFiltera, ProzorPodnosioca,
ProzorPretrage, ProzorStatistike.
"""

from __future__ import annotations

import datetime
from typing import Dict, List, Optional

import tkinter as tk
from tkinter import ttk, messagebox

from model import (Database, VRSTE_IDENTIFIKATORA, VRSTE_PROMETA, datum_za_prikaz,
                   proveri_podnosioca, validan_jmbg)
from view.widgets import vezi_samo_cifre_telefon


class ProzorFiltera(tk.Toplevel):
    """Prozor za napredne filtere tabele.

    Attributes:
        parent: Glavni prozor.
        db: Database objekat.
        godina: Trenutna godina.
    """

    def __init__(self, parent: tk.Widget, db: Database, godina: str) -> None:
        """Inicijalizuje ProzorFiltera.

        Args:
            parent: Glavni prozor.
            db: Database objekat.
            godina: Trenutna godina.
        """
        super().__init__(parent)
        self.parent = parent
        self.db = db
        self.godina = godina
        self.title("Napredni filteri")
        # Bez fiksne veličine: prozor je onoliki koliko sadržaj traži, pa se
        # dugmad "Primeni filter" / "Očisti filter" uvek vide.
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        self.bind("<Return>", lambda e: self.primeni())
        self.bind("<Escape>", lambda e: self.destroy())

        okvir = ttk.Frame(self, padding=20)
        okvir.pack(fill="both", expand=True)

        # Filter po vrsti prometa
        ttk.Label(okvir, text="Vrsta prometa:", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 5))
        self.vrsta_var = tk.StringVar(value="Sve")
        ttk.Radiobutton(okvir, text="Sve", variable=self.vrsta_var, value="Sve").pack(anchor="w")
        ttk.Radiobutton(okvir, text="Poljoprivredni proizvodi/usluge", variable=self.vrsta_var, value="1").pack(anchor="w")
        ttk.Radiobutton(okvir, text="Sekundarne sirovine", variable=self.vrsta_var, value="2").pack(anchor="w")

        ttk.Separator(okvir, orient="horizontal").pack(fill="x", pady=10)

        # Filter po opštini
        ttk.Label(okvir, text="Opština:", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 5))
        # Iste opštine pisane različito (Šabac / Шабац / SABAC) su jedna stavka
        from model.pismo import kljuc_pretrage
        po_kljucu: Dict[str, str] = {}
        for o in db.ucitaj_ljude():
            if o.get("opstina"):
                po_kljucu.setdefault(kljuc_pretrage(o["opstina"]), o["opstina"])
        opstine = sorted(po_kljucu.values(), key=kljuc_pretrage)
        self.opstina_var = tk.StringVar(value="Sve")
        ttk.Combobox(okvir, textvariable=self.opstina_var, values=["Sve"] + opstine, state="readonly", width=35).pack(anchor="w")

        ttk.Separator(okvir, orient="horizontal").pack(fill="x", pady=10)

        # Filter po iznosu
        ttk.Label(okvir, text="Iznos (RSD):", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 5))
        self.min_var = tk.StringVar(value="0")
        self.max_var = tk.StringVar(value="")
        ttk.Label(okvir, text="Min:").pack(anchor="w")
        ttk.Entry(okvir, textvariable=self.min_var, width=15).pack(anchor="w")
        ttk.Label(okvir, text="Max:").pack(anchor="w")
        ttk.Entry(okvir, textvariable=self.max_var, width=15).pack(anchor="w")

        ttk.Separator(okvir, orient="horizontal").pack(fill="x", pady=10)

        # Filter po datumu
        ttk.Label(okvir, text="Datum:", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 5))
        self.datum_var = tk.StringVar(value="Sve")
        ttk.Radiobutton(okvir, text="Sve", variable=self.datum_var, value="Sve").pack(anchor="w")
        ttk.Radiobutton(okvir, text="Samo ovog meseca", variable=self.datum_var, value="mesec").pack(anchor="w")

        ttk.Separator(okvir, orient="horizontal").pack(fill="x", pady=10)

        dugmad = ttk.Frame(okvir)
        dugmad.pack(fill="x")
        btn_primeni = ttk.Button(dugmad, text="Primeni filter", command=self.primeni)
        btn_primeni.pack(side="left", padx=(0, 5))
        btn_ocisti = ttk.Button(dugmad, text="Očisti filter", command=self.ocisti)
        btn_ocisti.pack(side="left", padx=5)
        ttk.Button(dugmad, text="Zatvori", command=self.destroy).pack(side="right")
        self.update_idletasks()
        try:
            x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_reqwidth()) // 2
            y = parent.winfo_rooty() + 60
            self.geometry("+%d+%d" % (max(x, 0), max(y, 0)))
        except tk.TclError:
            pass

    def primeni(self) -> None:
        """Primenjuje filtere na tabelu."""
        for naziv, v in (("Min", self.min_var.get()), ("Max", self.max_var.get())):
            if v.strip() and not v.strip().replace(".", "").isdigit():
                messagebox.showerror("Napredni filteri", "%s iznos mora biti ceo broj." % naziv,
                                     parent=self)
                return
        self.parent.filtriraj_tabelu(
            vrsta=self.vrsta_var.get() if self.vrsta_var.get() != "Sve" else None,
            opstina=self.opstina_var.get() if self.opstina_var.get() != "Sve" else None,
            min_iznos=self.min_var.get().replace(".", ""),
            max_iznos=self.max_var.get().replace(".", ""),
            datum_filter=self.datum_var.get() if self.datum_var.get() != "Sve" else None,
        )
        self.destroy()

    def ocisti(self) -> None:
        """Očisti filtere."""
        self.parent.filtriraj_tabelu()
        self.destroy()


class ProzorPodnosioca(tk.Toplevel):
    """Prozor za podnosioce: lista, podaci i godine izabranog podnosioca.

    Prozor je modalan — pozivalac posle zatvaranja osvežava izbor u glavnom
    prozoru.
    """

    POLJA = [("naziv", "Naziv podnosioca (za vas):"),
             ("pib_jmbg", "PIB (9 cifara) ili JMBG (13 cifara):"),
             ("email", "E-pošta (obavezno):"),
             ("telefon", "Telefon:"),
             ("jmbg", "JMBG podnosioca (13 cifara):")]

    def __init__(self, parent: tk.Widget, db: Database, izabrani_id: Optional[int] = None,
                 blokiraj: bool = True) -> None:
        super().__init__(parent)
        self.title("Podnosioci prijave")
        self.transient(parent)
        self.db = db
        self.trenutni_id: Optional[int] = None
        # Podnosilac koji je poslednji sačuvan — glavni prozor ga posle bira.
        self.izabran_id: Optional[int] = None

        okvir = ttk.Frame(self, padding=15)
        okvir.pack(fill="both", expand=True)

        levo = ttk.Frame(okvir)
        levo.pack(side="left", fill="y", padx=(0, 15))
        ttk.Label(levo, text="Podnosioci:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.lista = tk.Listbox(levo, width=28, height=12, exportselection=False)
        self.lista.pack(fill="y", expand=True, pady=5)
        self.lista.bind("<<ListboxSelect>>", lambda e: self._izabran())
        ttk.Button(levo, text="+ Novi podnosilac", command=self._novi).pack(fill="x", pady=2)
        ttk.Button(levo, text="Obriši podnosioca", command=self._obrisi).pack(fill="x", pady=2)

        desno = ttk.Frame(okvir)
        desno.pack(side="left", fill="both", expand=True)
        self.naslov = ttk.Label(desno, text="", font=("Segoe UI", 11, "bold"))
        self.naslov.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 10))
        self.entries: Dict[str, ttk.Entry] = {}
        for red, (kljuc, opis) in enumerate(self.POLJA, start=1):
            ttk.Label(desno, text=opis).grid(row=red, column=0, sticky="w", pady=4)
            e = ttk.Entry(desno, width=36)
            e.grid(row=red, column=1, padx=8, pady=4)
            self.entries[kljuc] = e
        self.status_jmbg = ttk.Label(desno, text="", font=("Segoe UI", 9))
        self.status_jmbg.grid(row=len(self.POLJA), column=2, sticky="w")
        self.entries["jmbg"].bind("<KeyRelease>", lambda e: self._proveri_jmbg())
        vezi_samo_cifre_telefon(self.entries["telefon"])

        self.godine_label = ttk.Label(desno, text="", foreground="gray")
        self.godine_label.grid(row=len(self.POLJA) + 1, column=0, columnspan=3, sticky="w", pady=(10, 0))

        dugmad = ttk.Frame(desno)
        dugmad.grid(row=len(self.POLJA) + 2, column=0, columnspan=3, sticky="w", pady=15)
        ttk.Button(dugmad, text="Sačuvaj", command=self.sacuvaj).pack(side="left", padx=(0, 5))
        ttk.Button(dugmad, text="Zatvori", command=self.destroy).pack(side="left")

        self._osvezi_listu(izabrani_id)
        if not self._podnosioci:
            self._novi()
        self.grab_set()
        if blokiraj:
            self.wait_window(self)

    def _osvezi_listu(self, izaberi: Optional[int] = None) -> None:
        self._podnosioci = self.db.ucitaj_sve_podnosioce()
        self.lista.delete(0, "end")
        for p in self._podnosioci:
            self.lista.insert("end", "%s  (%s)" % (p["naziv"], p["pib_jmbg"] or "bez PIB-a"))
        idx = next((i for i, p in enumerate(self._podnosioci) if p["id"] == izaberi), 0)
        if self._podnosioci:
            self.lista.selection_clear(0, "end")
            self.lista.selection_set(idx)
            self._izabran()

    def _izabran(self) -> None:
        sel = self.lista.curselection()
        if not sel:
            return
        p = self._podnosioci[sel[0]]
        self.trenutni_id = p["id"]
        for k, e in self.entries.items():
            e.delete(0, "end")
            e.insert(0, p.get(k) or "")
        godine = self.db.godine_podnosioca(p["id"])
        self.naslov.config(text="Podnosilac: " + p["naziv"])
        self.godine_label.config(text="Godine: " + (", ".join(godine) if godine else "nema (dodaje se iz glavnog prozora)"))
        self._proveri_jmbg()

    def _novi(self) -> None:
        self.trenutni_id = None
        self.lista.selection_clear(0, "end")
        for e in self.entries.values():
            e.delete(0, "end")
        self.naslov.config(text="Novi podnosilac")
        self.godine_label.config(text="Posle čuvanja dobija tekuću godinu (%s)." % datetime.date.today().year)
        self.status_jmbg.config(text="")
        self.entries["naziv"].focus_set()

    def _proveri_jmbg(self) -> None:
        v = self.entries["jmbg"].get().strip()
        if not v:
            self.status_jmbg.config(text="")
        elif len(v) == 13 and v.isdigit():
            ok = validan_jmbg(v)
            self.status_jmbg.config(text="ispravan" if ok else "NEISPRAVAN", foreground="green" if ok else "red")
        else:
            self.status_jmbg.config(text="%d/13" % len(v), foreground="gray")

    def sacuvaj(self) -> bool:
        d = {k: e.get().strip() for k, e in self.entries.items()}
        greske, upozorenja = proveri_podnosioca(d)
        if greske:
            messagebox.showerror("Podnosilac nije sačuvan", "Ispravite sledeće:\n\n• " + "\n• ".join(greske),
                                 parent=self)
            return False
        if upozorenja and not messagebox.askyesno(
                "Upozorenje", "\n".join(upozorenja) + "\n\nDa li ipak želite da sačuvate?", parent=self):
            return False
        if self.trenutni_id is None:
            self.trenutni_id = self.db.dodaj_podnosioca(d, str(datetime.date.today().year))
        else:
            self.db.sacuvaj_podnosioca(d, self.trenutni_id)
        self.izabran_id = self.trenutni_id
        self._osvezi_listu(self.trenutni_id)
        messagebox.showinfo("Sačuvano", "Podaci o podnosiocu su sačuvani.", parent=self)
        return True

    def _obrisi(self) -> None:
        if self.trenutni_id is None:
            return
        p = self.db.ucitaj_podnosioca(self.trenutni_id) or {}
        broj = self.db.broj_unosa_podnosioca(self.trenutni_id)
        poruka = "Obrisati podnosioca „%s“?" % p.get("naziv", "")
        if broj:
            poruka += ("\n\nPAŽNJA: biće obrisano i svih %d njegovih unosa (sve godine).\n"
                       "Pre brisanja se pravi backup baze." % broj)
        if not messagebox.askyesno("Brisanje podnosioca", poruka, parent=self):
            return
        if broj and not messagebox.askyesno("Potvrda", "Jeste li sigurni? Brišu se i unosi.", parent=self):
            return
        self.db.obrisi_podnosioca(self.trenutni_id)
        self.trenutni_id = None
        self._osvezi_listu()
        if not self._podnosioci:
            self._novi()


class ProzorGresaka(tk.Toplevel):
    """Prozor sa spiskom grešaka (može ih biti stotine — zato tekst sa klizačem)."""

    def __init__(self, parent: tk.Widget, naslov: str, uvod: str, stavke: List[str]) -> None:
        super().__init__(parent)
        self.title(naslov)
        self.transient(parent)
        self.geometry("760x420")
        okvir = ttk.Frame(self, padding=12)
        okvir.pack(fill="both", expand=True)
        ttk.Label(okvir, text=uvod, wraplength=720, justify="left",
                  font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 8))
        # Dugmad se pakuju PRE teksta (side="bottom"), inače ih tekst izgura van prozora.
        dugmad = ttk.Frame(okvir)
        dugmad.pack(side="bottom", fill="x", pady=(8, 0))
        ttk.Button(dugmad, text="Kopiraj spisak", command=lambda: self._kopiraj(stavke)).pack(side="left")
        ttk.Button(dugmad, text="Zatvori", command=self.destroy).pack(side="right")
        tekst_okvir = ttk.Frame(okvir)
        tekst_okvir.pack(fill="both", expand=True)
        self.tekst = tk.Text(tekst_okvir, wrap="word", font=("Segoe UI", 10), height=12)
        sb = ttk.Scrollbar(tekst_okvir, command=self.tekst.yview)
        self.tekst.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tekst.pack(side="left", fill="both", expand=True)
        self.tekst.insert("1.0", "\n".join(("• " + s) if s and not s.startswith("•") else s for s in stavke))
        self.tekst.configure(state="disabled")
        self.bind("<Escape>", lambda e: self.destroy())

    def _kopiraj(self, stavke: List[str]) -> None:
        self.clipboard_clear()
        self.clipboard_append("\n".join(stavke))


class ProzorPretrage(tk.Toplevel):
    """Prozor za pretragu unosa u bazi.

    Attributes:
        db: Database objekat.
        kriterijum: Combobox za izbor kriterijuma pretrage.
        vrednost: Entry polje za unos vrednosti pretrage.
        tree: Treeview za prikaz rezultata.
    """

    def __init__(self, parent: tk.Widget, db: Database) -> None:
        """Inicijalizuje ProzorPretrage.

        Args:
            parent: Roditeljski widget.
            db: Database objekat.
        """
        super().__init__(parent)
        self.title("Pretraga")
        self.db = db
        self.geometry("700x500")

        okvir = ttk.Frame(self, padding=10)
        okvir.pack(fill="both", expand=True)

        ttk.Label(okvir, text="Pretraga po:").grid(row=0, column=0, sticky="w")
        self.kriterijum = ttk.Combobox(okvir, values=["opstina", "ime", "identifikator", "iznos_od", "iznos_do", "datum_od", "datum_do"], width=15)
        self.kriterijum.grid(row=0, column=1, padx=5)
        self.kriterijum.current(0)

        self.vrednost = ttk.Entry(okvir, width=30)
        self.vrednost.grid(row=0, column=2, padx=5)

        ttk.Button(okvir, text="Pretraži", command=self.pretrazi).grid(row=0, column=3, padx=5)
        ttk.Button(okvir, text="Prikaži sve", command=self.prikazi_sve).grid(row=0, column=4, padx=5)

        kolone = ("id", "tip", "identifikator", "ime_naziv", "opstina", "datum", "iznos")
        naslovi = {"id": "R.br", "tip": "Vrsta", "identifikator": "JMBG/PIB/EBS",
                   "ime_naziv": "Ime / naziv", "opstina": "Opština", "datum": "Datum OD", "iznos": "Iznos"}
        self.tree = ttk.Treeview(okvir, columns=kolone, show="headings", height=15)
        for k in kolone:
            self.tree.heading(k, text=naslovi[k])
            self.tree.column(k, width=80)
        self.tree.column("ime_naziv", width=150)
        self.tree.grid(row=1, column=0, columnspan=5, pady=10, sticky="nsew")

        sb = ttk.Scrollbar(okvir, orient="vertical", command=self.tree.yview)
        sb.grid(row=1, column=5, sticky="ns")
        self.tree.configure(yscrollcommand=sb.set)

        self.prikazi_sve()

    def pretrazi(self) -> None:
        """Pretražuje bazu po odabranom kriterijumu i vrednosti."""
        kriterijum = self.kriterijum.get()
        vrednost = self.vrednost.get().strip()
        if not vrednost:
            return

        self._prikazi(self.db.pretrazi_po(kriterijum, vrednost))

    def prikazi_sve(self) -> None:
        """Prikazuje sve unose izabranog podnosioca i godine."""
        self._prikazi(self.db.ucitaj_ljude())

    def _prikazi(self, redovi: list) -> None:
        redni = {o["id"]: i for i, o in enumerate(self.db.ucitaj_ljude(), start=1)}
        self.tree.delete(*self.tree.get_children())
        for r in redovi:
            self.tree.insert("", "end", values=(
                redni.get(r["id"], ""), VRSTE_IDENTIFIKATORA.get(r["vrsta_identifikatora"], ""),
                r["identifikator"], r["ime_naziv"], r["opstina"], datum_za_prikaz(r["datum"]),
                format(r["iznos_prometa"], ",").replace(",", ".")))


class ProzorStatistike(tk.Toplevel):
    """Statistika izabranog podnosioca i godine — sa klizačem (mnogo opština)."""

    def __init__(self, parent: tk.Widget, db: Database) -> None:
        super().__init__(parent)
        self.title("Statistika")
        self.db = db
        self.geometry("520x480")
        self.minsize(380, 300)

        dugmad = ttk.Frame(self, padding=(10, 0, 10, 10))
        dugmad.pack(side="bottom", fill="x")
        ttk.Button(dugmad, text="Zatvori", command=self.destroy).pack(side="right")
        self.bind("<Escape>", lambda e: self.destroy())

        # Sadržaj u Canvas-u sa klizačem, da duga lista opština ne izađe van prozora
        spoljni = ttk.Frame(self)
        spoljni.pack(fill="both", expand=True)
        platno = tk.Canvas(spoljni, highlightthickness=0)
        klizac = ttk.Scrollbar(spoljni, orient="vertical", command=platno.yview)
        platno.configure(yscrollcommand=klizac.set)
        klizac.pack(side="right", fill="y")
        platno.pack(side="left", fill="both", expand=True)
        okvir = ttk.Frame(platno, padding=10)
        prozor_id = platno.create_window((0, 0), window=okvir, anchor="nw")
        def staje() -> bool:
            return okvir.winfo_reqheight() <= platno.winfo_height()

        def raspored(e: Optional[tk.Event] = None) -> None:
            # Kad sve staje: nema klizača i nema pomeranja točkićem
            if staje():
                platno.configure(scrollregion=(0, 0, 0, platno.winfo_height()))
                platno.yview_moveto(0)
                klizac.pack_forget()
            else:
                platno.configure(scrollregion=platno.bbox("all"))
                if not klizac.winfo_ismapped():
                    klizac.pack(side="right", fill="y", before=platno)

        okvir.bind("<Configure>", raspored)

        def promena_velicine(e: tk.Event) -> None:
            platno.itemconfigure(prozor_id, width=e.width)
            raspored()
        platno.bind("<Configure>", promena_velicine)

        def tockic(e: tk.Event) -> None:
            if staje():
                return
            if e.num == 4 or e.delta > 0:
                platno.yview_scroll(-1, "units")
            else:
                platno.yview_scroll(1, "units")
        for dog in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
            self.bind(dog, tockic)

        fmt = lambda n: format(int(n or 0), ",").replace(",", ".")
        stat = db.statistika()

        ttk.Label(okvir, text="STATISTIKA", font=("Segoe UI", 14, "bold")).pack(pady=(0, 10))
        ttk.Label(okvir, text="Ukupno unosa: %s" % fmt(stat["ukupno"]),
                  font=("Segoe UI", 11)).pack(anchor="w")
        ttk.Label(okvir, text="Ukupan iznos: %s RSD" % fmt(stat["ukupan_iznos"]),
                  font=("Segoe UI", 11)).pack(anchor="w")

        ttk.Separator(okvir, orient="horizontal").pack(fill="x", pady=10)
        ttk.Label(okvir, text="Po vrsti prometa:", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        for v in stat["po_vrsti_prometa"]:
            vrsta = VRSTE_PROMETA.get(str(v["vrsta_prometa"]), str(v["vrsta_prometa"]))
            ttk.Label(okvir, text="  %s: %s unosa, %s RSD"
                      % (vrsta, fmt(v["broj"]), fmt(v["iznos"]))).pack(anchor="w")

        ttk.Separator(okvir, orient="horizontal").pack(fill="x", pady=10)
        ttk.Label(okvir, text="Po opštini (%d):" % len(stat["po_opstini"]),
                  font=("Segoe UI", 10, "bold")).pack(anchor="w")
        for v in stat["po_opstini"]:
            ttk.Label(okvir, text="  %s: %s unosa, %s RSD"
                      % (v["opstina"], fmt(v["broj"]), fmt(v["iznos"]))).pack(anchor="w")


class ProzorBackupa(tk.Toplevel):
    """Podešavanje gde se čuva backup: samo lokalno ili i u OneDrive/Google Drive/folder."""

    def __init__(self, parent: tk.Widget, db: Database) -> None:
        from model.backup_lokacije import folder_za_backup, pronadji_cloud_foldere
        from model.putanje import folder_backupa
        super().__init__(parent)
        self.title("Gde se čuva backup")
        self.db = db
        self.transient(parent)
        self.resizable(False, False)
        self._folder_za_backup = folder_za_backup

        okvir = ttk.Frame(self, padding=15)
        okvir.pack(fill="both", expand=True)
        ttk.Label(okvir, text="Backup baze", font=("Segoe UI", 13, "bold")).pack(anchor="w")
        ttk.Label(okvir, wraplength=520, justify="left", text=(
            "Program pravi backup pri pokretanju, pre brisanja i uvoza i pri zatvaranju "
            "(ako je bilo izmena). Čuva se poslednjih 30.\n\n"
            "Lokalni backup na ovom računaru se pravi UVEK:\n%s\n\n"
            "Ako izaberete OneDrive, Google Drive ili drugi folder (USB, mrežni disk), "
            "program svaki backup kopira i tamo. OneDrive / Google Drive ga zatim sami "
            "pošalju na internet — tako baza preživi i kvar ili krađu računara."
            % folder_backupa())).pack(anchor="w", pady=(6, 10))

        self.izbor = tk.StringVar(value=db.dodatni_backup_folder())
        ttk.Radiobutton(okvir, text="Samo lokalno (na ovom računaru)", value="",
                        variable=self.izbor).pack(anchor="w")
        poznati = set()
        for naziv, putanja in pronadji_cloud_foldere():
            poznati.add(putanja)
            ttk.Radiobutton(okvir, text="%s  —  %s" % (naziv, putanja), value=putanja,
                            variable=self.izbor).pack(anchor="w")
        if not poznati:
            ttk.Label(okvir, foreground="gray", wraplength=520, text=(
                "OneDrive / Google Drive nisu pronađeni na ovom računaru. Ako ih koristite, "
                "instalirajte njihovu aplikaciju za računar, ili izaberite njihov folder "
                "ispod.")).pack(anchor="w", pady=(2, 2))

        red = ttk.Frame(okvir)
        red.pack(anchor="w", fill="x", pady=(4, 0))
        self.rb_drugi = ttk.Radiobutton(red, text="Drugi folder:", value="__drugi__",
                                        variable=self.izbor)
        self.rb_drugi.pack(side="left")
        trenutni = db.dodatni_backup_folder()
        self.drugi = tk.StringVar(value=trenutni if trenutni and trenutni not in poznati else "")
        if self.drugi.get():
            self.izbor.set("__drugi__")
        ttk.Entry(red, textvariable=self.drugi, width=42).pack(side="left", padx=4)
        ttk.Button(red, text="Izaberi...", command=self._izaberi).pack(side="left")

        poslednji = db.meta("backup_dodatni_poslednji", "") or "još nije"
        greska = db.meta("backup_dodatni_greska", "") or ""
        status = "Poslednja kopija van računara: %s" % poslednji
        ttk.Label(okvir, text=status, foreground="gray").pack(anchor="w", pady=(10, 0))
        if greska:
            ttk.Label(okvir, text="Poslednja kopija NIJE uspela: %s" % greska,
                      foreground="red", wraplength=520).pack(anchor="w")

        dugmad = ttk.Frame(okvir)
        dugmad.pack(fill="x", pady=(14, 0))
        ttk.Button(dugmad, text="Sačuvaj i napravi backup sada",
                   command=self._sacuvaj).pack(side="left")
        ttk.Button(dugmad, text="Otkaži", command=self.destroy).pack(side="right")
        self.bind("<Escape>", lambda e: self.destroy())
        self.grab_set()

    def _izaberi(self) -> None:
        from tkinter import filedialog
        f = filedialog.askdirectory(parent=self, title="Folder za backup (OneDrive, Google Drive, USB...)")
        if f:
            self.drugi.set(f)
            self.izbor.set("__drugi__")

    def _izabrani_folder(self) -> str:
        v = self.izbor.get()
        return self.drugi.get().strip() if v == "__drugi__" else v

    def _sacuvaj(self) -> None:
        import os
        folder = self._izabrani_folder()
        if self.izbor.get() == "__drugi__" and not folder:
            messagebox.showerror("Backup", "Izaberite folder.", parent=self)
            return
        if folder:
            try:
                cilj = self._folder_za_backup(folder)
                os.makedirs(cilj, exist_ok=True)
                proba = os.path.join(cilj, ".opps_proba")
                with open(proba, "w") as f:
                    f.write("ok")
                os.remove(proba)
            except OSError as e:
                messagebox.showerror("Backup", "U izabrani folder ne može da se piše:\n%s" % e,
                                     parent=self)
                return
        self.db.postavi_dodatni_backup_folder(folder)
        putanja = self.db.backup("rucno")
        greska = self.db.meta("backup_dodatni_greska", "")
        if putanja and not greska:
            gde = ("\n\nKopija: %s" % self._folder_za_backup(folder)) if folder else ""
            messagebox.showinfo("Backup", "Sačuvano. Backup je napravljen.%s" % gde, parent=self)
            self.destroy()
        else:
            messagebox.showerror("Backup", "Backup nije uspeo:\n%s" % (greska or "vidi log"),
                                 parent=self)


class ProzorDuplikata(tk.Toplevel):
    """Prozor koji se prikazuje kada unos sa istim identifikatorom i datumom
    već postoji.

    Umesto sistemskog dijaloga sa dugmadima Yes/No/Cancel (koja ne govore šta
    znače), ovaj prozor nudi tri jasno opisane opcije:

    - **Zameni** — briše postojeći unos i snima novi
    - **Dodaj kao novi** — snima novi unos bez brisanja postojećeg
    - **Ne snimaj** — odustaje od snimanja

    Attributes:
        rezultat: Izabrana opcija — "zameni", "dodaj", "preskoci" ili "zatvori".
        podaci: Podaci postojećeg (duplog) unosa, za popunjavanje forme.
    """

    def __init__(self, parent: tk.Widget, identifikator: str, datum: str,
                 duplikat: dict, blokiraj: bool = True) -> None:
        """Inicijalizuje ProzorDuplikata.

        Args:
            parent: Roditeljski widget.
            identifikator: JMBG/PIB/EBS koji je već u bazi.
            datum: Datum unosa koji je već u bazi (ISO format).
            duplikat: Dict sa postojećim unosom iz baze.
            blokiraj: Ako je True, čeka da korisnik izabere opciju (wait_window).
                Testovi postavljaju False pa sami pozovu ``_izaberi``.
        """
        super().__init__(parent)
        self.title("Unos već postoji")
        self.resizable(False, False)
        self.rezultat: str = "zatvori"
        self.podaci: dict = duplikat
        self.transient(parent)

        okvir = ttk.Frame(self, padding=20)
        okvir.pack(fill="both", expand=True)

        ttk.Label(okvir, text="⚠  Unos već postoji",
                  font=("Segoe UI", 13, "bold"), foreground="#b35c00").pack(anchor="w")
        ttk.Label(okvir,
                  text="U bazi već postoji unos sa identifikatorom %s i datumom %s."
                       % (identifikator, datum),
                  font=("Segoe UI", 10)).pack(anchor="w", pady=(8, 0))

        ttk.Separator(okvir, orient="horizontal").pack(fill="x", pady=12)

        ttk.Label(okvir, text="Postojeći unos u bazi:",
                  font=("Segoe UI", 10, "bold")).pack(anchor="w")

        info = ttk.Frame(okvir)
        info.pack(fill="x", pady=(6, 0))
        polja = [
            ("Ime / Naziv:", duplikat.get("ime_naziv", "")),
            ("Opština:", duplikat.get("opstina", "")),
            ("Adresa:", duplikat.get("adresa", "")),
            ("Telefon:", duplikat.get("telefon", "")),
            ("Datum:", "%s do %s" % (duplikat.get("datum", ""), duplikat.get("datum_do", ""))),
            ("Iznos:", "%s RSD" % format(duplikat.get("iznos_prometa", 0), ",").replace(",", ".")),
        ]
        for red, (naziv, vrednost) in enumerate(polja):
            ttk.Label(info, text=naziv, font=("Segoe UI", 9)).grid(
                row=red, column=0, sticky="w", padx=(0, 8))
            ttk.Label(info, text=str(vrednost), font=("Segoe UI", 9, "bold")).grid(
                row=red, column=1, sticky="w")

        ttk.Separator(okvir, orient="horizontal").pack(fill="x", pady=12)

        ttk.Label(okvir, text="Šta želite da uradite?",
                  font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0, 8))

        dugmad = ttk.Frame(okvir)
        dugmad.pack(fill="x")

        # Prvo (i podrazumevano za Enter) je "Dodaj kao novi": ista osoba
        # često preda robu više puta u godini, pa je to najčešći izbor.
        btn_dodaj = ttk.Button(dugmad, text="Dodaj kao novi (snimi bez brisanja)",
                               command=lambda: self._izaberi("dodaj"))
        btn_dodaj.pack(fill="x", pady=3)
        btn_zameni = ttk.Button(dugmad, text="Zameni (obriši staro, snimi novo)",
                                command=lambda: self._izaberi("zameni"))
        btn_zameni.pack(fill="x", pady=3)
        btn_preskoci = ttk.Button(dugmad, text="Ne snimaj (odustani)",
                                  command=lambda: self._izaberi("preskoci"))
        btn_preskoci.pack(fill="x", pady=3)

        # Enter potvrđuje izabrano dugme, strelice gore/dole (i Tab) prelaze
        # između njih, Escape odustaje. Bez ovoga je radilo samo Space
        # (podrazumevano ponašanje Tk dugmeta).
        # Izbor se pamti u self._izbor_idx umesto da se čita focus_get() — fokus
        # ne postoji dok prozor nije prikazan, pa bi Enter na samom otvaranju
        # promašio dugme.
        self._dugmad = [btn_dodaj, btn_zameni, btn_preskoci]
        self._izbor_idx = 0

        # Stil za izabrano dugme da se vidi koje će Enter potvrditi.
        try:
            stil = ttk.Style(self)
            stil.configure("Izabrano.TButton", font=("Segoe UI", 9, "bold"))
        except Exception:
            pass

        def osvezi_fokus() -> None:
            for i, b in enumerate(self._dugmad):
                b.configure(style="Izabrano.TButton" if i == self._izbor_idx else "TButton")
            try:
                self._dugmad[self._izbor_idx].focus_set()
            except Exception:
                pass

        def potvrdi(ev: Optional[tk.Event] = None) -> str:
            self._dugmad[self._izbor_idx].invoke()
            return "break"

        def pomeri(ev: Optional[tk.Event] = None, smer: int = 1) -> str:
            self._izbor_idx = (self._izbor_idx + smer) % len(self._dugmad)
            osvezi_fokus()
            return "break"

        for b in self._dugmad:
            b.bind("<Return>", potvrdi)
            b.bind("<KP_Enter>", potvrdi)
            b.bind("<Up>", lambda e: pomeri(e, -1))
            b.bind("<Down>", lambda e: pomeri(e, 1))
            b.bind("<Tab>", lambda e: pomeri(e, 1))
            b.bind("<Shift-Tab>", lambda e: pomeri(e, -1))
        self.bind("<Return>", potvrdi)
        self.bind("<KP_Enter>", potvrdi)
        self.bind("<Up>", lambda e: pomeri(e, -1))
        self.bind("<Down>", lambda e: pomeri(e, 1))
        self.bind("<Escape>", lambda e: self._izaberi("preskoci"))
        self.protocol("WM_DELETE_WINDOW", lambda: self._izaberi("preskoci"))
        # Izloženo i kao atributi radi testiranja bez dostave događaja.
        self._pomeri_izbor = pomeri
        self._potvrdi_izbor = potvrdi
        osvezi_fokus()

        self.update_idletasks()
        self._centriraj(parent)
        self.grab_set()
        if blokiraj:
            self.wait_window(self)

    def _centriraj(self, parent: tk.Widget) -> None:
        """Postavlja prozor u sredinu roditeljskog prozora."""
        try:
            self.update_idletasks()
            sirina = self.winfo_width()
            visina = self.winfo_height()
            x = parent.winfo_rootx() + (parent.winfo_width() - sirina) // 2
            y = parent.winfo_rooty() + (parent.winfo_height() - visina) // 3
            self.geometry("+%d+%d" % (max(x, 0), max(y, 0)))
        except Exception:
            pass

    def _izaberi(self, opcija: str) -> None:
        """Beleži izabranu opciju i zatvara prozor.

        Args:
            opcija: "zameni", "dodaj" ili "preskoci".
        """
        self.rezultat = opcija
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()


class ProzorPreslovljavanja(tk.Toplevel):
    """Preslovljavanje unosa na ćirilicu ili latinicu, uz pregled pre primene.

    Menjaju se samo ime/naziv, opština, adresa i naziv gazdinstva. Pre primene
    se pravi backup, a sve može da se poništi (Ctrl+Z).
    """

    NAZIVI_POLJA = {"ime_naziv": "Ime / naziv", "opstina": "Opština", "adresa": "Adresa",
                    "naziv_gazdinstva": "Naziv gazdinstva"}

    def __init__(self, parent: tk.Widget, controller) -> None:
        super().__init__(parent)
        from model.pismo import je_cirilica
        self.controller = controller
        self.db: Database = controller.db
        self.title("Preslovljavanje: ćirilica / latinica")
        self.geometry("820x560")
        self.minsize(640, 420)
        self.transient(parent)

        # Podrazumevano: suprotno pismu kojim je pisana većina unosa
        tekst = " ".join("%s %s" % (o.get("ime_naziv", ""), o.get("opstina", ""))
                         for o in self.db.ucitaj_ljude())
        self.na_cirilicu = tk.BooleanVar(value=not je_cirilica(tekst))
        self.sve_godine = tk.BooleanVar(value=False)
        self.promene: List[Dict] = []

        gore = ttk.Frame(self, padding=10)
        gore.pack(fill="x")
        ttk.Label(gore, text="Preslovi na:").grid(row=0, column=0, sticky="w")
        ttk.Radiobutton(gore, text="ćirilicu (Петар Петровић)", variable=self.na_cirilicu,
                        value=True, command=self.osvezi).grid(row=0, column=1, sticky="w", padx=8)
        ttk.Radiobutton(gore, text="latinicu (Petar Petrović)", variable=self.na_cirilicu,
                        value=False, command=self.osvezi).grid(row=0, column=2, sticky="w", padx=8)
        ttk.Label(gore, text="Unosi:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        ttk.Radiobutton(gore, text="samo godina %s" % self.db.godina, variable=self.sve_godine,
                        value=False, command=self.osvezi).grid(row=1, column=1, sticky="w", padx=8,
                                                               pady=(6, 0))
        ttk.Radiobutton(gore, text="sve godine ovog podnosioca", variable=self.sve_godine,
                        value=True, command=self.osvezi).grid(row=1, column=2, sticky="w", padx=8,
                                                              pady=(6, 0))
        ttk.Label(gore, text="Menjaju se samo ime/naziv, opština, adresa i naziv gazdinstva.",
                  foreground="gray").grid(row=2, column=0, columnspan=3, sticky="w", pady=(6, 0))

        dole = ttk.Frame(self, padding=10)
        dole.pack(fill="x", side="bottom")
        self.dugme = ttk.Button(dole, text="Preslovi", command=self.primeni)
        self.dugme.pack(side="right")
        ttk.Button(dole, text="Zatvori", command=self.destroy).pack(side="right", padx=6)
        self.opis = ttk.Label(dole, text="")
        self.opis.pack(side="left")

        self.upozorenje = ttk.Label(self, text="", foreground="#b35900", wraplength=780,
                                    padding=(10, 0))
        self.upozorenje.pack(fill="x", side="bottom")

        sredina = ttk.Frame(self, padding=(10, 0))
        sredina.pack(fill="both", expand=True)
        kolone = ("godina", "polje", "sada", "posle")
        self.tree = ttk.Treeview(sredina, columns=kolone, show="headings")
        for k, naslov, sirina in (("godina", "Godina", 60), ("polje", "Polje", 110),
                                  ("sada", "Sada", 300), ("posle", "Posle", 300)):
            self.tree.heading(k, text=naslov)
            self.tree.column(k, width=sirina, stretch=k in ("sada", "posle"))
        self.tree.tag_configure("proveri", background="#fff1d6", foreground="#000000")
        klizac = ttk.Scrollbar(sredina, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=klizac.set)
        self.tree.pack(side="left", fill="both", expand=True)
        klizac.pack(side="right", fill="y")

        self.osvezi()
        self.grab_set()

    def osvezi(self) -> None:
        from model.pismo import ima_latinicu_bez_kvacica
        na_cir = self.na_cirilicu.get()
        self.promene = self.db.predlog_preslovljavanja(na_cir, self.sve_godine.get())
        self.tree.delete(*self.tree.get_children())
        sumnjivih = 0
        for p in self.promene:
            for k in p["polja"]:
                staro = p["stari"].get(k) or ""
                proveri = na_cir and ima_latinicu_bez_kvacica(staro)
                sumnjivih += proveri
                self.tree.insert("", "end", values=(p["stari"]["godina"], self.NAZIVI_POLJA[k],
                                                    staro, p["novi"][k]),
                                 tags=("proveri",) if proveri else ())
        if self.promene:
            self.opis.config(text="Biće promenjeno %d unosa (%d polja)." % (
                len(self.promene), sum(len(p["polja"]) for p in self.promene)))
            self.dugme.state(["!disabled"])
        else:
            self.opis.config(text="Nema šta da se preslovi: sve je već na %s." % (
                "ćirilici" if na_cir else "latinici"))
            self.dugme.state(["disabled"])
        if sumnjivih:
            self.upozorenje.config(text=(
                "Pažnja: %d polja (označena) su na latinici bez č, ć, š, ž, đ. Takav tekst se "
                "preslovljava doslovno, npr. „Sabac“ → „Сабац“, „Djordje“ → „Дјордје“. Proverite "
                "ih i posle ispravite dvoklikom. Rimski brojevi i reči sa q, w, x, y ostaju "
                "na latinici." % sumnjivih))
        else:
            self.upozorenje.config(text="")

    def primeni(self) -> None:
        if not self.promene:
            return
        n = len(self.promene)
        if not messagebox.askyesno(
                "Preslovljavanje",
                "Preslovi %d unosa na %s?\n\nPre toga se pravi backup, a izmena može da se "
                "poništi sa Ctrl+Z (Unos → Poništi)." % (
                    n, "ćirilicu" if self.na_cirilicu.get() else "latinicu"),
                parent=self):
            return
        self.controller.primeni_preslovljavanje(self.promene, self.na_cirilicu.get())
        messagebox.showinfo("Preslovljavanje", "Preslovljeno %d unosa." % n, parent=self)
        self.destroy()


class ProzorPregledaUvoza(tk.Toplevel):
    """Pregled pre uvoza: svi redovi iz fajla, sa kvačicom za svaki.

    - ispravni redovi su označeni
    - redovi sa greškom su crveni i ne mogu da se označe
    - redovi koji već postoje (u bazi ili ponovljeni u fajlu) nisu označeni
    - opština koje nema na spisku je žuta, uz predlog
    """

    KVACICA, PRAZNO, ZABRANJENO = "☑", "☐", "✖"

    def __init__(self, parent: tk.Widget, stavke: List[Dict], naslov: str, uvezi,
                 napomene: Optional[List[str]] = None) -> None:
        super().__init__(parent)
        from model.validacije import datum_za_prikaz as prikaz_datuma
        self.stavke = stavke
        self.uvezi = uvezi            # funkcija(lista_unosa) -> bool (True = uvezeno)
        self.title("Pregled uvoza — " + naslov)
        self.geometry("1000x600")
        self.minsize(760, 420)
        self.transient(parent)
        self.oznaceno = [not s["greske"] and not s["postoji"] for s in stavke]

        gore = ttk.Frame(self, padding=(10, 10, 10, 4))
        gore.pack(fill="x")
        ttk.Label(gore, text="Pročitano redova: %d. Označite koje uvozite (klik na red ili "
                  "razmaknica), pa kliknite „Uvezi označene“." % len(stavke)).pack(anchor="w")
        for n in napomene or []:
            ttk.Label(gore, text=n, foreground="#b35900").pack(anchor="w")

        dole = ttk.Frame(self, padding=10)
        dole.pack(fill="x", side="bottom")
        ttk.Button(dole, text="Označi sve", command=lambda: self._sve(True)).pack(side="left")
        ttk.Button(dole, text="Poništi sve", command=lambda: self._sve(False)).pack(side="left", padx=6)
        self.dugme_opstine = ttk.Button(dole, text="Ispravi opštine po predlogu",
                                        command=self._ispravi_opstine)
        self.dugme_opstine.pack(side="left", padx=6)
        self.dugme_uvezi = ttk.Button(dole, text="Uvezi označene", command=self._uvezi)
        self.dugme_uvezi.pack(side="right")
        ttk.Button(dole, text="Odustani", command=self.destroy).pack(side="right", padx=6)
        self.brojac = ttk.Label(dole, text="")
        self.brojac.pack(side="right", padx=12)

        legenda = ttk.Frame(self, padding=(10, 0))
        legenda.pack(fill="x", side="bottom")
        for tekst, boja in (("greška — ne može da se uveze", "#f8d0d0"),
                            ("već postoji — nije označen", "#e4e4e4"),
                            ("proverite opštinu / upozorenje", "#fff1c2")):
            tk.Label(legenda, text="  " + tekst + "  ", background=boja,
                     foreground="#000000").pack(side="left", padx=(0, 6))

        sredina = ttk.Frame(self, padding=(10, 4))
        sredina.pack(fill="both", expand=True)
        kolone = ("uvoz", "red", "id", "ime", "opstina", "datum", "iznos", "napomena")
        self.tree = ttk.Treeview(sredina, columns=kolone, show="headings", selectmode="extended")
        for k, naslov_k, sirina, rastegni in (
                ("uvoz", "Uvoz", 46, False), ("red", "Red", 60, False),
                ("id", "JMBG / PIB", 110, False), ("ime", "Ime / naziv", 170, True),
                ("opstina", "Opština", 120, True), ("datum", "Datum OD", 85, False),
                ("iznos", "Iznos", 80, False), ("napomena", "Napomena", 280, True)):
            self.tree.heading(k, text=naslov_k)
            self.tree.column(k, width=sirina, stretch=rastegni,
                             anchor="center" if k == "uvoz" else ("e" if k == "iznos" else "w"))
        self.tree.tag_configure("greska", background="#f8d0d0", foreground="#000000")
        self.tree.tag_configure("postoji", background="#e4e4e4", foreground="#555555")
        self.tree.tag_configure("pazi", background="#fff1c2", foreground="#000000")
        klizac = ttk.Scrollbar(sredina, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=klizac.set)
        self.tree.pack(side="left", fill="both", expand=True)
        klizac.pack(side="right", fill="y")

        self._prikaz_datuma = prikaz_datuma
        for i, _ in enumerate(stavke):
            self.tree.insert("", "end", iid=str(i))
        self._osvezi_sve_redove()

        self.tree.bind("<ButtonRelease-1>", self._klik)
        self.tree.bind("<space>", self._razmaknica)
        self.bind("<Escape>", lambda e: self.destroy())
        self.grab_set()

    # --- prikaz -------------------------------------------------------------
    def _napomena(self, s: Dict) -> str:
        delovi = []
        if s["greske"]:
            delovi.append(" ".join(s["greske"]))
        if s["postoji"]:
            delovi.append(s["postoji"])
        if s["opstina"]:
            delovi.append("Opština: " + s["opstina"])
        delovi += s["upozorenja"]
        return " | ".join(delovi)

    def _osvezi_red(self, i: int) -> None:
        s = self.stavke[i]
        p = s["podaci"]
        if s["greske"]:
            znak, oznaka = self.ZABRANJENO, ("greska",)
        else:
            znak = self.KVACICA if self.oznaceno[i] else self.PRAZNO
            oznaka = ("postoji",) if s["postoji"] else (
                ("pazi",) if s["opstina"] or s["upozorenja"] else ())
        iznos = p.get("iznos_prometa", "")
        if isinstance(iznos, int):
            iznos = format(iznos, ",").replace(",", ".")
        self.tree.item(str(i), tags=oznaka, values=(
            znak, s["oznaka"].replace("Red ", ""), p.get("identifikator", ""),
            p.get("ime_naziv", ""), p.get("opstina", ""),
            self._prikaz_datuma(p.get("datum", "")), iznos, self._napomena(s)))

    def _osvezi_sve_redove(self) -> None:
        for i in range(len(self.stavke)):
            self._osvezi_red(i)
        self._osvezi_brojac()

    def _osvezi_brojac(self) -> None:
        n = sum(self.oznaceno)
        dozvoljeno = sum(1 for s in self.stavke if not s["greske"])
        gresaka = len(self.stavke) - dozvoljeno
        tekst = "Označeno: %d od %d" % (n, len(self.stavke))
        if gresaka:
            tekst += " (sa greškom: %d)" % gresaka
        self.brojac.config(text=tekst)
        self.dugme_uvezi.config(text="Uvezi označene (%d)" % n)
        self.dugme_uvezi.state(["!disabled"] if n else ["disabled"])
        ima_predloga = any(self._predlog(s) for s in self.stavke)
        self.dugme_opstine.state(["!disabled"] if ima_predloga else ["disabled"])

    # --- izbor --------------------------------------------------------------
    def prebaci(self, i: int) -> None:
        if self.stavke[i]["greske"]:
            return
        self.oznaceno[i] = not self.oznaceno[i]
        self._osvezi_red(i)
        self._osvezi_brojac()

    def _klik(self, e: tk.Event) -> None:
        if self.tree.identify_region(e.x, e.y) != "cell":
            return
        red = self.tree.identify_row(e.y)
        if red and not (e.state & 0x0001 or e.state & 0x0004 or e.state & 0x0008):
            self.prebaci(int(red))

    def _razmaknica(self, e: tk.Event) -> str:
        for red in self.tree.selection():
            self.prebaci(int(red))
        return "break"

    def _sve(self, stanje: bool) -> None:
        self.oznaceno = [stanje and not s["greske"] for s in self.stavke]
        self._osvezi_sve_redove()

    @staticmethod
    def _predlog(s: Dict) -> Optional[str]:
        from model.opstine import predlog_opstine
        return predlog_opstine(s["podaci"].get("opstina", "")) if s["opstina"] else None

    def _ispravi_opstine(self) -> None:
        promene = [(i, self._predlog(s)) for i, s in enumerate(self.stavke) if self._predlog(s)]
        if not promene:
            return
        primeri = "\n".join("  %s → %s" % (self.stavke[i]["podaci"]["opstina"], p)
                            for i, p in promene[:8])
        if len(promene) > 8:
            primeri += "\n  ..."
        if not messagebox.askyesno("Opštine", "Ispraviti opštinu u %d redova?\n\n%s"
                                   % (len(promene), primeri), parent=self):
            return
        for i, predlog in promene:
            self.stavke[i]["podaci"]["opstina"] = predlog
            self.stavke[i]["opstina"] = None
        self._osvezi_sve_redove()

    def _uvezi(self) -> None:
        izabrani = [s["podaci"] for s, o in zip(self.stavke, self.oznaceno) if o]
        if izabrani and self.uvezi(izabrani):
            self.destroy()


class ProzorVracanjaBackupa(tk.Toplevel):
    """Spisak backup-ova (datum, razlog, broj unosa) i vraćanje jednim klikom."""

    def __init__(self, parent: tk.Widget, controller) -> None:
        super().__init__(parent)
        self.controller = controller
        self.db: Database = controller.db
        self.title("Vraćanje backup-a")
        self.geometry("760x460")
        self.minsize(600, 320)
        self.transient(parent)

        gore = ttk.Frame(self, padding=(10, 10, 10, 4))
        gore.pack(fill="x")
        ttk.Label(gore, text="Izaberite backup koji želite da vratite. Trenutno stanje se pre toga "
                  "sačuva kao novi backup, pa se i vraćanje može opozvati.",
                  wraplength=720).pack(anchor="w")

        dole = ttk.Frame(self, padding=10)
        dole.pack(fill="x", side="bottom")
        ttk.Button(dole, text="Drugi fajl...", command=self._drugi_fajl).pack(side="left")
        self.dugme = ttk.Button(dole, text="Vrati izabrani backup", command=self._vrati)
        self.dugme.pack(side="right")
        ttk.Button(dole, text="Zatvori", command=self.destroy).pack(side="right", padx=6)

        sredina = ttk.Frame(self, padding=(10, 4))
        sredina.pack(fill="both", expand=True)
        kolone = ("vreme", "razlog", "podnosilaca", "unosa", "gde")
        self.tree = ttk.Treeview(sredina, columns=kolone, show="headings", selectmode="browse")
        for k, naslov, sirina in (("vreme", "Datum i vreme", 150), ("razlog", "Napravljen", 200),
                                  ("podnosilaca", "Podnosilaca", 90), ("unosa", "Unosa", 80),
                                  ("gde", "Gde", 140)):
            self.tree.heading(k, text=naslov)
            self.tree.column(k, width=sirina, anchor="e" if k in ("podnosilaca", "unosa") else "w")
        klizac = ttk.Scrollbar(sredina, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=klizac.set)
        self.tree.pack(side="left", fill="both", expand=True)
        klizac.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", lambda e: self._vrati())

        self.backupi = self.db.spisak_backupa()
        for i, b in enumerate(self.backupi):
            self.tree.insert("", "end", iid=str(i), values=(
                b["vreme"].strftime("%d.%m.%Y. %H:%M:%S"), b["razlog_opis"],
                b["podnosilaca"], b["unosa"], b["gde"]))
        if self.backupi:
            self.tree.selection_set("0")
        else:
            self.dugme.state(["disabled"])
        self.bind("<Escape>", lambda e: self.destroy())
        self.grab_set()

    def _drugi_fajl(self) -> None:
        from tkinter import filedialog
        f = filedialog.askopenfilename(parent=self, title="Izaberite backup (.db)",
                                       filetypes=[("Baza (.db)", "*.db"), ("Svi fajlovi", "*.*")])
        if f:
            self._potvrdi_i_vrati(f)

    def _vrati(self) -> None:
        izbor = self.tree.selection()
        if izbor:
            self._potvrdi_i_vrati(self.backupi[int(izbor[0])]["putanja"])

    def _potvrdi_i_vrati(self, putanja: str) -> None:
        try:
            opis = self.db.opis_backupa(putanja)
        except (ValueError, OSError) as e:
            messagebox.showerror("Vraćanje backup-a", str(e), parent=self)
            return
        if not messagebox.askyesno(
                "Vraćanje backup-a",
                "Vratiti backup od %s?\n\nU njemu je %d podnosilaca i %d unosa.\n\n"
                "SVI trenutni podaci biće zamenjeni podacima iz backup-a. Trenutno stanje se "
                "pre toga čuva kao backup („pre vraćanja backup-a“), pa možete da se vratite."
                % (opis["vreme"].strftime("%d.%m.%Y. %H:%M"), opis["podnosilaca"], opis["unosa"]),
                parent=self, icon="warning"):
            return
        if self.controller.vrati_backup(putanja):
            self.destroy()


class ProzorPoOsobi(tk.Toplevel):
    """Pregled po osobi: jedna osoba = jedan JMBG/PIB/EBS (ne ime i prezime)."""

    def __init__(self, parent: tk.Widget, controller, identifikator: Optional[str] = None) -> None:
        super().__init__(parent)
        self.controller = controller
        self.db: Database = controller.db
        self.title("Pregled po osobi (po JMBG / PIB / EBS)")
        self.geometry("980x620")
        self.minsize(720, 420)
        self.transient(parent)
        self.sve_godine = tk.BooleanVar(value=False)
        self.trazi = tk.StringVar()
        self.osobe: List[Dict] = []
        self.sort_kolona, self.sort_obrnuto = "iznos", True

        gore = ttk.Frame(self, padding=(10, 10, 10, 4))
        gore.pack(fill="x")
        ttk.Radiobutton(gore, text="godina %s" % self.db.godina, variable=self.sve_godine,
                        value=False, command=self.osvezi).pack(side="left")
        ttk.Radiobutton(gore, text="sve godine", variable=self.sve_godine, value=True,
                        command=self.osvezi).pack(side="left", padx=8)
        ttk.Label(gore, text="   Traži (JMBG ili ime):").pack(side="left")
        polje = ttk.Entry(gore, textvariable=self.trazi, width=28)
        polje.pack(side="left", padx=4)
        self.trazi.trace_add("write", lambda *a: self._prikazi())
        self.zbir = ttk.Label(gore, text="")
        self.zbir.pack(side="right")

        dole = ttk.Frame(self, padding=10)
        dole.pack(fill="x", side="bottom")
        ttk.Button(dole, text="Izvoz u Excel...", command=self._izvoz).pack(side="left")
        ttk.Button(dole, text="Zatvori", command=self.destroy).pack(side="right")

        podela = ttk.PanedWindow(self, orient="vertical")
        podela.pack(fill="both", expand=True, padx=10, pady=4)

        gornji = ttk.Frame(podela)
        kolone = ("identifikator", "ime", "opstina", "broj", "iznos", "prvi", "poslednji", "napomena")
        self.tree = ttk.Treeview(gornji, columns=kolone, show="headings", selectmode="browse")
        for k, naslov, sirina, poravnaj in (
                ("identifikator", "JMBG / PIB / EBS", 120, "w"), ("ime", "Ime / naziv", 190, "w"),
                ("opstina", "Opština", 110, "w"), ("broj", "Unosa", 60, "e"),
                ("iznos", "Ukupno RSD", 100, "e"), ("prvi", "Prvi datum", 85, "w"),
                ("poslednji", "Poslednji", 85, "w"), ("napomena", "Napomena", 200, "w")):
            self.tree.heading(k, text=naslov, command=lambda k=k: self._sortiraj(k))
            self.tree.column(k, width=sirina, anchor=poravnaj, stretch=k in ("ime", "napomena"))
        self.tree.tag_configure("pazi", background="#fff1c2", foreground="#000000")
        k1 = ttk.Scrollbar(gornji, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=k1.set)
        self.tree.pack(side="left", fill="both", expand=True)
        k1.pack(side="right", fill="y", before=self.tree)
        podela.add(gornji, weight=3)

        donji = ttk.Frame(podela)
        self.naslov_unosa = ttk.Label(donji, text="Izaberite osobu da vidite njene unose.",
                                      foreground="gray")
        self.naslov_unosa.pack(anchor="w", pady=(4, 2))
        k2kolone = ("godina", "datum", "datum_do", "vrsta", "ime", "adresa", "iznos")
        self.unosi = ttk.Treeview(donji, columns=k2kolone, show="headings", height=6)
        for k, naslov, sirina in (("godina", "Godina", 60), ("datum", "Datum OD", 85),
                                  ("datum_do", "Datum DO", 85), ("vrsta", "Vrsta", 150),
                                  ("ime", "Ime / naziv", 180), ("adresa", "Adresa", 180),
                                  ("iznos", "Iznos", 90)):
            self.unosi.heading(k, text=naslov)
            self.unosi.column(k, width=sirina, anchor="e" if k == "iznos" else "w")
        k2 = ttk.Scrollbar(donji, orient="vertical", command=self.unosi.yview)
        self.unosi.configure(yscrollcommand=k2.set)
        self.unosi.pack(side="left", fill="both", expand=True)
        k2.pack(side="right", fill="y", before=self.unosi)
        podela.add(donji, weight=2)

        self.tree.bind("<<TreeviewSelect>>", lambda e: self._prikazi_unose())
        self.bind("<Escape>", lambda e: self.destroy())
        self.osvezi()
        polje.focus_set()
        if identifikator:   # „Svi unosi ove osobe“ (desni klik u tabeli)
            self.trazi.set(identifikator)
            if self.tree.exists(identifikator):
                self.tree.selection_set(identifikator)
                self._prikazi_unose()

    @staticmethod
    def _fmt(n: int) -> str:
        return format(int(n or 0), ",").replace(",", ".")

    def osvezi(self) -> None:
        self.osobe = self.db.pregled_po_osobi(self.sve_godine.get())
        self._prikazi()

    def _vidljive(self) -> List[Dict]:
        from model.pismo import kljuc_pretrage
        t = kljuc_pretrage(self.trazi.get())
        if not t:
            return self.osobe
        return [o for o in self.osobe if t in o["identifikator"]
                or any(t in kljuc_pretrage(i) for i in o["imena"])]

    def _prikazi(self) -> None:
        osobe = self._vidljive()
        kljucevi = {"identifikator": lambda o: o["identifikator"],
                    "ime": lambda o: o["ime_naziv"].casefold(),
                    "opstina": lambda o: (o["opstina"] or "").casefold(),
                    "broj": lambda o: o["broj"], "iznos": lambda o: o["iznos"],
                    "prvi": lambda o: o["prvi"], "poslednji": lambda o: o["poslednji"],
                    "napomena": lambda o: len(o["imena"])}
        osobe = sorted(osobe, key=kljucevi[self.sort_kolona], reverse=self.sort_obrnuto)
        self.tree.delete(*self.tree.get_children())
        for o in osobe:
            napomena = ("različita imena: " + ", ".join(o["imena"])) if len(o["imena"]) > 1 else ""
            self.tree.insert("", "end", iid=o["identifikator"], tags=("pazi",) if napomena else (),
                             values=(o["identifikator"], o["ime_naziv"], o["opstina"], o["broj"],
                                     self._fmt(o["iznos"]), datum_za_prikaz(o["prvi"]),
                                     datum_za_prikaz(o["poslednji"]), napomena))
        self.zbir.config(text="Osoba: %d   Unosa: %d   Ukupno: %s RSD" % (
            len(osobe), sum(o["broj"] for o in osobe), self._fmt(sum(o["iznos"] for o in osobe))))
        self.unosi.delete(*self.unosi.get_children())

    def _sortiraj(self, kolona: str) -> None:
        if self.sort_kolona == kolona:
            self.sort_obrnuto = not self.sort_obrnuto
        else:
            self.sort_kolona, self.sort_obrnuto = kolona, kolona in ("broj", "iznos")
        self._prikazi()

    def _prikazi_unose(self) -> None:
        izbor = self.tree.selection()
        self.unosi.delete(*self.unosi.get_children())
        if not izbor:
            return
        redovi = self.db.unosi_osobe(izbor[0], self.sve_godine.get())
        self.naslov_unosa.config(text="Unosi za %s (%d):" % (izbor[0], len(redovi)),
                                 foreground="")
        for r in redovi:
            self.unosi.insert("", "end", values=(
                r["godina"], datum_za_prikaz(r["datum"]), datum_za_prikaz(r["datum_do"]),
                VRSTE_PROMETA.get(str(r["vrsta_prometa"]), r["vrsta_prometa"]),
                r["ime_naziv"], r["adresa"], self._fmt(r["iznos_prometa"])))

    def _izvoz(self) -> None:
        from tkinter import filedialog
        from model.excel import izvezi_pregled_osoba
        f = filedialog.asksaveasfilename(
            parent=self, defaultextension=".xlsx",
            initialfile="OPPS_po_osobi_%s.xlsx" % ("sve_godine" if self.sve_godine.get()
                                                   else self.db.godina),
            filetypes=[("Excel fajlovi", "*.xlsx")])
        if not f:
            return
        try:
            n = izvezi_pregled_osoba(self._vidljive(), f)
        except Exception as e:  # noqa: BLE001
            messagebox.showerror("Izvoz", "Izvoz nije uspeo:\n%s" % e, parent=self)
            return
        messagebox.showinfo("Izvoz", "Izvezeno %d osoba u:\n%s" % (n, f), parent=self)


class ProzorAzuriranja(tk.Toplevel):
    """Nova verzija: šta je novo, „Ažuriraj sada“ / „Kasnije“, traka napretka."""

    def __init__(self, parent: tk.Widget, controller, izdanje: Dict, trenutna: str) -> None:
        from model import azuriranje
        super().__init__(parent)
        self.controller = controller
        self.izdanje = izdanje
        self.vrsta = azuriranje.vrsta_programa()
        self.ime = azuriranje.ime_fajla_izdanja(self.vrsta)
        self._otkazano = False
        self._radi = False
        self.title("Nova verzija programa")
        self.geometry("620x460")
        self.minsize(480, 320)
        self.transient(parent)

        gore = ttk.Frame(self, padding=(14, 12, 14, 4))
        gore.pack(fill="x")
        ttk.Label(gore, text="Dostupna je nova verzija: %s" % izdanje["oznaka"].lstrip("v"),
                  font=("TkDefaultFont", 13, "bold")).pack(anchor="w")
        ttk.Label(gore, text="Vi imate %s. Podaci ostaju gde jesu; pre ažuriranja se pravi backup."
                  % trenutna, wraplength=580).pack(anchor="w", pady=(2, 0))

        dole = ttk.Frame(self, padding=(14, 6, 14, 12))
        dole.pack(fill="x", side="bottom")
        self.napredak = ttk.Progressbar(dole, mode="determinate", maximum=100)
        self.poruka = ttk.Label(dole, text="")
        self.dugme_kasnije = ttk.Button(dole, text="Kasnije", command=self._kasnije)
        self.dugme_kasnije.pack(side="right")
        fajl = izdanje["fajlovi"].get(self.ime or "")
        self.razlog_rucno = None
        if not fajl:
            self.razlog_rucno = ("Ova verzija programa se ne ažurira sama (pokrenuta je iz "
                                 "izvornog koda)." if self.vrsta == "izvorni" else
                                 "U izdanju nema fajla %s." % self.ime)
        else:
            self.razlog_rucno = azuriranje.moze_da_pise(self.vrsta)
        if self.razlog_rucno:
            self.dugme = ttk.Button(dole, text="Otvori stranicu za preuzimanje",
                                    command=self._stranica)
        else:
            self.dugme = ttk.Button(dole, text="Ažuriraj sada", command=self._azuriraj)
        self.dugme.pack(side="right", padx=6)

        sredina = ttk.LabelFrame(self, text="Šta je novo", padding=6)
        sredina.pack(fill="both", expand=True, padx=14, pady=4)
        tekst = tk.Text(sredina, wrap="word", height=10, relief="flat",
                        font=("TkDefaultFont", 11))
        klizac = ttk.Scrollbar(sredina, orient="vertical", command=tekst.yview)
        tekst.configure(yscrollcommand=klizac.set)
        klizac.pack(side="right", fill="y")
        tekst.pack(side="left", fill="both", expand=True)
        tekst.insert("1.0", izdanje.get("beleske") or "(bez opisa)")
        if self.razlog_rucno:
            tekst.insert("1.0", self.razlog_rucno + "\n\n")
        tekst.configure(state="disabled")

        self.protocol("WM_DELETE_WINDOW", self._kasnije)
        self.bind("<Escape>", lambda e: self._kasnije())
        self.grab_set()

    def _stranica(self) -> None:
        import webbrowser
        webbrowser.open(self.izdanje["adresa"])
        self.destroy()

    def _kasnije(self) -> None:
        if self._radi:
            self._otkazano = True
            self.poruka.configure(text="Otkazujem...")
            return
        self.destroy()

    def _azuriraj(self) -> None:
        import os
        import threading
        from model import azuriranje
        self._radi = True
        self.dugme.state(["disabled"])
        self.dugme_kasnije.configure(text="Otkaži")
        self.napredak.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.poruka.pack(side="bottom", anchor="w", before=self.napredak)
        self.poruka.configure(text="Preuzimam %s..." % self.ime)
        stanje: Dict = {"skinuto": 0, "ukupno": 0}
        fajl = self.izdanje["fajlovi"][self.ime]

        def posao() -> None:
            try:
                sha = azuriranje.ocekivani_sha256(self.izdanje, self.ime)
                folder = azuriranje.folder_za_preuzimanje(self.vrsta)
                odrediste = os.path.join(folder, self.ime + ".novi") if self.vrsta == "portable" \
                    else os.path.join(folder, self.ime)
                azuriranje.preuzmi(
                    fajl["url"], odrediste, sha, fajl.get("velicina", 0),
                    napredak=lambda s, u: stanje.update(skinuto=s, ukupno=u),
                    otkazano=lambda: self._otkazano)
                stanje["putanja"] = odrediste
            except Exception as e:  # noqa: BLE001
                stanje["greska"] = e
            stanje["gotovo"] = True

        threading.Thread(target=posao, daemon=True).start()
        self.after(150, self._prati, stanje)

    def _prati(self, stanje: Dict) -> None:
        if not self.winfo_exists():
            return
        if stanje["ukupno"]:
            self.napredak["value"] = 100 * stanje["skinuto"] / stanje["ukupno"]
            self.poruka.configure(text="Preuzimam %s... %.1f / %.1f MB" % (
                self.ime, stanje["skinuto"] / 1e6, stanje["ukupno"] / 1e6))
        if not stanje.get("gotovo"):
            self.after(150, self._prati, stanje)
            return
        self._radi = False
        greska = stanje.get("greska")
        if greska is not None:
            self.dugme_kasnije.configure(text="Zatvori")
            if isinstance(greska, InterruptedError):
                self.destroy()
                return
            self.poruka.configure(text="Ažuriranje nije uspelo.")
            messagebox.showerror("Ažuriranje", "Ažuriranje nije uspelo:\n\n%s\n\nProgram radi "
                                 "kao i do sada (verzija nije promenjena)." % greska, parent=self)
            self.dugme.configure(text="Otvori stranicu za preuzimanje", command=self._stranica)
            self.dugme.state(["!disabled"])
            return
        self.poruka.configure(text="Preuzeto i provereno. Zatvaram program i pokrećem novu verziju...")
        self.update_idletasks()
        self.controller.zavrsi_azuriranje(self.izdanje, stanje["putanja"], self.vrsta)


class ProzorOAplikaciji(tk.Toplevel):
    """O aplikaciji: naziv i verzija, opis, autor, sličica (ikonica), autorska prava."""

    def __init__(self, parent: tk.Widget) -> None:
        import os
        from model.putanje import putanja_ikone
        from model.verzija import AUTOR, AUTORSKA_PRAVA, VERZIJA
        super().__init__(parent)
        self.title("O aplikaciji")
        self.resizable(False, False)
        self.transient(parent)

        okvir = ttk.Frame(self, padding=(36, 22, 36, 16))
        okvir.pack(fill="both", expand=True)
        ttk.Label(okvir, text="OPPS Generator %s" % VERZIJA,
                  font=("TkDefaultFont", 15, "bold")).pack()
        ttk.Label(okvir, text="Obaveštenje o prometu poljoprivrednih proizvoda\n"
                  "i sekundarnih sirovina — XML za ePorezi",
                  justify="center").pack(pady=(6, 12))
        ttk.Label(okvir, text="Autor: %s" % AUTOR, font=("TkDefaultFont", 11, "bold")).pack()

        self.slika = None
        putanja = putanja_ikone("ikona_96.png")
        if os.path.isfile(putanja):
            try:
                self.slika = tk.PhotoImage(file=putanja)
                ttk.Label(okvir, image=self.slika).pack(pady=10)
            except tk.TclError:
                self.slika = None
        ttk.Label(okvir, text=AUTORSKA_PRAVA).pack(
            pady=(0 if self.slika else 10, 0))

        dugme = ttk.Button(okvir, text="U redu", command=self.destroy)
        dugme.pack(pady=(16, 0))
        dugme.focus_set()
        self.bind("<Return>", lambda e: self.destroy())
        self.bind("<Escape>", lambda e: self.destroy())

        # na sredinu glavnog prozora
        self.update_idletasks()
        x = parent.winfo_rootx() + (parent.winfo_width() - self.winfo_reqwidth()) // 2
        y = parent.winfo_rooty() + (parent.winfo_height() - self.winfo_reqheight()) // 3
        self.geometry("+%d+%d" % (max(x, 0), max(y, 0)))
        self.grab_set()
