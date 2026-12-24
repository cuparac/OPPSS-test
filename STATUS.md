# STATUS — OPPS Generator

Dnevnik projekta: dokle se stiglo, šta je planirano i šta je odlučeno.
Ažurira se uz svaku verziju.

**Poslednje ažuriranje:** 25.12.2026.
**Trenutna verzija:** 17.7.3 (`model/verzija.py`)
**GitHub:** https://github.com/cuparac/OPPSS-test (javni repo)
**Glavna grana:** `main` (= v17). Grane `v16` i `v15` ostaju kao istorija.
**Radni folder na Mac-u:** `~/Desktop/OPPSS/OPPSS-test` (git). Stari folder
`~/Desktop/OPPSS/v17` je samo arhiva (`~/Desktop/OPPSS/arhiva/`).

---

## Gde se šta nalazi

| Šta | Gde |
|---|---|
| Kod | ovaj repo, grana `main` |
| Gotovi programi | GitHub → Releases (Windows installer i portable .exe 64/32/ARM64, Mac M čip / Intel) |
| Build | `.github/workflows/napravi-exe.yml` (tag `vX.Y` → Release) |
| Podaci korisnika | Windows portable: `podaci/` pored .exe · Windows instaliran: `Dokumenti\OPPS Generator` · Mac: `~/Library/Application Support/OPPS Generator` · izvorni kod: `podaci/` u projektu |
| Testovi | `python -m unittest discover -s tests -v` |
| Samoprovera spakovanog programa | `program --samotest izlaz.txt` |

Pravi podaci (baza, backup, log) se **nikad** ne šalju na GitHub (`.gitignore`).

---

## Urađeno

### 17.0 (03.12.2026)
- XML po zvaničnoj šemi `opps.xsd` (v16 je pravio XML koji portal ne prihvata)
- jedna baza, podnosioci sa svojim godinama, prenos starih `baza_GGGG.db`
- jasne poruke o greškama, 30 backup-ova, ispravljeni undo/redo i uvoz
- pravila polja: e-pošta osobe nije obavezna, gazdinstvo je uslovno

### 17.1–17.2 (03.12.2026)
- Windows `.exe` 64/32-bit, `NAPRAVI_EXE.bat`, samoprovera `--samotest`
- Mac aplikacija za Apple M čip i Intel (macOS 10.15+)
- GitHub Release sa direktnim skidanjem
- CSV iz Excel-a (windows-1250, `1.000`), datum kao 8 cifara, Poništi/Ponovi u meniju

### 17.3 (04.12.2026)
- uvoz iz Excel-a (.xlsx/.xls) i CSV-a, izvoz u Excel, prazan šablon
- backup i u OneDrive / Google Drive / iCloud / Dropbox / drugi folder (po izboru)
- spisak svih opština Srbije u formi (filtriranje dok se kuca)
- provera nove verzije (GitHub Releases, jednom dnevno)
- klizač u Statistici
- Mac podaci u Application Support (automatski prenos iz Documents)
- CI: push na main = samo testovi, tag = build + Release; tag mora = VERZIJA

### 17.4 (04.12.2026)
- preslovljavanje unosa na ćirilicu/latinicu (pregled, backup, Ctrl+Z, upozorenje za latinicu bez kvačica)
- opštine na ćirilici (po azbuci), pretraga bez obzira na pismo, ćirilična Excel zaglavlja
- novi moderan README

### 17.5 (04.12.2026) — posle probe
- ispravljeno: izmena unosa (prazna vrsta/identifikator), JMBG→PIB više ne briše cifre,
  provera nove verzije u .exe/.app (certifi), napredni filteri (dugmad van prozora),
  klizač Statistike kad sve staje
- novo: podrazumevano Sekundarne sirovine + JMBG, strelice bez menija, predlozi opština
  dok se kuca, „Dodaj kao novi“ prvo, uvoz sa pregledom i kvačicama (+ provera opština),
  Windows ARM64

### 17.6 (04.12.2026)
- autor i autorska prava (O aplikaciji, .exe svojstva, Mac Get Info, README, LICENSE)
- Ctrl+Z vraća „Obriši sve“
- posle prepisa po JMBG-u kursor na Datum OD

### 17.7 (05.12.2026)
- Windows installer (Inno Setup, onedir — brže pokretanje) odvojeno od portable .exe
- automatsko ažuriranje (SHA-256, backup, isto ime .exe; installer tiho; Mac skripta)
- vraćanje backup-a, pregled po osobi (JMBG), pamćenje prozora i kolona, nova ikonica
- forma: novi unos ostaje otvoren (kursor na JMBG), izmena se zatvara

### 17.7.1 (05.12.2026)
- nova ikonica korisnika (ikone/izvor.png), Windows fajlovi nazvani `OPPS_Generator_v17_Windows_…` (17.7 → 17.7.1 ručno, posle toga automatski)

### 17.7.2 (05.12.2026)
- O aplikaciji: prozor sa ikonicom (autor → sličica → autorska prava), bez tehničkih podataka
- proba automatskog ažuriranja 17.7.1 → 17.7.2

### 17.7.3 (25.12.2026)
- novi izgled: forma u jednoj koloni, brza pretraga, desni klik, teme (`view/tema.py`)
- testovi koriste jedan glavni prozor (Tk 9 na Mac-u pada kad se gasi i pravi ponovo)

---

## Planirano / ideje

| Stavka | Status |
|---|---|
| Ispravka već predate prijave (`IspravkaObavestenja`) | kasnije — ispravka sadrži SVE unose i zamenjuje staru u celosti; ID prijave je broj (JBIPKojaSeMenja) |
| Zaštita ličnih podataka (šifrovanje diska, lozinka programa) | objašnjeno, čeka odluku |
| CLI verzija nad `model/` paketom | nije potrebno za sada |
| Potpisivanje .exe / Mac aplikacije sertifikatom | **ne** — preskupo za ličnu upotrebu; ima smisla samo ako se program prodaje |

---

## Odluke

- **Autor i vlasnik: Milan Janković, sva prava zadržana** (ranije je README navodio MIT licencu — zamenjeno 17.6).

- **Windows: dve odvojene verzije** — portable (onefile, kao do sada) i installer.
  Portable je spor pri pokretanju zbog raspakivanja + Defender-a; to se ne može popraviti
  bez instalacije. Instalirana verzija prepoznaje se po `instalirano.txt` pored .exe.
- **Ažuriranje ne radi bez SHA-256** (GitHub `digest` ili `SHA256SUMS.txt` u izdanju).

- **Repo ostaje javni**: provera nove verzije i skidanje iz Release-a rade bez prijave.
  Ako repo postane privatan, provera nove verzije prestaje da radi (ćuti).
- **Mac aplikacija ne čuva podatke u sebi** (kvari potpis, podaci nestaju pri
  zameni verzije) — koristi Application Support.
- **Backup u cloud ide preko foldera** koji OneDrive/Google Drive već sinhronizuju,
  bez prijave na njihove servise iz programa.

---

## Kako se objavljuje nova verzija

1. `model/verzija.py` → nova `VERZIJA`; dopuniti CHANGELOG.md i ovaj fajl.
2. `python -m unittest discover -s tests -v`
3. `git commit` → `git tag vX.Y` → `git push origin main vX.Y`
4. GitHub Actions napravi i proveri sve verzije i objavi Release (~10 min).
