"""Pronalaženje foldera za backup van računara (OneDrive, Google Drive...).

Program ne razgovara sa OneDrive-om ili Google Drive-om direktno: oni na
računaru imaju svoj folder koji njihova aplikacija sama šalje na internet.
Program samo kopira backup u taj folder.
"""

from __future__ import annotations

import glob
import os
import sys
from typing import List, Tuple

PODFOLDER = "OPPS Generator backup"


def _postoji(p: str) -> bool:
    return bool(p) and os.path.isdir(p)


def pronadji_cloud_foldere() -> List[Tuple[str, str]]:
    """Lista (naziv, putanja) cloud foldera koji postoje na ovom računaru."""
    home = os.path.expanduser("~")
    kandidati: List[Tuple[str, str]] = []

    # OneDrive
    for env in ("OneDrive", "OneDriveConsumer", "OneDriveCommercial"):
        kandidati.append(("OneDrive", os.environ.get(env, "")))
    kandidati += [("OneDrive", p) for p in glob.glob(os.path.join(home, "OneDrive*"))]
    kandidati += [("OneDrive", p) for p in
                  glob.glob(os.path.join(home, "Library", "CloudStorage", "OneDrive*"))]

    # Google Drive (Windows: disk G:, Mac: CloudStorage)
    if sys.platform.startswith("win"):
        for slovo in "GHIJKLMNOPQRSTUVWXYZ":
            for ime in ("My Drive", "Moj disk", "Мој диск"):
                kandidati.append(("Google Drive", "%s:\\%s" % (slovo, ime)))
    for osnova in glob.glob(os.path.join(home, "Library", "CloudStorage", "GoogleDrive*")):
        for ime in ("My Drive", "Moj disk", "Мој диск"):
            kandidati.append(("Google Drive", os.path.join(osnova, ime)))
    for ime in ("Google Drive", "My Drive"):
        kandidati.append(("Google Drive", os.path.join(home, ime)))

    # iCloud Drive (Mac) i Dropbox
    kandidati.append(("iCloud Drive",
                      os.path.join(home, "Library", "Mobile Documents", "com~apple~CloudDocs")))
    kandidati.append(("Dropbox", os.path.join(home, "Dropbox")))
    kandidati += [("Dropbox", p) for p in
                  glob.glob(os.path.join(home, "Library", "CloudStorage", "Dropbox*"))]

    nadjeni: List[Tuple[str, str]] = []
    vidjeni = set()
    for naziv, putanja in kandidati:
        if not _postoji(putanja):
            continue
        kljuc = os.path.normcase(os.path.realpath(putanja))
        if kljuc in vidjeni:
            continue
        vidjeni.add(kljuc)
        nadjeni.append((naziv, putanja))
    return nadjeni


def folder_za_backup(osnova: str) -> str:
    """Podfolder "OPPS Generator backup" u izabranom folderu."""
    return os.path.join(osnova, PODFOLDER)
