"""Pokreće sve testove. Na GitHub-u svaki pad ispisuje i kao napomenu uz build,
da se razlog vidi bez otvaranja celog dnevnika."""

import os
import sys
import unittest

KOREN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main() -> int:
    os.chdir(KOREN)
    sys.path.insert(0, KOREN)
    testovi = unittest.defaultTestLoader.discover("tests")
    rezultat = unittest.TextTestRunner(stream=sys.stdout, verbosity=2).run(testovi)
    if os.environ.get("GITHUB_ACTIONS"):
        for test, opis in rezultat.failures + rezultat.errors:
            tekst = "%s\n%s" % (test.id(), opis[-1500:])
            tekst = tekst.replace("%", "%25").replace("\r", "").replace("\n", "%0A")
            print("::error title=Pao test::" + tekst)
    return 0 if rezultat.wasSuccessful() else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
