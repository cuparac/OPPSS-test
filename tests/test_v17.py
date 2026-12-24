"""Testovi za OPPS Generator v17.

Pokretanje iz foldera v17:
    python -m unittest discover -s tests -v

Svaki test radi u privremenom folderu (promenljiva OPPS_PODACI), pa prave
podatke ne dira.
"""

from __future__ import annotations

import glob
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest
from unittest import mock

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOREN)

from lxml import etree  # noqa: E402

from model import (Database, GreskaPrijave, GreskaUvoza, generisi_xml,  # noqa: E402
                   procitaj_xml_prijavu, proveri_unos, uvezi_staru_bazu, validan_jmbg,
                   validan_pib, parsiraj_datum)
from model import database as dbmod  # noqa: E402

SEMA = etree.XMLSchema(etree.parse(os.path.join(KOREN, "opps.xsd")))

JMBG = "0101990710008"  # ispravan (kontrolna cifra)
PODNOSILAC = dict(naziv="Otkup DOO", pib_jmbg="104052135", email="otkup@primer.rs",
                  telefon="011/123-456", jmbg=JMBG)


def unos(**kw):
    d = dict(vrsta_prometa="1", vrsta_identifikatora="1", identifikator=JMBG,
             ime_naziv="Petar Petrović", opstina="Novi Sad", adresa="Glavna 1",
             email_osobe="", telefon="060 123 4567", broj_gazdinstva="", naziv_gazdinstva="",
             datum="2026-03-01", datum_do="2026-03-05", iznos_prometa=15000)
    d.update(kw)
    return d


class Osnova(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.env = mock.patch.dict(os.environ, {"OPPS_PODACI": os.path.join(self.tmp, "podaci")})
        self.env.start()
        self.db = Database()
        self.pid = self.db.dodaj_podnosioca(PODNOSILAC, "2026")
        self.db.postavi_kontekst(self.pid, "2026")

    def tearDown(self):
        self.db.zatvori()
        self.env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)


class TestValidacije(unittest.TestCase):
    def test_jmbg(self):
        self.assertTrue(validan_jmbg(JMBG))
        self.assertFalse(validan_jmbg("0101990710006"))
        self.assertFalse(validan_jmbg("123"))  # ranije je bacao izuzetak

    def test_pib(self):
        self.assertTrue(validan_pib("104052135"))
        self.assertFalse(validan_pib("104052136"))

    def test_nemoguc_datum(self):
        self.assertIsNone(parsiraj_datum("31/02/2026"))
        self.assertIsNone(parsiraj_datum("45/13/2026"))
        self.assertEqual(str(parsiraj_datum("05.03.2026.")), "2026-03-05")
        self.assertEqual(str(parsiraj_datum("05032026")), "2026-03-05")
        self.assertIsNone(parsiraj_datum("31022026"))

    def test_iznos_sa_razdvajanjem_hiljada(self):
        from model.validacije import iznos_u_broj
        self.assertEqual(iznos_u_broj("1.000"), 1000)
        self.assertEqual(iznos_u_broj("12 345 678"), 12345678)
        self.assertEqual(iznos_u_broj("15000"), 15000)
        self.assertIsNone(iznos_u_broj("1000,50"))
        self.assertIsNone(iznos_u_broj("1.00"))
        self.assertIsNone(iznos_u_broj("-5"))

    def test_email_nije_obavezan_ali_mora_biti_ispravan(self):
        self.assertEqual(proveri_unos(unos(email_osobe=""), "2026")[0], [])
        self.assertTrue(proveri_unos(unos(email_osobe="loš mejl"), "2026")[0])

    def test_datum_van_godine(self):
        g, _ = proveri_unos(unos(datum="2025-12-30", datum_do="2026-01-02"), "2026")
        self.assertTrue(any("2026. godini" in x for x in g))


class TestXml(Osnova):
    def test_minimalan_unos_prolazi_zvanicnu_semu(self):
        self.db.dodaj_osobu(unos())
        xml = generisi_xml(self.db)
        doc = etree.fromstring(xml)
        self.assertTrue(SEMA.validate(doc), SEMA.error_log)
        self.assertNotIn(b"ElektronskaAdresa", xml)
        self.assertNotIn(b"Gazdinstva", xml)
        self.assertIn(b"<RedniBroj>1</RedniBroj>", xml)

    def test_sva_polja_prolaze_zvanicnu_semu(self):
        self.db.dodaj_osobu(unos(email_osobe="pera@mail.rs", broj_gazdinstva="123456789012",
                                 naziv_gazdinstva="Gazdinstvo Petrović", vrsta_prometa="2"))
        self.db.dodaj_osobu(unos(vrsta_identifikatora="0", identifikator="103920327"))
        self.assertTrue(SEMA.validate(etree.fromstring(generisi_xml(self.db))), SEMA.error_log)

    def test_greske_navode_unos_i_polje(self):
        self.db.dodaj_osobu(unos())
        self.db.dodaj_osobu(unos(ime_naziv="Marko", email_osobe="x@", datum="2026-02-31"))
        with self.assertRaises(GreskaPrijave) as cm:
            generisi_xml(self.db)
        tekst = "\n".join(cm.exception.greske)
        self.assertIn("Unos br. 2 (Marko", tekst)
        self.assertIn("E-pošta", tekst)
        self.assertIn("Datum OD", tekst)

    def test_email_podnosioca_obavezan(self):
        self.db.sacuvaj_podnosioca(dict(PODNOSILAC, email=""), self.pid)
        self.db.dodaj_osobu(unos())
        with self.assertRaises(GreskaPrijave) as cm:
            generisi_xml(self.db)
        self.assertIn("E-pošta podnosioca je obavezna", "\n".join(cm.exception.greske))

    def test_prazna_prijava(self):
        with self.assertRaises(GreskaPrijave):
            generisi_xml(self.db)

    def test_xml_uvoz_pa_izvoz_daje_isti_xml(self):
        self.db.dodaj_osobu(unos(broj_gazdinstva="1234"))
        self.db.dodaj_osobu(unos(ime_naziv="Jovan", iznos_prometa=99))
        xml1 = generisi_xml(self.db)
        putanja = os.path.join(self.tmp, "p.xml")
        with open(putanja, "wb") as f:
            f.write(xml1)
        drugi = self.db.dodaj_podnosioca(dict(PODNOSILAC, naziv="Drugi"), "2026")
        self.db.postavi_kontekst(drugi, "2026")
        self.db.uvezi_unose(procitaj_xml_prijavu(putanja)["unosi"])
        self.assertNotIn(b"None", generisi_xml(self.db))
        self.assertEqual(generisi_xml(self.db).count(b"<PodaciOPrometu>"), 2)


class TestPodnosilacGodine(Osnova):
    def test_unosi_odvojeni_po_podnosiocu_i_godini(self):
        self.db.dodaj_osobu(unos())
        drugi = self.db.dodaj_podnosioca(dict(PODNOSILAC, naziv="Drugi"), "2025")
        self.assertEqual(self.db.godine_podnosioca(drugi), ["2025"])
        self.assertEqual(self.db.godine_podnosioca(self.pid), ["2026"])
        self.db.postavi_kontekst(drugi, "2025")
        self.assertEqual(self.db.broj_unosa(), 0)
        self.db.dodaj_godinu(self.pid, "2025")
        self.db.postavi_kontekst(self.pid, "2025")
        self.assertEqual(self.db.broj_unosa(), 0)
        self.db.postavi_kontekst(self.pid, "2026")
        self.assertEqual(self.db.broj_unosa(), 1)

    def test_poslednji_izbor_se_pamti(self):
        self.assertEqual(self.db.poslednji_izbor(), (self.pid, "2026"))

    def test_ne_moze_ukloniti_godinu_sa_unosima(self):
        self.db.dodaj_osobu(unos())
        with self.assertRaises(ValueError):
            self.db.ukloni_godinu(self.pid, "2026")

    def test_brisanje_podnosioca_brise_njegove_unose(self):
        self.db.dodaj_osobu(unos())
        self.db.obrisi_podnosioca(self.pid)
        self.assertEqual(self.db.conn.execute("SELECT COUNT(*) FROM unosi").fetchone()[0], 0)


class TestUndo(Osnova):
    def setUp(self):
        super().setUp()
        from controller import UndoStack
        self.u = UndoStack()

    def test_brisanje_undo_redo(self):
        id = self.db.dodaj_osobu(unos())
        red = self.db.ucitaj_unos(id)
        self.db.obrisi_osobu(id)
        self.u.push("obrisi", red)
        self.u.undo(self.db)
        self.assertEqual(self.db.ucitaj_unos(id)["ime_naziv"], "Petar Petrović")  # isti id
        self.u.redo(self.db)
        self.assertEqual(self.db.broj_unosa(), 0)  # ranije je ostajao u bazi

    def test_dodavanje_undo_redo_undo(self):
        id = self.db.dodaj_osobu(unos())
        self.u.push("dodaj", self.db.ucitaj_unos(id))
        self.u.undo(self.db)
        self.u.redo(self.db)
        self.u.undo(self.db)
        self.assertEqual(self.db.broj_unosa(), 0)

    def test_zameni_moze_da_se_ponisti(self):
        stari = self.db.ucitaj_unos(self.db.dodaj_osobu(unos(iznos_prometa=100)))
        novi_id = self.db.zameni_osobu(stari["id"], unos(iznos_prometa=200))
        self.u.push("zameni", {"stari": stari, "novi": self.db.ucitaj_unos(novi_id)})
        self.u.undo(self.db)
        self.assertEqual([o["iznos_prometa"] for o in self.db.ucitaj_ljude()], [100])

    def test_undo_ne_dira_drugog_podnosioca(self):
        id = self.db.dodaj_osobu(unos())
        self.u.push("dodaj", self.db.ucitaj_unos(id))
        drugi = self.db.dodaj_podnosioca(dict(PODNOSILAC, naziv="Drugi"), "2026")
        self.db.postavi_kontekst(drugi, "2026")
        drugi_id = self.db.dodaj_osobu(unos())
        self.u.undo(self.db)  # briše SAMO unos koji je dodat (po id-ju)
        self.assertIsNotNone(self.db.ucitaj_unos(drugi_id))


class TestUvozCsv(Osnova):
    def _csv(self, tekst):
        p = os.path.join(self.tmp, "u.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write(tekst)
        return p

    def test_csv_iz_excela_windows1250(self):
        fajl = os.path.join(self.tmp, "excel.csv")
        zaglavlje = ";".join(["vrsta_prometa", "vrsta_identifikatora", "identifikator",
                              "ime_naziv", "opstina", "adresa", "email_osobe", "telefon",
                              "broj_gazdinstva", "naziv_gazdinstva", "datum", "datum_do",
                              "iznos_prometa"])
        red = "1;1;0101990710008;Đorđe Čučković;Šabac;Žička 5;;0601234567;;;1.5.2026;2.5.2026;1.500"
        with open(fajl, "w", encoding="cp1250") as f:
            f.write(zaglavlje + "\n" + red + "\n")
        redovi = Database.procitaj_csv(fajl)
        self.assertEqual(redovi[0][1]["ime_naziv"], "Đorđe Čučković")
        self.db.uvezi_unose(redovi)
        unos = self.db.ucitaj_ljude()[-1]
        self.assertEqual(unos["iznos_prometa"], 1500)
        self.assertEqual(unos["datum"], "2026-05-01")

    def test_los_red_nista_ne_uvozi(self):
        p = self._csv("vrsta_prometa;vrsta_identifikatora;identifikator;ime_naziv;opstina;adresa;"
                      "telefon;datum;datum_do;iznos_prometa\n"
                      "1;1;%s;Ok;NS;A 1;060111222;01.03.2026;02.03.2026;100\n"
                      "9;1;123;;;;abc;99.99.2026;x;nije_broj\n" % JMBG)
        with self.assertRaises(GreskaUvoza) as cm:
            self.db.uvezi_unose(self.db.procitaj_csv(p))
        self.assertTrue(any(g.startswith("Red 3") for g in cm.exception.greske))
        self.assertEqual(self.db.broj_unosa(), 0)

    def test_izvoz_uvoz_bez_dupliranja(self):
        self.db.dodaj_osobu(unos())
        p = os.path.join(self.tmp, "e.csv")
        self.db.export_csv(p)
        r = self.db.uvezi_unose(self.db.procitaj_csv(p))
        self.assertEqual((r["uvezeno"], r["preskoceno"]), (0, 1))
        drugi = self.db.dodaj_podnosioca(dict(PODNOSILAC, naziv="Drugi"), "2026")
        self.db.postavi_kontekst(drugi, "2026")
        self.assertEqual(self.db.uvezi_unose(self.db.procitaj_csv(p))["uvezeno"], 1)


class TestExcel(Osnova):
    def test_xlsx_nula_na_pocetku_datumi_i_reci(self):
        import datetime as dt
        from openpyxl import Workbook
        from model.excel import KOLONE
        wb = Workbook()
        ws = wb.active
        ws.append(["Spisak otkupa"])  # naslov iznad zaglavlja
        ws.append([n for _, n in KOLONE])
        # JMBG kao broj (Excel izgubio nulu), datum kao pravi datum, reči za vrste
        ws.append(["poljoprivredni", "JMBG", 101990710008, "Petar", "Novi Sad", "Glavna 1", None,
                   601234567, None, None, dt.datetime(2026, 5, 1), "02.05.2026", 15000.0])
        ws.append([None] * 13)
        p = os.path.join(self.tmp, "u.xlsx")
        wb.save(p)
        redovi = Database.procitaj_tabelu(p)
        self.assertEqual(len(redovi), 1)
        oznaka, r = redovi[0]
        self.assertEqual(oznaka, "Red 3")
        self.assertEqual(r["identifikator"], JMBG)
        self.assertEqual(r["vrsta_prometa"], "1")
        self.assertEqual(r["vrsta_identifikatora"], "1")
        self.assertEqual(r["telefon"], "0601234567")
        self.db.uvezi_unose(redovi)
        u = self.db.ucitaj_ljude()[-1]
        self.assertEqual((u["datum"], u["datum_do"], u["iznos_prometa"]),
                         ("2026-05-01", "2026-05-02", 15000))

    def test_izvoz_i_sablon_xlsx(self):
        from model.excel import izvezi_xlsx, napravi_sablon_xlsx
        self.db.dodaj_osobu(unos())
        p = os.path.join(self.tmp, "e.xlsx")
        self.assertEqual(izvezi_xlsx(self.db.ucitaj_ljude(), p), 1)
        r = self.db.uvezi_unose(Database.procitaj_tabelu(p))
        self.assertEqual((r["uvezeno"], r["preskoceno"]), (0, 1))
        s = os.path.join(self.tmp, "s.xlsx")
        napravi_sablon_xlsx(s)
        self.assertEqual(Database.procitaj_tabelu(s), [])

    def test_csv_sa_citljivim_zaglavljem(self):
        from model.excel import KOLONE
        p = os.path.join(self.tmp, "c.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write(";".join(n for _, n in KOLONE) + "\n")
            f.write("1;PIB;104052135;Firma;Niš;Ulica 1;;0601234567;;;01.03.2026;02.03.2026;100\n")
        oznaka, r = Database.procitaj_tabelu(p)[0]
        self.assertEqual((r["vrsta_identifikatora"], r["identifikator"]), ("0", "104052135"))

    def test_nedostaje_kolona(self):
        p = os.path.join(self.tmp, "c.csv")
        with open(p, "w", encoding="utf-8") as f:
            f.write("ime_naziv;opstina\nA;B\n")
        with self.assertRaises(GreskaUvoza):
            Database.procitaj_tabelu(p)


class TestOpstine(Osnova):
    def test_pretraga_bez_kvacica(self):
        from model.opstine import OPSTINE, pretrazi
        self.assertGreater(len(OPSTINE), 190)
        self.assertEqual(len(OPSTINE), len(set(OPSTINE)))
        for o in ("Beograd", "Novi Sad", "Niš", "Zemun", "Šabac", "Kosovska Mitrovica"):
            self.assertIn(o, OPSTINE)
        self.assertEqual(pretrazi("sab")[0], "Šabac")
        self.assertEqual(pretrazi("cacak")[0], "Čačak")

    def test_koriscene_opstine_najcesce_prve(self):
        self.db.dodaj_osobu(unos(opstina="Niš", identifikator="0101990710008"))
        for d in ("2026-03-02", "2026-03-03"):
            self.db.dodaj_osobu(unos(opstina="Ub", datum=d, datum_do=d))
        self.assertEqual(self.db.koriscene_opstine(), ["Ub", "Niš"])


class TestCirilica(Osnova):
    def test_preslovljavanje(self):
        from model.pismo import kljuc_pretrage, u_cirilicu, u_latinicu
        self.assertEqual(u_cirilicu("Vranjska Banja"), "Врањска Бања")
        self.assertEqual(u_cirilicu("Džep Ljig Njegoš"), "Џеп Љиг Његош")
        self.assertEqual(u_latinicu("Ђорђе Чучковић"), "Đorđe Čučković")
        self.assertEqual(kljuc_pretrage("ШАБАЦ"), kljuc_pretrage("šabac"))

    def test_opstine_na_cirilici(self):
        from model.opstine import OPSTINE_CIR, pretrazi
        self.assertIn("Нови Сад", OPSTINE_CIR)
        self.assertEqual(OPSTINE_CIR[0], "Ада")
        self.assertEqual(pretrazi("шаб"), ["Шабац"])
        self.assertEqual(pretrazi("sab"), ["Šabac"])
        self.assertEqual(pretrazi("чач")[0], "Чачак")

    def test_pretraga_u_oba_pisma(self):
        self.db.dodaj_osobu(unos(opstina="Шабац", ime_naziv="Петар Петровић"))
        for upit in ("шаб", "ШАБ", "Šab", "sab"):
            self.assertEqual(len(self.db.pretrazi_po("opstina", upit)), 1, upit)
        self.assertEqual(len(self.db.pretrazi_po("ime", "petrov")), 1)

    def test_excel_cirilicna_zaglavlja(self):
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.append(["Врста промета", "Врста идентификатора", "ЈМБГ / ПИБ / ЕБС",
                   "Име и презиме / назив", "Општина", "Адреса", "Телефон", "Датум од",
                   "Датум до", "Износ промета"])
        ws.append(["пољопривредни", "ЈМБГ", JMBG, "Петар", "Ниш", "Улица 1", "0601234567",
                   "01.03.2026", "02.03.2026", 100])
        p = os.path.join(self.tmp, "c.xlsx")
        wb.save(p)
        _, r = Database.procitaj_tabelu(p)[0]
        self.assertEqual((r["vrsta_prometa"], r["vrsta_identifikatora"], r["opstina"]),
                         ("1", "1", "Ниш"))


class TestPreslovljavanje(Osnova):
    def test_preslovi_tekst(self):
        from model.pismo import ima_latinicu_bez_kvacica, preslovi
        self.assertEqual(preslovi("Ulica Kralja Petra I bb", True), "Улица Краља Петра I бб")
        self.assertEqual(preslovi("Agro-Max DOO", True), "Агро-Max ДОО")
        self.assertEqual(preslovi("ЉУБОВИЈА", False), "LJUBOVIJA")
        self.assertEqual(preslovi("Џеп", False), "Džep")
        self.assertTrue(ima_latinicu_bez_kvacica("Sabac"))
        self.assertFalse(ima_latinicu_bez_kvacica("Šabac"))
        self.assertFalse(ima_latinicu_bez_kvacica("Шабац"))

    def test_pregled_primena_i_ponisti(self):
        from controller import UndoStack
        self.db.dodaj_osobu(unos(ime_naziv="Đorđe Čučković", opstina="Šabac", adresa="Žička 5"))
        self.db.dodaj_osobu(unos(ime_naziv="Пера", opstina="Ниш", adresa="Улица 1",
                                 datum="2026-04-01", datum_do="2026-04-02"))
        self.db.dodaj_godinu(self.pid, "2025")
        self.db.postavi_kontekst(self.pid, "2025")
        self.db.dodaj_osobu(unos(ime_naziv="Marko", datum="2025-03-01", datum_do="2025-03-02"))
        self.db.postavi_kontekst(self.pid, "2026")

        promene = self.db.predlog_preslovljavanja(na_cirilicu=True)
        self.assertEqual(len(promene), 1)            # ćirilični unos se ne dira
        self.assertEqual(self.db.ucitaj_ljude()[0]["ime_naziv"], "Đorđe Čučković")  # samo pregled
        self.assertEqual(len(self.db.predlog_preslovljavanja(True, sve_godine=True)), 2)

        stek = UndoStack()
        self.db.izmeni_vise([x["novi"] for x in promene])
        stek.push("preslovi", promene)
        o = self.db.ucitaj_ljude()[0]
        self.assertEqual((o["ime_naziv"], o["opstina"], o["adresa"]),
                         ("Ђорђе Чучковић", "Шабац", "Жичка 5"))
        self.assertEqual(o["identifikator"], JMBG)  # ostala polja netaknuta
        self.assertEqual(stek.undo(self.db), "Poništeno: preslovljavanje")
        self.assertEqual(self.db.ucitaj_ljude()[0]["ime_naziv"], "Đorđe Čučković")
        stek.redo(self.db)
        self.assertEqual(self.db.ucitaj_ljude()[0]["ime_naziv"], "Ђорђе Чучковић")

        # Na latinicu: oba unosa u 2026 su sada na ćirilici
        self.assertEqual(len(self.db.predlog_preslovljavanja(na_cirilicu=False)), 2)


class TestUvozSaPregledom(Osnova):
    def test_pripremi_i_uvezi_izabrane(self):
        self.db.dodaj_osobu(unos(datum="2026-01-05", datum_do="2026-01-05", iznos_prometa=100))
        redovi = [("Red 2", unos(opstina="Sabac", datum="01.03.2026", datum_do="01.03.2026")),
                  ("Red 3", unos(datum="05.01.2026", datum_do="05.01.2026", iznos_prometa=100)),
                  ("Red 4", unos(opstina="Sabac", datum="01.03.2026", datum_do="01.03.2026")),
                  ("Red 5", unos(datum="31.02.2026"))]
        st = self.db.pripremi_uvoz(redovi)
        self.assertEqual([bool(s["greske"]) for s in st], [False, False, False, True])
        self.assertEqual([s["postoji"] for s in st][:3],
                         ["", "već postoji u bazi", "isti red se ponavlja u fajlu"])
        self.assertIn("Šabac", st[0]["opstina"])
        self.assertEqual(self.db.broj_unosa(), 1)            # pregled ništa ne upisuje
        r = self.db.uvezi_pripremljene([st[0]["podaci"]])
        self.assertEqual((r["uvezeno"], self.db.broj_unosa()), (1, 2))
        with self.assertRaises(GreskaUvoza):
            self.db.uvezi_pripremljene([st[3]["podaci"]])

    def test_provera_opstina(self):
        from model.opstine import predlog_opstine, proveri_opstinu
        self.assertIsNone(proveri_opstinu("Šabac"))
        self.assertIsNone(proveri_opstinu("Палилула"))
        self.assertIsNone(proveri_opstinu("Moje Selo", poznate=["Moje Selo"]))
        self.assertEqual(predlog_opstine("Sabac"), "Šabac")
        self.assertEqual(predlog_opstine("Нови Сат"), "Нови Сад")
        self.assertIn("nije na spisku", proveri_opstinu("Gornje Selo"))


class TestAzuriranje(unittest.TestCase):
    def test_poredjenje_verzija(self):
        from model.azuriranje import novija_od
        self.assertTrue(novija_od("v17.4", "17.3"))
        self.assertTrue(novija_od("v18.0", "17.10"))
        self.assertFalse(novija_od("v17.3", "17.3"))
        self.assertFalse(novija_od("v17.2", "17.3"))
        self.assertFalse(novija_od("", "17.3"))

    def test_razlog_greske(self):
        import ssl
        import urllib.error
        import model.azuriranje as az
        e = urllib.error.URLError(ssl.SSLCertVerificationError("CERTIFICATE_VERIFY_FAILED"))
        with mock.patch.object(az.urllib.request, "urlopen", side_effect=e):
            self.assertIsNone(az.najnovija_verzija())
        self.assertIn("sertifikat", az.poslednja_greska)

    def test_bez_interneta_vraca_none(self):
        import model.azuriranje as az
        with mock.patch.object(az.urllib.request, "urlopen", side_effect=OSError("offline")):
            self.assertIsNone(az.najnovija_verzija())


class TestVracanjeIPregled(Osnova):
    def test_vracanje_backupa(self):
        self.db.dodaj_osobu(unos())
        putanja = self.db.backup("rucno")
        opis = Database.opis_backupa(putanja)
        self.assertEqual((opis["unosa"], opis["podnosilaca"]), (1, 1))
        self.db.dodaj_osobu(unos(datum="2026-03-05", datum_do="2026-03-05"))
        self.assertEqual(self.db.broj_unosa(), 2)
        self.db.vrati_backup(putanja)
        self.db.postavi_kontekst(*self.db.poslednji_izbor())
        self.assertEqual(self.db.broj_unosa(), 1)
        # pre vraćanja je napravljen backup trenutnog stanja (2 unosa)
        razlozi = [b["razlog"] for b in self.db.spisak_backupa()]
        self.assertIn("pre_vracanja", razlozi)

    def test_vracanje_odbija_tudji_fajl(self):
        tudji = os.path.join(self.tmp, "nije_baza.db")
        sqlite3.connect(tudji).execute("CREATE TABLE x (a)").connection.close()
        with self.assertRaises(ValueError):
            self.db.vrati_backup(tudji)

    def test_pregled_po_jmbg_a_ne_po_imenu(self):
        drugi = "0101985710005"
        self.db.dodaj_osobu(unos(ime_naziv="Petar Petrović", iznos_prometa="100"))
        self.db.dodaj_osobu(unos(ime_naziv="Pera Petrović", iznos_prometa="50",
                                 datum="2026-03-05", datum_do="2026-03-05"))
        # isto ime, druga osoba (drugi JMBG)
        self.db.dodaj_osobu(unos(identifikator=drugi, ime_naziv="Petar Petrović",
                                 iznos_prometa="70"))
        osobe = {o["identifikator"]: o for o in self.db.pregled_po_osobi()}
        self.assertEqual(len(osobe), 2)
        self.assertEqual(osobe[JMBG]["broj"], 2)
        self.assertAlmostEqual(float(osobe[JMBG]["iznos"]), 150)
        self.assertEqual(len(osobe[JMBG]["imena"]), 2)      # dva različita zapisa imena
        self.assertEqual(osobe[drugi]["broj"], 1)
        self.assertEqual(len(self.db.unosi_osobe(JMBG, False)), 2)


def _pisi(putanja, tekst):
    with open(putanja, "w", encoding="utf-8") as f:
        f.write(tekst)


def _citaj(putanja):
    with open(putanja, encoding="utf-8") as f:
        return f.read()


class TestAutoAzuriranje(unittest.TestCase):
    def test_sta_je_novo_bez_tabela(self):
        from model.azuriranje import sta_je_novo
        telo = ("## Šta je novo u 17.7\n### Novo\n- **Ikonica** i `x`\n\n"
                "## OPPS Generator — Windows\n| Fajl |")
        t = sta_je_novo(telo)
        self.assertIn("Ikonica i x", t)
        self.assertNotIn("Fajl", t)

    def test_sume_i_imena(self):
        from model import azuriranje as a
        h = "a" * 64
        self.assertEqual(a.procitaj_sume("%s  OPPS_Generator_v17_Windows_64bit.exe\n" % h),
                         {"OPPS_Generator_v17_Windows_64bit.exe": h})
        with mock.patch.object(a, "_windows_arhitektura", lambda: "64bit"):
            self.assertEqual(a.ime_fajla_izdanja("instaliran"), "OPPS_Generator_v17_Windows_Setup_64bit.exe")
            self.assertEqual(a.ime_fajla_izdanja("portable"), "OPPS_Generator_v17_Windows_64bit.exe")
        self.assertIsNone(a.ime_fajla_izdanja("izvorni"))
        self.assertEqual(a.vrsta_programa(), "izvorni")

    def test_zamena_exe_isto_ime(self):
        from model import azuriranje as a
        tmp = tempfile.mkdtemp()
        try:
            trenutni, novi = os.path.join(tmp, "OPPS.exe"), os.path.join(tmp, "OPPS.exe.novi")
            for f, t in ((trenutni, "staro"), (novi, "novo")):
                with open(f, "w") as h:
                    h.write(t)
            stari = a.zameni_exe(trenutni, novi)
            with open(trenutni) as h1, open(stari) as h2:
                self.assertEqual((h1.read(), h2.read()), ("novo", "staro"))
            self.assertFalse(os.path.exists(novi))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_preuzimanje_proverava_sha(self):
        import hashlib
        import io
        from model import azuriranje as a
        sadrzaj = b"novi program" * 1000

        class Odg(io.BytesIO):
            headers = {"Content-Length": str(len(sadrzaj))}

        tmp = tempfile.mkdtemp()
        try:
            cilj = os.path.join(tmp, "x.exe")
            url = a._PREFIKS_PREUZIMANJA + "v1/x.exe"
            with mock.patch.object(a, "_otvori", lambda u: Odg(sadrzaj)):
                with self.assertRaises(ValueError):
                    a.preuzmi(url, cilj, "0" * 64)
                self.assertFalse(os.path.exists(cilj))
                with self.assertRaises(ValueError):      # bez sume se ne skida
                    a.preuzmi(url, cilj, "")
                a.preuzmi(url, cilj, hashlib.sha256(sadrzaj).hexdigest())
            with open(cilj, "rb") as h:
                self.assertEqual(h.read(), sadrzaj)
            with self.assertRaises(ValueError):
                a._otvori("https://zlo.example/x.exe")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_mac_skripta_menja_aplikaciju(self):
        if sys.platform != "darwin":
            self.skipTest("samo Mac")
        import subprocess
        from model import azuriranje as a
        tmp = tempfile.mkdtemp()
        try:
            stara, nova = os.path.join(tmp, "A pp.app"), os.path.join(tmp, "n", "A pp.app")
            os.makedirs(stara)
            os.makedirs(nova)
            _pisi(os.path.join(nova, "v"), "2")
            skripta = a.mac_skripta(stara, nova, 999999).replace("\nopen ", "\ntrue ")
            skripta = skripta.replace("open %s; exit 1" % __import__("shlex").quote(stara), "exit 1")
            subprocess.run(["/bin/sh", "-c", skripta], check=True, timeout=20)
            self.assertEqual(_citaj(os.path.join(stara, "v")), "2")
            self.assertFalse(os.path.exists(stara + ".stari"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_instalirana_verzija_podaci_u_dokumentima(self):
        from model import putanje
        tmp = tempfile.mkdtemp()
        try:
            open(os.path.join(tmp, putanje.OZNAKA_INSTALACIJE), "w").close()
            with mock.patch.object(sys, "frozen", True, create=True), \
                    mock.patch.object(sys, "platform", "win32"), \
                    mock.patch.object(sys, "executable", os.path.join(tmp, "OPPS Generator.exe")), \
                    mock.patch.object(putanje, "folder_dokumenata", lambda: tmp):
                self.assertTrue(putanje.instalirana_verzija())
                self.assertEqual(putanje.folder_programa(), os.path.join(tmp, "OPPS Generator"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


class TestBackupIPrenos(Osnova):
    def test_cuva_se_vise_backupa(self):
        for _ in range(dbmod.BROJ_BACKUPA + 5):
            self.db.backup("test")
        n = len(glob.glob(os.path.join(os.environ["OPPS_PODACI"], "backup", "opps_*.db")))
        self.assertEqual(n, dbmod.BROJ_BACKUPA)

    def _stara_baza(self, godina, podnosioci, ljudi):
        p = os.path.join(self.tmp, "baza_%s.db" % godina)
        c = sqlite3.connect(p)
        c.execute("CREATE TABLE podnosioc (id INTEGER PRIMARY KEY AUTOINCREMENT, naziv TEXT NOT NULL, "
                  "pib_jmbg TEXT, email TEXT, telefon TEXT, jmbg TEXT, aktivan INTEGER DEFAULT 0)")
        c.execute("CREATE TABLE ljudi (id INTEGER PRIMARY KEY AUTOINCREMENT, godina TEXT, vrsta_prometa TEXT, "
                  "vrsta_identifikatora TEXT, identifikator TEXT, ime_naziv TEXT, opstina TEXT, adresa TEXT, "
                  "email_osobe TEXT, telefon TEXT, broj_gazdinstva TEXT, naziv_gazdinstva TEXT, datum TEXT, "
                  "datum_do TEXT, iznos_prometa INTEGER)")
        for p_ in podnosioci:
            c.execute("INSERT INTO podnosioc (naziv,pib_jmbg,email,telefon,jmbg,aktivan) VALUES (?,?,?,?,?,?)", p_)
        for o in ljudi:
            c.execute("INSERT INTO ljudi (godina,vrsta_prometa,vrsta_identifikatora,identifikator,ime_naziv,"
                      "opstina,adresa,email_osobe,telefon,broj_gazdinstva,naziv_gazdinstva,datum,datum_do,"
                      "iznos_prometa) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", o)
        c.commit()
        c.close()
        return p

    def test_prenos_starih_baza(self):
        st = ("Stari", "111111111", "s@s.rs", "011222333", JMBG, 1)
        red = lambda g: (g, "1", "1", JMBG, "Ana", "NS", "A", None, "060111222", None, None,
                         "%s-01-01" % g, "%s-01-01" % g, 10)
        p25 = self._stara_baza("2025", [st, ("Neaktivan", "", "", "", "", 0)], [red("2025")] * 2)
        p24 = self._stara_baza("2024", [st], [red("2024")])
        r = uvezi_staru_bazu(self.db, p25)
        self.assertEqual(r["unosa"], 2)
        uvezi_staru_bazu(self.db, p24)
        self.assertTrue(uvezi_staru_bazu(self.db, p25).get("vec_uvezen"))  # ne duplira
        stari = [p for p in self.db.ucitaj_sve_podnosioce() if p["naziv"] == "Stari"]
        self.assertEqual(len(stari), 1)  # isti podnosilac iz dve godine = jedan
        self.assertEqual(self.db.godine_podnosioca(stari[0]["id"]), ["2025", "2024"])
        self.db.postavi_kontekst(stari[0]["id"], "2025")
        self.assertEqual(self.db.broj_unosa(), 2)
        for o in self.db.ucitaj_ljude():
            self.assertNotIn(None, [o[k] for k in dbmod.POLJA_UNOSA])


_prozor = None


def glavni_prozor():
    """Jedan glavni prozor za sve testove. Kao i u programu, pravi se samo jednom:
    Tk 9 na Mac-u ume da padne kad se prozor ugasi pa napravi novi u istom procesu."""
    global _prozor
    if _prozor is None:
        from view.main_window import MainWindow
        _prozor = MainWindow()
    return _prozor


def ocisti_prozor(view):
    """Vraća prozor u početno stanje posle testa."""
    import tkinter
    for w in view.winfo_children():
        if isinstance(w, tkinter.Toplevel):
            w.destroy()
    for posao in view.tk.splitlist(view.tk.call("after", "info")):
        view.after_cancel(posao)
    view.filter = None
    view.brza_var.set("")
    view._primeni_pretragu()
    view.tree.delete(*view.tree.get_children())
    view.update()
    view.controller = view.db = None


class TestGui(unittest.TestCase):
    """Pokreće pravi prozor i radi kroz formu (bez iskačućih prozora)."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.env = mock.patch.dict(os.environ, {"OPPS_PODACI": os.path.join(self.tmp, "podaci")})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_unos_kroz_formu_i_xml(self):
        import tkinter
        try:
            view = glavni_prozor()
        except tkinter.TclError:
            self.skipTest("nema ekrana")
        from controller import Controller
        import controller as ctrl
        from view import main_window as mw

        db = Database()
        pid = db.dodaj_podnosioca(PODNOSILAC, "2026")
        c = Controller(db, view)
        view.controller = c
        view.db = db
        greske = []
        import model.azuriranje as az
        with mock.patch.object(az, "najnovija_verzija", return_value=None), \
                mock.patch.object(ctrl.messagebox, "showinfo"), \
                mock.patch.object(ctrl.messagebox, "askyesno", return_value=False), \
                mock.patch.object(mw.messagebox, "showerror", side_effect=lambda *a, **k: greske.append(a)), \
                mock.patch.object(ctrl.messagebox, "showerror", side_effect=lambda *a, **k: greske.append(a)):
            c.pokreni()
            self.assertEqual((db.podnosilac_id, db.godina), (pid, "2026"))
            self.assertEqual(view.godina_var.get(), "2026")

            win = view.forma_osobe()
            entries = c.view._poslednja_forma
            entries["identifikator"].insert(0, JMBG)
            for k, v in dict(ime_naziv="Petar", opstina="Niš", adresa="Ulica 2", telefon="0601234567",
                             iznos_prometa="500").items():
                entries[k].delete(0, "end")
                entries[k].insert(0, v)
            for k in ("datum_unos", "datum_do"):
                entries[k].delete(0, "end")
                entries[k].insert(0, "10/03/2026")
            self.assertEqual(c.sacuvaj_osobu(entries, None, win), "snimljeno")
            self.assertEqual(db.broj_unosa(), 1)

            # nemoguć datum se odbija
            entries["datum_unos"].delete(0, "end")
            entries["datum_unos"].insert(0, "31/02/2026")
            self.assertEqual(c.sacuvaj_osobu(entries, None, win), "greska")
            win.destroy()

            izlaz = os.path.join(self.tmp, "prijava.xml")
            with mock.patch.object(ctrl.filedialog, "asksaveasfilename", return_value=izlaz):
                c.generisi()
            self.assertTrue(SEMA.validate(etree.parse(izlaz)), SEMA.error_log)
            self.assertEqual(len(greske), 1)  # samo poruka za nemoguć datum
        ocisti_prozor(view)
        db.zatvori()



class TestForma(unittest.TestCase):
    """Forma za unos u pravom prozoru (preskače se bez ekrana)."""

    def setUp(self):
        if sys.platform.startswith("linux") and not os.environ.get("DISPLAY"):
            self.skipTest("nema ekrana")
        self.tmp = tempfile.mkdtemp()
        self.env = mock.patch.dict(os.environ, {"OPPS_PODACI": os.path.join(self.tmp, "p")})
        self.env.start()
        from controller import Controller
        self.db = Database()
        pid = self.db.dodaj_podnosioca(PODNOSILAC, "2026")
        self.db.postavi_kontekst(pid, "2026")
        self.view = glavni_prozor()
        self.c = Controller(self.db, self.view)
        self.view.controller = self.c
        self.view.db = self.db

    def tearDown(self):
        ocisti_prozor(self.view)
        self.db.zatvori()
        self.env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_podrazumevano_i_strelice(self):
        win = self.view.forma_osobe()
        e = self.view._poslednja_forma
        self.assertEqual((e["vrsta_tip"].get(), e["id_tip"].get()), ("Sekundarne sirovine", "JMBG"))
        e["vrsta_tip"].focus_force()
        self.view.update()
        e["vrsta_tip"].event_generate("<Up>")
        self.assertEqual(e["vrsta_tip"].get(), "Poljoprivredni proizvodi/usluge")
        win.destroy()

    def test_izmena_cuva_vrstu_i_ne_brise_jmbg(self):
        self.db.dodaj_osobu(unos(vrsta_prometa="1", vrsta_identifikatora="1"))
        o = self.db.ucitaj_ljude()[0]
        win = self.view.forma_osobe(o, o["id"])
        e = self.view._poslednja_forma
        self.assertEqual((e["vrsta_tip"].get(), e["id_tip"].get()),
                         ("Poljoprivredni proizvodi/usluge", "JMBG"))
        e["id_tip"].set("PIB")
        e["id_tip"].event_generate("<<ComboboxSelected>>")
        self.view.update()
        e["identifikator"].event_generate("<KeyRelease>", keysym="a")
        self.assertEqual(e["identifikator"].get(), JMBG)   # 13 cifara ostaje
        win.destroy()

    def test_predlozi_opstina(self):
        win = self.view.forma_osobe()
        polje = self.view._poslednja_forma["opstina"]
        polje.focus_force()
        self.view.update()
        polje.insert(0, "kra")
        polje.event_generate("<KeyRelease>", keysym="a")
        self.assertEqual(polje.predlozi(), ["Kragujevac", "Kraljevo"])
        polje.event_generate("<Down>")
        polje.event_generate("<Return>")
        self.assertEqual(polje.get(), "Kragujevac")
        win.destroy()

    def test_obrisi_sve_moze_da_se_ponisti(self):
        import controller as ctrl
        for d in ("2026-03-01", "2026-03-02", "2026-03-03"):
            self.db.dodaj_osobu(unos(datum=d, datum_do=d))
        with mock.patch.object(ctrl.messagebox, "askyesno", return_value=True):
            self.c.obrisi_sve()
        self.assertEqual(self.db.broj_unosa(), 0)
        self.c.undo()
        self.assertEqual(self.db.broj_unosa(), 3)
        self.c.redo()
        self.assertEqual(self.db.broj_unosa(), 0)

    def test_posle_prepisa_kursor_na_datum(self):
        self.db.dodaj_osobu(unos())
        win = self.view.forma_osobe()
        e = self.view._poslednja_forma
        e["identifikator"].focus_force()
        self.view.update()
        e["identifikator"].insert(0, JMBG)
        e["identifikator"].event_generate("<KeyRelease>", keysym="8")
        self.view.update()
        self.assertEqual(e["ime_naziv"].get(), "Petar Petrović")
        self.assertIs(win.focus_get(), e["datum_unos"])
        win.destroy()

    def test_o_aplikaciji_autor(self):
        from view.dialogs import ProzorOAplikaciji
        d = ProzorOAplikaciji(self.view)
        tekstovi = []
        stek = [d]
        while stek:
            w = stek.pop()
            stek.extend(w.winfo_children())
            if w.winfo_class() == "TLabel":
                tekstovi.append(str(w.cget("text")) or "<slika>")
        sve = "\n".join(reversed(tekstovi))
        self.assertIsNotNone(d.slika)
        self.assertEqual((d.slika.width(), d.slika.height()), (96, 96))
        # redosled: autor, sličica, autorska prava; bez baze/Python-a/platforme
        poredak = [t for t in reversed(tekstovi)]
        i_autor = next(i for i, t in enumerate(poredak) if t.startswith("Autor: Milan Janković"))
        self.assertEqual(poredak[i_autor + 1], "<slika>")
        self.assertIn("Sva prava zadržana", poredak[i_autor + 2])
        for nema in ("Baza", "Python", "Platforma", "Šema"):
            self.assertNotIn(nema, sve)
        d.destroy()

    def test_duplikat_prvo_dodaj_kao_novi(self):
        from view.dialogs import ProzorDuplikata
        d = ProzorDuplikata(self.view, JMBG, "2026-03-01", unos(), blokiraj=False)
        self.assertIn("Dodaj kao novi", d._dugmad[0].cget("text"))
        d._potvrdi_izbor()
        self.assertEqual(d.rezultat, "dodaj")

    def _dugme(self, win, tekst):
        stek = [win]
        while stek:
            w = stek.pop()
            if isinstance(w, __import__("tkinter").ttk.Button) and tekst in str(w.cget("text")):
                return w
            stek.extend(w.winfo_children())
        raise AssertionError("nema dugmeta " + tekst)

    def _popuni(self, e, jmbg=JMBG, ime="Marko Marković"):
        e["identifikator"].insert(0, jmbg)
        e["ime_naziv"].insert(0, ime)
        e["opstina"].insert(0, "Novi Sad")
        e["adresa"].insert(0, "Glavna 1")
        e["iznos_prometa"].insert(0, "1000")
        e["telefon"].insert(0, "0601234567")

    def test_dodaj_ostaje_otvoreno_i_vraca_na_jmbg(self):
        win = self.view.forma_osobe()
        e = self.view._poslednja_forma
        self._popuni(e)
        self.view.update()
        self._dugme(win, "Sačuvaj").invoke()
        self.view.update()
        self.assertEqual(self.db.broj_unosa(), 1)
        self.assertTrue(win.winfo_exists())
        self.assertEqual(e["identifikator"].get(), "")
        self.assertIs(win.focus_get(), e["identifikator"])
        win.destroy()

    def test_izmena_zatvara_formu(self):
        self.db.dodaj_osobu(unos())
        o = self.db.ucitaj_ljude()[0]
        win = self.view.forma_osobe(o, o["id"])
        e = self.view._poslednja_forma
        e["ime_naziv"].delete(0, "end")
        e["ime_naziv"].insert(0, "Petar Izmenjeni")
        self._dugme(win, "Sačuvaj").invoke()
        self.view.update()
        self.assertFalse(win.winfo_exists())
        self.assertEqual(self.db.broj_unosa(), 1)
        self.assertEqual(self.db.ucitaj_ljude()[0]["ime_naziv"], "Petar Izmenjeni")

    def test_raspored_prozora_se_pamti(self):
        import json
        mere = "%dx%d" % self.view.najmanje      # GitHub-ov Windows ima ekran 1024x768
        self.view.geometry(mere + "+0+0")
        self.view.update()
        self.view.tree.column(self.view.tree["columns"][0], width=177)
        self.view.sacuvaj_raspored()
        self.assertTrue(self.db.meta("prozor_geometrija").startswith(mere))
        sirine = json.loads(self.db.meta("kolone_tabele"))
        self.assertEqual(sirine[self.view.tree["columns"][0]], 177)

    def test_ikonica_prozora(self):
        from model.putanje import putanja_ikone
        self.assertTrue(os.path.isfile(putanja_ikone()))
        self.assertTrue(hasattr(self.view, "_ikona"))

    def test_prozor_azuriranja_iz_izvornog_koda(self):
        from view.dialogs import ProzorAzuriranja
        izd = {"oznaka": "v99.0", "adresa": "https://github.com/x", "beleske": "- novo",
               "fajlovi": {}}
        d = ProzorAzuriranja(self.view, self.c, izd, "17.7")
        self.assertIn("Otvori stranicu", d.dugme.cget("text"))   # izvorni kod se ne menja sam
        d.destroy()

    # --- 17.7.3: novi izgled ---
    def _izaberi(self, i=0):
        self.view.osvezi_sve()
        red = self.view.tree.get_children()[i]
        self.view.tree.selection_set(red)
        return int(red)

    def test_izmena_ne_uzima_podatke_drugog_unosa(self):
        self.db.dodaj_osobu(unos())
        self.db.dodaj_osobu(unos(ime_naziv="Drugo Ime", datum="2026-03-09", datum_do="2026-03-09"))
        o = self.db.ucitaj_unos(self._izaberi())
        win = self.view.forma_osobe(o, o["id"])
        e = self.view._poslednja_forma
        e["identifikator"].focus_force()
        self.view.update()
        e["adresa"].focus_force()
        self.view.update()
        self.assertEqual(e["ime_naziv"].get(), "Petar Petrović")
        win.destroy()

    def test_kopiranje_cuva_nulu(self):
        self.db.dodaj_osobu(unos())
        self._izaberi()
        self.view.kopiraj_id()
        self.assertEqual(self.view.clipboard_get(), JMBG)
        self.view.kopiraj_red()
        self.assertIn('="%s"' % JMBG, self.view.clipboard_get().split("\t"))

    def test_brza_pretraga(self):
        self.db.dodaj_osobu(unos())
        self.db.dodaj_osobu(unos(identifikator="0101985710005", ime_naziv="Ђорђе Чолић", opstina="Шабац"))
        broj = lambda t: (self.view.pretrazi_odmah(t), len(self.view.tree.get_children()))[1]
        self.assertEqual([broj(t) for t in ("djordje", "sabac", "petr", "0101985", "nema", "")][1:],
                         [1, 1, 1, 0, 2])
        self.assertIn("2 unosa", self.view.ukupno_label.cget("text"))

    def test_desni_klik_komande(self):
        self.db.dodaj_osobu(unos())
        o = self.db.ucitaj_unos(self._izaberi())
        self.view.napuni_meni_reda(o)
        m = self.view.context_menu_row
        stavke = [m.entrycget(i, "label") for i in range(m.index("end") + 1) if m.type(i) == "command"]
        self.assertEqual(stavke, ["Izmeni unos", "Novi unos za ovu osobu", "Dupliraj unos",
                                  "Svi unosi ove osobe...", "Prikaži samo ovu osobu", "Kopiraj JMBG",
                                  "Kopiraj ceo red (za Excel)", "Obriši unos..."])

    def test_novi_za_osobu_dodaje_a_ne_menja(self):
        self.db.dodaj_osobu(unos())
        self._izaberi()
        self.view.novi_za_osobu()
        e = self.view._poslednja_forma
        self.assertEqual((e["identifikator"].get(), e["ime_naziv"].get(), e["iznos_prometa"].get()),
                         (JMBG, "Petar Petrović", ""))
        for k in ("datum_unos", "datum_do"):
            e[k].delete(0, "end")
            e[k].insert(0, "07/07/2026")
        e["iznos_prometa"].insert(0, "500")
        self._dugme(e["adresa"].winfo_toplevel(), "Sačuvaj").invoke()
        self.assertEqual(self.db.broj_unosa(), 2)
        e["adresa"].winfo_toplevel().destroy()

    def test_gazdinstvo_sklopljeno_i_enter_redosled(self):
        win = self.view.forma_osobe()
        e = self.view._poslednja_forma
        self.view.update()
        self.assertFalse(e["broj_gazdinstva"].winfo_ismapped())
        e["iznos_prometa"].focus_force()
        self.view.update()
        e["iznos_prometa"].event_generate("<Return>")
        self.assertIn("Sačuvaj", win.focus_get().cget("text"))      # preskače sklopljeno
        e["vrsta_tip"].focus_force()
        self.view.update()
        e["vrsta_tip"].event_generate("<Up>")
        self.view.update()
        self.assertTrue(e["broj_gazdinstva"].winfo_ismapped())
        win.destroy()

    def test_tema_se_pamti(self):
        pre = self.view.dark_theme
        self.view.promeni_temu()
        self.assertEqual(self.db.meta("tema"), "svetla" if pre else "tamna")
        self.view.promeni_temu()
        self.assertEqual(self.view.dark_theme, pre)


if __name__ == "__main__":
    unittest.main()
