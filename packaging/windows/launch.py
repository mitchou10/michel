"""Point d'entrée de Michel.exe, et de Michel lancé depuis le code sous Windows."""

import os
import sys
from pathlib import Path

os.environ.setdefault("GSK_RENDERER", "cairo")  # le même dessin que sous Linux
if not getattr(sys, "frozen", False):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from michel import app, setup  # noqa: E402

if __name__ == "__main__":
    if "--setup" in sys.argv:  # lancement avec la session ; « --remove » l'annule
        sys.exit(setup.main(sys.argv[1:]))
    sys.exit(app.main())
