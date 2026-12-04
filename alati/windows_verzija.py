"""Pravi fajl sa podacima o verziji za Windows .exe (PyInstaller --version-file).

Desni klik na .exe → Properties → Details tada prikazuje naziv programa,
verziju, autora i autorska prava.

    python alati/windows_verzija.py build/verzija_exe.txt
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from model.verzija import AUTOR, AUTORSKA_PRAVA, VERZIJA  # noqa: E402

brojevi = [int(x) for x in VERZIJA.split(".")] + [0, 0, 0, 0]
cetiri = tuple(brojevi[:4])

SABLON = """VSVersionInfo(
  ffi=FixedFileInfo(filevers=%(c)r, prodvers=%(c)r, mask=0x3f, flags=0x0, OS=0x40004,
                    fileType=0x1, subtype=0x0, date=(0, 0)),
  kids=[
    StringFileInfo([StringTable('040904B0', [
      StringStruct('CompanyName', %(autor)r),
      StringStruct('FileDescription', 'OPPS Generator - ePorezi prijava'),
      StringStruct('FileVersion', %(v)r),
      StringStruct('InternalName', 'OPPS Generator'),
      StringStruct('LegalCopyright', %(prava)r),
      StringStruct('OriginalFilename', 'OPPS_Generator.exe'),
      StringStruct('ProductName', 'OPPS Generator'),
      StringStruct('ProductVersion', %(v)r)])]),
    VarFileInfo([VarStruct('Translation', [1033, 1200])])
  ]
)
"""

izlaz = sys.argv[1] if len(sys.argv) > 1 else "verzija_exe.txt"
os.makedirs(os.path.dirname(os.path.abspath(izlaz)), exist_ok=True)
with open(izlaz, "w", encoding="utf-8") as f:
    f.write(SABLON % {"c": cetiri, "v": VERZIJA, "autor": AUTOR, "prava": AUTORSKA_PRAVA})
print("Napravljen", izlaz)
