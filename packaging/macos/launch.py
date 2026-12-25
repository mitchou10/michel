"""Point d'entrée de Michel.app."""

import os
import sys

# Sinon la fenêtre reste noire : vu sur macOS 15, avec GTK de Homebrew.
os.environ.setdefault("GSK_RENDERER", "cairo")

from michel import app, setup  # noqa: E402

if __name__ == "__main__":
    if "--setup" in sys.argv:  # lancement avec la session ; « --remove » l'annule
        sys.exit(setup.main(sys.argv[1:]))
    sys.exit(app.main())
