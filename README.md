# OPPS Generator v17

Program za unos podataka i pravljenje XML prijave **OPPS** (Obaveštenje o prometu
poljoprivrednih proizvoda i sekundarnih sirovina) za portal **ePorezi** Poreske
uprave Republike Srbije.

> Program nije zvanični alat Poreske uprave. Korisnik je odgovoran za ispravnost
> unetih podataka.

---

## Sadržaj

- [Šta je novo u v17](#šta-je-novo-u-v17)
- [Instalacija](#instalacija)
- [Prvo pokretanje](#prvo-pokretanje)
- [Svakodnevni rad](#svakodnevni-rad)
- [Pravila za polja](#pravila-za-polja)
- [Pravljenje XML prijave](#pravljenje-xml-prijave)
- [Uvoz i izvoz](#uvoz-i-izvoz)
- [Gde su podaci i backup](#gde-su-podaci-i-backup)
- [Prečice](#prečice)
- [Za programere](#za-programere)
- [Rešavanje problema](#rešavanje-problema)

---

## Šta je novo u v17

**17.3**
- **Uvoz iz Excel-a** (`.xlsx` i stari `.xls`) pored CSV-a, **izvoz u Excel** i
  **prazan Excel šablon** za popunjavanje. Nula na početku JMBG-a se ne gubi.
- **Backup i u OneDrive / Google Drive / iCloud / Dropbox / USB**, po izboru
  (Datoteka → Gde se čuva backup). Podrazumevano je i dalje samo lokalno.
- **Spisak svih opština u Srbiji** u formi: kucaš „sab“ i strelicom nadole biraš
  Šabac. Na vrhu su opštine koje već koristiš. Može da se upiše i nešto van spiska.
- **Obaveštenje o novoj verziji** (jednom dnevno, tiho bez interneta) i
  Pomoć → Proveri da li postoji nova verzija.
- Statistika ima klizač (ne izlazi van prozora).
- Mac: podaci su sada u `~/Library/Application Support/OPPS Generator`
  (podaci iz 17.2 se sami prenose).

**17.0–17.2**
- **XML po zvaničnoj šemi.** Prethodne verzije pravile su XML po netačnoj šemi
  koju portal ne bi prihvatio. Sada se XML pravi tačno po zvaničnoj šemi
  `opps.xsd` i proverava se protiv nje pre snimanja.
- **Svaki podnosilac ima svoje godine.** Na vrhu prozora biraš podnosioca, a zatim
  jednu od njegovih godina.
- **Jedna baza** (`podaci/opps.db`) u folderu programa. Podaci više ne „nestaju“
  kada se program pokrene iz prečice.
- **Greške se prijavljuju jasno**, npr. „Unos br. 37 (Petar Petrović): datum OD
  nije ispravan“.
- **Čuva se 30 backup-ova** umesto jednog.
- Ispravljeni undo/redo, uvoz CSV/XML i provera datuma.

Detaljan spisak izmena je u [CHANGELOG.md](CHANGELOG.md).

---

## Instalacija

Potreban je **Python 3.10 ili noviji** sa python.org (novije verzije
`reportlab` paketa ne rade na starijem Pythonu).

> **macOS:** ugrađeni Python (`/usr/bin/python3`) ima zastareli Tk 8.5 i
> prikazuje **prazan crn prozor**. Instaliraj Python sa python.org, koji
> sadrži Tk 8.6.

```bash
pip install -r requirements.txt
python opps_generator_gui.py
```

### Mac aplikacija

Sa GitHub-a, **Releases**:
- `OPPS_Generator_v17_Mac_arm64.zip` — Mac sa Apple M čipom (M1–M5)
- `OPPS_Generator_v17_Mac_Intel.zip` — Mac sa Intel procesorom (macOS 10.15+)

(Apple meni → About This Mac: „Chip: Apple M…“ ili „Processor: Intel…“.) Raspakuj i
prevuci **OPPS Generator** u Applications. Python nije potreban. Podaci su u
skrivenom folderu `~/Library/Application Support/OPPS Generator` (u programu:
**Alat → Otvori folder sa podacima**). Aplikacija ne piše u samu sebe: to bi
pokvarilo potpis i podaci bi nestali pri zameni novom verzijom. Prvo pokretanje:
System Settings → Privacy & Security → „Open Anyway“ (aplikacija nije
potpisana Apple sertifikatom).

### Windows (.exe)

**Najlakše:** gotov `.exe` se skida direktno sa GitHub-a, strana repozitorijuma
→ **Releases** (desno) → poslednja verzija → `OPPS_Generator_v17_64bit.exe`
(ili `_32bit.exe`). Instalacija nije potrebna.

Sam pravljenje `.exe`:
Na Windows računaru: dvoklik na **`NAPRAVI_EXE.bat`** u folderu v17 (potreban
je Python 3.13 samo na tom računaru). Nastaje jedan `.exe` koji radi bez
Pythona. **64-bitni** `.exe` je preporučen; **32-bitni** radi i na 32-bitnom
Windows-u, ali bez taba „Grafikoni“. Detalji:
[kreiranje_exe_uputstvo.txt](kreiranje_exe_uputstvo.txt).

`KorisnikouputstvoOPPSS.pdf` je zvanično uputstvo Poreske uprave za unos OPPS
prijave na portalu ePorezi (tamo se predaje XML koji pravi ovaj program).

Fajl **`opps.xsd` mora biti pored programa** ili spakovan u `.exe`. Bez njega
program neće napraviti XML. To je namerno, da se ne bi napravio fajl koji
portal odbije.

---

## Prvo pokretanje

1. **Prenos podataka iz stare verzije.** Ako pored programa postoje fajlovi
   `baza_2025.db`, `baza_2026.db`…, program nudi da ih prenese u novu bazu:
   - unosi idu podnosiocu koji je bio *aktivan* u tom fajlu
   - isti podnosilac iz više godina spaja se u jednog (po PIB/JMBG)
   - stari fajlovi se ne menjaju, a isti fajl se ne prenosi dva puta

   Stare baze iz drugog foldera prenose se preko **Alat → Prenesi staru bazu**.
2. **Podnosilac.** Ako baza nema nijednog podnosioca, otvara se prozor
   **Podnosioci**. Unesi podatke i klikni **Sačuvaj**. Novi podnosilac
   automatski dobija tekuću godinu.

---

## Svakodnevni rad

| Radnja | Kako |
|---|---|
| Izbor podnosioca | padajuća lista **Podnosilac** na vrhu |
| Izbor godine | padajuća lista **Godina** (samo godine izabranog podnosioca) |
| Nova godina | dugme **+ Nova godina** |
| Uklanjanje prazne godine | **Unos → Ukloni praznu godinu** (godina sa unosima ne može da se ukloni) |
| Podaci o podnosiocu, novi podnosilac, brisanje | dugme **Podnosioci...** (Ctrl+P) |
| Novi unos | **+ Dodaj unos** (Ctrl+N) |
| Izmena unosa | dvoklik na red u tabeli |
| Poništi / ponovi | **Unos → Poništi / Ponovi**, Ctrl+Z / Ctrl+Y (na Mac-u i Cmd+Z / Cmd+Shift+Z) |

Tabela, statistika, izveštaji i XML uvek se odnose **samo na izabranog
podnosioca i izabranu godinu**. Program pamti poslednji izbor.

**Ponovni unos iste osobe:** kada se ukuca ceo JMBG koji već postoji kod tog
podnosioca (u bilo kojoj godini), ime, opština, adresa i telefon se popunjavaju
sami. Datumi i iznos se unose za novi period.

**R.br** u tabeli je redni broj unosa. Isti broj se upisuje kao `RedniBroj`
u XML, pa se greške iz XML provere lako pronalaze.

---

## Pravila za polja

Pravila prate zvaničnu šemu i ono što portal prihvata pri ručnom unosu.

**Unos (izvršilac prometa)**

| Polje | Obavezno | Pravilo |
|---|---|---|
| Vrsta prometa | da | 1 = poljoprivredni proizvodi/usluge, 2 = sekundarne sirovine |
| JMBG / PIB / EBS | da | JMBG 13 cifara (provera kontrolne cifre), PIB 9 cifara, EBS 9 cifara |
| Ime i prezime / naziv, opština, adresa | da | najviše 255 znakova |
| E-pošta | **ne** | ako je uneta, mora biti ispravna (bez naših slova i razmaka) |
| Telefon | da | 6–15 cifara; razmaci, `+`, `-`, `/` se uklanjaju |
| Broj i naziv gazdinstva | **ne** | popunjava se samo ako se unosi gazdinstvo |
| Datum OD / DO | da | stvaran datum u izabranoj godini; DO ne može biti pre OD. Može se kucati samo ciframa (`01052025`), sa `/` ili sa tačkama |
| Iznos prometa | da | pozitivan ceo broj (RSD) |

JMBG ili PIB koji ne prolazi proveru kontrolne cifre daje **upozorenje**.
Unos se tada može sačuvati samo uz potvrdu.

**Podnosilac:** sva polja su obavezna, **uključujući e-poštu**. U XML
prijavi polje `EPostaPodnosioca` je obavezno. Ako podaci podnosioca nisu
potpuni, glavni prozor to prikazuje crvenim slovima.

---

## Pravljenje XML prijave

**NAPRAVI XML PRIJAVU** (Ctrl+G ili Datoteka → Napravi XML prijavu):

1. Program proverava podnosioca i sve unose. Ako postoji bilo kakva greška,
   XML se **ne pravi**. Otvara se spisak svih grešaka, a svaka navodi redni
   broj, ime i polje.
2. XML se proverava protiv `opps.xsd`.
3. Program pita gde da se snimi fajl. Predloženi folder je `prijave/` pored
   programa, a ime je `OPPS_prijava_<podnosilac>_<godina>.xml`.

Napravljeni fajl se uploaduje na ePorezi.

> Pretpostavka: prijava se predaje za celu godinu (`PoreskiPeriod` = godina).
> Ispravka već predate prijave (`IspravkaObavestenja`) za sada nije podržana.

---

## Uvoz i izvoz

**Datoteka → Uvoz iz Excel-a ili CSV-a** (`.xlsx`, `.xls`, `.csv`) i
**Uvezi XML prijavu** uvoze unose u *izabranog podnosioca i godinu*:

- svaki red se proverava istim pravilima kao ručni unos
- ako ijedan red ima grešku, **ne uvozi se ništa**, a prikazuje se spisak
  grešaka po redovima
- unosi koji već postoje se preskaču, pa ponovni uvoz istog fajla ne pravi
  duplikate
- pre uvoza se pravi backup

**Excel:** najlakše je da napraviš **Datoteka → Prazan Excel šablon za uvoz**,
popuniš list „Unosi“ i uvezeš ga. Kolone JMBG i telefon su u šablonu tekstualne,
pa Excel ne briše nulu na početku (a i kad je obriše, program je vraća prema
dužini JMBG/PIB-a). Prvi red su nazivi kolona; mogu biti čitljivi („JMBG / PIB /
EBS“, „Opština“, „Datum OD“…) ili tehnički (`identifikator`, `opstina`…). Iznad
naziva kolona sme da postoji naslov. Vrsta identifikatora može da se piše kao
`JMBG`, `PIB`, `EBS` ili 1/0/5. **Izvoz u Excel** pravi fajl istog oblika.

**CSV format** (separator `;`, UTF-8; ovakav fajl pravi i **Izvoz CSV**):

```
vrsta_prometa;vrsta_identifikatora;identifikator;ime_naziv;opstina;adresa;email_osobe;telefon;broj_gazdinstva;naziv_gazdinstva;datum;datum_do;iznos_prometa
1;1;0101990710008;Petar Petrović;Novi Sad;Glavna 1;;0601234567;;;01.03.2026;05.03.2026;15000
```

`vrsta_identifikatora`: 1 = JMBG, 0 = PIB, 5 = EBS. Datumi mogu biti u
obliku `01.03.2026`, `01/03/2026` ili `2026-03-01`. Kolone `email_osobe`,
`broj_gazdinstva` i `naziv_gazdinstva` mogu da se izostave.

> Ako CSV otvaraš u Excel-u, Excel briše vodeće nule iz JMBG-a (npr.
> `0101990…` postaje `101990…`). Kolonu `identifikator` formatiraj kao
> **Tekst** pre snimanja.
>
> CSV snimljen iz Excel-a se čita i u UTF-8 i u windows-1250 kodiranju
> (srpski Excel na Windows-u). Iznos može biti i `1.000` ili `1 000`, ali bez decimala.

Izveštaji za štampu: **Datoteka → Izveštaj (HTML)** i **PDF izveštaj**.

---

## Gde su podaci i backup

Sve je u folderu `podaci/` pored programa (otvara se preko **Alat → Otvori
folder sa podacima**):

| Putanja | Šta je |
|---|---|
| `podaci/opps.db` | baza (svi podnosioci, godine i unosi) |
| `podaci/backup/` | automatski backup-ovi, poslednjih 30 |
| `podaci/opps_generator.log` | dnevnik rada i grešaka |
| `prijave/` | predloženi folder za XML prijave |

Automatski backup se pravi:
- pri svakom pokretanju
- pre uvoza
- pre brisanja svih unosa ili podnosioca
- pre prenosa starih baza

Backup se pravi i pri zatvaranju programa, ako je bilo izmena.

**Backup van računara:** **Datoteka → Gde se čuva backup** nudi pronađene
foldere OneDrive, Google Drive, iCloud Drive i Dropbox, ili bilo koji drugi
folder (USB, mrežni disk). Svaki backup se tada pravi lokalno **i** kopira u
`<izabrani folder>/OPPS Generator backup/` (i tamo poslednjih 30). Program ne
razgovara sa OneDrive-om/Google-om: kopira u njihov folder, a njihova
aplikacija šalje na internet. Ako kopiranje ne uspe (npr. USB nije ubačen),
program to kaže pri sledećem pokretanju.

Ručni backup u izabrani folder (npr. na USB): **Datoteka → Backup u izabrani folder**.

**Vraćanje backup-a:** zatvori program, zameni `podaci/opps.db` željenim
fajlom iz `podaci/backup/` (preimenuj ga u `opps.db`) i ponovo pokreni program.

> Program je namenjen za **jednog korisnika na jednom računaru**. Bazu ne drži
> na deljenom mrežnom disku i ne otvaraj program dva puta istovremeno.

---

## Prečice

| Prečica | Radnja |
|---|---|
| Ctrl+N | novi unos |
| Ctrl+D | obriši unos |
| Ctrl+G | napravi XML prijavu |
| Ctrl+P | podnosioci |
| Ctrl+F | pretraga |
| Ctrl+Z / Ctrl+Y | poništi / ponovi |
| Enter (u formi) | sledeće polje; snimanje je na dugmetu **Sačuvaj** |
| Dvoklik | izmena unosa |
| Desni klik | kontekstni meni |

---

## Za programere

### Struktura

```
OPPSS-test/
├── opps_generator_gui.py   # ulazna tačka
├── controller.py           # poslovna logika (Controller, UndoStack)
├── opps.xsd                # zvanična šema Poreske uprave
├── NAPRAVI_EXE.bat         # pravljenje .exe na Windows-u (dvoklik)
├── samotest.py             # samoprovera spakovanog .exe (--samotest)
├── model/
│   ├── putanje.py          # folder programa, podaci, backup, log, xsd
│   ├── verzija.py          # broj verzije (mora da odgovara tagu na GitHub-u)
│   ├── excel.py            # uvoz/izvoz .xlsx/.xls, šablon, čitljivi nazivi kolona
│   ├── opstine.py          # spisak opština i gradova Srbije
│   ├── backup_lokacije.py  # pronalaženje OneDrive/Google Drive/iCloud/Dropbox foldera
│   ├── azuriranje.py       # provera nove verzije (GitHub Releases)
│   ├── database.py         # SQLite: podnosilac, podnosilac_godina, unosi, meta; uvoz; prenos starih baza
│   ├── validacije.py       # pravila polja (proveri_unos, proveri_podnosioca), JMBG/PIB, datumi
│   └── xml_generator.py    # XML po opps.xsd, čitanje XML prijave, HTML/PDF izveštaj
├── view/
│   ├── main_window.py      # glavni prozor, forma za unos
│   ├── dialogs.py          # podnosioci, greške, filteri, pretraga, statistika, duplikat
│   └── widgets.py          # polje za datum, kalendar
└── tests/test_v17.py       # testovi
```

### Testovi

```bash
python -m unittest discover -s tests -v
```

Testovi rade u privremenom folderu (promenljiva `OPPS_PODACI`), pa prave
podatke ne diraju. Pokrivaju sledeće:
- XML generisan za razne unose prolazi zvaničnu `opps.xsd`
- greške navode unos i polje
- podnosioci i godine su odvojeni
- undo/redo
- uvoz CSV/XML (sve ili ništa, bez duplikata)
- prenos starih baza
- backup
- unos kroz pravi prozor

### Nova verzija programa (Release)

1. U `model/verzija.py` povećaj `VERZIJA` (npr. `"17.4"`), dopuni CHANGELOG i STATUS.md.
2. `git commit`, pa `git tag v17.4` i `git push origin main v17.4`.
3. GitHub (Actions) proveri da tag odgovara `VERZIJA`, pokrene testove, napravi
   Windows `.exe` (64/32) i Mac aplikacije (M/Intel), proveri svaku i objavi Release.

Običan push na `main` pokreće samo testove (jedan kratak posao), bez build-a.

### Nova verzija šeme

Ako Poreska uprava objavi novu `opps.xsd`, stavi je pored programa (ima prednost
nad spakovanom) i pokreni testove. Ako se promene nazivi ili redosled polja,
menja se lista `POLJA_PROMETA` u `model/xml_generator.py`.

### CLI verzija

CLI (`opps_generator_cli.py` iz v16) nije prebačen u v17. Imao je svoju zastarelu
kopiju cele logike. Ako bude potreban, treba ga napisati nad istim `model/`
paketom.

---

## Rešavanje problema

| Problem | Rešenje |
|---|---|
| „Nije pronađena zvanična šema opps.xsd“ | stavi `opps.xsd` pored programa |
| „ModuleNotFoundError: No module named 'lxml'“ | `pip install -r requirements.txt` |
| Ne vidim stare podatke | **Alat → Prenesi staru bazu** i izaberi `baza_GGGG.db` |
| Ne vidim unose | proveri izabranog podnosioca i godinu; proveri da li je uključen filter (narandžasta poruka gore desno) |
| XML nije napravljen | pročitaj spisak grešaka, ispravi unose (dvoklik) i probaj ponovo |
| Neočekivana greška | detalji su u `podaci/opps_generator.log` |
| Uvoz iz Excel-a: „nedostaje kolona“ | prvi red mora imati nazive kolona; najlakše je krenuti od praznog šablona |
| Backup u OneDrive/Google Drive ne uspeva | proveri da li je njihova aplikacija pokrenuta i folder postoji; ponovo izaberi u Datoteka → Gde se čuva backup |

---

**Licenca:** MIT · **Autor:** cuparac · **Verzija:** 17.3
