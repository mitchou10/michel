# Security policy

## Supported versions

Only the [latest stable release](https://github.com/mitchou10/michel/releases/latest) receives
security fixes. Pre-releases (`-rc`) are for testing.

## Report a vulnerability

**Do not open a public issue.**

Go to the [Security tab](https://github.com/mitchou10/michel/security) and choose "Report a
vulnerability". If the button is missing, open an issue that only asks for a private contact, with no
details about the problem.

Please include:

- the version, shown at the bottom of the bar's menu;
- the steps to reproduce, with made-up data;
- what an attacker could do with it.

Remove passwords, API keys and personal data first.

## What counts as a vulnerability

- An action that runs without explicit consent, or on another target than the one shown
- Data sent to the AI service without the user having agreed
- Analysed content that changes what Michel does or shows
- An API key or a known secret written to disk or sent in clear text
- A file read from a place Michel says it refuses to read

A malicious command or file with a good score is a detection gap, not a vulnerability: use the "Wrong
verdict" issue form.
