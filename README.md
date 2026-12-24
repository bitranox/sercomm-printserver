# sercomm-printserver

[![CI](https://github.com/bitranox/sercomm-printserver/actions/workflows/default_cicd_public.yml/badge.svg)](https://github.com/bitranox/sercomm-printserver/actions/workflows/default_cicd_public.yml)
[![CodeQL](https://github.com/bitranox/sercomm-printserver/actions/workflows/codeql.yml/badge.svg)](https://github.com/bitranox/sercomm-printserver/actions/workflows/codeql.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://github.com/bitranox/sercomm-printserver/blob/main/LICENSE)
[![Open in Codespaces](https://img.shields.io/badge/Codespaces-Open-blue?logo=github&logoColor=white&style=flat-square)](https://codespaces.new/bitranox/sercomm-printserver?quickstart=1)
[![PyPI](https://img.shields.io/pypi/v/sercomm-printserver.svg)](https://pypi.org/project/sercomm-printserver/)
[![PyPI - Downloads](https://img.shields.io/pypi/dm/sercomm-printserver.svg)](https://pypi.org/project/sercomm-printserver/)
[![Code Style: Ruff](https://img.shields.io/badge/Code%20Style-Ruff-46A3FF?logo=ruff&labelColor=000)](https://docs.astral.sh/ruff/)
[![codecov](https://codecov.io/gh/bitranox/sercomm-printserver/branch/main/graph/badge.svg)](https://app.codecov.io/gh/bitranox/sercomm-printserver/tree/main)
[![security: bandit](https://img.shields.io/badge/security-bandit-yellow.svg)](https://github.com/PyCQA/bandit)

An old network print server still prints, but nobody knows its address any more, its password is
lost, or one port swallows every job until somebody restarts the device. Managing it by hand is
risky: over FTP, merely reading the file `RESET` restarts it, and reading `DEFAULTC` wipes its
settings.

`sercomm-printserver` finds these devices, shows what they are doing, changes their settings safely,
prints through them and brings back one that is out of reach. It is a command line tool and a Python
library for the SerComm PS301 and the same hardware sold by TRENDnet, Perle, Netgear and Linksys.

## What you can use it for

- [Find the print servers on your network](https://github.com/bitranox/sercomm-printserver/blob/main/docs/usage.md#finding-and-reading-devices) and read their
  firmware, addresses, ports and printers.
- [Change, back up and restore a device's configuration](https://github.com/bitranox/sercomm-printserver/blob/main/docs/usage.md#configuration-of-the-device);
  without `--yes` you only see what would change.
- [Print a file](https://github.com/bitranox/sercomm-printserver/blob/main/docs/usage.md#printing) over LPD or a RAW port, from a script too.
- [Find a port that accepts jobs and loses them](https://github.com/bitranox/sercomm-printserver/blob/main/docs/usage.md#a-wedged-port), and restart the device only
  when there is one.
- [Reach a device whose address is lost or unusable](https://github.com/bitranox/sercomm-printserver/blob/main/docs/usage.md#a-device-without-a-usable-address) through
  its MAC address.
- [Do the same from Python](https://github.com/bitranox/sercomm-printserver/blob/main/docs/python-api.md), with fakes to test your code without a device.

## What it does

- Nothing on the device changes without `--yes`. The actions that can cut a device off or open it up
  also want its name (`--confirm-name`).
- Every device command answers in JSON on request, with
  [exit codes](https://github.com/bitranox/sercomm-printserver/blob/main/docs/usage.md#json-and-exit-codes) a script can rely on.
- It was measured on a PS301 with firmware 6022 and 6A10. For the other models it relies on their
  firmware images and manuals.
- A password does not protect these devices: anyone on the network can clear it without logging in.
  Keep them on a network you trust.
- It sends your file as it is. The file must already be in the printer's language.

## Quick start

With an up-to-date [uv](https://docs.astral.sh/uv/) ([install or update it](https://github.com/bitranox/sercomm-printserver/blob/main/INSTALL.md#install-or-update-uv)):

```bash
uv tool install --managed-python --python 3.15 --compile-bytecode --exclude-newer "7 days" --exclude-newer-package "sercomm-printserver=false" --exclude-newer-package "ipscout=false" --exclude-newer-package "lib-log-rich=false" --exclude-newer-package "lib-layered-config=false" --exclude-newer-package "lib-cli-exit-tools=false" sercomm-printserver
```

Then search the networks this computer is attached to:

```bash
sercomm-printserver discover
```

Packages younger than seven days are skipped, so a hijacked release that is pulled within that time
does not reach you; only this project's own packages are exempt. The
[installation page](https://github.com/bitranox/sercomm-printserver/blob/main/INSTALL.md) explains each option and has the executables that need no Python.

## Claude Code skill

The repository ships a skill that lets Claude Code operate these devices:

```text
/plugin marketplace add bitranox/sercomm-printserver
/plugin install sercomm-printserver@sercomm-printserver
```

## Documentation

- [Installation](https://github.com/bitranox/sercomm-printserver/blob/main/INSTALL.md)
- [Command line](https://github.com/bitranox/sercomm-printserver/blob/main/docs/usage.md)
- [Python API](https://github.com/bitranox/sercomm-printserver/blob/main/docs/python-api.md)
- [Configuration](https://github.com/bitranox/sercomm-printserver/blob/main/CONFIG.md)
- [Device notes](https://github.com/bitranox/sercomm-printserver/blob/main/docs/Manual-PS301.md) (German): models, firmware versions, protocols
- [CONFIG keys](https://github.com/bitranox/sercomm-printserver/blob/main/docs/config-keys.md) of the devices
- [Changelog](https://github.com/bitranox/sercomm-printserver/blob/main/CHANGELOG.md)
- [AI stance](https://github.com/bitranox/sercomm-printserver/blob/main/ai-stance.md)
- [AI transparency](https://github.com/bitranox/sercomm-printserver/blob/main/ai-transparency.md)
- [Contributing](https://github.com/bitranox/sercomm-printserver/blob/main/CONTRIBUTING.md), [development](https://github.com/bitranox/sercomm-printserver/blob/main/DEVELOPMENT.md) and the
  [module reference](https://github.com/bitranox/sercomm-printserver/blob/main/docs/systemdesign/module_reference.md)

## License

[MIT](https://github.com/bitranox/sercomm-printserver/blob/main/LICENSE)
