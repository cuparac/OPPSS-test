"""Baza podataka za OPPSS Generator v17.

Jedna SQLite baza (``podaci/opps.db``) umesto posebnog fajla za svaku godinu:

- ``podnosilac``          — podnosioci prijave
- ``podnosilac_godina``   — koje godine ima svaki podnosilac (godina može biti i prazna)
- ``unosi``               — prometi, svaki vezan za podnosioca i godinu
- ``meta``                — verzija šeme, poslednji izbor, uvezeni stari fajlovi

``Database`` uvek radi u "kontekstu" izabranog podnosioca i godine
(``postavi_kontekst``): sve metode za unose (učitavanje, pretraga, statistika,
izveštaji) vide samo unose tog podnosioca u toj godini.
"""

from __future__ import annotations

import csv
import datetime
import glob
import logging
import os
import shutil
import sqlite3
from contextlib import contextmanager
from typing import Any, Dict, Iterator, List, Optional, Tuple

from .putanje import folder_backupa, putanja_baze
from .pismo import kljuc_pretrage, preslovi
from .validacije import datum_u_iso, iznos_u_broj, proveri_unos, telefon_cifre

logger = logging.getLogger(__name__)

VERZIJA_SEME = 1
BROJ_BACKUPA = 30

# Polja unosa koja korisnik unosi (redosled = kolone u CSV-u)
POLJA_UNOSA = ("vrsta_prometa", "vrsta_identifikatora", "identifikator", "ime_naziv",
               "opstina", "adresa", "email_osobe", "telefon", "broj_gazdinstva",
               "naziv_gazdinstva", "datum", "datum_do", "iznos_prometa")
POLJA_PODNOSIOCA = ("naziv", "pib_jmbg", "email", "telefon", "jmbg")


class GreskaUvoza(Exception):
    """Uvoz nije izvršen; ``greske`` je lista poruka (po redovima)."""

    def __init__(self, greske: List[str]) -> None:
        super().__init__("\n".join(greske))
        self.greske = greske


def normalizuj_unos(podaci: Dict[str, Any]) -> Dict[str, Any]:
    """Vraća očišćenu kopiju unosa: trim, telefon samo cifre, None -> ''.

    Ranije je uvoz XML-a upisivao ``None`` za prazna polja, pa se u sledećem
    XML-u pojavljivao tekst "None".
    """
    r: Dict[str, Any] = {}
    for k in POLJA_UNOSA:
        v = podaci.get(k)
        r[k] = "" if v is None else str(v).strip()
    r["telefon"] = telefon_cifre(r["telefon"])
    for k in ("datum", "datum_do"):
        iso = datum_u_iso(r[k])
        if iso:
            r[k] = iso
    broj = iznos_u_broj(r["iznos_prometa"])
    if broj is not None:
        r["iznos_prometa"] = broj
    return r


def _ocisti_stare_backupe(folder: str) -> None:
    """Čuva poslednjih BROJ_BACKUPA backup-ova u folderu."""
    stari = sorted(glob.glob(os.path.join(folder, "opps_*.db")))
    for f in stari[:-BROJ_BACKUPA]:
        try:
            os.remove(f)
        except OSError as e:
            logger.warning("Ne mogu da obrišem stari backup %s: %s", f, e)


class Database:
    """SQLite baza (jedan fajl za sve podnosioce i godine)."""

    def __init__(self, putanja: Optional[str] = None, napravi_backup: bool = True) -> None:
        self._db_file = putanja or putanja_baze()
        nova = not os.path.exists(self._db_file)
        # isolation_level=None: transakcije se vode ručno (BEGIN/COMMIT) u
        # ``transakcija()``, pa grupne operacije prolaze cele ili nikako.
        self.conn = sqlite3.connect(self._db_file, isolation_level=None)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        # Pretraga bez obzira na pismo, kvačice i velika slova (Šabac = Шабац = sabac)
        self.conn.create_function("kljuc_pretrage", 1, kljuc_pretrage, deterministic=True)
        self.podnosilac_id: Optional[int] = None
        self.godina: Optional[str] = None
        # Da li je u ovom radu bilo izmena podataka (za backup pri zatvaranju).
        self.bilo_izmena = False
        if napravi_backup and not nova:
            self.backup("pokretanje")
        self.kreiraj_tabele()

    @property
    def db_file(self) -> str:
        return self._db_file

    # ------------------------------------------------------------------
    # Šema, transakcije, backup
    # ------------------------------------------------------------------
    def kreiraj_tabele(self) -> None:
        with self.transakcija() as c:
            c.execute("""CREATE TABLE IF NOT EXISTS meta (
                kljuc TEXT PRIMARY KEY, vrednost TEXT)""")
            c.execute("""CREATE TABLE IF NOT EXISTS podnosilac (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                naziv TEXT NOT NULL,
                pib_jmbg TEXT NOT NULL DEFAULT '',
                email TEXT NOT NULL DEFAULT '',
                telefon TEXT NOT NULL DEFAULT '',
                jmbg TEXT NOT NULL DEFAULT '')""")
            c.execute("""CREATE TABLE IF NOT EXISTS podnosilac_godina (
                podnosilac_id INTEGER NOT NULL REFERENCES podnosilac(id) ON DELETE CASCADE,
                godina TEXT NOT NULL,
                PRIMARY KEY (podnosilac_id, godina))""")
            c.execute("""CREATE TABLE IF NOT EXISTS unosi (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                podnosilac_id INTEGER NOT NULL,
                godina TEXT NOT NULL,
                vrsta_prometa TEXT NOT NULL,
                vrsta_identifikatora TEXT NOT NULL,
                identifikator TEXT NOT NULL,
                ime_naziv TEXT NOT NULL,
                opstina TEXT NOT NULL,
                adresa TEXT NOT NULL,
                email_osobe TEXT NOT NULL DEFAULT '',
                telefon TEXT NOT NULL,
                broj_gazdinstva TEXT NOT NULL DEFAULT '',
                naziv_gazdinstva TEXT NOT NULL DEFAULT '',
                datum TEXT NOT NULL,
                datum_do TEXT NOT NULL,
                iznos_prometa INTEGER NOT NULL,
                kreirano TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
                izmenjeno TEXT,
                FOREIGN KEY (podnosilac_id, godina)
                    REFERENCES podnosilac_godina(podnosilac_id, godina) ON DELETE CASCADE)""")
            c.execute("CREATE INDEX IF NOT EXISTS idx_unosi_kontekst ON unosi(podnosilac_id, godina)")
            c.execute("CREATE INDEX IF NOT EXISTS idx_unosi_identifikator ON unosi(identifikator)")
            c.execute("INSERT OR IGNORE INTO meta VALUES ('verzija_seme', ?)", (str(VERZIJA_SEME),))

    @contextmanager
    def transakcija(self, menja_podatke: bool = True) -> Iterator[sqlite3.Cursor]:
        """Sve unutar bloka se upisuje ili ništa (rollback na grešku)."""
        c = self.conn.cursor()
        try:
            c.execute("BEGIN")
            yield c
            c.execute("COMMIT")
            if menja_podatke:
                self.bilo_izmena = True
        except BaseException:
            if self.conn.in_transaction:
                c.execute("ROLLBACK")
            raise

    def backup(self, razlog: str = "rucno", folder: Optional[str] = None) -> Optional[str]:
        """Pravi konzistentnu kopiju baze (SQLite backup API).

        Automatski backup-ovi idu u ``podaci/backup`` i čuva se poslednjih
        ``BROJ_BACKUPA`` (ranije se čuvao samo jedan, prepisivan pri svakom
        pokretanju).
        """
        try:
            cilj_folder = folder or folder_backupa()
            vreme = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
            cilj = os.path.join(cilj_folder, "opps_%s_%s.db" % (vreme, razlog))
            n = 1
            while os.path.exists(cilj):
                n += 1
                cilj = os.path.join(cilj_folder, "opps_%s_%s_%d.db" % (vreme, razlog, n))
            dst = sqlite3.connect(cilj)
            with dst:
                self.conn.backup(dst)
            dst.close()
            if folder is None:
                _ocisti_stare_backupe(cilj_folder)
                self._kopiraj_u_dodatni_folder(cilj)
            logger.info("Backup baze: %s", cilj)
            return cilj
        except Exception as e:  # backup ne sme da sruši rad
            logger.error("Backup nije uspeo: %s", e)
            if folder is not None:
                raise
            return None

    # --- Vraćanje backup-a --------------------------------------------------
    RAZLOZI_BACKUPA = {
        "pokretanje": "pri pokretanju", "zatvaranje": "pri zatvaranju",
        "pre_uvoza": "pre uvoza", "pre_brisanja_svih": "pre brisanja svih unosa",
        "pre_brisanja_podnosioca": "pre brisanja podnosioca",
        "pre_prenosa": "pre prenosa starih baza",
        "pre_preslovljavanja": "pre preslovljavanja", "pre_vracanja": "pre vraćanja backup-a",
        "pre_azuriranja": "pre ažuriranja programa", "rucno": "ručno",
    }

    @staticmethod
    def opis_backupa(putanja: str) -> Dict[str, Any]:
        """Datum, razlog, broj podnosilaca i unosa u backup fajlu (samo čitanje).

        Baca ``ValueError`` ako fajl nije baza ovog programa.
        """
        ime = os.path.basename(putanja)
        vreme = None
        razlog = ""
        delovi = ime[:-3].split("_") if ime.endswith(".db") else []
        if len(delovi) >= 4 and delovi[0] == "opps":
            try:
                vreme = datetime.datetime.strptime(delovi[1] + delovi[2], "%Y%m%d%H%M%S")
            except ValueError:
                vreme = None
            razlog = "_".join(delovi[4:]) if len(delovi) > 4 else ""
            if razlog and razlog.split("_")[-1].isdigit():
                razlog = "_".join(razlog.split("_")[:-1])
        if vreme is None:
            vreme = datetime.datetime.fromtimestamp(os.path.getmtime(putanja))
        try:
            veza = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(putanja), uri=True)
            try:
                tabele = {r[0] for r in veza.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'")}
                if not {"unosi", "podnosilac"} <= tabele:
                    raise ValueError("Fajl nije baza OPPS Generatora 17 (nema tabele unosi/podnosilac).")
                podnosilaca = veza.execute("SELECT COUNT(*) FROM podnosilac").fetchone()[0]
                unosa = veza.execute("SELECT COUNT(*) FROM unosi").fetchone()[0]
            finally:
                veza.close()
        except sqlite3.Error as e:
            raise ValueError("Fajl nije ispravna baza: %s" % e)
        return {"putanja": putanja, "vreme": vreme, "razlog": razlog,
                "razlog_opis": Database.RAZLOZI_BACKUPA.get(razlog, razlog.replace("_", " ")),
                "velicina": os.path.getsize(putanja), "podnosilaca": podnosilaca, "unosa": unosa}

    def spisak_backupa(self) -> List[Dict[str, Any]]:
        """Svi backup-ovi (lokalni i u izabranom dodatnom folderu), najnoviji prvi."""
        from .backup_lokacije import folder_za_backup
        folderi = [("na računaru", folder_backupa())]
        dodatni = self.dodatni_backup_folder()
        if dodatni:
            folderi.append(("u izabranom folderu", folder_za_backup(dodatni)))
        spisak = []
        vidjeni = set()
        for gde, folder in folderi:
            for putanja in glob.glob(os.path.join(folder, "opps_*.db")):
                ime = os.path.basename(putanja)
                if ime in vidjeni:      # ista kopija i lokalno i u cloud-u
                    continue
                vidjeni.add(ime)
                try:
                    opis = self.opis_backupa(putanja)
                except (ValueError, OSError):
                    continue
                opis["gde"] = gde
                spisak.append(opis)
        spisak.sort(key=lambda o: o["vreme"], reverse=True)
        return spisak

    def vrati_backup(self, putanja: str) -> Dict[str, Any]:
        """Zamenjuje sadržaj baze backup-om. Pre toga pravi backup trenutnog stanja.

        Podešavanje backup foldera ostaje kakvo je sada (ne vraća se staro).
        """
        opis = self.opis_backupa(putanja)        # proveri pre bilo kakve promene
        if os.path.abspath(putanja) == os.path.abspath(self._db_file):
            raise ValueError("Izabran je fajl baze koja je trenutno otvorena.")
        sacuvaj = {k: self.meta(k, None) for k in ("backup_dodatni_folder", "provera_verzije")}
        self.backup("pre_vracanja")
        izvor = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(putanja), uri=True)
        try:
            izvor.backup(self.conn)
        finally:
            izvor.close()
        self.kreiraj_tabele()
        for k, v in sacuvaj.items():
            if v is not None:
                self.postavi_meta(k, v)
        self.podnosilac_id = None
        self.godina = None
        self.bilo_izmena = True
        logger.info("Vraćen backup: %s", putanja)
        return opis

    # --- Dodatni folder za backup (OneDrive, Google Drive, USB...) ---------
    def dodatni_backup_folder(self) -> str:
        """Izabrani folder van računara ('' = samo lokalno)."""
        try:
            return self.meta("backup_dodatni_folder", "") or ""
        except sqlite3.Error:  # pre kreiranja tabela
            return ""

    def postavi_dodatni_backup_folder(self, folder: str) -> None:
        self.postavi_meta("backup_dodatni_folder", folder or "")
        self.postavi_meta("backup_dodatni_greska", "")

    def _kopiraj_u_dodatni_folder(self, fajl: str) -> None:
        """Kopija lokalnog backup-a u izabrani folder; greška se pamti, ne ruši rad."""
        osnova = self.dodatni_backup_folder()
        if not osnova:
            return
        from .backup_lokacije import folder_za_backup
        try:
            cilj_folder = folder_za_backup(osnova)
            os.makedirs(cilj_folder, exist_ok=True)
            shutil.copy2(fajl, os.path.join(cilj_folder, os.path.basename(fajl)))
            _ocisti_stare_backupe(cilj_folder)
            self.postavi_meta("backup_dodatni_poslednji",
                              datetime.datetime.now().strftime("%d.%m.%Y. %H:%M"))
            self.postavi_meta("backup_dodatni_greska", "")
        except Exception as e:
            logger.error("Kopija backup-a u %s nije uspela: %s", osnova, e)
            try:
                self.postavi_meta("backup_dodatni_greska", "%s" % e)
            except sqlite3.Error:
                pass

    def meta(self, kljuc: str, podrazumevano: Optional[str] = None) -> Optional[str]:
        red = self.conn.execute("SELECT vrednost FROM meta WHERE kljuc = ?", (kljuc,)).fetchone()
        return red[0] if red else podrazumevano

    def postavi_meta(self, kljuc: str, vrednost: str) -> None:
        with self.transakcija(menja_podatke=False) as c:
            c.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (kljuc, vrednost))

    def koriscene_opstine(self, najvise: int = 30) -> List[str]:
        """Opštine iz unosa izabranog podnosioca, najčešće prve."""
        if self.podnosilac_id is None:
            return []
        redovi = self.conn.execute(
            "SELECT opstina FROM unosi WHERE podnosilac_id = ? AND opstina <> '' "
            "GROUP BY opstina ORDER BY COUNT(*) DESC, opstina LIMIT ?",
            (self.podnosilac_id, najvise)).fetchall()
        return [r[0] for r in redovi]

    def zatvori(self) -> None:
        if self.conn:
            self.conn.close()

    # ------------------------------------------------------------------
    # Kontekst (izabrani podnosilac i godina)
    # ------------------------------------------------------------------
    def postavi_kontekst(self, podnosilac_id: Optional[int], godina: Optional[str]) -> None:
        self.podnosilac_id = podnosilac_id
        self.godina = str(godina) if godina else None
        if podnosilac_id is not None and godina:
            self.postavi_meta("poslednji_izbor", "%s|%s" % (podnosilac_id, godina))

    def poslednji_izbor(self) -> Tuple[Optional[int], Optional[str]]:
        v = self.meta("poslednji_izbor")
        if not v or "|" not in v:
            return None, None
        pid, god = v.split("|", 1)
        try:
            return int(pid), god
        except ValueError:
            return None, None

    def ima_kontekst(self) -> bool:
        return self.podnosilac_id is not None and bool(self.godina)

    def _kontekst(self) -> Tuple[int, str]:
        if not self.ima_kontekst():
            raise RuntimeError("Nije izabran podnosilac i godina.")
        return self.podnosilac_id, self.godina  # type: ignore[return-value]

    # ------------------------------------------------------------------
    # Podnosioci i godine
    # ------------------------------------------------------------------
    def ucitaj_sve_podnosioce(self) -> List[Dict[str, Any]]:
        return [dict(r) for r in self.conn.execute("SELECT * FROM podnosilac ORDER BY naziv, id")]

    def ucitaj_podnosioca(self, id: Optional[int] = None) -> Optional[Dict[str, Any]]:
        """Podnosilac po id-ju; bez id-ja — trenutno izabrani."""
        if id is None:
            id = self.podnosilac_id
        if id is None:
            return None
        r = self.conn.execute("SELECT * FROM podnosilac WHERE id = ?", (id,)).fetchone()
        return dict(r) if r else None

    def dodaj_podnosioca(self, podaci: Dict[str, Any], godina: Optional[str] = None) -> int:
        p = {k: str(podaci.get(k) or "").strip() for k in POLJA_PODNOSIOCA}
        p["telefon"] = telefon_cifre(p["telefon"])
        with self.transakcija() as c:
            c.execute("INSERT INTO podnosilac (naziv, pib_jmbg, email, telefon, jmbg) VALUES (?,?,?,?,?)",
                      tuple(p[k] for k in POLJA_PODNOSIOCA))
            novi = c.lastrowid
            if godina:
                c.execute("INSERT OR IGNORE INTO podnosilac_godina VALUES (?, ?)", (novi, str(godina)))
        return int(novi)

    def sacuvaj_podnosioca(self, podaci: Dict[str, Any], id: int) -> None:
        p = {k: str(podaci.get(k) or "").strip() for k in POLJA_PODNOSIOCA}
        p["telefon"] = telefon_cifre(p["telefon"])
        with self.transakcija() as c:
            c.execute("UPDATE podnosilac SET naziv=?, pib_jmbg=?, email=?, telefon=?, jmbg=? WHERE id=?",
                      tuple(p[k] for k in POLJA_PODNOSIOCA) + (id,))

    def broj_unosa_podnosioca(self, id: int) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM unosi WHERE podnosilac_id = ?", (id,)).fetchone()[0]

    def obrisi_podnosioca(self, id: int) -> None:
        """Briše podnosioca sa SVIM njegovim godinama i unosima (pre toga backup)."""
        self.backup("pre_brisanja_podnosioca")
        with self.transakcija() as c:
            c.execute("DELETE FROM podnosilac WHERE id = ?", (id,))
        if self.podnosilac_id == id:
            self.podnosilac_id = None
            self.godina = None

    def godine_podnosioca(self, id: int) -> List[str]:
        return [r[0] for r in self.conn.execute(
            "SELECT godina FROM podnosilac_godina WHERE podnosilac_id = ? ORDER BY godina DESC", (id,))]

    def dodaj_godinu(self, id: int, godina: str) -> None:
        with self.transakcija() as c:
            c.execute("INSERT OR IGNORE INTO podnosilac_godina VALUES (?, ?)", (id, str(godina)))

    def broj_unosa_u_godini(self, id: int, godina: str) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM unosi WHERE podnosilac_id = ? AND godina = ?",
                                 (id, str(godina))).fetchone()[0]

    def ukloni_godinu(self, id: int, godina: str) -> None:
        """Uklanja godinu podnosioca — samo ako u njoj nema unosa."""
        if self.broj_unosa_u_godini(id, godina):
            raise ValueError("Godina %s ima unose i ne može se ukloniti." % godina)
        with self.transakcija() as c:
            c.execute("DELETE FROM podnosilac_godina WHERE podnosilac_id = ? AND godina = ?", (id, str(godina)))

    # ------------------------------------------------------------------
    # Unosi (uvek u kontekstu izabranog podnosioca i godine)
    # ------------------------------------------------------------------
    def ucitaj_ljude(self) -> List[Dict[str, Any]]:
        """Svi unosi izabranog podnosioca u izabranoj godini (redosled unosa)."""
        if not self.ima_kontekst():
            return []
        pid, god = self._kontekst()
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM unosi WHERE podnosilac_id = ? AND godina = ? ORDER BY id", (pid, god))]

    def ucitaj_ljude_stranicu(self, offset: int = 0, limit: int = 100) -> List[Dict[str, Any]]:
        if not self.ima_kontekst():
            return []
        pid, god = self._kontekst()
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM unosi WHERE podnosilac_id = ? AND godina = ? ORDER BY id LIMIT ? OFFSET ?",
            (pid, god, limit, offset))]

    def broj_unosa(self) -> int:
        if not self.ima_kontekst():
            return 0
        pid, god = self._kontekst()
        return self.conn.execute("SELECT COUNT(*) FROM unosi WHERE podnosilac_id = ? AND godina = ?",
                                 (pid, god)).fetchone()[0]

    def ucitaj_unos(self, id: int) -> Optional[Dict[str, Any]]:
        r = self.conn.execute("SELECT * FROM unosi WHERE id = ?", (id,)).fetchone()
        return dict(r) if r else None

    def _upisi_unos(self, c: sqlite3.Cursor, podaci: Dict[str, Any],
                    id: Optional[int] = None, podnosilac_id: Optional[int] = None,
                    godina: Optional[str] = None) -> int:
        """INSERT jednog unosa u okviru postojeće transakcije."""
        if podnosilac_id is None or godina is None:
            podnosilac_id, godina = self._kontekst()
        r = normalizuj_unos(podaci)
        kolone = ("podnosilac_id", "godina") + POLJA_UNOSA
        vrednosti = [podnosilac_id, str(godina)] + [r[k] for k in POLJA_UNOSA]
        if id is not None:
            kolone = ("id",) + kolone
            vrednosti = [id] + vrednosti
        c.execute("INSERT INTO unosi (%s) VALUES (%s)" % (", ".join(kolone), ", ".join("?" * len(kolone))),
                  vrednosti)
        return int(c.lastrowid)

    def dodaj_osobu(self, podaci: Dict[str, Any]) -> int:
        """Dodaje unos u izabranog podnosioca i godinu. Vraća id."""
        with self.transakcija() as c:
            return self._upisi_unos(c, podaci)

    def vrati_unos(self, red: Dict[str, Any]) -> None:
        """Vraća obrisani unos sa ISTIM id-jem, podnosiocem i godinom (za undo).

        Pošto je id AUTOINCREMENT, obrisani id se nikad ne dodeljuje drugom
        unosu, pa je vraćanje sa istim id-jem bezbedno.
        """
        with self.transakcija() as c:
            c.execute("INSERT OR IGNORE INTO podnosilac_godina VALUES (?, ?)",
                      (red["podnosilac_id"], red["godina"]))
            self._upisi_unos(c, red, id=red["id"], podnosilac_id=red["podnosilac_id"], godina=red["godina"])

    def vrati_unose(self, redovi: List[Dict[str, Any]]) -> None:
        """Vraća više obrisanih unosa (sa istim id-jem) u JEDNOJ transakciji (undo)."""
        with self.transakcija() as c:
            for red in redovi:
                c.execute("INSERT OR IGNORE INTO podnosilac_godina VALUES (?, ?)",
                          (red["podnosilac_id"], red["godina"]))
                self._upisi_unos(c, red, id=red["id"], podnosilac_id=red["podnosilac_id"],
                                 godina=red["godina"])

    def obrisi_unose(self, ids: List[int]) -> None:
        with self.transakcija() as c:
            c.executemany("DELETE FROM unosi WHERE id = ?", [(i,) for i in ids])

    def izmeni_osobu(self, id: int, podaci: Dict[str, Any]) -> None:
        r = normalizuj_unos(podaci)
        with self.transakcija() as c:
            c.execute("UPDATE unosi SET %s, izmenjeno = datetime('now', 'localtime') WHERE id = ?"
                      % ", ".join("%s = ?" % k for k in POLJA_UNOSA),
                      [r[k] for k in POLJA_UNOSA] + [id])

    # Polja koja mogu da se preslove (ostala su brojevi, datumi, e-pošta)
    POLJA_PRESLOVLJAVANJA = ("ime_naziv", "opstina", "adresa", "naziv_gazdinstva")

    def predlog_preslovljavanja(self, na_cirilicu: bool,
                                sve_godine: bool = False) -> List[Dict[str, Any]]:
        """Šta bi se promenilo: [{"stari": red, "novi": red, "polja": [...]}].

        Ništa ne menja u bazi — služi za pregled pre primene.
        """
        if not self.ima_kontekst():
            return []
        pid, god = self._kontekst()
        if sve_godine:
            redovi = self.conn.execute(
                "SELECT * FROM unosi WHERE podnosilac_id = ? ORDER BY godina, id", (pid,))
        else:
            redovi = self.conn.execute(
                "SELECT * FROM unosi WHERE podnosilac_id = ? AND godina = ? ORDER BY id", (pid, god))
        promene = []
        for r in redovi:
            stari = dict(r)
            novi = dict(stari)
            polja = []
            for k in self.POLJA_PRESLOVLJAVANJA:
                vrednost = preslovi(stari.get(k) or "", na_cirilicu)
                if vrednost != (stari.get(k) or ""):
                    novi[k] = vrednost
                    polja.append(k)
            if polja:
                promene.append({"stari": stari, "novi": novi, "polja": polja})
        return promene

    def izmeni_vise(self, redovi: List[Dict[str, Any]]) -> None:
        """Upisuje izmenjena polja za više unosa u JEDNOJ transakciji (sve ili ništa)."""
        with self.transakcija() as c:
            for r in redovi:
                c.execute("UPDATE unosi SET %s, izmenjeno = datetime('now', 'localtime') WHERE id = ?"
                          % ", ".join("%s = ?" % k for k in self.POLJA_PRESLOVLJAVANJA),
                          [r.get(k) or "" for k in self.POLJA_PRESLOVLJAVANJA] + [r["id"]])

    def obrisi_osobu(self, id: int) -> None:
        with self.transakcija() as c:
            c.execute("DELETE FROM unosi WHERE id = ?", (id,))

    def zameni_osobu(self, stari_id: int, podaci: Dict[str, Any]) -> int:
        """Briše stari i upisuje novi unos u jednoj transakciji. Vraća novi id."""
        with self.transakcija() as c:
            c.execute("DELETE FROM unosi WHERE id = ?", (stari_id,))
            return self._upisi_unos(c, podaci)

    def obrisi_sve(self) -> int:
        """Briše sve unose izabranog podnosioca u izabranoj godini (pre toga backup)."""
        pid, god = self._kontekst()
        self.backup("pre_brisanja_svih")
        with self.transakcija() as c:
            c.execute("DELETE FROM unosi WHERE podnosilac_id = ? AND godina = ?", (pid, god))
            return c.rowcount

    def pronadji_po_identifikatoru(self, identifikator: str) -> Optional[Dict[str, Any]]:
        """Poslednji unos sa ovim identifikatorom kod izabranog podnosioca (bilo koje
        godine) — za prepis podataka iste osobe u novi unos."""
        if self.podnosilac_id is None:
            return None
        r = self.conn.execute(
            "SELECT * FROM unosi WHERE podnosilac_id = ? AND identifikator = ? "
            "ORDER BY godina DESC, id DESC LIMIT 1", (self.podnosilac_id, identifikator)).fetchone()
        return dict(r) if r else None

    def ucitaj_po_identifikatoru(self, identifikator: str) -> List[Dict[str, Any]]:
        if not self.ima_kontekst():
            return []
        pid, god = self._kontekst()
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM unosi WHERE podnosilac_id = ? AND godina = ? AND identifikator = ? "
            "ORDER BY datum, id", (pid, god, identifikator))]

    def razlike_po_identifikatoru(self, identifikator: str) -> Dict[str, List[tuple]]:
        """Polja koja se razlikuju među unosima istog identifikatora u godini."""
        polja = ("ime_naziv", "opstina", "adresa", "email_osobe", "telefon",
                 "broj_gazdinstva", "naziv_gazdinstva", "vrsta_prometa", "vrsta_identifikatora")
        unosi = self.ucitaj_po_identifikatoru(identifikator)
        razlike: Dict[str, List[tuple]] = {}
        if len(unosi) < 2:
            return razlike
        for polje in polja:
            grupe: Dict[str, List] = {}
            for o in unosi:
                original = (o.get(polje) or "").strip()
                grupe.setdefault(original.casefold(), [original, 0])[1] += 1
            if len(grupe) > 1:
                razlike[polje] = sorted(((v, n) for v, n in grupe.values()), key=lambda t: (-t[1], t[0]))
        return razlike

    def ima_duplikat(self, identifikator: str, datum: str) -> Optional[Dict[str, Any]]:
        if not self.ima_kontekst():
            return None
        pid, god = self._kontekst()
        r = self.conn.execute(
            "SELECT * FROM unosi WHERE podnosilac_id = ? AND godina = ? AND identifikator = ? AND datum = ?",
            (pid, god, identifikator, datum)).fetchone()
        return dict(r) if r else None

    # ------------------------------------------------------------------
    # Pretraga i statistika
    # ------------------------------------------------------------------
    def pretraga(self, uslov: str, parametri: Optional[List[Any]] = None) -> List[Dict[str, Any]]:
        if not self.ima_kontekst():
            return []
        pid, god = self._kontekst()
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM unosi WHERE podnosilac_id = ? AND godina = ? AND (%s) ORDER BY id" % uslov,
            (pid, god, *(parametri or [])))]

    def pretrazi_po(self, kriterijum: str, vrednost: str) -> List[Dict[str, Any]]:
        vrednost = (vrednost or "").strip()
        tekstualni = {"opstina": "opstina", "ime": "ime_naziv", "identifikator": "identifikator"}
        if kriterijum in tekstualni:
            if kriterijum == "identifikator":
                return self.pretraga("identifikator LIKE ?", ["%" + vrednost + "%"])
            return self.pretraga("instr(kljuc_pretrage(%s), ?) > 0" % tekstualni[kriterijum],
                                 [kljuc_pretrage(vrednost)])
        if kriterijum in ("iznos_od", "iznos_do"):
            try:
                broj = int(vrednost)
            except ValueError:
                return []
            return self.pretraga("iznos_prometa %s ?" % (">=" if kriterijum == "iznos_od" else "<="), [broj])
        if kriterijum in ("datum_od", "datum_do"):
            iso = datum_u_iso(vrednost)
            if not iso:
                return []
            return self.pretraga("datum %s ?" % (">=" if kriterijum == "datum_od" else "<="), [iso])
        return self.pretraga("identifikator LIKE ?", ["%" + vrednost + "%"])

    def pregled_po_osobi(self, sve_godine: bool = False) -> List[Dict[str, Any]]:
        """Zbir po osobi — osoba je JMBG/PIB/EBS (ime može da se ponavlja kod
        različitih ljudi, a identifikator je jedinstven).

        Za svaku osobu: identifikator, vrsta identifikatora, ime i opština iz
        poslednjeg unosa, broj unosa, ukupan iznos, prvi i poslednji datum i
        ``imena`` (sva različita imena pod istim brojem — više od jednog znači
        da je negde verovatno greška u kucanju).
        """
        if not self.ima_kontekst():
            return []
        pid, god = self._kontekst()
        uslov, par = ("podnosilac_id = ?", [pid]) if sve_godine else (
            "podnosilac_id = ? AND godina = ?", [pid, god])
        redovi = self.conn.execute(
            "SELECT * FROM unosi WHERE %s ORDER BY datum, id" % uslov, par).fetchall()
        osobe: Dict[str, Dict[str, Any]] = {}
        for r in redovi:
            o = osobe.setdefault(r["identifikator"], {
                "identifikator": r["identifikator"],
                "vrsta_identifikatora": r["vrsta_identifikatora"],
                "broj": 0, "iznos": 0, "prvi": r["datum"], "poslednji": r["datum"],
                "imena": [], "godine": set()})
            o["broj"] += 1
            o["iznos"] += int(r["iznos_prometa"] or 0)
            o["poslednji"] = max(o["poslednji"], r["datum_do"] or r["datum"])
            o["ime_naziv"] = r["ime_naziv"]      # poslednji unos (po datumu)
            o["opstina"] = r["opstina"]
            o["godine"].add(r["godina"])
            if r["ime_naziv"] not in o["imena"]:
                o["imena"].append(r["ime_naziv"])
        rezultat = list(osobe.values())
        for o in rezultat:
            o["godine"] = sorted(o["godine"])
        rezultat.sort(key=lambda o: (-o["iznos"], o["ime_naziv"]))
        return rezultat

    def unosi_osobe(self, identifikator: str, sve_godine: bool = False) -> List[Dict[str, Any]]:
        if not self.ima_kontekst():
            return []
        pid, god = self._kontekst()
        if sve_godine:
            return [dict(r) for r in self.conn.execute(
                "SELECT * FROM unosi WHERE podnosilac_id = ? AND identifikator = ? "
                "ORDER BY datum, id", (pid, identifikator))]
        return [dict(r) for r in self.conn.execute(
            "SELECT * FROM unosi WHERE podnosilac_id = ? AND godina = ? AND identifikator = ? "
            "ORDER BY datum, id", (pid, god, identifikator))]

    def statistika(self) -> Dict[str, Any]:
        if not self.ima_kontekst():
            return {"ukupno": 0, "ukupan_iznos": 0, "po_opstini": [], "po_vrsti_prometa": []}
        pid, god = self._kontekst()
        uslov, par = "WHERE podnosilac_id = ? AND godina = ?", (pid, god)
        ukupno, iznos = self.conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(iznos_prometa), 0) FROM unosi " + uslov, par).fetchone()
        po_opstini = [{"opstina": r[0] or "Bez opštine", "broj": r[1], "iznos": r[2]}
                      for r in self.conn.execute(
                          "SELECT opstina, COUNT(*), COALESCE(SUM(iznos_prometa), 0) FROM unosi "
                          + uslov + " GROUP BY opstina ORDER BY opstina", par)]
        po_vrsti = [{"vrsta_prometa": r[0], "broj": r[1], "iznos": r[2]}
                    for r in self.conn.execute(
                        "SELECT vrsta_prometa, COUNT(*), COALESCE(SUM(iznos_prometa), 0) FROM unosi "
                        + uslov + " GROUP BY vrsta_prometa ORDER BY vrsta_prometa", par)]
        return {"ukupno": ukupno, "ukupan_iznos": iznos, "po_opstini": po_opstini, "po_vrsti_prometa": po_vrsti}

    # ------------------------------------------------------------------
    # Grupni uvoz (CSV / XML): sve ili ništa, bez duplikata
    # ------------------------------------------------------------------
    def _postoji_isti(self, c: sqlite3.Cursor, r: Dict[str, Any]) -> bool:
        pid, god = self._kontekst()
        return c.execute(
            "SELECT 1 FROM unosi WHERE podnosilac_id = ? AND godina = ? AND identifikator = ? "
            "AND datum = ? AND datum_do = ? AND iznos_prometa = ? AND vrsta_prometa = ? LIMIT 1",
            (pid, god, r["identifikator"], r["datum"], r["datum_do"], r["iznos_prometa"],
             r["vrsta_prometa"])).fetchone() is not None

    def pripremi_uvoz(self, redovi: List[Tuple[str, Dict[str, Any]]]) -> List[Dict[str, Any]]:
        """Proverava svaki red pre uvoza (ništa ne upisuje), za prozor sa pregledom.

        Za svaki red: {"oznaka", "podaci", "greske", "upozorenja", "opstina",
        "postoji"}. ``postoji`` je razlog zašto red ne treba uvoziti (već je u
        bazi ili se ponavlja u fajlu), inače "".
        """
        from .opstine import proveri_opstinu
        _, god = self._kontekst()
        poznate = self.koriscene_opstine(najvise=1000)
        vidjeni = set()
        stavke = []
        for oznaka, podaci in redovi:
            r = normalizuj_unos(podaci)
            g, u = proveri_unos(r, god)
            kljuc = (r["identifikator"], r["datum"], r["datum_do"], str(r["iznos_prometa"]),
                     r["vrsta_prometa"])
            postoji = ""
            if not g:
                if self._postoji_isti(self.conn.cursor(), r):
                    postoji = "već postoji u bazi"
                elif kljuc in vidjeni:
                    postoji = "isti red se ponavlja u fajlu"
                vidjeni.add(kljuc)
            stavke.append({"oznaka": oznaka, "podaci": r, "greske": g, "upozorenja": u,
                           "opstina": proveri_opstinu(r["opstina"], poznate),
                           "postoji": postoji})
        return stavke

    def uvezi_pripremljene(self, unosi: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Upisuje izabrane (već proverene) unose u jednoj transakciji, posle backup-a.

        Unosi koji već postoje se i ovde preskaču (sigurnost od duplog uvoza).
        """
        pid, god = self._kontekst()
        greske = []
        for i, r in enumerate(unosi, start=1):
            g, _ = proveri_unos(normalizuj_unos(r), god)
            greske += ["Unos %d: %s" % (i, x) for x in g]
        if greske:
            raise GreskaUvoza(greske)
        self.backup("pre_uvoza")
        uvezeno = preskoceno = 0
        with self.transakcija() as c:
            for r in unosi:
                r = normalizuj_unos(r)
                if self._postoji_isti(c, r):
                    preskoceno += 1
                    continue
                self._upisi_unos(c, r, podnosilac_id=pid, godina=god)
                uvezeno += 1
        return {"uvezeno": uvezeno, "preskoceno": preskoceno, "upozorenja": []}

    def uvezi_unose(self, redovi: List[Tuple[str, Dict[str, Any]]]) -> Dict[str, Any]:
        """Uvozi listu unosa u izabranog podnosioca i godinu.

        Svaki red se proverava istim pravilima kao ručni unos. Ako IJEDAN red
        ima grešku, ne uvozi se ništa (``GreskaUvoza`` sa spiskom grešaka po
        redovima). Unosi koji već postoje (isti identifikator, datumi, iznos i
        vrsta) se preskaču, pa ponovni uvoz istog fajla ne duplira podatke.

        Args:
            redovi: Lista (oznaka_reda, podaci), npr. ("red 5", {...}).

        Returns:
            {"uvezeno": n, "preskoceno": m, "upozorenja": [...]}
        """
        pid, god = self._kontekst()
        greske: List[str] = []
        upozorenja: List[str] = []
        pripremljeni = []
        for oznaka, podaci in redovi:
            r = normalizuj_unos(podaci)
            g, u = proveri_unos(r, god)
            greske += ["%s: %s" % (oznaka, x) for x in g]
            upozorenja += ["%s: %s" % (oznaka, x) for x in u]
            pripremljeni.append(r)
        if greske:
            raise GreskaUvoza(greske)
        if not pripremljeni:
            raise GreskaUvoza(["Fajl ne sadrži nijedan unos."])

        self.backup("pre_uvoza")
        uvezeno = preskoceno = 0
        with self.transakcija() as c:
            for r in pripremljeni:
                if self._postoji_isti(c, r):
                    preskoceno += 1
                    continue
                self._upisi_unos(c, r, podnosilac_id=pid, godina=god)
                uvezeno += 1
        return {"uvezeno": uvezeno, "preskoceno": preskoceno, "upozorenja": upozorenja}

    def export_csv(self, fajl_putanja: str) -> int:
        """Izvozi unose (kolone kompatibilne sa uvozom; datumi DD.MM.YYYY)."""
        ljudi = self.ucitaj_ljude()
        with open(fajl_putanja, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, delimiter=";")
            w.writerow(POLJA_UNOSA)
            for o in ljudi:
                red = []
                for k in POLJA_UNOSA:
                    v = o.get(k, "")
                    if k in ("datum", "datum_do") and v:
                        v = datetime.date.fromisoformat(v).strftime("%d.%m.%Y")
                    red.append(v)
                w.writerow(red)
        return len(ljudi)

    @staticmethod
    def procitaj_csv(fajl_putanja: str) -> List[Tuple[str, Dict[str, Any]]]:
        """Čita CSV (separator ; ili ,) u listu (oznaka_reda, podaci)."""
        # Excel na Windows-u (srpska podešavanja) snima CSV u windows-1250,
        # a ne u UTF-8 — probaj UTF-8, pa windows-1250.
        with open(fajl_putanja, "rb") as f:
            sirovo = f.read()
        try:
            sirovo.decode("utf-8-sig")
            kodiranje = "utf-8-sig"
        except UnicodeDecodeError:
            kodiranje = "cp1250"
        with open(fajl_putanja, "r", encoding=kodiranje, newline="") as f:
            uzorak = f.read(4096)
            f.seek(0)
            delim = ";" if uzorak.count(";") >= uzorak.count(",") else ","
            reader = csv.reader(f, delimiter=delim)
            redovi = list(reader)
        from .excel import KOLONE, NEOBAVEZNE, mapiraj_zaglavlje, normalizuj_red
        if not redovi:
            raise GreskaUvoza(["CSV fajl je prazan."])
        mapa, nedostaju = mapiraj_zaglavlje(redovi[0])
        if nedostaju:
            nazivi = dict(KOLONE)
            raise GreskaUvoza(["CSV nema obavezne kolone: "
                               + ", ".join("%s (%s)" % (k, nazivi[k]) for k in nedostaju)])
        rezultat = []
        for i, red in enumerate(redovi[1:], start=2):
            if not any(c.strip() for c in red):
                continue
            podaci = {k: (red[j] if j < len(red) else "") for j, k in mapa.items()}
            for k in NEOBAVEZNE:
                podaci.setdefault(k, "")
            rezultat.append(("Red %d" % i, normalizuj_red(podaci)))
        return rezultat

    @staticmethod
    def procitaj_tabelu(fajl_putanja: str) -> List[Tuple[str, Dict[str, Any]]]:
        """Uvoz iz .xlsx, .xls ili .csv — prema nastavku imena fajla."""
        ext = os.path.splitext(fajl_putanja)[1].lower()
        if ext in (".xlsx", ".xlsm", ".xls"):
            from .excel import GreskaTabele, procitaj_excel
            try:
                return procitaj_excel(fajl_putanja)
            except GreskaTabele as e:
                raise GreskaUvoza([str(e)])
            except ImportError as e:
                raise GreskaUvoza(["Za uvoz iz Excel-a nedostaje biblioteka: %s" % e])
        return Database.procitaj_csv(fajl_putanja)


# ---------------------------------------------------------------------------
# Prenos starih baza (baza_YYYY.db iz v13–v16) u novu bazu
# ---------------------------------------------------------------------------
def _kljuc_podnosioca(p: Dict[str, Any]) -> Tuple[str, str, str]:
    pib = (p.get("pib_jmbg") or "").strip()
    jmbg = (p.get("jmbg") or "").strip()
    if pib or jmbg:
        return (pib, jmbg, "")
    return ("", "", (p.get("naziv") or "").strip().casefold())


def uvezi_staru_bazu(db: Database, putanja: str) -> Dict[str, Any]:
    """Prenosi jednu staru bazu ``baza_YYYY.db`` u novu bazu.

    - Podnosioci se spajaju po PIB/JMBG (isti podnosilac iz više godina
      postaje jedan podnosilac sa više godina).
    - Unosi idu podnosiocu koji je bio *aktivan* u tom fajlu (ako aktivnog
      nema — prvom; ako podnosilaca uopšte nema, pravi se "Podnosilac YYYY").
    - Stari fajl se samo čita, ne menja se.
    - Isti fajl se ne prenosi dva puta (pamti se u tabeli meta).

    Returns:
        {"fajl", "godina", "podnosilac", "unosa", "preskoceno"}
    """
    ime = os.path.basename(putanja)
    oznaka = "uvezen:" + ime
    if db.meta(oznaka):
        return {"fajl": ime, "vec_uvezen": True}

    stara = sqlite3.connect("file:%s?mode=ro" % os.path.abspath(putanja), uri=True)
    stara.row_factory = sqlite3.Row
    try:
        tabele = {r[0] for r in stara.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        podnosioci = [dict(r) for r in stara.execute("SELECT * FROM podnosioc")] if "podnosioc" in tabele else []
        ljudi = [dict(r) for r in stara.execute("SELECT * FROM ljudi ORDER BY id")] if "ljudi" in tabele else []
    finally:
        stara.close()

    godina_fajla = "".join(ch for ch in ime if ch.isdigit())[:4] or None
    postojeci = {_kljuc_podnosioca(p): p["id"] for p in db.ucitaj_sve_podnosioce()}

    def obezbedi_podnosioca(p: Dict[str, Any]) -> int:
        kljuc = _kljuc_podnosioca(p)
        if kljuc in postojeci:
            return postojeci[kljuc]
        podaci = {k: p.get(k, "") for k in POLJA_PODNOSIOCA}
        if not (podaci.get("naziv") or "").strip():
            podaci["naziv"] = "Podnosilac %s" % (godina_fajla or "")
        novi = db.dodaj_podnosioca(podaci)
        postojeci[kljuc] = novi
        return novi

    for p in podnosioci:
        obezbedi_podnosioca(p)
    if podnosioci:
        aktivni = [p for p in podnosioci if p.get("aktivan") == 1] or podnosioci
        vlasnik = obezbedi_podnosioca(aktivni[0])
    else:
        vlasnik = obezbedi_podnosioca({"naziv": "Podnosilac %s" % (godina_fajla or "")})

    unosa = preskoceno = 0
    with db.transakcija() as c:
        for o in ljudi:
            godina = str(o.get("godina") or godina_fajla or "")
            if not godina:
                preskoceno += 1
                continue
            c.execute("INSERT OR IGNORE INTO podnosilac_godina VALUES (?, ?)", (vlasnik, godina))
            db._upisi_unos(c, o, podnosilac_id=vlasnik, godina=godina)
            unosa += 1
        if godina_fajla:
            c.execute("INSERT OR IGNORE INTO podnosilac_godina VALUES (?, ?)", (vlasnik, godina_fajla))
        c.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)",
                  (oznaka, datetime.datetime.now().isoformat(timespec="seconds")))
    naziv = (db.ucitaj_podnosioca(vlasnik) or {}).get("naziv", "")
    logger.info("Preneta stara baza %s: %d unosa -> podnosilac %s", ime, unosa, naziv)
    return {"fajl": ime, "godina": godina_fajla, "podnosilac": naziv,
            "unosa": unosa, "preskoceno": preskoceno}


def pronadji_stare_baze(*folderi: str) -> List[str]:
    """Pronalazi ``baza_YYYY.db`` fajlove u zadatim folderima."""
    nadjeni: List[str] = []
    for folder in folderi:
        for f in sorted(glob.glob(os.path.join(folder, "baza_[0-9][0-9][0-9][0-9].db"))):
            if os.path.abspath(f) not in nadjeni:
                nadjeni.append(os.path.abspath(f))
    return nadjeni
