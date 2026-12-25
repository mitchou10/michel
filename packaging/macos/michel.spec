# Recette de PyInstaller pour Michel.app. Lancée par build.sh.
import os
import platform
from pathlib import Path

ROOT = Path(SPECPATH).parents[1]
version = {}
exec((ROOT / "michel/__init__.py").read_text(encoding="utf-8"), version)
version = version["__version__"]

analysis = Analysis(
    ["launch.py"],
    pathex=[str(ROOT)],
    datas=[
        (str(ROOT / "michel/icons"), "michel/icons"),
        (str(ROOT / "michel/locales"), "michel/locales"),
    ],
    # Chargés à la demande par `michel.platforms`, donc invisibles pour PyInstaller.
    hiddenimports=["michel.platforms.macos"],
    excludes=["michel.platforms.linux", "tkinter"],
    hooksconfig={
        "gi": {
            "icons": ["Adwaita", "hicolor"],
            "themes": [],
            "languages": ["fr"],
            "module-versions": {"Gtk": "4.0", "Gdk": "4.0"},
        }
    },
)
program = EXE(
    PYZ(analysis.pure),
    analysis.scripts,
    exclude_binaries=True,
    name="Michel",
    console=False,
)
folder = COLLECT(program, analysis.binaries, analysis.datas, name="Michel")
app = BUNDLE(
    folder,
    name="Michel.app",
    icon=os.environ.get("MICHEL_ICON"),
    bundle_identifier="io.github.mitchou10.Michel",
    version=version,
    info_plist={
        # Celle de la machine qui construit : GTK vient de Homebrew.
        "LSMinimumSystemVersion": platform.mac_ver()[0].split(".")[0] + ".0",
        "NSHighResolutionCapable": True,
        "NSMicrophoneUsageDescription": (
            "Pour écrire ce que tu dictes, seulement quand tu cliques sur le micro."
        ),
        "NSDownloadsFolderUsageDescription": (
            "Pour vérifier les fichiers que tu télécharges, si tu l'as demandé."
        ),
    },
)
