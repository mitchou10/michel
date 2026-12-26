"""Les voix de Windows, par `System.Speech`, livré avec PowerShell.

Elles sont toutes fabriquées sur place.
"""

import json
import math

from michel.i18n import t
from michel.platforms.program import Program
from michel.platforms.windows import commands, shell

_OPEN = """
Add-Type -AssemblyName System.Speech
$asked = ConvertFrom-Json $env:MICHEL_ASK
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$names = @($voice.GetInstalledVoices() | Where-Object { $_.Enabled -and
  $_.VoiceInfo.Culture.TwoLetterISOLanguageName -eq $asked.language } |
  ForEach-Object { $_.VoiceInfo.Name })
"""
_LIST = """
$names | ForEach-Object { ConvertTo-Json -Compress @{ name = $_ } }
"""
_NONE = 3
# La voix choisie, sinon celle du système si elle parle cette langue.
_SAY = f"""
if (-not $names) {{ exit {_NONE} }}
$usual = $voice.Voice.Name
if ($names -contains $asked.voice) {{ $voice.SelectVoice($asked.voice) }}
elseif ($names -notcontains $usual) {{ $voice.SelectVoice($names[0]) }}
$voice.Rate = $asked.rate
$voice.SetOutputToDefaultAudioDevice()
$voice.Speak([string]$asked.text)
"""


class Speaker(Program):
    def voices(self, language: str) -> list[str]:
        answer = shell.ask(_OPEN + _LIST, json.dumps({"language": language}))
        return [str(line["name"]) for line in shell.lines(answer) if "name" in line]

    def say(self, text: str, language: str, voice: str, speed: float) -> None:
        asked = {
            "text": text,
            "language": language,
            "voice": voice,
            # De -10 à 10, trois fois plus vite à 10.
            "rate": round(10 * math.log(speed, 3)),
        }
        code = self.run(
            [commands.powershell(), *commands.arguments(shell.START + _OPEN + _SAY)],
            asked=json.dumps(asked, ensure_ascii=False),
            flags=commands.NO_WINDOW,
        )
        if code == _NONE:
            raise OSError(t("aucune voix pour cette langue"))
        if code:
            raise OSError(t("le programme de voix s'est arrêté"))
