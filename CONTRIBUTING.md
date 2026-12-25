# Contributing to Michel

Thank you for helping. Issues and pull requests are welcome in English or French.

- **Found a bug, or a wrong verdict?** [Open an issue](https://github.com/mitchou10/michel/issues/new/choose).
- **Found a vulnerability?** Do not open an issue: follow [SECURITY.md](SECURITY.md).
- **Planning a large change?** Open an issue first, so we can agree on the approach.

## Set up

You need Ubuntu with GNOME for the interface. The core and the tests run without GTK.

```bash
sudo apt install git make curl python3-gi gir1.2-gtk-4.0 gir1.2-adw-1 gir1.2-secret-1 \
  gir1.2-gstreamer-1.0 gstreamer1.0-plugins-good
git clone https://github.com/mitchou10/michel.git
cd michel
git switch dev
make hooks
```

`make hooks` installs [uv](https://docs.astral.sh/uv/) if it is missing, the development tools, and
the checks that run at each commit.

| Command | Effect |
|---|---|
| `make app`, `make bar` | run Michel from the source code |
| `make tests` | runs the tests |
| `make lint` | runs every check: format, lint, types, dead code, secrets |
| `make langue` | checks the translations |
| `make screenshots` | takes the tutorial screenshots again |

If Michel is already running, stop it to see your changes:
`gapplication action io.github.mitchou10.Michel quit`.

## Make a change

1. Start from `dev`: `git switch dev && git pull && git switch -c feat/my-idea`.
2. Write the change, with a test when it can be tested without GTK.
3. Run `make tests` and `make lint`.
4. Open a pull request **against `dev`**, not `main`.

[michel/README.md](michel/README.md) (in French) explains what each file does.

### Commit messages

They follow [Conventional Commits](https://www.conventionalcommits.org), in English, and decide the
next version number:

```text
feat: warn about suspicious downloads
fix: keep the window open after a refusal
```

Allowed types: `feat`, `fix`, `docs`, `style`, `refactor`, `perf`, `test`, `build`, `ci`, `chore` and
`revert`. The first line has 100 characters at most and no final period.

Do not change the version or `CHANGELOG.md` by hand:
[releases](docs/releases/README.md) take care of them.

### Rules that must not be broken

Michel reads hostile content and can act on the machine. Every change must keep these true:

- **Consent.** Every action goes through `Gate.execute`, and `Gate.grant` is only called after an
  explicit yes from the user.
- **Display.** Analysed text goes through `clean` before it is shown, and is never treated as markup.
- **Network.** Nothing is sent without going through `redact`, and the user sees new kinds of data
  before they leave.
- **Honesty.** When a check cannot be done, say so. Never raise a score because of it.
- **Systems.** Code that only works on one system goes in `michel/platforms`. See
  [its guide](michel/platforms/README.md) (in French).

## Common contributions

### A detection rule

Add a group, a severity, a pattern and a readable reason to `_RULES` in
[rules.py](michel/rules.py). The group says what the rule reads: `SHARED` (any text), `SHELL`
(Linux and macOS commands), `LINUX` or `MACOS`. PowerShell and `cmd` patterns go in
[windows_rules.py](michel/windows_rules.py), without a group. To say "then, later on the line",
write `…` instead of `.*`: [patterns.py](michel/patterns.py) keeps the analysis fast on crafted
text. Then add two tests in [test_rules.py](tests/test_rules.py),
[test_macos.py](tests/test_macos.py) or [test_windows.py](tests/test_windows.py): a command that
must be flagged, and a similar ordinary command that must not.

### A translation

A language is a single file. Run `make langue CODE=es`, fill in the file, then follow
[the guide](michel/locales/README.md) (in French). In the code, French text is the key:
wrap any new text in `t("…")`, and add its English version to
[en.json](michel/locales/en.json).

### A screenshot

If your change is visible, update the tutorial in `docs/`. Add the new step to `scenario` in
[screenshots.py](tools/screenshots.py), run `make screenshots`, and do not touch the window while it
runs. Commit only the images that really changed. All data shown must be made up.

## License

By contributing, you agree that your work is released under the [MIT license](LICENSE).
