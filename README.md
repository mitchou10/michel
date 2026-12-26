# Michel

[![CI](https://github.com/mitchou10/michel/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mitchou10/michel/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-blue.svg)](pyproject.toml)
[![Linux, macOS, Windows](https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows-lightgrey.svg)](#supported-systems)

A desktop assistant for Linux, macOS and Windows that tells you whether a command, a download, a copied text or a
running process looks legitimate, with a confidence score. It can also act for you, but only
after you say yes.

![Michel advises against a command that runs a script from the internet](docs/images/02-barre-danger.png)

**[Tutorial with screenshots](docs/README.md)** (in French). The app itself is available in French
and English.

## What it does

- **Checks** a command, a file, the clipboard or a running process with local rules, and looks for
  [where the program comes from](docs/verdict/README.md).
- **Looks inside** [archives and packages](docs/fichiers/README.md) without running anything.
- **Warns you**, if you turn it on, about a suspicious [copy](docs/presse-papier/README.md),
  [process](docs/processus/README.md#être-alerté) or [download](docs/fichiers/README.md).
- **Acts with your consent**: runs a command, quarantines or restores a file, stops a process,
  clears the clipboard.
- **Reads a screenshot**, with an AI model that sees images: a [fake update or CAPTCHA](docs/capture/README.md)
  is neither a file nor a command.
- **Listens to you**, if you choose a service: [dictate](docs/voix/README.md) in the bar, then
  read the text before sending it.
- **Asks an AI**, if you connect one: a [second opinion](docs/ia/README.md), a
  [step-by-step investigation](docs/analyse/README.md), or a
  [conversation](docs/questions/README.md) about a result.

> [!IMPORTANT]
> A high score means "no known suspicious sign", not "safe". Michel is not an antivirus: a new or
> well-hidden attack can get a good score.

## Supported systems

| | Linux | macOS | Windows |
|---|---|---|---|
| Status | ready | to be tried | to be tried |
| Made for | Ubuntu 26.04 or later, GNOME | macOS 15 or later, Apple Silicon | Windows 10 or 11, 64-bit |
| Download | `.deb` | `.dmg` | `.zip`, nothing to install |
| Check commands, files, copies and processes | yes | yes | yes |
| Run a command, quarantine a file, stop a process | yes | yes | yes |
| Alerts for copies, processes and downloads | yes | yes | yes |
| Screenshot | yes | yes | yes |
| Open the bar | Super+J | Ctrl+Option+J | Ctrl+Alt+J |
| Check the last copy | Super+Shift+J | Ctrl+Option+Shift+J | Ctrl+Alt+Shift+J |

> [!WARNING]
> **"To be tried"** means that automatic tests pass on GitHub's machines, but nobody has used Michel
> on a real Mac or Windows PC yet. Do not rely on it there: Michel shows the same warning. If you can
> try it, please report on [issue #50](https://github.com/mitchou10/michel/issues/50) for macOS or
> [issue #68](https://github.com/mitchou10/michel/issues/68) for Windows.

## Install

Download the file for your system and its `.sha256` checksum from the
[releases page](https://github.com/mitchou10/michel/releases). There are no automatic updates.

### Ubuntu

```bash
sha256sum -c michel_*_all.deb.sha256
sudo apt install ./michel_*_all.deb
```

Open Michel from the list of applications, or run `michel --bar`. To add the shortcuts and start it
with your session, use "Start Michel with the session" in the settings.
See [how to remove it](docs/installation/README.md#retirer-michel) (in French).

### macOS

1. Check the file: `shasum -a 256 -c Michel-*-arm64.dmg.sha256`
2. Open the `.dmg` and drag Michel to Applications.
3. Open Michel. macOS blocks it, because the app is not signed with an Apple developer account. If
   you downloaded it from this repository and checked it, allow this app only: System Settings,
   "Privacy & Security", "Open Anyway".

Never turn off Gatekeeper. [More about the Mac app](packaging/macos/README.md) (in French).

### Windows

1. Check the file in PowerShell. The result must be the one in the `.sha256` file:

   ```powershell
   (Get-FileHash Michel-*-x64.zip).Hash
   ```

2. Extract the whole folder where you want to keep it, then open `Michel.exe`. Windows warns that the
   publisher is unknown, because the app is not signed. Continue only if you downloaded it from this
   repository and checked it.

Never turn off Microsoft Defender, and do not add an exception for Michel. Administrator rights are
not needed. [More about the Windows app](packaging/windows/README.md) (in French).

![The bar of Michel on Windows, with a warning that it has not been tried yet](docs/images/29-windows.png)

## Run from source

On Ubuntu 26.04 with GNOME, where Michel is developed. The interface uses the system's Python and
GTK:

```bash
sudo apt install git make python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-secret-1 \
  gir1.2-gstreamer-1.0 gstreamer1.0-plugins-good
git clone https://github.com/mitchou10/michel.git
cd michel
make bar
```

Type `ls -la` in the bar, then press Enter: that is your first check. Type `help` to see what else
it understands.

| Command | Effect |
|---|---|
| `make bar` | opens or closes the assistant bar |
| `make app` | opens the main window |
| `make bar-install` | adds Super+J (bar) and Super+Shift+J (check the last copy), and starts Michel with your session |
| `make bar-remove` | undoes `make bar-install` |
| `make shortcut` | adds Michel to the list of applications |

## Your data

- **Local by default.** Nothing goes over the network until you turn on the AI,
  [speech recognition](docs/voix/README.md) or an online voice for
  [reading aloud](docs/lecture/README.md).
- **Your choice of service.** [Pick a provider](docs/fournisseurs/README.md), online or on your
  machine, or type the address of any OpenAI-compatible API.
- **What the AI receives** is limited: doubtful items, your questions, and what you agree to send
  after seeing it. [Full list](docs/ia/README.md). Known secrets are hidden first, but this filter
  can miss some. Nothing is hidden for you in a [screenshot](docs/capture/README.md): you crop it or
  black out parts before sending.
- **Your voice**: the microphone only opens when you click it. The sound goes to the
  service you accepted, and is never written to the disk.
- **Reading aloud**: off at first. It uses the voice of your machine unless you
  choose a service.
- **Security log**: what Michel checks, asks, does and sends is [recorded](docs/journal/README.md) on
  your machine, known secrets hidden. Private content is only measured. On at first, 90 days at most. You can
  search it, check it and export it in the app.
- **API keys**: kept in the keyring of your system, never in a file.

| | Linux | macOS | Windows |
|---|---|---|---|
| API keys | GNOME keyring | Keychain | Credential Manager |
| Settings | `~/.config/michel` | `~/Library/Application Support/michel` | `%APPDATA%\michel` |
| Conversations and quarantine | `~/.local/share/michel` | same folder | `%LOCALAPPDATA%\michel` |

## Safeguards

- A voice never gives consent: the microphone is off while Michel waits for your answer.
- No action runs without your explicit consent, for one action on one target. Closing the dialog
  means no.
- Only quarantine and clearing the clipboard can be allowed for a whole session. A command is
  always asked again.
- Doubtful, unknown and dangerous items need an extra confirmation.
- The AI runs nothing itself. It can raise a score by 20 points at most, and never above what the
  program's origin allows.

## Limits

- On macOS and Windows, Michel [still has to be tried](#supported-systems) on a real machine.
- On macOS and Windows, the shortcuts only work while Michel is running.
- On macOS, alerts and screenshots need your permission. macOS may ask again after an update, because
  the app is not signed with an Apple developer account.
- On Windows, a screenshot replaces what you had copied: the system tool puts it in the clipboard.
- Allowed commands run without a terminal, so those that ask for input, such as a `sudo` password,
  fail. They stop after 5 minutes.
- The `uv run michel history`, `show` and `notify` commands still show made-up examples.

## Contributing

Bug reports, detection rules and translations are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
To report a vulnerability, follow [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
