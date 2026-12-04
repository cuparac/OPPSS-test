"""Controller za OPPSS Generator v17 (MVC).

Povezuje Model (baza, validacije, XML) i View (glavni prozor). Sve radi u
kontekstu izabranog podnosioca i godine.
"""

from __future__ import annotations

import datetime
import logging
import os
import re
import webbrowser
from typing import Any, Dict, List, Optional, Tuple, TYPE_CHECKING

from tkinter import filedialog, messagebox, simpledialog

from model import (Database, GreskaPrijave, GreskaUvoza, VRSTE_IDENTIFIKATORA,
                   VRSTE_PROMETA, datum_u_iso, generisi_html_izvestaj, generisi_pdf_izvestaj,
                   generisi_xml, procitaj_xml_prijavu, pronadji_stare_baze, proveri_unos,
                   telefon_cifre, uvezi_staru_bazu)
from model.pismo import kljuc_pretrage
from model.putanje import folder_podataka, folder_programa
from model.verzija import AUTOR, AUTORSKA_PRAVA, VERZIJA
from view.dialogs import (ProzorFiltera, ProzorGresaka, ProzorPodnosioca,
                          ProzorAzuriranja, ProzorPoOsobi, ProzorPregledaUvoza, ProzorPreslovljavanja,
                          ProzorPretrage,
                          ProzorStatistike, ProzorVracanjaBackupa)

if TYPE_CHECKING:
    from view.main_window import MainWindow

logger = logging.getLogger(__name__)


_NAZIV_OPERACIJE = {"preslovi": "preslovljavanje", "obrisi_sve": "brisanje svih unosa",
                    "dodaj": "dodavanje", "obrisi": "brisanje", "izmeni": "izmena",
                    "zameni": "zamena"}


class UndoStack:
    """Undo/redo nad unosima.

    Svaka operacija čuva PUNE redove iz baze (sa id-jem, podnosiocem i
    godinom), pa se unos vraća baš tamo gde je bio i sa istim id-jem. Stek se
    prazni pri promeni podnosioca ili godine.
    """

    def __init__(self) -> None:
        self.undo_stack: List[Tuple[str, Any]] = []
        self.redo_stack: List[Tuple[str, Any]] = []

    def push(self, operacija: str, podaci: Any) -> None:
        self.undo_stack.append((operacija, podaci))
        self.redo_stack.clear()

    def ocisti(self) -> None:
        self.undo_stack.clear()
        self.redo_stack.clear()

    @staticmethod
    def _primeni(db: Database, operacija: str, p: Any, unazad: bool) -> None:
        if operacija == "dodaj":
            db.obrisi_osobu(p["id"]) if unazad else db.vrati_unos(p)
        elif operacija == "obrisi":
            db.vrati_unos(p) if unazad else db.obrisi_osobu(p["id"])
        elif operacija == "izmeni":
            db.izmeni_osobu(p["stari"]["id"], p["stari"] if unazad else p["novi"])
        elif operacija == "obrisi_sve":
            if unazad:
                db.vrati_unose(p)
            else:
                db.obrisi_unose([r["id"] for r in p])
        elif operacija == "preslovi":
            db.izmeni_vise([x["stari" if unazad else "novi"] for x in p])
        elif operacija == "zameni":
            if unazad:
                db.obrisi_osobu(p["novi"]["id"])
                db.vrati_unos(p["stari"])
            else:
                db.obrisi_osobu(p["stari"]["id"])
                db.vrati_unos(p["novi"])

    def undo(self, db: Database) -> Optional[str]:
        if not self.undo_stack:
            return None
        operacija, p = self.undo_stack.pop()
        self._primeni(db, operacija, p, unazad=True)
        self.redo_stack.append((operacija, p))
        return "Poništeno: " + _NAZIV_OPERACIJE.get(operacija, operacija)

    def redo(self, db: Database) -> Optional[str]:
        if not self.redo_stack:
            return None
        operacija, p = self.redo_stack.pop()
        self._primeni(db, operacija, p, unazad=False)
        self.undo_stack.append((operacija, p))
        return "Ponovljeno: " + _NAZIV_OPERACIJE.get(operacija, operacija)


def _bezbedno_ime(tekst: str) -> str:
    return re.sub(r"[^\w\-]+", "_", tekst or "", flags=re.UNICODE).strip("_")[:40] or "podnosilac"


class Controller:
    """Poslovna logika OPPSS Generator-a."""

    def __init__(self, db: Database, view: "MainWindow") -> None:
        self.db = db
        self.view = view
        self.undo_stack = UndoStack()
        self._podaci_za_snimanje: Optional[Dict[str, Any]] = None
        self._duplikat: Optional[Dict[str, Any]] = None

    # ------------------------------------------------------------------
    # Pokretanje, prenos starih baza, izbor podnosioca i godine
    # ------------------------------------------------------------------
    def pokreni(self) -> None:
        """Poziva se jednom posle prikaza prozora."""
        self.prenesi_stare_baze_automatski()
        pid, god = self.db.poslednji_izbor()
        podnosioci = self.db.ucitaj_sve_podnosioce()
        if not any(p["id"] == pid for p in podnosioci):
            pid, god = (podnosioci[0]["id"], None) if podnosioci else (None, None)
        if pid is not None:
            godine = self.db.godine_podnosioca(pid)
            if god not in godine:
                god = godine[0] if godine else None
        self._postavi_kontekst(pid, god)
        if not podnosioci:
            messagebox.showinfo(
                "Dobro došli",
                "U bazi još nema nijednog podnosioca.\n\n"
                "Unesite podatke o podnosiocu — posle toga možete da dodajete unose.",
                parent=self.view)
            self.otvori_podnosioca()
        self._upozori_na_backup()
        self.javi_posle_azuriranja()
        self.ponudi_prenos_iz_portable()
        self.proveri_novu_verziju()

    def proveri_novu_verziju(self, rucno: bool = False) -> None:
        """Jednom dnevno (u pozadini) pita GitHub da li postoji novija verzija.

        Bez interneta ili ako GitHub ne odgovori — ćuti. Šalje se samo
        običan zahtev za javnu stranicu izdanja, nikakvi podaci iz programa.
        """
        import threading

        danas = datetime.date.today().isoformat()
        if not rucno:
            if self.db.meta("provera_verzije_iskljucena", "") == "1":
                return
            if self.db.meta("provera_verzije", "") == danas:
                return
            try:
                self.db.postavi_meta("provera_verzije", danas)
            except Exception:  # noqa: BLE001
                return
        rezultat: Dict[str, Any] = {}

        def posao() -> None:
            from model import azuriranje
            rezultat["v"] = azuriranje.najnovije_izdanje()
            rezultat["greska"] = azuriranje.poslednja_greska
            rezultat["gotovo"] = True

        threading.Thread(target=posao, daemon=True).start()

        def cekaj(pokusaj: int = 0) -> None:
            if not rezultat.get("gotovo"):
                if pokusaj < 40:
                    self.view.after(250, cekaj, pokusaj + 1)
                elif rucno:
                    self._javi_verziju(None, True, "GitHub nije odgovorio za 10 sekundi.")
                return
            self._javi_verziju(rezultat.get("v"), rucno, rezultat.get("greska", ""))

        self.view.after(250, cekaj)

    def _javi_verziju(self, izdanje: Optional[Dict[str, Any]], rucno: bool,
                      greska: str = "") -> None:
        from model.azuriranje import ADRESA_IZDANJA, novija_od
        if not izdanje:
            if greska:
                logger.info("Provera nove verzije: %s", greska)
            if rucno:
                if messagebox.askyesno(
                        "Nova verzija",
                        "Provera nije uspela.\n\n%s\n\nOtvoriti stranicu sa verzijama u "
                        "pregledaču?" % (greska or "Nepoznat razlog."), parent=self.view):
                    webbrowser.open(ADRESA_IZDANJA)
            return
        if novija_od(izdanje["oznaka"], VERZIJA):
            ProzorAzuriranja(self.view, self, izdanje, VERZIJA)
        elif rucno:
            messagebox.showinfo("Nova verzija", "Imate najnoviju verziju (%s)." % VERZIJA,
                                parent=self.view)

    def zavrsi_azuriranje(self, izdanje: Dict[str, Any], putanja: str, vrsta: str) -> None:
        """Skinuto i provereno: backup, zamena programa, zatvaranje, pokretanje nove verzije."""
        from model import azuriranje
        try:
            self.db.backup("pre_azuriranja")
            azuriranje.pripremi(izdanje, putanja, vrsta)
            self.db.postavi_meta("azurirano_sa", VERZIJA)
        except Exception as e:  # noqa: BLE001
            logger.exception("Ažuriranje")
            messagebox.showerror("Ažuriranje", "Ažuriranje nije uspelo:\n\n%s\n\nProgram radi "
                                 "kao i do sada." % e, parent=self.view)
            return
        logger.info("Ažuriranje na %s (%s) — program se zatvara", izdanje["oznaka"], vrsta)
        self.view.zatvori_program()

    def javi_posle_azuriranja(self) -> None:
        """Prvo pokretanje posle ažuriranja: kratka potvrda (ili upozorenje)."""
        sa = self.db.meta("azurirano_sa", "")
        if not sa:
            return
        self.db.postavi_meta("azurirano_sa", "")
        if sa == VERZIJA:
            messagebox.showwarning(
                "Ažuriranje", "Ažuriranje nije završeno — i dalje radi verzija %s.\n\n"
                "Pokušajte ponovo (Pomoć → Proveri i ažuriraj) ili skinite novu verziju ručno."
                % VERZIJA, parent=self.view)
        else:
            messagebox.showinfo("Ažuriranje", "Program je ažuriran: %s → %s.\n\n"
                                "Podaci su na istom mestu; backup od pre ažuriranja je u "
                                "Datoteka → Vrati backup." % (sa, VERZIJA), parent=self.view)

    def _upozori_na_backup(self) -> None:
        """Ako kopija backup-a u OneDrive/Google Drive/folder nije uspela — reci to."""
        folder = self.db.dodatni_backup_folder()
        greska = self.db.meta("backup_dodatni_greska", "") if folder else ""
        if greska:
            messagebox.showwarning(
                "Backup",
                "Kopija backup-a u izabrani folder NIJE uspela:\n%s\n\n%s\n\n"
                "Proverite da li je folder (OneDrive, Google Drive, USB) dostupan: "
                "Datoteka → Gde se čuva backup." % (folder, greska),
                parent=self.view)

    def prenesi_stare_baze_automatski(self) -> None:
        """Pronalazi stare ``baza_YYYY.db`` fajlove pored programa i nudi prenos."""
        folderi = {folder_programa(), os.getcwd(), os.path.dirname(folder_programa())}
        stari = [f for f in pronadji_stare_baze(*folderi)
                 if not self.db.meta("uvezen:" + os.path.basename(f))]
        if not stari:
            return
        spisak = "\n".join("• " + os.path.basename(f) for f in stari)
        if not messagebox.askyesno(
                "Prenos podataka iz stare verzije",
                "Pronađene su baze iz prethodne verzije programa:\n\n%s\n\n"
                "Da li da ih prenesem u novu bazu?\n"
                "(Stari fajlovi ostaju netaknuti.)" % spisak, parent=self.view):
            return
        self._prenesi(stari)

    def ponudi_prenos_iz_portable(self) -> None:
        """Instalirana verzija, prvi put i bez podataka: ponudi prenos iz portable .exe."""
        from model.putanje import instalirana_verzija
        if not instalirana_verzija() or self.db.meta("ponudjen_prenos_portable", ""):
            return
        self.db.postavi_meta("ponudjen_prenos_portable", "1")
        if self.db.ucitaj_sve_podnosioce():
            return
        if messagebox.askyesno(
                "Podaci iz portable verzije",
                "Da li ste do sada koristili portable verziju (.exe bez instalacije)?\n\n"
                "Ako jeste, njeni podaci mogu da se prenesu ovde: izaberite fajl opps.db "
                "u folderu podaci pored starog .exe.", parent=self.view):
            self.prenesi_iz_portable()

    def prenesi_iz_portable(self) -> None:
        """Meni: podaci iz portable verzije (njen podaci/opps.db) u ovaj program."""
        f = filedialog.askopenfilename(
            parent=self.view, title="Izaberite opps.db iz foldera podaci pored starog .exe",
            filetypes=[("Baza programa", "opps.db"), ("Baza (.db)", "*.db")])
        if not f:
            return
        if not messagebox.askyesno(
                "Prenos podataka",
                "Podaci iz:\n%s\n\nzameniće podatke u ovom programu (trenutno stanje se pre toga "
                "čuva kao backup). Nastaviti?" % f, parent=self.view):
            return
        self.vrati_backup(f)

    def prenesi_staru_bazu(self) -> None:
        """Meni: ručni izbor stare baze za prenos."""
        fajlovi = filedialog.askopenfilenames(
            parent=self.view, title="Izaberite stare baze (baza_YYYY.db)",
            filetypes=[("Stare baze", "baza_*.db"), ("SQLite baze", "*.db")])
        if fajlovi:
            self._prenesi(list(fajlovi))

    def _prenesi(self, fajlovi: List[str]) -> None:
        self.db.backup("pre_prenosa")
        izvestaj, greske = [], []
        for f in fajlovi:
            try:
                r = uvezi_staru_bazu(self.db, f)
                if r.get("vec_uvezen"):
                    izvestaj.append("• %s — već je prenet ranije, preskočeno." % r["fajl"])
                else:
                    izvestaj.append("• %s → podnosilac „%s“, %s. godina: %d unosa"
                                    % (r["fajl"], r["podnosilac"], r["godina"], r["unosa"]))
            except Exception as e:
                logger.exception("Prenos %s nije uspeo", f)
                greske.append("• %s: %s" % (os.path.basename(f), e))
        self.osvezi_izbor()
        tekst = "\n".join(izvestaj)
        if greske:
            ProzorGresaka(self.view, "Prenos starih baza",
                          "Neke baze nisu prenete:", greske + ["", "Preneto:"] + izvestaj)
        else:
            messagebox.showinfo("Prenos završen", tekst +
                                "\n\nProverite da li su unosi dodeljeni pravom podnosiocu.",
                                parent=self.view)

    def _postavi_kontekst(self, pid: Optional[int], godina: Optional[str]) -> None:
        if (pid, godina) != (self.db.podnosilac_id, self.db.godina):
            self.undo_stack.ocisti()
        self.db.postavi_kontekst(pid, godina)
        self.view.sort_column = None
        self.view.sort_reverse = False
        self.view.filter = None
        self.view.current_page = 0
        self.view.osvezi_naslove_kolona()
        self.view.osvezi_izbor()
        self.view.osvezi_sve()

    def osvezi_izbor(self) -> None:
        """Ponovo učitava podnosioce/godine (posle izmena) zadržavajući izbor."""
        pid, god = self.db.podnosilac_id, self.db.godina
        podnosioci = self.db.ucitaj_sve_podnosioce()
        if not any(p["id"] == pid for p in podnosioci):
            pid = podnosioci[0]["id"] if podnosioci else None
        godine = self.db.godine_podnosioca(pid) if pid is not None else []
        if god not in godine:
            god = godine[0] if godine else None
        self._postavi_kontekst(pid, god)

    def izaberi_podnosioca(self, pid: int) -> None:
        godine = self.db.godine_podnosioca(pid)
        tekuca = str(datetime.date.today().year)
        self._postavi_kontekst(pid, tekuca if tekuca in godine else (godine[0] if godine else None))

    def izaberi_godinu(self, godina: str) -> None:
        self._postavi_kontekst(self.db.podnosilac_id, godina)

    def nova_godina(self) -> None:
        if self.db.podnosilac_id is None:
            messagebox.showwarning("Nova godina", "Prvo izaberite ili unesite podnosioca.", parent=self.view)
            return
        godine = self.db.godine_podnosioca(self.db.podnosilac_id)
        predlog = str(datetime.date.today().year)
        if predlog in godine:
            predlog = str(int(max(godine)) + 1)
        unos = simpledialog.askstring("Nova godina", "Unesite godinu (npr. %s):" % predlog,
                                      initialvalue=predlog, parent=self.view)
        if unos is None:
            return
        unos = unos.strip()
        if not (unos.isdigit() and 2000 <= int(unos) <= 2100):
            messagebox.showerror("Nova godina", "Godina mora biti broj između 2000 i 2100.", parent=self.view)
            return
        self.db.dodaj_godinu(self.db.podnosilac_id, unos)
        self._postavi_kontekst(self.db.podnosilac_id, unos)

    def ukloni_godinu(self) -> None:
        if not self._ima_kontekst():
            return
        pid, god = self.db.podnosilac_id, self.db.godina
        if self.db.broj_unosa_u_godini(pid, god):
            messagebox.showwarning("Ukloni godinu",
                                   "Godina %s ima unose i ne može se ukloniti.\n"
                                   "Prvo obrišite unose ako zaista želite da je uklonite." % god,
                                   parent=self.view)
            return
        if messagebox.askyesno("Ukloni godinu", "Ukloniti praznu godinu %s?" % god, parent=self.view):
            self.db.ukloni_godinu(pid, god)
            self.osvezi_izbor()

    def _ima_kontekst(self) -> bool:
        if self.db.ima_kontekst():
            return True
        messagebox.showwarning("Nije izabrano",
                               "Prvo izaberite podnosioca i godinu (gore levo).\n"
                               "Ako podnosilac nema godinu, kliknite „+ Nova godina“.",
                               parent=self.view)
        return False

    # ------------------------------------------------------------------
    # CRUD unosa
    # ------------------------------------------------------------------
    def dodaj_osobu(self) -> None:
        if self._ima_kontekst():
            self.view.forma_osobe()

    def _izabrani_id(self) -> Optional[int]:
        sel = self.view.tree.selection()
        if not sel:
            messagebox.showwarning("Upozorenje", "Izaberite unos u tabeli!", parent=self.view)
            return None
        return int(sel[0])

    def izmeni_osobu(self) -> None:
        id = self._izabrani_id()
        if id is None:
            return
        osoba = self.db.ucitaj_unos(id)
        if osoba:
            self.view.forma_osobe(osoba, id)

    def obrisi_osobu(self) -> None:
        id = self._izabrani_id()
        if id is None:
            return
        osoba = self.db.ucitaj_unos(id)
        if osoba and messagebox.askyesno("Brisanje", "Obrisati unos: %s?" % osoba.get("ime_naziv", ""),
                                         parent=self.view):
            self.db.obrisi_osobu(id)
            self.undo_stack.push("obrisi", osoba)
            self.view.osvezi_sve()

    def obrisi_sve(self) -> None:
        if not self._ima_kontekst():
            return
        ljudi = self.db.ucitaj_ljude()
        if not ljudi:
            messagebox.showinfo("Brisanje", "Nema unosa za brisanje.", parent=self.view)
            return
        p = self.db.ucitaj_podnosioca() or {}
        if not messagebox.askyesno(
                "BRISANJE SVIH UNOSA",
                "Obrisati SVE unose podnosioca „%s“ za %s. godinu?\n\nBroj unosa: %d\n"
                "Ukupan iznos: %s RSD\n\nPre brisanja se pravi backup baze, a brisanje "
                "može da se poništi sa Ctrl+Z (Unos → Poništi) dok je program otvoren."
                % (p.get("naziv", ""), self.db.godina, len(ljudi),
                   format(sum(o["iznos_prometa"] for o in ljudi), ",").replace(",", ".")),
                parent=self.view):
            return
        if messagebox.askyesno("POTVRDA", "Jeste li zaista sigurni?", parent=self.view):
            self.db.obrisi_sve()
            self.undo_stack.push("obrisi_sve", ljudi)
            self.view.osvezi_sve()
            self.view.status("Obrisano %d unosa — Ctrl+Z (Unos → Poništi) vraća sve" % len(ljudi))

    def podaci_iz_forme(self, entries: Dict[str, Any]) -> Dict[str, Any]:
        """Pretvara polja forme u rečnik unosa (datumi u ISO, ako su ispravni)."""
        vrste_pr = {v: k for k, v in VRSTE_PROMETA.items()}
        vrste_id = {v: k for k, v in VRSTE_IDENTIFIKATORA.items()}
        datum_od = entries["datum_unos"].get()
        datum_do = entries["datum_do"].get()
        return {
            "vrsta_prometa": vrste_pr.get(entries["vrsta_tip"].get(), ""),
            "vrsta_identifikatora": vrste_id.get(entries["id_tip"].get(), ""),
            "identifikator": entries["identifikator"].get().strip(),
            "ime_naziv": entries["ime_naziv"].get().strip(),
            "opstina": entries["opstina"].get().strip(),
            "adresa": entries["adresa"].get().strip(),
            "email_osobe": entries["email_osobe"].get().strip(),
            "telefon": telefon_cifre(entries["telefon"].get()),
            "broj_gazdinstva": entries["broj_gazdinstva"].get().strip(),
            "naziv_gazdinstva": entries["naziv_gazdinstva"].get().strip(),
            "datum": datum_u_iso(datum_od) or datum_od.strip(),
            "datum_do": datum_u_iso(datum_do) or datum_do.strip(),
            "iznos_prometa": entries["iznos_prometa"].get().strip(),
        }

    def sacuvaj_osobu(self, entries: Dict[str, Any], indeks_izmene: Optional[int] = None,
                      parent: Any = None) -> str:
        """Validira i čuva unos. Vraća "snimljeno", "duplikat" ili "greska"."""
        r = self.podaci_iz_forme(entries)
        greske, upozorenja = proveri_unos(r, self.db.godina)
        if greske:
            messagebox.showerror("Unos nije sačuvan",
                                 "Ispravite sledeće:\n\n• " + "\n• ".join(greske), parent=parent)
            return "greska"
        if upozorenja and not messagebox.askyesno(
                "Upozorenje", "\n".join(upozorenja) + "\n\nDa li ipak želite da sačuvate unos?",
                parent=parent):
            return "greska"
        r["iznos_prometa"] = int(r["iznos_prometa"])

        if indeks_izmene is None:
            duplikat = self.db.ima_duplikat(r["identifikator"], r["datum"])
            if duplikat:
                self._podaci_za_snimanje = r
                self._duplikat = duplikat
                return "duplikat"
        self._upisi_osobu(r, indeks_izmene)
        return "snimljeno"

    def _upisi_osobu(self, r: Dict[str, Any], indeks_izmene: Optional[int]) -> None:
        if indeks_izmene is not None:
            stari = self.db.ucitaj_unos(indeks_izmene)
            self.db.izmeni_osobu(indeks_izmene, r)
            novi = self.db.ucitaj_unos(indeks_izmene)
            if stari and novi:
                self.undo_stack.push("izmeni", {"stari": stari, "novi": novi})
        else:
            novi_id = self.db.dodaj_osobu(r)
            self.undo_stack.push("dodaj", self.db.ucitaj_unos(novi_id))
        self.view.osvezi_sve()

    def resi_duplikat(self, odluka: str) -> bool:
        """"zameni" / "dodaj" / "preskoci" za prethodno prijavljen duplikat."""
        r, duplikat = self._podaci_za_snimanje, self._duplikat
        self._podaci_za_snimanje = self._duplikat = None
        if r is None or odluka == "preskoci":
            return False
        if odluka == "zameni" and duplikat:
            novi_id = self.db.zameni_osobu(duplikat["id"], r)
            self.undo_stack.push("zameni", {"stari": duplikat, "novi": self.db.ucitaj_unos(novi_id)})
            self.view.osvezi_sve()
            return True
        self._upisi_osobu(r, None)
        return True

    # ------------------------------------------------------------------
    # Sortiranje / filtriranje
    # ------------------------------------------------------------------
    def sort_by(self, col: str) -> None:
        if self.view.sort_column == col:
            self.view.sort_reverse = not self.view.sort_reverse
        else:
            self.view.sort_column = col
            self.view.sort_reverse = False
        self.view.osvezi_naslove_kolona()
        self.view.osvezi_tabelu()

    def filtriraj_tabelu(self, vrsta: Optional[str] = None, opstina: Optional[str] = None,
                         min_iznos: str = "0", max_iznos: str = "",
                         datum_filter: Optional[str] = None) -> None:
        try:
            min_val = int(min_iznos) if min_iznos else 0
            max_val = int(max_iznos) if max_iznos else None
        except ValueError:
            min_val, max_val = 0, None
        datum_od = datum_do = None
        if datum_filter == "mesec":
            danas = datetime.date.today()
            datum_od = danas.replace(day=1).isoformat()
            sledeci = (danas.replace(day=28) + datetime.timedelta(days=4)).replace(day=1)
            datum_do = (sledeci - datetime.timedelta(days=1)).isoformat()

        def prolazi(o: Dict[str, Any]) -> bool:
            if vrsta and o.get("vrsta_prometa") != vrsta:
                return False
            if opstina and kljuc_pretrage(o.get("opstina", "")) != kljuc_pretrage(opstina):
                return False
            iznos = o.get("iznos_prometa", 0)
            if iznos < min_val or (max_val is not None and iznos > max_val):
                return False
            if datum_od and not (datum_od <= o.get("datum", "") <= datum_do):
                return False
            return True

        aktivan = any([vrsta, opstina, min_val, max_val is not None, datum_filter])
        self.view.filter = prolazi if aktivan else None
        self.view.current_page = 0
        self.view.osvezi_tabelu()

    # ------------------------------------------------------------------
    # Dijalozi
    # ------------------------------------------------------------------
    def pretraga(self) -> None:
        if self._ima_kontekst():
            ProzorPretrage(self.view, self.db)

    def statistika(self) -> None:
        if self._ima_kontekst():
            ProzorStatistike(self.view, self.db)

    def pregled_po_osobi(self) -> None:
        if self._ima_kontekst():
            ProzorPoOsobi(self.view, self)

    def preslovljavanje(self) -> None:
        if self._ima_kontekst():
            ProzorPreslovljavanja(self.view, self)

    def primeni_preslovljavanje(self, promene: List[Dict[str, Any]], na_cirilicu: bool) -> int:
        """Backup, pa sve izmene u jednoj transakciji; može da se poništi (Ctrl+Z)."""
        if not promene:
            return 0
        self.db.backup("pre_preslovljavanja")
        self.db.izmeni_vise([x["novi"] for x in promene])
        self.undo_stack.push("preslovi", promene)
        self.view.osvezi_sve()
        logger.info("Preslovljeno %d unosa na %s", len(promene),
                    "ćirilicu" if na_cirilicu else "latinicu")
        return len(promene)

    def pretraga_po_id(self) -> None:
        sel = self.view.tree.selection()
        if not sel:
            return
        osoba = self.db.ucitaj_unos(int(sel[0]))
        if osoba:
            win = ProzorPretrage(self.view, self.db)
            win.kriterijum.set("identifikator")
            win.vrednost.delete(0, "end")
            win.vrednost.insert(0, osoba["identifikator"])
            win.pretrazi()

    def otvori_podnosioca(self) -> None:
        dlg = ProzorPodnosioca(self.view, self.db, self.db.podnosilac_id)
        if dlg.izabran_id is not None and dlg.izabran_id != self.db.podnosilac_id:
            self.izaberi_podnosioca(dlg.izabran_id)
        else:
            self.osvezi_izbor()

    def otvori_filtere(self) -> None:
        if self._ima_kontekst():
            ProzorFiltera(self.view, self.db, self.db.godina)

    def prikazi_about(self) -> None:
        import platform
        import sys
        messagebox.showinfo("O aplikaciji",
                            "OPPS Generator %s\n\n"
                            "Obaveštenje o prometu poljoprivrednih proizvoda\n"
                            "i sekundarnih sirovina — XML za ePorezi\n\n"
                            "Autor: %s\n%s\n\n"
                            "Baza: %s\nŠema: opps.xsd (zvanična)\n\n"
                            "Python: %s\nPlatforma: %s"
                            % (VERZIJA, AUTOR, AUTORSKA_PRAVA, self.db.db_file,
                               sys.version.split()[0], platform.system()),
                            parent=self.view)

    # ------------------------------------------------------------------
    # Izvoz / uvoz / izveštaji
    # ------------------------------------------------------------------
    def _osnova_imena(self) -> str:
        p = self.db.ucitaj_podnosioca() or {}
        return "%s_%s" % (_bezbedno_ime(p.get("naziv", "")), self.db.godina)

    def export_csv(self) -> None:
        if not self._ima_kontekst():
            return
        fajl = filedialog.asksaveasfilename(
            parent=self.view, defaultextension=".csv", initialfile="OPPS_%s.csv" % self._osnova_imena(),
            filetypes=[("CSV fajlovi", "*.csv"), ("Svi fajlovi", "*.*")])
        if fajl:
            n = self.db.export_csv(fajl)
            messagebox.showinfo("Izvoz", "Izvezeno %d unosa u:\n%s" % (n, fajl), parent=self.view)

    def export_xlsx(self) -> None:
        if not self._ima_kontekst():
            return
        fajl = filedialog.asksaveasfilename(
            parent=self.view, defaultextension=".xlsx", initialfile="OPPS_%s.xlsx" % self._osnova_imena(),
            filetypes=[("Excel fajlovi", "*.xlsx"), ("Svi fajlovi", "*.*")])
        if not fajl:
            return
        try:
            from model.excel import izvezi_xlsx
            n = izvezi_xlsx(self.db.ucitaj_ljude(), fajl)
        except Exception as e:  # noqa: BLE001 — npr. fajl otvoren u Excel-u
            logger.exception("Izvoz u Excel")
            messagebox.showerror("Izvoz", "Izvoz nije uspeo:\n%s" % e, parent=self.view)
            return
        messagebox.showinfo("Izvoz", "Izvezeno %d unosa u:\n%s" % (n, fajl), parent=self.view)

    def sablon_xlsx(self) -> None:
        fajl = filedialog.asksaveasfilename(
            parent=self.view, defaultextension=".xlsx", initialfile="OPPS_sablon_za_uvoz.xlsx",
            filetypes=[("Excel fajlovi", "*.xlsx"), ("Svi fajlovi", "*.*")])
        if not fajl:
            return
        try:
            from model.excel import napravi_sablon_xlsx
            napravi_sablon_xlsx(fajl)
        except Exception as e:  # noqa: BLE001
            logger.exception("Šablon")
            messagebox.showerror("Šablon", "Šablon nije napravljen:\n%s" % e, parent=self.view)
            return
        messagebox.showinfo(
            "Šablon", "Prazan šablon je sačuvan:\n%s\n\nPopunite list „Unosi“ i uvezite ga preko "
            "Datoteka → Uvoz iz Excel-a ili CSV-a." % fajl, parent=self.view)

    def _posle_uvoza(self, rezultat: Dict[str, Any]) -> None:
        self.undo_stack.ocisti()
        self.view.osvezi_sve()
        poruka = "Uvezeno: %d unosa\nPreskočeno (već postoje): %d" % (rezultat["uvezeno"], rezultat["preskoceno"])
        if rezultat["upozorenja"]:
            ProzorGresaka(self.view, "Uvoz završen", poruka + "\n\nUpozorenja (unosi su ipak uvezeni):",
                          rezultat["upozorenja"])
        else:
            messagebox.showinfo("Uvoz završen", poruka, parent=self.view)

    def import_csv(self) -> None:
        """Uvoz iz Excel-a (.xlsx, .xls) ili CSV-a — korisnik bira fajl."""
        if not self._ima_kontekst():
            return
        fajl = filedialog.askopenfilename(
            parent=self.view, title="Izaberite Excel ili CSV fajl",
            filetypes=[("Excel ili CSV", ("*.xlsx", "*.xls", "*.csv")),
                       ("Excel (.xlsx, .xls)", ("*.xlsx", "*.xls")),
                       ("CSV fajlovi", "*.csv"), ("Svi fajlovi", "*.*")])
        if not fajl:
            return
        try:
            redovi = self.db.procitaj_tabelu(fajl)
        except GreskaUvoza as e:
            ProzorGresaka(self.view, "Uvoz nije izvršen",
                          "Fajl ne može da se uveze. Ispravite ga i pokušajte ponovo:", e.greske)
            return
        self.pregled_uvoza(redovi, os.path.basename(fajl))

    def pregled_uvoza(self, redovi: List[Tuple[str, Dict[str, Any]]], naslov: str,
                      napomene: Optional[List[str]] = None) -> Optional[ProzorPregledaUvoza]:
        """Prozor sa svim redovima i kvačicama; uvoze se samo označeni."""
        if not redovi:
            messagebox.showinfo("Uvoz", "Fajl ne sadrži nijedan unos.", parent=self.view)
            return None
        stavke = self.db.pripremi_uvoz(redovi)
        return ProzorPregledaUvoza(self.view, stavke, naslov, self._uvezi_izabrane, napomene)

    def _uvezi_izabrane(self, unosi: List[Dict[str, Any]]) -> bool:
        try:
            rezultat = self.db.uvezi_pripremljene(unosi)
        except GreskaUvoza as e:
            ProzorGresaka(self.view, "Uvoz nije izvršen", "Ništa nije uvezeno:", e.greske)
            return False
        self._posle_uvoza(rezultat)
        return True

    def import_xml(self) -> None:
        if not self._ima_kontekst():
            return
        fajl = filedialog.askopenfilename(parent=self.view, title="Izaberite XML prijavu",
                                          filetypes=[("XML fajlovi", "*.xml"), ("Svi fajlovi", "*.*")])
        if not fajl:
            return
        try:
            prijava = procitaj_xml_prijavu(fajl)
        except Exception as e:
            messagebox.showerror("Uvoz XML-a", "Fajl nije moguće pročitati:\n%s" % e, parent=self.view)
            return
        p = self.db.ucitaj_podnosioca() or {}
        napomene = []
        if prijava["godina"] and prijava["godina"] != self.db.godina:
            napomene.append("• Prijava je za %s. godinu, a izabrana je %s." % (prijava["godina"], self.db.godina))
        xml_pib = prijava["podnosilac"].get("pib_jmbg")
        if xml_pib and xml_pib != p.get("pib_jmbg"):
            napomene.append("• PIB/JMBG podnosioca u fajlu (%s) nije isti kao kod izabranog (%s)."
                            % (xml_pib, p.get("pib_jmbg", "")))
        napomene.insert(0, "Uvoz u podnosioca „%s“, %s. godina." % (p.get("naziv", ""), self.db.godina))
        self.pregled_uvoza(prijava["unosi"], os.path.basename(fajl), napomene)

    def export_html(self) -> None:
        if not self._ima_kontekst():
            return
        fajl = filedialog.asksaveasfilename(
            parent=self.view, defaultextension=".html", initialfile="OPPS_izvestaj_%s.html" % self._osnova_imena(),
            filetypes=[("HTML fajlovi", "*.html"), ("Svi fajlovi", "*.*")])
        if fajl:
            with open(fajl, "w", encoding="utf-8") as f:
                f.write(generisi_html_izvestaj(self.view, self.db))
            webbrowser.open("file://" + os.path.abspath(fajl))

    def export_pdf(self) -> None:
        if not self._ima_kontekst():
            return
        fajl = filedialog.asksaveasfilename(
            parent=self.view, defaultextension=".pdf", initialfile="OPPS_izvestaj_%s.pdf" % self._osnova_imena(),
            filetypes=[("PDF fajlovi", "*.pdf"), ("Svi fajlovi", "*.*")])
        if not fajl:
            return
        try:
            generisi_pdf_izvestaj(self.db, self.db.godina, fajl)
            messagebox.showinfo("PDF izveštaj", "PDF sačuvan:\n%s" % fajl, parent=self.view)
        except ImportError:
            messagebox.showerror("Greška", "ReportLab nije instaliran (pip install reportlab).", parent=self.view)

    def generisi(self) -> None:
        """Pravi XML prijavu, proverava je protiv opps.xsd i čuva je."""
        if not self._ima_kontekst():
            return
        try:
            xml = generisi_xml(self.db)
        except GreskaPrijave as e:
            ProzorGresaka(self.view, "XML nije napravljen",
                          "Prijava ima %d grešaka. Ispravite ih (dvoklik na unos u tabeli) "
                          "pa pokušajte ponovo:" % len(e.greske), e.greske)
            return
        except FileNotFoundError as e:
            messagebox.showerror("Nedostaje šema", str(e), parent=self.view)
            return
        folder = os.path.join(os.path.dirname(folder_podataka()), "prijave")
        os.makedirs(folder, exist_ok=True)
        fajl = filedialog.asksaveasfilename(
            parent=self.view, defaultextension=".xml", initialdir=folder,
            initialfile="OPPS_prijava_%s.xml" % self._osnova_imena(),
            filetypes=[("XML fajlovi", "*.xml"), ("Svi fajlovi", "*.*")])
        if fajl:
            with open(fajl, "wb") as f:
                f.write(xml)
            messagebox.showinfo("XML napravljen",
                                "XML je proveren protiv zvanične šeme i sačuvan:\n%s\n\n"
                                "Broj unosa: %d" % (fajl, self.db.broj_unosa()), parent=self.view)

    export_xml = generisi

    def backup_baze(self) -> None:
        folder = filedialog.askdirectory(parent=self.view, title="Izaberite folder za backup")
        if not folder:
            return
        try:
            putanja = self.db.backup("rucno", folder=folder)
            messagebox.showinfo("Backup", "Backup napravljen:\n%s" % putanja, parent=self.view)
        except Exception as e:
            messagebox.showerror("Backup", "Backup nije uspeo:\n%s" % e, parent=self.view)

    def otvori_vracanje_backupa(self) -> None:
        ProzorVracanjaBackupa(self.view, self)

    def vrati_backup(self, putanja: str) -> bool:
        try:
            opis = self.db.vrati_backup(putanja)
        except (ValueError, OSError, Exception) as e:  # noqa: BLE001
            logger.exception("Vraćanje backup-a")
            messagebox.showerror("Vraćanje backup-a", "Backup nije vraćen:\n%s" % e, parent=self.view)
            return False
        self.undo_stack.ocisti()
        pid, god = self.db.poslednji_izbor()
        podnosioci = self.db.ucitaj_sve_podnosioce()
        if not any(p["id"] == pid for p in podnosioci):
            pid, god = (podnosioci[0]["id"], None) if podnosioci else (None, None)
        if pid is not None:
            godine = self.db.godine_podnosioca(pid)
            if god not in godine:
                god = godine[0] if godine else None
        self.db.podnosilac_id = None   # da _postavi_kontekst sigurno osveži sve
        self._postavi_kontekst(pid, god)
        messagebox.showinfo("Vraćanje backup-a", "Vraćen je backup od %s (%d unosa)."
                            % (opis["vreme"].strftime("%d.%m.%Y. %H:%M"), opis["unosa"]),
                            parent=self.view)
        return True

    def otvori_folder_podataka(self) -> None:
        webbrowser.open("file://" + folder_podataka())

    # ------------------------------------------------------------------
    # Undo / redo
    # ------------------------------------------------------------------
    def undo(self) -> None:
        rezultat = self.undo_stack.undo(self.db)
        self.view.osvezi_sve()
        self.view.status(rezultat or "Nema operacija za poništavanje.")

    def redo(self) -> None:
        rezultat = self.undo_stack.redo(self.db)
        self.view.osvezi_sve()
        self.view.status(rezultat or "Nema operacija za ponavljanje.")
