"""Verzija programa — mora biti ista kao oznaka (tag) Release-a na GitHub-u.

GitHub build odbija da objavi Release ako se oznaka (npr. v17.3) ne slaže sa
ovim brojem.
"""

VERZIJA = "17.7.2"

AUTOR = "Milan Janković"
AUTORSKA_PRAVA = "© 2026 Milan Janković. Sva prava zadržana."

# Odakle program proverava da li postoji novija verzija (javni Release-ovi).
GITHUB_REPO = "cuparac/OPPSS-test"
