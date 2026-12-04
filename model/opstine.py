"""Spisak opština i gradova u Srbiji (za padajući spisak u formi).

Izvor: Zakon o teritorijalnoj organizaciji Republike Srbije (preko Vikipedije,
„Municipalities and cities of Serbia“): 117 opština, 28 gradova, grad Beograd,
gradske opštine i opštine na Kosovu i Metohiji prema zakonu Srbije.

Spisak je samo pomoć pri kucanju: u polje „Opština“ može da se upiše i
nešto čega nema na spisku.
"""

from __future__ import annotations

from typing import List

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

_LAT = str.maketrans("čćšžđČĆŠŽĐ", "ccszdCCSZD")


def _bez_kvacica(t: str) -> str:
    return t.translate(_LAT).lower()


def pretrazi(tekst: str) -> List[str]:
    """Opštine koje počinju (pa one koje sadrže) uneti tekst; bez obzira na kvačice."""
    t = _bez_kvacica(tekst.strip())
    if not t:
        return list(OPSTINE)
    pocinju = [o for o in OPSTINE if _bez_kvacica(o).startswith(t)]
    sadrze = [o for o in OPSTINE if t in _bez_kvacica(o) and o not in pocinju]
    return pocinju + sadrze
