"""Point d'entrée de Michel.app."""

import sys

from michel import app, setup

if __name__ == "__main__":
    if "--setup" in sys.argv:  # lancement avec la session ; « --remove » l'annule
        sys.exit(setup.main(sys.argv[1:]))
    sys.exit(app.main())
