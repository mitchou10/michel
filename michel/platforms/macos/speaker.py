"""Les voix de macOS, par son programme `say`. Le texte n'est pas dans la commande :
tous les comptes de la machine pourraient l'y lire.
"""

import re
import subprocess

from michel.i18n import t
from michel.platforms.program import Program

_SAY = "/usr/bin/say"
_VOICE = re.compile(r"(\S.*?)\s+([a-z]{2,3})[_-]\w+\s+#")
# Pour les autres langues, la première voix de la liste.
_USUAL = {"en": "Samantha", "fr": "Thomas"}
_WORDS = 180  # par minute, à la vitesse normale


def read_voices(listed: str, language: str) -> list[str]:
    found = (_VOICE.match(line) for line in listed.splitlines())
    names = [match[1] for match in found if match and match[2] == language]
    # « Eddy (Français) » et ses semblables, moins naturelles, viennent après.
    return sorted(names, key=lambda name: "(" in name)


class Speaker(Program):
    def voices(self, language: str) -> list[str]:
        try:
            listed = subprocess.run(
                [_SAY, "-v", "?"],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=20,
            )
        except subprocess.SubprocessError as error:
            raise OSError(t("le programme de voix s'est arrêté")) from error
        return read_voices(listed.stdout.decode(errors="replace"), language)

    def say(self, text: str, language: str, voice: str, speed: float) -> None:
        names = self.voices(language)
        if not names:
            raise OSError(t("aucune voix pour cette langue"))
        if voice not in names:
            usual = _USUAL.get(language)
            voice = usual if usual in names else names[0]
        line = [_SAY, "-v", voice, "-r", str(round(_WORDS * speed)), "-f", "-"]
        # « [[…]] » donnerait des ordres à la voix.
        if self.run(line, text.replace("[[", "[ [").encode()):
            raise OSError(t("le programme de voix s'est arrêté"))
