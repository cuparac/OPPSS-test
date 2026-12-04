"""Spisak opština i gradova u Srbiji (za padajući spisak u formi).

Izvor: Zakon o teritorijalnoj organizaciji Republike Srbije (preko Vikipedije,
„Municipalities and cities of Serbia“): 117 opština, 28 gradova, grad Beograd,
gradske opštine i opštine na Kosovu i Metohiji prema zakonu Srbije.

Nazivi su ovde na latinici; ćirilični se prave preslovljavanjem (OPSTINE_CIR).
Spisak je samo pomoć pri kucanju: u polje „Opština“ može da se upiše i
nešto čega nema na spisku.
"""

from __future__ import annotations

from typing import List, Optional

from .pismo import je_cirilica, kljuc_pretrage, u_cirilicu, u_latinicu

OPSTINE = (
    "Ada", "Aleksandrovac", "Aleksinac", "Alibunar", "Apatin", "Aranđelovac", "Arilje",
    "Babušnica", "Bač", "Bačka Palanka", "Bačka Topola", "Bački Petrovac", "Bajina Bašta",
    "Barajevo", "Batočina", "Bečej", "Bela Crkva", "Bela Palanka", "Beočin", "Beograd",
    "Blace", "Bogatić", "Bojnik", "Boljevac", "Bor", "Bosilegrad", "Brus", "Bujanovac",
    "Crna Trava", "Crveni Krst", "Čačak", "Čajetina", "Čoka", "Čukarica", "Ćićevac", "Ćuprija",
    "Dečani", "Despotovac", "Dimitrovgrad", "Doljevac", "Đakovica", "Gadžin Han", "Glogovac",
    "Gnjilane", "Golubac", "Gora", "Gornji Milanovac", "Gračanica", "Grocka", "Inđija", "Irig",
    "Istok", "Ivanjica", "Jagodina", "Kačanik", "Kanjiža", "Kikinda", "Kladovo", "Klina",
    "Knić", "Knjaževac", "Koceljeva", "Kosjerić", "Kosovo Polje", "Kosovska Kamenica",
    "Kosovska Mitrovica", "Kostolac", "Kovačica", "Kovin", "Kragujevac", "Kraljevo", "Krupanj",
    "Kruševac", "Kučevo", "Kula", "Kuršumlija", "Lajkovac", "Lapovo", "Lazarevac", "Lebane",
    "Leposavić", "Leskovac", "Lipljan", "Ljig", "Ljubovija", "Loznica", "Lučani", "Majdanpek",
    "Mali Iđoš", "Mali Zvornik", "Malo Crniće", "Medijana", "Medveđa", "Merošina", "Mionica",
    "Mladenovac", "Negotin", "Niš", "Niška Banja", "Nova Crnja", "Nova Varoš", "Novi Bečej",
    "Novi Beograd", "Novi Kneževac", "Novi Pazar", "Novi Sad", "Novo Brdo", "Obilić",
    "Obrenovac", "Odžaci", "Opovo", "Orahovac", "Osečina", "Palilula (Beograd)",
    "Palilula (Niš)", "Pančevo", "Pantelej", "Paraćin", "Peć", "Pećinci", "Petrovac na Mlavi",
    "Petrovaradin", "Pirot", "Plandište", "Podujevo", "Požarevac", "Požega", "Preševo",
    "Priboj", "Prijepolje", "Priština", "Prizren", "Prokuplje", "Rača", "Rakovica", "Raška",
    "Ražanj", "Rekovac", "Ruma", "Savski Venac", "Sečanj", "Senta", "Sevojno", "Sjenica",
    "Smederevo", "Smederevska Palanka", "Sokobanja", "Sombor", "Sopot", "Srbica", "Srbobran",
    "Sremska Mitrovica", "Sremski Karlovci", "Stara Pazova", "Stari Grad (Beograd)",
    "Subotica", "Surčin", "Surdulica", "Suva Reka", "Svilajnac", "Svrljig", "Šabac", "Šid",
    "Štimlje", "Štrpce", "Temerin", "Titel", "Topola", "Trgovište", "Trstenik", "Tutin", "Ub",
    "Uroševac", "Užice", "Valjevo", "Varvarin", "Velika Plana", "Veliko Gradište", "Vitina",
    "Vladičin Han", "Vladimirci", "Vlasotince", "Voždovac", "Vračar", "Vranje",
    "Vranjska Banja", "Vrbas", "Vrnjačka Banja", "Vršac", "Vučitrn", "Zaječar", "Zemun",
    "Zrenjanin", "Zubin Potok", "Zvečan", "Zvezdara", "Žabalj", "Žabari", "Žagubica",
    "Žitište", "Žitorađa",
)

_AZBUKA = "абвгдђежзијклљмнњопрстћуфхцчџш"


def _po_azbuci(naziv: str) -> List[int]:
    return [_AZBUKA.index(c) if c in _AZBUKA else 100 + ord(c) for c in naziv.lower()]


OPSTINE_CIR = tuple(sorted((u_cirilicu(o) for o in OPSTINE), key=_po_azbuci))


def spisak(cirilica: bool = False) -> List[str]:
    return list(OPSTINE_CIR if cirilica else OPSTINE)


def pretrazi(tekst: str, cirilica: Optional[bool] = None) -> List[str]:
    """Opštine koje počinju (pa one koje sadrže) uneti tekst.

    Ne zavisi od kvačica ni od pisma: "sab", "šab" i "шаб" nalaze Šabac.
    Rezultat je na ćirilici ako se kuca ćirilicom (ili ako je cirilica=True).
    """
    if cirilica is None:
        cirilica = je_cirilica(tekst)
    nazivi = OPSTINE_CIR if cirilica else OPSTINE
    t = kljuc_pretrage(tekst)
    if not t:
        return list(nazivi)
    tacno = u_latinicu(tekst.strip()).casefold()

    def rang(naziv: str) -> int:
        k = kljuc_pretrage(naziv)
        if u_latinicu(naziv).casefold().startswith(tacno):
            return 0          # počinje tačno onako kako je kucano (sa kvačicama)
        if k.startswith(t):
            return 1          # počinje, bez obzira na kvačice
        return 2 if t in k else 3

    rangovi = [(rang(n), i, n) for i, n in enumerate(nazivi)]
    return [n for r, _, n in sorted(rangovi) if r < 3]
