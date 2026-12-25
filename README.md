# Michel

[![CI](https://github.com/mitchou10/michel/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mitchou10/michel/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python 3.13+](https://img.shields.io/badge/python-3.13%2B-blue.svg)](pyproject.toml)
[![Linux, GNOME](https://img.shields.io/badge/platform-Linux%20%7C%20GNOME-lightgrey.svg)](#quick-start)

A desktop assistant for Linux that tells you whether a command, a download, a copied text or a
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
- **Asks an AI**, if you connect one: a [second opinion](docs/ia/README.md), a
  [step-by-step investigation](docs/analyse/README.md), or a
  [conversation](docs/questions/README.md) about a result.

> [!IMPORTANT]
> A high score means "no known suspicious sign", not "safe". Michel is not an antivirus: a new or
> well-hidden attack can get a good score.

> [!WARNING]
> **macOS is untested.** The code for it exists, but nobody has run Michel on a real Mac yet: do not
> rely on it there. Each [release](https://github.com/mitchou10/michel/releases) from 0.6.0 has a
> `.dmg` for Apple Silicon. If you have a Mac, trying it and reporting on
> [issue #50](https://github.com/mitchou10/michel/issues/50) would help a lot.

## Quick start

### Install on Ubuntu

On Ubuntu 26.04 or later with GNOME, download the `.deb` and its checksum from the
[releases page](https://github.com/mitchou10/michel/releases), then:

```bash
sha256sum -c michel_*_all.deb.sha256
sudo apt install ./michel_*_all.deb
```

Open Michel from the list of applications, or run `michel --bar`. To add Super+J and start it with
your session, use "Start Michel with the session" in the settings. There are no automatic updates.
See [how to remove it](docs/installation/README.md#retirer-michel) (in French).

### Requirements to run from source

Michel is developed and tested on Ubuntu 26.04 with GNOME. The interface uses the system's Python
and GTK:

```bash
sudo apt install git make python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-secret-1
```

### Run from source

```bash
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

- **Local by default.** Nothing goes over the network until you turn on the AI.
- **Your choice of service.** Any OpenAI-compatible API works, including one on your machine.
- **What the AI receives** is limited: doubtful items, your questions, and what you agree to send
  after seeing it. [Full list](docs/ia/README.md). Known secrets are hidden first, but this filter
  can miss some. Nothing is hidden for you in a [screenshot](docs/capture/README.md): you crop it or
  black out parts before sending.
- **API key**: kept in the GNOME keyring. Settings are in `~/.config/michel`, and conversations in
  `~/.local/share/michel`.

## Safeguards

- No action runs without your explicit consent, for one action on one target. Closing the dialog
  means no.
- Only quarantine and clearing the clipboard can be allowed for a whole session. A command is
  always asked again.
- Doubtful, unknown and dangerous items need an extra confirmation.
- The AI runs nothing itself. It can raise a score by 20 points at most, and never above what the
  program's origin allows.

## Limits

- Made for Linux with GNOME. [macOS](packaging/macos/README.md) and
  [Windows](packaging/windows/README.md) versions exist, but nobody has tried them on a real machine
  yet.
- Allowed commands run without a terminal, so those that ask for input, such as a `sudo` password,
  fail. They stop after 5 minutes.
- The `uv run michel history`, `show` and `notify` commands still show made-up examples.

## Contributing

Bug reports, detection rules and translations are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md).
To report a vulnerability, follow [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE)
