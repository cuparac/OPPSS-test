# CHANGELOG

Sve značajne izmene OPPSS Generatora su dokumentovane u ovom fajlu.

---

## [17.7.3] — 2026-12-25

### Novo
- **Forma za unos u jednoj koloni**, podeljena na „Osoba“, „Promet“ i „Gazdinstvo“. Kursor
  je odmah na broju (JMBG). Gazdinstvo je sklopljeno i samo se otvara za poljoprivredne
  proizvode ili kad ima podataka.
- **Brza pretraga iznad tabele** po imenu, JMBG-u i opštini (Ctrl+F), dok kucate.
  Dosadašnji prozor za pretragu je u meniju Alat → Detaljna pretraga.
- **Desni klik na unos:** Novi unos za ovu osobu, Dupliraj unos, Svi unosi ove osobe,
  Prikaži samo ovu osobu, Kopiraj ceo red (za Excel).
- Izabrana svetla ili tamna tema se pamti.

### Izmenjeno
- Glavni prozor: istaknuta dugmad „Dodaj unos“ i „Napravi XML prijavu“, iznosi poravnati
  desno, redovi naizmenično obojeni, drugi datum se vidi samo kad se razlikuje.
- „Obriši SVE“ je samo u meniju Unos, da se ne klikne greškom.
- Dugmad za strane se vide samo kad ima više od 100 unosa.

### Ispravljeno
- Pri izmeni unosa, prolazak kroz polje JMBG je mogao da zameni ime i adresu podacima iz
  novijeg unosa iste osobe.
- „Kopiraj identifikator“ je gubio nulu na početku JMBG-a.

---

## [17.7.2] — 2026-12-05

### Izmenjeno
- **O aplikaciji:** novi prozor sa ikonicom programa — naziv i verzija, opis, autor,
  ispod sličica, a ispod nje autorska prava. Uklonjeni su tehnički podaci (baza, šema,
  Python, platforma).
- Ovo je i prva verzija koja stiže **automatskim ažuriranjem** (iz 17.7.1).

---

## [17.7.1] — 2026-12-05

### Izmenjeno
- **Nova ikonica** (MJ · OPPSS Generator, autor Milan Janković) — u prozoru, na .exe,
  installer-u i Mac aplikaciji. Napomena: Windows pamti ikonice po imenu fajla; pošto
  Windows fajlovi sada imaju novo ime, nova ikonica se vidi odmah.
- **Windows fajlovi u nazivu imaju „Windows“**, kao što Mac fajlovi imaju „Mac“:
  `OPPS_Generator_v17_Windows_64bit.exe` (portable) i
  `OPPS_Generator_v17_Windows_Setup_64bit.exe` (sa instalacijom); isto za 32bit i ARM64.
- Verzija 17.7 zbog promene naziva ne može sama da pređe na 17.7.1 — 17.7.1 se skida
  ručno (jednom). Od 17.7.1 dalje automatsko ažuriranje radi.

---

## [17.7] — 2026-12-05

### Novo
- **Windows verzija sa instalacijom** (`OPPS_Generator_v17_Setup_….exe`), odvojena od
  portable verzije koja ostaje kao do sada. Pokreće se znatno brže, ima prečicu u Start
  meniju, ne traži administratora, a podaci su u `Dokumenti\OPPS Generator` (ostaju i
  posle deinstalacije). Prenos podataka iz portable verzije: Alat → Prenesi podatke iz
  portable verzije (ponudi se i sam pri prvom pokretanju).
- **Automatsko ažuriranje:** kad izađe nova verzija, program pokaže šta je novo i na
  „Ažuriraj sada“ sam je skine, proveri (SHA-256), napravi backup, zatvori se i pokrene
  novu. Portable `.exe` zadržava isto ime i mesto, a stari se briše. Pomoć → Proveri i
  ažuriraj program.
- **Vraćanje backup-a:** Datoteka → Vrati backup (spisak sa datumom, razlogom i brojem
  unosa; trenutno stanje se pre toga sačuva).
- **Pregled po osobi:** Alat → Pregled po osobi — zbir po JMBG-u (ne po imenu, jer više
  osoba može imati isto ime), broj unosa, prvi/poslednji datum, upozorenje kad je ista
  osoba upisana pod različitim imenima, svi unosi te osobe, izvoz u Excel.
- **Program pamti veličinu i položaj prozora i širine kolona tabele.**
- **Nova ikonica** programa (prozor, .exe, Mac aplikacija, installer).

### Ispravljeno
- Izmena postojećeg unosa: posle „Sačuvaj“ forma se zatvara (ranije je ostajala otvorena
  i nova osoba ukucana u nju bi prepisala izmenjeni unos).
- Novi unos: posle „Sačuvaj“ forma ostaje otvorena, prikaže zelenu potvrdu i kursor je
  na JMBG-u za sledeću osobu.

---

## [17.6] — 2026-12-04

### Novo
- **Autor i autorska prava:** „O aplikaciji“ prikazuje *Autor: Milan Janković* i
  *© 2026 Milan Janković. Sva prava zadržana.* Isto piše u svojstvima `.exe`
  fajla (desni klik → Properties → Details), u Mac aplikaciji (Get Info) i u
  README-u. Dodat fajl `LICENSE` (sva prava zadržana) umesto ranije navedene MIT licence.
- **Brisanje svih unosa može da se poništi** (Ctrl+Z / Unos → Poništi) dok je
  program otvoren. Backup pre brisanja ostaje kao i do sada.
- **Kursor na Datum OD posle prepisa:** kad se ukuca JMBG koji već postoji i
  podaci se sami popune, kursor prelazi na Datum OD (ostaju samo datumi i iznos).

---

## [17.5] — 2026-12-04

Izmene posle probe programa.

### Ispravljeno
- **Izmena unosa:** Vrsta prometa i Identifikator su bili prazni i morali su
  ponovo da se biraju. Sada su popunjeni onim što je sačuvano.
- **Promena JMBG → PIB više ne briše cifre.** Ranije je greškom izabran PIB
  odsecao JMBG na 9 cifara. Sada broj ostaje, a označi se crveno dok se ne
  vrati tip ili ispravi broj.
- **Provera nove verzije u .exe/.app:** spakovana aplikacija nije imala
  sertifikate za https, pa je provera uvek javljala grešku. Sertifikati
  (`certifi`) se sada pakuju. Poruka navodi tačan razlog i nudi otvaranje
  stranice sa verzijama. Samoprovera na GitHub-u proverava i ovo.
- **Napredni filteri:** dugmad „Primeni filter“ i „Očisti filter“ bila su
  ispod ivice prozora. Prozor je sada veličine sadržaja, a Enter primenjuje
  filter. Opština se poredi bez obzira na pismo i kvačice.
- **Statistika:** kad sve staje u prozor, nema klizača i točkić ne pomera sadržaj.

### Novo
- **Podrazumevano za novi unos:** Vrsta prometa = Sekundarne sirovine,
  Identifikator = JMBG.
- **Strelice gore/dole** u poljima Vrsta prometa i Identifikator samo menjaju
  izbor, bez otvaranja padajućeg menija.
- **Opština: predlozi se otvaraju sami dok se kuca**, bez prekidanja kucanja.
  ↓/↑ biraju, Enter ili Tab upisuju i prelaze na sledeće polje, Esc zatvara.
  Bez izbora ostaje tačno ono što je ukucano.
- **Duplikat:** prvo i podrazumevano dugme je „Dodaj kao novi“.
- **Uvoz sa pregledom** (Excel, CSV i XML). Pre uvoza se prikazuju svi redovi
  sa kvačicom:
  - ispravni su označeni
  - redovi sa greškom su crveni i ne mogu da se označe
  - redovi koji već postoje u bazi ili se ponavljaju u fajlu nisu označeni
  - opština koje nema na spisku je žuta, uz predlog („Sabac“ → „Šabac“,
    „Novi Sat“ → „Novi Sad“), i dugme „Ispravi opštine po predlogu“
  - Označi sve / Poništi sve, brojač i „Uvezi označene (N)“

  Pravilo „sve ili ništa“ je zamenjeno: redovi sa greškom se ne uvoze, ostali mogu.
- **Windows ARM64** (`OPPS_Generator_v17_ARM64.exe`) za Windows 11 na ARM
  procesoru (Snapdragon, Surface Pro X). Pravi se i proverava na pravom ARM
  računaru na GitHub-u.

---

## [17.4] — 2026-12-04

### Novo
- **Preslovljavanje unosa na ćirilicu ili latinicu** (Alat → Preslovi unose).
  - Pre primene se prikazuje pregled svih izmena („Sada“ → „Posle“), za izabranu
    godinu ili sve godine podnosioca.
  - Menjaju se ime/naziv, opština, adresa i naziv gazdinstva; JMBG, telefon,
    datumi, iznos i e-pošta se ne diraju.
  - Pravi se backup, sve ide u jednoj transakciji i može da se poništi (Ctrl+Z).
  - Latinica bez kvačica („Sabac“) se označi žuto, jer se preslovljava doslovno.
  - Rimski brojevi („Petra I“) i reči sa q, w, x, y („Max“) ostaju na latinici;
    „ЉУБОВИЈА“ postaje „LJUBOVIJA“.
- **Ćirilica:** spisak opština i na ćirilici (po azbuci). Pismo spiska prati
  dosadašnje unose i pismo kojim se kuca.
- **Pretraga bez obzira na pismo, kvačice i velika slova:** `sab` = `Šab` = `шаб`
  (ranije „шабац“ nije nalazio „Шабац“).
- Uvoz iz Excel-a razume ćirilične nazive kolona i vrednosti (`Општина`, `ЈМБГ`, `пољопривредни`).
- Novi README.

---

## [17.3] — 2026-12-04

### Novo
- **Uvoz iz Excel-a** (`.xlsx` preko openpyxl, stari `.xls` preko xlrd) i iz CSV-a
  istim menijem (Datoteka → Uvoz iz Excel-a ili CSV-a). Nazivi kolona mogu biti
  čitljivi ili tehnički; zaglavlje se traži u prvih 10 redova; prazni redovi se
  preskaču. Nula na početku JMBG/PIB-a i telefona se vraća ako ju je Excel
  obrisao; datumske ćelije i brojevi `15000.0` se pravilno čitaju; vrsta
  identifikatora može biti `JMBG`/`PIB`/`EBS`.
- **Izvoz u Excel (.xlsx)** i **prazan Excel šablon** sa listom „Uputstvo“ i primerom.
- **Backup van računara po izboru:** OneDrive, Google Drive, iCloud Drive, Dropbox
  (sami se pronalaze) ili bilo koji folder. Lokalni backup ostaje uvek. Greška pri
  kopiranju se prijavljuje pri sledećem pokretanju. Backup i pri zatvaranju, ako
  je bilo izmena.
- **Spisak svih opština u Srbiji** (201: opštine, gradovi, gradske opštine,
  Kosovo i Metohija) u formi, sa filtriranjem dok se kuca, bez obzira na kvačice;
  najčešće korišćene opštine su na vrhu.
- **Provera nove verzije** na GitHub Releases, jednom dnevno u pozadini, bez
  slanja ikakvih podataka; ručno: Pomoć → Proveri da li postoji nova verzija.
- Broj verzije na jednom mestu (`model/verzija.py`), u naslovu prozora i u
  „O aplikaciji“.

### Izmene
- **Mac:** podaci se čuvaju u `~/Library/Application Support/OPPS Generator`
  umesto u `Documents`. Postojeći podaci iz 17.2 se pri prvom pokretanju
  kopiraju; stari folder ostaje netaknut, uz belešku.
- Statistika ima klizač i dugme Zatvori; iznosi sa razdvajanjem hiljada.
- GitHub: `main` je glavna grana. Push na `main` pokreće samo testove; tag
  verzije pokreće build, samoproveru i Release (pre su se build-ovi pokretali
  dva puta kad se pošalju i grana i tag). Tag mora da odgovara `VERZIJA`.
- Samoprovera `.exe`/`.app` proverava i Excel (openpyxl, xlrd).

---

## [17.0] — 2026-12-03

Verzija pripremljena za upotrebu kao glavni program za unos. Nastala posle
pregleda v16, u kome je utvrđeno da XML iz v16 ne prolazi zvaničnu šemu.

### Posle probe na Mac-u (2026-12-03)
- **Mac aplikacija za Apple M čip (arm64) i za Intel (macOS 10.15+)** u Release-u; podaci u
  `Documents/OPPS Generator`.
- **GitHub Release:** na oznaku verzije (npr. `v17.0`) GitHub objavi oba `.exe`
  za direktno skidanje, tek posle testova i samoprovere.
- **Samoprovera `.exe`** (`--samotest`): proverava spakovanu šemu, XML, PDF i
  prozor. GitHub build i `NAPRAVI_EXE.bat` je pokreću nad gotovim `.exe`.
- **CSV iz Excel-a**: čita se i windows-1250 (srpski Excel na Windows-u);
  iznos `1.000` / `1 000` se prihvata; za JMBG od 12 cifara objašnjenje da je
  Excel obrisao početnu nulu.
- `.exe` bez konzole više ne pokušava da piše log na nepostojeći izlaz.
- **`NAPRAVI_EXE.bat`** — .exe za Windows jednim dvoklikom (32- ili 64-bitni,
  prema instaliranom Pythonu); uputstvo za .exe prepravljeno.
- Dugmad na dnu glavnog prozora i prozora sa greškama više ne ispadaju van
  prozora; kolona Iznos staje u tabelu.
- **Unos → Poništi / Ponovi** u meniju (pre samo prečica); na Mac-u i Cmd+Z.
- Datum se prihvata i kao 8 cifara (`01052025`), npr. kad se nalepi.
- Prepis podataka po JMBG-u radi i kad se broj nalepi ili se pređe na
  sledeće polje, i ne prepisuje ponovo (ne briše ručne ispravke).

### XML prijava
- **XML po zvaničnoj šemi `opps.xsd`.** Ugrađena šema u v16 nije bila
  zvanična, pa je program pravio XML koji portal ne bi prihvatio. Ispravljeni
  su nazivi elemenata (`IdentifikatorIzvrsiocaPrometa`, `ImePrezimeNaziv`,
  `OpstinaPrebivalista`, `ElektronskaAdresa`, `BrojPoljoprivrednogGazdinstva`,
  `NazivPoljoprivrednogGazdinstva`, `DatumOd`) i redosled (`IznosPrometa` pre
  datuma). Dodat je obavezan `RedniBroj`.
- **Prazna neobavezna polja se izostavljaju.** Šema ne dozvoljava prazna polja,
  a v16 je uvek slao prazna polja gazdinstva.
- **Provera protiv `opps.xsd` iz fajla**, umesto ugrađene kopije. Bez šeme XML
  se ne pravi.
- **Greške po unosu i polju**, npr. „Unos br. 3 (Petar Petrović): Datum OD nije
  ispravan“, umesto „XML ne prolazi XSD validaciju“. XML se ne snima dok sve
  nije ispravno.
- XML ima UTF-8 deklaraciju. Ime fajla sadrži podnosioca i godinu, a program
  uvek pita gde da se snimi, uz predlog foldera `prijave/` (v16 je dugmetom
  tiho pisao u trenutni folder).

### Podnosioci i godine
- **Jedna baza** `podaci/opps.db` umesto posebnog fajla za svaku godinu.
- **Svaki podnosilac ima svoje godine.** Na vrhu prozora se bira podnosilac,
  a zatim njegova godina. Dodato je „+ Nova godina“ i uklanjanje prazne godine.
  Unosi su vezani za podnosioca i godinu.
- Program pamti poslednji izbor i ne otvara automatski novu kalendarsku godinu.
- Ukinut je koncept „aktivnog“ podnosioca.
- **Prenos starih baza** `baza_GGGG.db`: nudi se automatski ili preko menija.
  Podnosioci se spajaju po PIB/JMBG, a stari fajlovi se ne menjaju.

### Validacija (usklađena sa šemom i portalom)
- E-pošta izvršioca prometa nije obavezna. Ako je uneta, proverava se po
  šablonu iz šeme.
- Broj i naziv gazdinstva nisu obavezni.
- E-pošta podnosioca je obavezna.
- **Datumi se stvarno proveravaju.** v16 je prihvatao `31/02/2026` i
  `45/13/2026`. Datumi moraju biti i u izabranoj godini.
- Dodata provera kontrolne cifre PIB-a (upozorenje). JMBG i PIB sa
  neispravnom kontrolnom cifrom daju upozorenje i čuvaju se samo uz potvrdu.
- Provera dužine polja (255, odnosno 2000 znakova za naziv gazdinstva).
- `validan_jmbg` više ne baca izuzetak za kraće unose. Ranije je zbog toga
  čuvanje podnosioca tiho pucalo.

### Ispravljene greške iz v16
- **Undo posle promene godine brisao je tuđi unos.** Undo stek se sada prazni
  pri promeni podnosioca ili godine, a operacije čuvaju pun red sa istim id-jem.
- **Undo/redo brisanja nije radio** (vraćeni unos dobijao je novi id).
- **„Zameni“ kod duplikata nije moglo da se poništi.** Sada je to jedna
  transakcija i može da se poništi.
- **Uvoz CSV-a upisivao je loše redove** i prijavljivao „uvezeno 0“. Sada se
  sve proverava, a ako je ijedan red loš, ne uvozi se ništa. Ponovni uvoz ne
  pravi duplikate.
- **Uvoz XML-a upisivao je `None`.** Svaki uvoz pravio je i novog podnosioca.
  Sada se uvozi zvanični format (i stari iz v16) u izabranog podnosioca i
  godinu, uz iste provere kao CSV.
- **Prevlačenje fajla (drag & drop) nikad nije radilo** i uklonjeno je. Zamena
  je meni „Uvezi XML prijavu“.
- **Čuvao se samo jedan backup**, prepisivan pri svakom pokretanju. Sada se
  čuva poslednjih 30 (SQLite backup API), uz automatski backup pre uvoza,
  brisanja i prenosa.
- **Baza, backup i log tražili su se u trenutnom folderu.** Kad se program
  pokrene iz prečice, otvarala se prazna baza. Sada su u `podaci/` pored
  programa.
- **Neuhvaćene greške** (npr. pri generisanju XML-a) samo su se ispisivale u
  konzolu. Sada se prikazuju korisniku i upisuju u log.
- **Sortiranje je sortiralo samo trenutnu stranu** od 100 unosa. Sada sortiranje
  i filter važe za sve unose. Uključen filter se jasno prikazuje.
- Grupne operacije (uvoz, prenos, zamena) izvršavaju se u transakciji: cele ili
  nikako.

### Ostalo
- Ulazna tačka je `opps_generator_gui.py`.
- CLI verzija nije prebačena u v17.
- JSON migracija (verzije pre v13) je uklonjena.
- Testovi u projektu: `tests/test_v17.py` (24 testa, uključujući proveru XML-a
  protiv zvanične šeme i unos kroz pravi prozor).

---

## [16.0] — 2026-10-07

### Arhitektura
- **MVC refaktoring** — monolitni `gui.py` (2008 linija) razdvojen na tri sloja:
  - `model/` — baza, validacije, XML/HTML/PDF generator (bez GUI zavisnosti)
  - `view/` — GUI komponente (prozori, dijalozi, widget-i)
  - `controller.py` — business logika koja povezuje Model i View
- **Entry point** — `opps_generator_gui_v16.py`

### Ispravke
- **Naslov prozora** — prikazivao je v15.3, sada v16
- **Dijalog O aplikaciji** — prikazivao je v15.7, sada v16
- **Prvi podnosilac na praznoj bazi** — na praznoj bazi nije bilo načina da se
  napravi prvi podnosilac (dugme „+ Novi" je bilo uklonjeno, a „Sacuvaj" je
  odbijao sa „Nije izabran podnosioc"), pa generisanje XML prijave nije moglo da
  se završi. Vraćena dugmad „+ Novi" i „Aktivan"; „Sacuvaj" na praznoj bazi
  kreira prvog podnosioca i postavlja ga kao aktivnog
- **Id podnosioca se ponovo koristi** posle brisanja (AUTOINCREMENT je čuvao
  najveći ikad upotrebljeni broj)
- **Brisanje aktivnog podnosioca** — prvi preostali preuzima aktivnost
- **Prozor za duplikat sa tri jasne opcije** — umesto sistemskog dijaloga sa
  dugmadima Yes/No/Cancel (koja ne govore šta znače): „Zameni", „Dodaj kao novi",
  „Ne snimaj". Kod duplikata se forma popunjava podacima postojećeg unosa
- **Uklonjeno UNIQUE ograničenje** na (identifikator, datum, godina) da bi
  „Dodaj kao novi" mogao da radi; postojeća baza se automatski migrira
- **Upozorenje na različite podatke istog identifikatora** — ista osoba treba da
  ima iste podatke u svim unosima tokom godine. Ako se opština, adresa, ime,
  telefon ili gazdinstvo razlikuju među unosima sa istim JMBG/PIB/EBS, pri
  kucanju tog identifikatora prikazuje se upozorenje sa svim pronađenim
  vrednostima i brojem pojavljivanja. Datumi i iznos se ne proveravaju
- **Enter potvrđuje u prozoru za duplikat** — u prozoru sa opcijama radilo je samo
  Space (podrazumevano ponašanje Tk dugmeta). Sada Enter potvrđuje izabrano dugme,
  strelice gore/dole (i Tab / Shift+Tab) prelaze između opcija u krug, Escape
  odustaje; izabrano dugme je podebljano
- **Enter prelazi na sledeće polje** — ranije je Enter odmah snimao unos, pa je
  pritisnut na pola forme prikazivao „Popunite sva obavezna polja!". Sada Enter
  ide na sledeće polje (kao Tab), a snimanje je na dugmetu „Sačuvaj"
- **Prepis podataka kod ponovnog unosa istog JMBG/PIB/EBS** — čim se ukuca ceo
  identifikator, ostali podaci (ime/naziv, opština, adresa, e-pošta, telefon,
  gazdinstvo, vrste) prepisuju se iz poslednjeg unosa sa tim identifikatorom;
  **datumi i iznos se ne prepisuju** (unose se za novi period). Poruka:
  „↻ Podaci prepisani iz prethodnog unosa"
- **Broj telefona prima samo cifre** — u polje telefona nije moglo da se ukuca
  slovo, ali se sadržaj polja čuvao samo `strip`-ovan, pa je „060abc111" mogao da
  uđe u bazu. Sada polje odbija slova odmah pri kucanju (dozvoljeni su cifre,
  razmak, `+`, `-` i `/`), a pri snimanju se zadržavaju samo cifre. Unos bez
  cifara ili van opsega 6–15 cifara se odbija sa porukom. Isto važi i za formu
  podnosioca. Kursor ostaje na mestu gde je kucano, ne skače na kraj polja.
  Normalizacija je ugrađena i u DB sloj (`dodaj_osobu`, `izmeni_osobu`,
  `dodaj_podnosioca`, `sacuvaj_podnosioca`) i u CLI, jer CSV uvoz i CLI ne
  prolaze kroz GUI polje — tako telefon bez cifara ne može da uđe u bazu ni
  jednim putem.
- **PDF izveštaj prikazuje ćirilicu** — PDF je koristio ReportLab-ov ugrađeni
  `Helvetica`, koji nema ćirilične glifove, pa su se ćirilična imena i opštine
  ispisivala kao crni kvadratići (`■■■■■`). Latinica sa dijakriticima (č, ć, š,
  ž, đ) je prolazila, pa se defekt lako prečutao. Sada se registruje sistemski
  font sa punom ćirilicom (DejaVu / Liberation / Noto na Linuxu; Arial / Tahoma /
  Verdana / Calibri na Windowsu; Arial na macOS-u) i primenjuje na naslov,
  statistiku i tabelu. Ako font nije nađen, generisanje se ne prekida — ispisuje
  se upozorenje u log i koristi Helvetica.
- **CLI više ne puca nad bazom koju je napravio GUI** — CLI je imao svoju kopiju
  klase `Database` sa starom strukturom tabele `podnosioc` (kolona `godina` kao
  ključ), dok GUI koristi novu (`id`, `naziv`, `aktivan`). Pošto obe verzije dele
  isti fajl `baza_<godina>.db`, CLI je nad bazom koju je napravio GUI pucao sa
  `sqlite3.OperationalError: no such column: godina` već pri pokretanju. Sada CLI
  ima istu strukturu kao GUI i istu automatsku migraciju starih baza, pa radi u
  oba smera (GUI→CLI i CLI→GUI), uključujući više podnosioca, aktivnog
  podnosioca i ponovni upis bez duplikata.
- **CLI unos ne zadržava prethodne vrednosti** — forma podnosioca i forma unosa
  nudile su stare vrednosti u zagradama (`Telefon [0601112223]:`) i prazan Enter
  ih je zadržavao, pa je bilo lako nenamerno snimiti pogrešan telefon ili JMBG
  od prethodnog podnosioca. Sada se sve unosi ispočetka; polja se ne popunjavaju
  ranijim vrednostima.
- **CLI briše ekran pri svakom izboru** — ispis se više ne nagomilava u cmd
  prozoru: pre glavnog menija i posle svakog izabranog koraka ekran se čisti
  (`cls` na Windowsu, `clear` na Linuxu/macOS), pa svaki korak izgleda kao da se
  otvara novi prozor. Pri vrhu stoji koji je korak izabran.
- **CLI jasno ispisuje šta je koji broj** — umesto `Izaberite 0, 1 ili 5` sada
  stoji spisak: `0 - PIB (9 cifara)`, `1 - JMBG (13 cifara)`, `5 - EBS (9
  cifara)`, a posle izbora ispisuje se i `Izabrano: PIB`. Isto i za vrstu
  prometa. Poruka o grešci kaže koje brojeve treba ukucati.
- **CLI čeka povratak sa ekrana sa rezultatom** — brisanje ekrana je brisalo i
  tabelu, statistiku, rezultate pretrage i XML poruku odmah pošto se ispišu, pa
  je izgledalo kao da se odmah vraća na početni meni. Sada svaki takav ekran
  čeka `Pritisnite 0 ili Enter za povratak u meni` (isto i posle snimanja unosa,
  podnosioca, brisanja i promene godine).

### Testovi
- **Integracioni testovi** — 114 testova kroz ceo Model + View + Controller stack:
  svi prolaze (0 padova); četiri nasleđena buga iz v15.9 popravljena.
  Testovi su lokalni — `tests/` je u `.gitignore`, ne ide u repozitorijum.

### Uklonjeno iz v16
- `gui.py` — backward-compat shim više nije potreban
- `opps_generator_gui_v15.9.py` — stari entry point
- `opps.xsd` — XSD šema je ugrađena u kod (`model/validacije.py`)
- `docs/superpowers/` — interni planning fajlovi

### Preimenovano
- `opps_generator_cli_v15.py` → `opps_generator_cli.py`

### Ispravljeni bugovi nasleđeni iz v15.9
Sva četiri su popravljena (i u v16 i u v15.9):

| # | Bug | Greška (pre) | Rešenje |
|---|-----|--------------|---------|
| 1 | Statistika prozor | `TypeError: string indices must be integers` / `KeyError 'ukupno_unosa'` | `Database.statistika()` vraća liste reči (`opstina`/`vrsta_prometa`, `broj`, `iznos`), dijalog ih tako čita |
| 2 | Pretraga prozor | `sqlite3.ProgrammingError` / `no such column: ime` | nova `Database.pretrazi_po()` prevodi kriterijume u SQL uslov i parametre |
| 3 | Malformiran datum | neuhvaćen `ValueError` | `konvertuj_datum()` u `try/except`, prikazuje se poruka |
| 4 | Kolone posle filtera | 7 vrednosti u 9 kolona (pomeranje) | `filtriraj_tabelu` upisuje svih 9 kolona |

### Starije verzije
Starije verzije (v13.5–v15.9) su dostupne kao git tagovi:
`git checkout v15.9`

---

## [15.9] — 2026-10-06

### Nove funkcionalnosti
- **Pravi PDF export** — ReportLab umesto HTML izveštaja (v15.9)
- **Dark theme fix** — Tekst dugme u meniju se sada menja (Dark/Light)
- **requirements.txt** — Dodat reportlab u zavisnosti

---

## [15.8] — 2026-10-05

### Nove funkcionalnosti
- **Indeksi u bazi** — UNIQUE constraint na (identifikator, datum, godina) + 5 indeksa (godina, identifikator, datum, opstina, vrsta_prometa)
- **Lazy loading** — Paginacija tabele (100 unosa po stranici) sa dugmadima << Prva / < Prethodna / Sledeća > / Poslednja >>
- **Keširanje XSD seme** — XSD šema se učitava samo jednom i kešira u memoriji

---

## [15.7] — 2026-10-05

### Nove funkcionalnosti
- **Tabovi (kartice)** — Notebook sa 5 tabova: Svi unosi, Po opštini, Po vrsti prometa, Po datumu, Grafikoni
- **Grafikoni** — Matplotlib bar/pie chart-ovi po opštini i vrsti prometa
- **Dark theme** — Tamna tema preko Alat menija (🌙 Dark theme)

---

## [15.6] — 2026-10-05

### Nove funkcionalnosti
- **Napredni filteri** — Filter po datumu: "Samo ove godine", "Samo ovog meseca"
- **Sortiranje tabele** — Status label ispod tabele prikazuje trenutno sortiranje (kolona + smer)

---

## [15.5] — 2026-10-05

### Nove funkcionalnosti
- **Više podnosioca u bazi** — Podržano više podnosioca (različiti PIB/JMBG, opštine, vrste prometa). Migracija tabele `podnosioc` sa `godina` PK na `id` PK, dodata `naziv` i `aktivan` polja
- **Selektor podnosioca** — Combobox u ProzorPodnosioca za izbor između podnosioca
- **Upravljanje podnosiocima** — Dugmad + Novi / - Obriši / Aktivan
- **XML import** — Podnosioc iz XML-a se dodaje kao novi i postavlja kao aktivan
- **XML export** — Koristi se aktivni podnosilac za generisanje prijave
- **Migracija postojeće baze** — Automatska konverzija stare tabele (godina PK → id PK)

---

## [15.4] — 2026-09-19

### Nove funkcionalnosti
- **Auto-backup baze** — Automatski backup pri svakom pokretanju (`backup_baza_{godina}_{timestamp}.db`)
- **Pametni duplikati** — Provera identifikator + datum pri unosu, dijalog sa opcijama Zameni / Dodaj kao novi / Preskoči
- **PDF export** — PDF izveštaj preko pregledača (bez dodatnih biblioteka)
- **Undo/Redo** — Ctrl+Z / Ctrl+Y za poništavanje i ponavljanje operacija (dodaj, izmeni, obriši)
- **Drag & drop XML upload** — Povuci XML fajl na prozor za učitavanje (Windows, `windnd` opciono)
- **Napredni filteri** — Filter po vrsti prometa, opštini i range iznosa (min/max)

---

## [15.3] — 2026-09-19

### Nove funkcionalnosti
- **Modularna arhitektura** — Podela na 5 modula: `gui.py`, `database.py`, `validacije.py`, `xml_generator.py`, `opps_generator_gui_v15.8.py` (entry point)
- **Type hintovi** — Anotacije na svim javnim funkcijama i klasama
- **Docstringovi** — Google stil dokumentacije za sve klase i javne metode
- **Logging** — Zamena `print()` sa `logging` modulom (log fajl: `opps_generator.log`)
- **Pytest testovi** — 25 testova pokrivajući Database, validacije i XML generator
- **HTML injection fix** — `html.escape()` na sve dinamičke vrednosti u HTML izveštaju
- **Placeholder podnosioc fix** — `ValueError` umesto podrazumevanih vrednosti kada podnosioc ne postoji

---

## [15.2] — 2026-09-15

### Nove funkcionalnosti
- **Brisanje svih unosa** — Opcija za brisanje svih unosa za izabranu godinu sa dva nivoa potvrde i prikazom broja unosa i ukupnog iznosa
- **Backup baze podataka** — Ručno kopiranje SQLite baze u odabrani folder sa timestamp-om u nazivu fajla
- **Import iz CSV** — Uvoz podataka iz CSV fajla. Podržava različite formate datuma (`Y-m-d`, `d/m/Y`, `d.m.Y`) i varijante naziva kolona (ENG/SRB)
- **Izveštaj za štampu** — HTML izveštaj sa svim podacima, statistikom po opštini, i dugmetom za štampu (Ctrl+P iz pregledača)
- **Sortiranje tabele** — Klikom na zaglavlje bilo koje kolone sortira se tabela. Ponovni klik menja redosled (rastajući ↔ opadajući). Indikatori ▼/▲ u zaglavlju
- **Kontekstni meni** — Desni klik na red u tabeli (Izmeni, Obriši, Kopiraj identifikator, Pretraga po ID-ju) ili na prazan prostor (Dodaj novi, Osveži, Statistika)

---

## [15.1] — 2026-09-15

### Ispravljeni bugovi
- **Bug 1: DatumEntry kursor** — Kursor se sada može pozicionirati bilo gde u polju za datum. Navigacioni tasteri (⬅ ➡ Home End BackSpace Delete Tab) ne okidaju formatiranje
- **Bug 2: Provera duplikata identifikatora** — Prilikom unosa postojećeg identifikatora prikazuje se upozorenje sa podacima postojećeg unosa. Ne blokira unos (razlika može biti u datumu/iznosu)
- **Bug 3: Dvoklik za izmenu** — Dvoklik na red u tabeli otvara formu za izmenu. Dugme menja tekst: "Sačuvaj" za novi unos, "Sačuvaj izmene" za izmenu. Popravljena greška gde polja za datum nisu bila popunjena prilikom izmene

---

## [15.0] — 2026-09-08

### Nove funkcionalnosti
- **SQLite baza** — Zamena za JSON bazu (brža, sigurnija, SQL upiti)
- **CSV export** — Izvoz u Excel format (sa `;` delimiterom)
- **Pretraga** — Po opštini, imenu, identifikatoru, iznosu, datumu
- **Statistika** — Ukupno po godini, vrsti prometa, opštini
- **Migracija** — Automatska konverzija JSON → SQLite
- **Meni** — Datoteka, Unos, Alat, Pomoć
- **Property ispravke** — Ispravan redosled inicijalizacije

---

## [14.0] — 2026-09-01

### Nove funkcionalnosti
- **CLI standalone** — XSD šema ugrađena u kod
- **GUI standalone** — XSD šema ugrađena u kod
- **.exe kompatibilnost** — Spreman za PyInstaller

---

## [13.9] — 2026-08-25

### Nove funkcionalnosti
- **CLI verzija** — Command-line interfejs za terminal/server
- **Prečice tastature** — Ctrl+N, Ctrl+D, Ctrl+G, Ctrl+P, F1
- **About dijalog** — Informacije o aplikaciji
- **Error handling za lxml** — Bolje rukovanje greškama

---

## [13.8] — 2026-08-18

### Nove funkcionalnosti
- **EBS identifikator** — Podrška za Jedinstveni broj subjekta (9 cifara)
- **Poljoprivredno gazdinstvo** — Opciona polja za broj i naziv
- **Email osobe** — Opciono polje za kontakt osobe
- **Validacija JSON strukture** — Provera ključeva u bazi

---

## [13.7] — 2026-08-11

### Nove funkcionalnosti
- **fcntl na Windows** — Atomic write umesto fcntl
- **assert → if** — Ispravna validacija iznosa
- **Provera datuma** — Sprečava unos krajnjeg datuma pre početnog
- **Tabela** — Prikaz oba datuma u formatu "DD/MM/YYYY - DD/MM/YYYY"
- **XSD iz memorije** — Validacija bez čitanja fajla sa diska
- **strip()** — Uklanja sve whitespace umesto samo space
- **Error handling** — Za korumpirani JSON

---

## [13.6] — 2026-08-04

### Ispravljeni bugovi
- **JMBG validacija** — Ekstrahuje godinu iz JMBG-a, probava oba raspona (1000-1999 i 2000-2999)
- **tree.index()** — Ispravno indeksiranje nakon brisanja reda
- **Datum OD/DO** — Dva posebna polja sa kalendar dugmadima
- **File lock** — fcntl.flock() za atomicno čuvanje

---

## [13.5] — 2026-07-28

### Originalna verzija
- GUI aplikacija sa tkinter interfejsom
- JMBG validacija (osnovna)
- JSON baza podataka
- XML generisanje sa XSD validacijom
- Kalendar widget za izbor datuma
