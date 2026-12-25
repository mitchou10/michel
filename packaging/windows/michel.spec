# Recette de PyInstaller pour Michel.exe. Lancée par build.sh.
import os
from pathlib import Path

ROOT = Path(SPECPATH).parents[1]

analysis = Analysis(
    ["launch.py"],
    pathex=[str(ROOT)],
    datas=[
        (str(ROOT / "michel/icons"), "michel/icons"),
        (str(ROOT / "michel/locales"), "michel/locales"),
        (str(ROOT / "LICENSE"), "."),
    ],
    # Chargé à la demande par `michel.platforms`, donc invisible pour PyInstaller.
    hiddenimports=["michel.platforms.windows"],
    excludes=["michel.platforms.linux", "michel.platforms.macos", "tkinter"],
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
    icon=os.environ["MICHEL_ICON"],
    upx=False,  # un programme compressé ressemble à un virus pour un antivirus
)
COLLECT(program, analysis.binaries, analysis.datas, name="Michel", upx=False)
