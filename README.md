<div align="center">

<img src="ikone/ikona.png" width="120" alt="OPPS Generator">

# OPPS Generator

**Brz unos i ispravna XML prijava OPPS za portal ePorezi**

*Obaveštenje o prometu poljoprivrednih proizvoda i sekundarnih sirovina, Poreska uprava Republike Srbije*

[![Verzija](https://img.shields.io/github/v/release/cuparac/OPPSS-test?label=verzija&color=2ea44f&style=for-the-badge)](https://github.com/cuparac/OPPSS-test/releases/latest)
[![Testovi](https://img.shields.io/github/actions/workflow/status/cuparac/OPPSS-test/napravi-exe.yml?branch=main&label=testovi&style=for-the-badge)](https://github.com/cuparac/OPPSS-test/actions)
[![Preuzimanja](https://img.shields.io/github/downloads/cuparac/OPPSS-test/total?label=preuzimanja&color=blue&style=for-the-badge)](https://github.com/cuparac/OPPSS-test/releases)

![Windows](https://img.shields.io/badge/Windows-64%20%7C%2032%20%7C%20ARM-0078D6?logo=windows&logoColor=white)
![macOS](https://img.shields.io/badge/macOS-M%20%C4%8Dip%20%7C%20Intel-000000?logo=apple&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![XSD](https://img.shields.io/badge/XML-zvani%C4%8Dna%20opps.xsd-orange)
![Ćirilica](https://img.shields.io/badge/pismo-%C4%87irilica%20%7C%20latinica-8A2BE2)
![Autorska prava](https://img.shields.io/badge/%C2%A9%202026-Milan%20Jankovi%C4%87-lightgrey)

[**⬇️ Preuzmi**](#preuzimanje) · [**✨ Mogućnosti**](#mogucnosti) · [**🚀 Početak**](#prvi-koraci) · [**📥 Uvoz iz Excel-a**](#uvoz) · [**💾 Backup**](#backup) · [**❓ Pomoć**](#pomoc)

</div>

> [!NOTE]
> Program nije zvanični alat Poreske uprave. Za ispravnost unetih podataka odgovoran je korisnik.
>
> **Autor i vlasnik:** Milan Janković · © 2026, sva prava zadržana. Kod je javno vidljiv,
> ali kopiranje, menjanje i distribucija nisu dozvoljeni bez pisane dozvole autora ([uslovi](LICENSE)).

---

<a id="preuzimanje"></a>

## ⬇️ Preuzimanje

Python ne treba. Za Windows postoje **dve odvojene verzije** — izaberite jednu:

**🪟 Windows sa instalacijom** *(preporučeno: brže se pokreće, prečica u Start meniju, ne traži administratora)*

| Računar | Fajl | |
|:--|:--|:--:|
| **Windows 10/11, 64-bit** | `OPPS_Generator_v17_Windows_Setup_64bit.exe` | [**Preuzmi**](https://github.com/cuparac/OPPSS-test/releases/latest/download/OPPS_Generator_v17_Windows_Setup_64bit.exe) |
| Windows, 32-bit *(bez taba Grafikoni)* | `OPPS_Generator_v17_Windows_Setup_32bit.exe` | [Preuzmi](https://github.com/cuparac/OPPSS-test/releases/latest/download/OPPS_Generator_v17_Windows_Setup_32bit.exe) |
| Windows 11 na **ARM** procesoru | `OPPS_Generator_v17_Windows_Setup_ARM64.exe` | [Preuzmi](https://github.com/cuparac/OPPSS-test/releases/latest/download/OPPS_Generator_v17_Windows_Setup_ARM64.exe) |

**🪟 Windows portable** *(bez instalacije — preuzmete .exe i pokrenete)*

| Računar | Fajl | |
|:--|:--|:--:|
| **Windows 10/11, 64-bit** | `OPPS_Generator_v17_Windows_64bit.exe` | [**Preuzmi**](https://github.com/cuparac/OPPSS-test/releases/latest/download/OPPS_Generator_v17_Windows_64bit.exe) |
| Windows, 32-bit *(bez taba Grafikoni)* | `OPPS_Generator_v17_Windows_32bit.exe` | [Preuzmi](https://github.com/cuparac/OPPSS-test/releases/latest/download/OPPS_Generator_v17_Windows_32bit.exe) |
| Windows 11 na **ARM** procesoru (Snapdragon, Surface Pro X) | `OPPS_Generator_v17_Windows_ARM64.exe` | [Preuzmi](https://github.com/cuparac/OPPSS-test/releases/latest/download/OPPS_Generator_v17_Windows_ARM64.exe) |

**🍎 Mac**

| Računar | Fajl | |
|:--|:--|:--:|
| 🍎 **Mac sa Apple M čipom** (M1–M5) | `OPPS_Generator_v17_Mac_arm64.zip` | [**Preuzmi**](https://github.com/cuparac/OPPSS-test/releases/latest/download/OPPS_Generator_v17_Mac_arm64.zip) |
| 🍎 Mac sa Intel procesorom (macOS 10.15+) | `OPPS_Generator_v17_Mac_Intel.zip` | [Preuzmi](https://github.com/cuparac/OPPSS-test/releases/latest/download/OPPS_Generator_v17_Mac_Intel.zip) |

<details>
<summary><b>Windows sa instalacijom</b></summary>

1. Pokrenite `OPPS_Generator_v17_Windows_Setup_….exe` i pratite korake (ako Windows upozori: **More info → Run anyway**).
2. Program je u Start meniju (i na radnoj površini, ako ste to izabrali).
3. Podaci su u `Dokumenti\OPPS Generator` i **ostaju i posle deinstalacije**.
4. Prelazite sa portable verzije? Program to ponudi pri prvom pokretanju, ili:
   **Alat → Prenesi podatke iz portable verzije** i izaberite `podaci\opps.db` pored starog `.exe`.

</details>

<details>
<summary><b>Windows portable: prvo pokretanje</b></summary>

Portable verzija se pokreće sporije (pri svakom pokretanju se raspakuje u privremeni folder,
a Windows Defender je pregleda) — to je cena rada bez instalacije.

1. `.exe` stavite u svoj folder, npr. `Dokumenti\OPPS\`, **ne** u `Program Files`.
2. Dvoklik. Ako se pojavi „Windows protected your PC“: **More info → Run anyway**.
   Program nije potpisan plaćenim sertifikatom, a fajl je proveren pre objavljivanja.
3. Pored `.exe` nastaje folder `podaci` (baza, backup, log).

</details>

<details>
<summary><b>Mac: prvo pokretanje</b></summary>

1. Koji Mac imam? Apple meni → **About This Mac**. „Chip: Apple M…“ znači M čip, a „Processor: Intel…“ znači Intel.
2. Dvoklik na zip, pa prevucite **OPPS Generator** u **Applications**.
3. Prvi put macOS kaže da ne može da proveri aplikaciju:
   **System Settings → Privacy & Security → Open Anyway**.
4. Podaci su u `~/Library/Application Support/OPPS Generator`
   (u programu: **Alat → Otvori folder sa podacima**).

</details>

**Automatsko ažuriranje:** program jednom dnevno proveri da li postoji nova verzija. Ako postoji,
pokaže šta je novo i na **„Ažuriraj sada“** sam skine novu verziju, proveri je (SHA-256), napravi
backup, zatvori se i pokrene novu — portable `.exe` zadržava **isto ime i mesto**, a stari se briše.
Ručno: **Pomoć → Proveri i ažuriraj program**. Ništa se ne šalje, a bez interneta program ćuti.

---

<a id="mogucnosti"></a>

## ✨ Mogućnosti

<table>
<tr>
<td width="50%" valign="top">

### ✅ Prijava koju portal prihvata
XML se pravi po **zvaničnoj šemi `opps.xsd`** i proverava pre snimanja.
Ako bilo šta nije u redu, XML se ne pravi, a dobijate spisak grešaka:
*„Unos br. 37 (Petar Petrović): datum OD nije ispravan“*.

</td>
<td width="50%" valign="top">

### 👥 Više podnosilaca, više godina
Svaki podnosilac ima svoje godine. Tabela, statistika i XML se uvek odnose
na izabranog podnosioca i godinu. Program pamti poslednji izbor.

</td>
</tr>
<tr>
<td valign="top">

### 📥 Uvoz iz Excel-a i CSV-a
`.xlsx`, `.xls` i `.csv`, uz prazan Excel šablon. Pre uvoza vidite **sve redove
sa kvačicama**: greške su crvene, duplikati nisu označeni, a pogrešno napisane
opštine se same ispravljaju po predlogu.

</td>
<td valign="top">

### 🔤 Ćirilica i latinica
Unosi mogu biti na bilo kom pismu. Pretraga nalazi **Шабац**
i kad kucate `sab`. Postojeći unosi se jednim klikom **preslovljavaju**
na ćirilicu ili latinicu, uz pregled pre primene.

</td>
</tr>
<tr>
<td valign="top">

### 🗺️ Sve opštine Srbije
201 naziv: opštine, gradovi, gradske opštine i Kosovo i Metohija.
Kucate `kra` i birate Kragujevac ili Kraljevo. Na vrhu su opštine koje
najčešće koristite.

</td>
<td valign="top">

### 💾 Backup bez brige
Čuva se 30 automatskih kopija. Po želji idu i u **OneDrive, Google Drive,
iCloud, Dropbox** ili na USB.

</td>
</tr>
<tr>
<td valign="top">

### ⚡ Brz unos
Posle „Sačuvaj“ forma ostaje otvorena i kursor je na JMBG-u za sledeću osobu.
Ponovni unos istog JMBG-a sam popunjava ime, opštinu, adresu i telefon.
Opština se predlaže dok kucate. Enter prelazi na sledeće polje, a datum
može da se kuca kao `01052026`.

</td>
<td valign="top">

### 📊 Izveštaji
Statistika po opštini i vrsti prometa, **pregled po osobi (po JMBG-u**, ne po
imenu), grafikoni, HTML i PDF izveštaj za štampu (ćirilica radi i u PDF-u).

</td>
</tr>
</table>

---

<a id="prvi-koraci"></a>

## 🚀 Prvi koraci

```mermaid
flowchart LR
    A[👤 Podnosilac<br/>jednom] --> B[📝 Unosi<br/>ručno ili iz Excel-a]
    B --> C{✔️ Provera<br/>svih polja}
    C -- greška --> D[📋 Spisak grešaka<br/>dvoklik i ispravka]
    D --> C
    C -- sve u redu --> E[📄 XML prijava<br/>po opps.xsd]
    E --> F[🌐 Upload na ePorezi]
```

1. **Podnosilac:** pri prvom pokretanju otvara se prozor **Podnosioci**. Unesite podatke i kliknite **Sačuvaj**.
2. **Unosi:** **+ Dodaj unos** (Ctrl+N), ili **Datoteka → Uvoz iz Excel-a ili CSV-a**.
3. **Prijava:** **NAPRAVI XML PRIJAVU** (Ctrl+G). Fajl se snima u `prijave/OPPS_prijava_<podnosilac>_<godina>.xml`.
4. Fajl se uploaduje na portal **ePorezi**.

> [!TIP]
> Imate baze iz starih verzija (`baza_2025.db`…)? Program ih pri prvom pokretanju sam nudi za prenos,
> ili ih prenesite preko **Alat → Prenesi staru bazu**. Stari fajlovi se ne menjaju.

<details>
<summary><b>📋 Svakodnevni rad: sve radnje</b></summary>

| Radnja | Kako |
|:--|:--|
| Novi unos | **+ Dodaj unos** (Ctrl+N); podrazumevano Sekundarne sirovine i JMBG |
| Vrsta prometa / identifikator | strelice ↑/↓ menjaju izbor |
| Opština | kucajte; ↓ i Enter biraju predlog, Esc zatvara listu |
| JMBG koji već postoji | podaci se sami popune, a kursor pređe na **Datum OD** |
| Isti JMBG i datum već postoje | **Dodaj kao novi** (Enter), Zameni ili Ne snimaj |
| Izbor podnosioca / godine | padajuće liste na vrhu prozora |
| Nova godina | dugme **+ Nova godina** |
| Uklanjanje prazne godine | **Unos → Ukloni praznu godinu** |
| Podnosioci (izmena, novi, brisanje) | **Podnosioci...** (Ctrl+P) |
| Izmena unosa | dvoklik na red |
| Poništi / ponovi | Ctrl+Z vraća poslednju radnju (dodavanje, brisanje, **brisanje svih unosa**, izmena, preslovljavanje), Ctrl+Y je ponovo izvršava (Mac: Cmd+Z / Cmd+Shift+Z). Pamti se dok je program otvoren i dok se ne promeni podnosilac ili godina. |
| Pretraga | Ctrl+F, po opštini, imenu, JMBG-u, iznosu, datumu |
| Statistika | **Alat → Statistika** |

**R.br** u tabeli je isti broj koji ide u XML kao `RedniBroj`, pa se greška
koju javi portal lako pronađe.

</details>

---

## 📏 Pravila za polja

Pravila prate zvaničnu šemu i ono što portal prihvata pri ručnom unosu.

| Polje | Obavezno | Pravilo |
|:--|:--:|:--|
| Vrsta prometa | ✅ | 1 = poljoprivredni proizvodi/usluge, 2 = sekundarne sirovine |
| JMBG / PIB / EBS | ✅ | JMBG 13 cifara (proverava se kontrolna cifra), PIB 9, EBS 9 |
| Ime / naziv, opština, adresa | ✅ | do 255 znakova, ćirilica ili latinica |
| E-pošta | — | ako je uneta, mora biti ispravna |
| Telefon | ✅ | 6–15 cifara; razmaci, `+`, `-`, `/` se uklanjaju |
| Broj i naziv gazdinstva | — | samo ako se unosi gazdinstvo |
| Datum OD / DO | ✅ | u izabranoj godini, DO nije pre OD; `01.05.2026`, `01/05/2026` ili `01052026` |
| Iznos prometa | ✅ | pozitivan ceo broj (RSD) |

**Podnosilac:** sva polja su obavezna, **uključujući e-poštu** (`EPostaPodnosioca` je obavezan u XML-u).

> [!IMPORTANT]
> Prijava se pravi za celu godinu (`PoreskiPeriod` = godina). Ispravka već predate
> prijave (`IspravkaObavestenja`) za sada nije podržana.

---

<a id="uvoz"></a>

## 📥 Uvoz i izvoz

| Meni **Datoteka** | Šta radi |
|:--|:--|
| **Uvoz iz Excel-a ili CSV-a...** | `.xlsx`, `.xls`, `.csv` u izabranog podnosioca i godinu |
| **Izvoz u Excel (.xlsx)...** | sve unose, u obliku koji može ponovo da se uveze |
| **Izvoz CSV...** | isto, kao CSV (`;`, UTF-8) |
| **Prazan Excel šablon za uvoz...** | šablon sa listom „Uputstvo“ i primerom |
| **Uvezi XML prijavu...** | unose iz već napravljene XML prijave |

**Najlakše:** napravite prazan šablon, popunite list „Unosi“ i uvezite ga.

Pre uvoza se otvara **pregled** sa svim redovima iz fajla i kvačicom pored svakog:

| Red | Izgled | Kvačica |
|:--|:--|:--:|
| ispravan | običan | ☑ označen |
| sa greškom (npr. nemoguć datum) | 🟥 crven, razlog u koloni „Napomena“ | ✖ ne može da se uveze |
| već postoji u bazi ili se ponavlja u fajlu | ⬜ siv | ☐ nije označen |
| opština nije na spisku ili je drugačije napisana | 🟨 žut, uz predlog („Sabac“ → „Šabac“?) | ☑ označen |

- Klik na red (ili razmaknica) uključuje i isključuje kvačicu; tu su i **Označi sve / Poništi sve**.
- **Ispravi opštine po predlogu** zamenjuje pogrešno napisane opštine jednim klikom.
- **Uvezi označene (N)** pravi backup i uvozi samo označene redove.
- Redove sa greškom ispravite u fajlu i uvezite ga ponovo. Već uvezeni redovi se tada sami preskaču.

<details>
<summary><b>Šta program razume u tabeli</b></summary>

- **Nazivi kolona** (prvi red; iznad sme da stoji naslov): čitljivi („JMBG / PIB / EBS“,
  „Opština“, „Datum OD“), ćirilični („Општина“, „Датум од“) ili tehnički (`identifikator`, `opstina`).
- **Vrsta identifikatora:** `JMBG` / `PIB` / `EBS` (i `ЈМБГ`…) ili 1 / 0 / 5.
- **Vrsta prometa:** 1 / 2 ili reči („poljoprivredni“, „sekundarne sirovine“).
- **JMBG i telefon kao broj:** Excel briše nulu na početku, a program je vraća prema dužini JMBG-a ili PIB-a.
- **Datumi:** prave datumske ćelije, `01.03.2026`, `01/03/2026`, `2026-03-01`.
- **Iznos:** `15000`, `15.000` ili `15 000`, bez decimala.
- **CSV iz srpskog Excel-a** (windows-1250) se čita ispravno.

Primer CSV-a:

```csv
vrsta_prometa;vrsta_identifikatora;identifikator;ime_naziv;opstina;adresa;email_osobe;telefon;broj_gazdinstva;naziv_gazdinstva;datum;datum_do;iznos_prometa
1;1;0101990710008;Петар Петровић;Нови Сад;Главна 1;;0601234567;;;01.03.2026;05.03.2026;15000
```

</details>

---

## 🔤 Ćirilica i latinica

| | Podržano |
|:--|:--|
| Unos (ime, opština, adresa, gazdinstvo) | ✅ oba pisma, i mešano |
| XML prijava | ✅ UTF-8, prolazi `opps.xsd` |
| PDF i HTML izveštaj | ✅ ćirilični font se nalazi sam |
| Pretraga | ✅ ne zavisi od pisma, kvačica i velikih slova: `sab` = `Šab` = `шаб` |
| Spisak opština | ✅ na ćirilici (po azbuci) ili latinici, prema pismu kojim kucate i dosadašnjim unosima |
| Uvoz iz Excel-a | ✅ ćirilični nazivi kolona i vrednosti |
| **Preslovljavanje postojećih unosa** | ✅ **Alat → Preslovi unose**, na ćirilicu ili latinicu |
| E-pošta | samo latinica (pravilo e-pošte) |

### 🔁 Preslovljavanje

**Alat → Preslovi unose (ćirilica / latinica)** prebacuje već upisane unose u jedno pismo:

1. Izaberete **ćirilicu ili latinicu**, i **samo izabranu godinu** ili **sve godine** podnosioca.
2. Program prikaže **pregled** svake izmene („Sada“ → „Posle“). U bazi se još ništa ne menja.
3. **Preslovi** napravi backup i upiše sve odjednom. Predomislili ste se? **Ctrl+Z**.

Menjaju se samo ime/naziv, opština, adresa i naziv gazdinstva.

> [!WARNING]
> Ćirilica → latinica je uvek tačna. Latinica → ćirilica je tačna samo ako je tekst
> pisan **sa kvačicama**: „Sabac“ postaje „Сабац“, a „Djordje“ postaje „Дјордје“.
> Takva polja su u pregledu **označena žuto**; ispravite ih posle dvoklikom.
> Rimski brojevi („Petra I“) i strane reči sa q, w, x, y („Max“) ostaju na latinici.

> [!NOTE]
> Program sam ne menja pismo onoga što upisujete. Šta upišete, to ide u XML. Ako su
> unosi pisani različito, Statistika „po opštini“ prikazuje *Шабац* i *Šabac* kao dve
> stavke. Posle preslovljavanja to postaje jedna stavka.

---

<a id="backup"></a>

## 💾 Podaci i backup

| Gde | Šta |
|:--|:--|
| `podaci/opps.db` | baza: svi podnosioci, godine i unosi |
| `podaci/backup/` | poslednjih 30 automatskih backup-ova |
| `podaci/opps_generator.log` | dnevnik rada i grešaka |
| `prijave/` | predloženi folder za XML prijave |

Folder `podaci` je pored `.exe` (Windows portable), u `Dokumenti\OPPS Generator` (Windows sa instalacijom), odnosno u `~/Library/Application Support/OPPS Generator` (Mac).
Otvara se preko **Alat → Otvori folder sa podacima**.

**Backup se pravi sam:** pri pokretanju, pri zatvaranju (ako je bilo izmena), pre uvoza,
pre brisanja, pre prenosa starih baza i pre ažuriranja.

**Vraćanje backup-a:** **Datoteka → Vrati backup...** prikazuje sve kopije (datum, zašto je
napravljena, broj unosa). Trenutno stanje se pre vraćanja i samo sačuva, pa se i vraćanje može opozvati.

### ☁️ Backup u OneDrive / Google Drive

**Datoteka → Gde se čuva backup** nudi pronađene foldere **OneDrive, Google Drive, iCloud Drive
i Dropbox**, ili bilo koji drugi folder (USB, mrežni disk). Tada se svaki backup pravi lokalno
**i** kopira u `<folder>/OPPS Generator backup/`.

Program se ne prijavljuje na te servise. Kopira u njihov folder, a njihova aplikacija šalje
fajl na internet. Ako kopiranje ne uspe (npr. USB nije ubačen), program to javi pri sledećem pokretanju.

<details>
<summary><b>Kako se vraća backup</b></summary>

1. Zatvorite program.
2. Izaberite fajl iz `podaci/backup/` (ili iz cloud foldera) i preimenujte ga u `opps.db`.
3. Zamenite njime `podaci/opps.db` i pokrenite program.

</details>

> [!WARNING]
> Program je za **jednog korisnika na jednom računaru**. Bazu ne držite na deljenom
> mrežnom disku i ne otvarajte program dva puta istovremeno.

---

## ⌨️ Prečice

| Prečica | Radnja | Prečica | Radnja |
|:--|:--|:--|:--|
| `Ctrl+N` | novi unos | `Ctrl+F` | pretraga |
| `Ctrl+D` | obriši unos | `Ctrl+Z` / `Ctrl+Y` | poništi / ponovi |
| `Ctrl+G` | napravi XML prijavu | `Enter` (u formi) | sledeće polje |
| `Ctrl+P` | podnosioci | `F1` | o aplikaciji |

Na Mac-u radi i `Cmd` umesto `Ctrl` za poništi/ponovi.

---

<a id="pomoc"></a>

## ❓ Rešavanje problema

| Problem | Rešenje |
|:--|:--|
| „Nije pronađena zvanična šema opps.xsd“ | stavite `opps.xsd` pored programa |
| Ne vidim stare podatke | **Alat → Prenesi staru bazu** i izaberite `baza_GGGG.db` |
| Ne vidim unose | proverite podnosioca i godinu, i da li je uključen filter (narandžasta poruka gore desno) |
| XML nije napravljen | pročitajte spisak grešaka, ispravite unose (dvoklik) i probajte ponovo |
| Uvoz iz Excel-a: „nedostaje kolona“ | prvi red mora imati nazive kolona; krenite od praznog šablona |
| Backup u OneDrive ne uspeva | proverite da li je njihova aplikacija pokrenuta; ponovo izaberite folder |
| „Provera nije uspela“ (nova verzija) | poruka navodi razlog; „Da“ otvara stranicu sa verzijama u pregledaču |
| Mac: prazan crn prozor (iz izvornog koda) | koristite Python sa python.org, ne sistemski |
| Neočekivana greška | detalji su u `podaci/opps_generator.log` |

---

<details>
<summary><h2>🛠️ Za programere</h2></summary>

### Pokretanje iz izvornog koda

Potreban je **Python 3.10+** sa [python.org](https://www.python.org/downloads/). Na Mac-u sistemski
Python ima stari Tk 8.5, koji prikazuje prazan prozor.

```bash
pip install -r requirements.txt
python opps_generator_gui.py
```

### Struktura

```
OPPSS-test/
├── opps_generator_gui.py     # ulazna tačka (--samotest za proveru spakovanog programa)
├── controller.py             # poslovna logika (Controller, UndoStack)
├── opps.xsd                  # zvanična šema Poreske uprave
├── model/
│   ├── verzija.py            # broj verzije (mora da odgovara tagu)
│   ├── database.py           # SQLite, uvoz, backup, prenos starih baza
│   ├── validacije.py         # pravila polja, JMBG/PIB, datumi
│   ├── xml_generator.py      # XML po opps.xsd, HTML/PDF izveštaj
│   ├── excel.py              # uvoz/izvoz .xlsx/.xls, šablon
│   ├── pismo.py              # ćirilica ↔ latinica, ključ pretrage
│   ├── opstine.py            # opštine i gradovi Srbije
│   ├── backup_lokacije.py    # OneDrive / Google Drive / iCloud / Dropbox
│   ├── azuriranje.py         # provera nove verzije i automatsko ažuriranje
│   └── putanje.py            # gde su podaci, backup, log, šema
├── view/                     # glavni prozor, dijalozi, kalendar
├── tests/test_v17.py         # testovi
├── ikone/                    # ikonica programa (izvor.png → alati/pripremi_ikonu.py)
├── installer/opps.iss        # Windows installer (Inno Setup)
├── NAPRAVI_EXE.bat           # .exe na Windows-u jednim dvoklikom
└── STATUS.md                 # dnevnik projekta: urađeno i planirano
```

### Testovi

```bash
python -m unittest discover -s tests -v
```

Testovi rade u privremenom folderu (`OPPS_PODACI`) i ne diraju prave podatke.

### Objavljivanje nove verzije

```bash
# 1. model/verzija.py → VERZIJA = "17.7"; dopuniti CHANGELOG.md i STATUS.md
git commit -am "v17.4: ..."
git tag v17.4
git push origin main v17.4
```

GitHub Actions proveri da tag odgovara `VERZIJA`, pokrene testove, napravi Windows `.exe`
(64/32) i Mac aplikacije (M/Intel), pokrene samoproveru svake i objavi **Release**.
Običan push na `main` pokreće samo testove.

### Nova verzija šeme

Novu `opps.xsd` stavite pored programa (ima prednost nad spakovanom) i pokrenite testove.
Ako se promene nazivi ili redosled polja, menja se `POLJA_PROMETA` u `model/xml_generator.py`.

### Pravljenje `.exe` ručno

Na Windows-u dvoklik na **`NAPRAVI_EXE.bat`**. Detalji su u [kreiranje_exe_uputstvo.txt](kreiranje_exe_uputstvo.txt).

</details>

---

<div align="center">

📖 [CHANGELOG](CHANGELOG.md) · 🗂️ [STATUS projekta](STATUS.md) · 📘 [Zvanično uputstvo Poreske uprave za ePorezi (PDF)](KorisnikouputstvoOPPSS.pdf)

<sub><b>Autor: Milan Janković</b> · © 2026 Milan Janković. Sva prava zadržana. (<a href="LICENSE">uslovi</a>) · Verzija 17.6</sub>

</div>
