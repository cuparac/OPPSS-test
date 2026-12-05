@echo off
REM ============================================================
REM  OPPS Generator v17 - pravljenje .exe fajla (Windows)
REM  Pokretanje: dvoklik na ovaj fajl u folderu v17.
REM  Potreban je instaliran Python 3.12 ili 3.13 sa python.org.
REM ============================================================
setlocal
cd /d "%~dp0"
title OPPS Generator v17 - pravljenje exe

echo.
echo === 1/5 Trazim Python ===
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    echo GRESKA: Python nije pronadjen.
    echo Instalirajte Python 3.13 sa https://www.python.org/downloads/windows/
    echo i oznacite "Add python.exe to PATH".
    goto :kraj
)
%PY% --version
if errorlevel 1 goto :greska

for /f %%B in ('%PY% -c "import struct; print(struct.calcsize(chr(80))*8)"') do set "BITA=%%B"
echo Python je %BITA%-bitni, pa ce i exe biti %BITA%-bitni.

%PY% -c "import tkinter" 2>nul
if errorlevel 1 (
    echo GRESKA: Python nema tkinter. Ponovo pokrenite instalaciju Pythona,
    echo izaberite Modify i oznacite "tcl/tk and IDLE".
    goto :kraj
)

echo.
echo === 2/5 Pravim izolovano okruzenje (.venv_exe) ===
if not exist ".venv_exe\Scripts\python.exe" (
    %PY% -m venv .venv_exe
    if errorlevel 1 goto :greska
)
set "VPY=.venv_exe\Scripts\python.exe"

echo.
echo === 3/5 Instaliram pakete ===
"%VPY%" -m pip install --upgrade pip
"%VPY%" -m pip install "lxml>=4.6" reportlab openpyxl xlrd certifi pyinstaller
if errorlevel 1 goto :greska
"%VPY%" -m pip install --only-binary :all: matplotlib
if errorlevel 1 (
    echo.
    echo NAPOMENA: matplotlib nije instaliran ^(za 32-bitni Python ne postoji^).
    echo Program radi normalno, samo tab "Grafikoni" nece prikazivati grafikone.
    echo.
)

echo.
echo === 4/5 Pokrecem testove ===
"%VPY%" -m unittest discover -s tests
if errorlevel 1 (
    echo.
    echo GRESKA: testovi nisu prosli. Exe NIJE napravljen.
    echo Posaljite ceo ovaj prozor ^(ili snimak ekrana^) na proveru.
    goto :kraj
)

echo.
echo === 5/5 Pravim i proveravam exe ===
"%VPY%" -m PyInstaller --noconfirm --clean --onefile --windowed ^
    --name "OPPS_Generator_v17_Windows_%BITA%bit" ^
    --add-data "opps.xsd;." ^
    --add-data "ikone/ikona.png;." ^
    --add-data "ikone/ikona_96.png;." ^
    --icon "ikone\ikona.ico" ^
    opps_generator_gui.py
if errorlevel 1 goto :greska

echo.
echo === Samoprovera gotovog exe ===
"dist\OPPS_Generator_v17_Windows_%BITA%bit.exe" --samotest "%CD%\samotest.txt"
if errorlevel 1 (
    type "samotest.txt"
    echo.
    echo GRESKA: samoprovera exe nije prosla. Posaljite snimak ovog prozora.
    goto :kraj
)
type "samotest.txt"

if not exist "gotovo" mkdir "gotovo"
copy /y "dist\OPPS_Generator_v17_Windows_%BITA%bit.exe" "gotovo\" >nul
copy /y "README.md" "gotovo\" >nul

echo.
echo ============================================================
echo  GOTOVO:  %CD%\gotovo\OPPS_Generator_v17_Windows_%BITA%bit.exe
echo.
echo  Exe premestite u folder u koji smete da pisete, npr.
echo  Dokumenti\OPPS\ (NE u Program Files). Pored njega ce
echo  program napraviti folder "podaci" sa bazom i backup-om.
echo ============================================================
explorer "gotovo"
goto :kraj

:greska
echo.
echo GRESKA - pogledajte poruke iznad. Exe NIJE napravljen.

:kraj
echo.
pause
endlocal
