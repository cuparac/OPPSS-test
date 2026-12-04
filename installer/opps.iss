; OPPS Generator — Windows installer (Inno Setup 6)
;
; Pravi ga GitHub Actions (.github/workflows/napravi-exe.yml):
;   iscc /DVerzija=17.7 /DNaziv=64bit /DArh=x64compatible /DIzvor=..\dist_inst\OPPS Generator installer\opps.iss
;
; - instalira se samo za trenutnog korisnika (ne traži administratora):
;   %LOCALAPPDATA%\Programs\OPPS Generator
; - podaci (baza, backup, prijave) NISU u folderu programa nego u
;   Dokumenti\OPPS Generator — deinstalacija i ažuriranje ih ne diraju
; - portable .exe je posebna verzija i ne treba joj installer

#ifndef Verzija
  #define Verzija "0.0"
#endif
#ifndef Naziv
  #define Naziv "64bit"
#endif
#ifndef Arh
  #define Arh ""
#endif
#ifndef Izvor
  #define Izvor "..\dist_inst\OPPS Generator"
#endif

[Setup]
; Isti AppId za sve verzije: nova verzija preko stare = ažuriranje
AppId={{6F3C2B9A-4E1D-4C7A-9B8E-0A17C5D2E417}
AppName=OPPS Generator
AppVersion={#Verzija}
AppVerName=OPPS Generator {#Verzija}
AppPublisher=Milan Janković
AppCopyright=© 2026 Milan Janković. Sva prava zadržana.
AppPublisherURL=https://github.com/cuparac/OPPSS-test
VersionInfoVersion={#Verzija}
DefaultDirName={autopf}\OPPS Generator
DefaultGroupName=OPPS Generator
DisableProgramGroupPage=yes
DisableDirPage=auto
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
#if Arh != ""
ArchitecturesAllowed={#Arh}
ArchitecturesInstallIn64BitMode={#Arh}
#endif
OutputDir=..\izlaz_inst
OutputBaseFilename=OPPS_Generator_v17_Windows_Setup_{#Naziv}
SetupIconFile=..\ikone\ikona.ico
UninstallDisplayIcon={app}\OPPS Generator.exe
UninstallDisplayName=OPPS Generator
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
LicenseFile=..\LICENSE

[Languages]
Name: "en"; MessagesFile: "compiler:Default.isl"

[Messages]
en.WelcomeLabel2=Instaliraće se OPPS Generator [ver].%n%nPodaci (baza, backup, prijave) čuvaju se u Dokumenti\OPPS Generator i ostaju i posle deinstalacije.
en.FinishedLabel=OPPS Generator je instaliran. Pokrenite ga iz Start menija ili prečicom na radnoj površini.

[Tasks]
Name: "desktopicon"; Description: "Prečica na radnoj površini"; GroupDescription: "Prečice:"

[Files]
Source: "{#Izvor}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
; oznaka za program: „instaliran sam“ → podaci u Dokumentima
Source: "instalirano.txt"; DestDir: "{app}"; Flags: ignoreversion

[InstallDelete]
; stari fajlovi prethodne verzije (biblioteke se menjaju od verzije do verzije)
Type: filesandordirs; Name: "{app}\_internal"

[Icons]
Name: "{group}\OPPS Generator"; Filename: "{app}\OPPS Generator.exe"
Name: "{group}\Deinstaliraj OPPS Generator"; Filename: "{uninstallexe}"
Name: "{autodesktop}\OPPS Generator"; Filename: "{app}\OPPS Generator.exe"; Tasks: desktopicon

[Run]
; običan installer: kvačica „Pokreni OPPS Generator“ na kraju
Filename: "{app}\OPPS Generator.exe"; Description: "Pokreni OPPS Generator"; Flags: nowait postinstall skipifsilent
; automatsko ažuriranje (tiha instalacija iz programa): program se sam ponovo pokreće
Filename: "{app}\OPPS Generator.exe"; Parameters: "--azurirano"; Flags: nowait; Check: WizardSilent
