# Installation

Runs on Linux, macOS and Windows. The Python package supports Python 3.10, 3.11, 3.12, 3.13, 3.14 and 3.15;
the commands below let uv bring the newest of them. The [executables](#executables-without-python)
need no Python.

## Install or update uv

Linux and macOS:

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Windows (PowerShell):

```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

You already have uv? Update it, because an old one does not know the options used below:

```bash
uv self update
```

If that answers "Self-update is only available for uv binaries installed via the standalone
installation scripts", a package manager installed uv: update it there, for example with
`brew upgrade uv` or `winget upgrade astral-sh.uv`.

## Install sercomm-printserver

```bash
uv tool install --managed-python --python 3.15 --compile-bytecode --exclude-newer "7 days" --exclude-newer-package "sercomm-printserver=false" --exclude-newer-package "ipscout=false" --exclude-newer-package "lib-log-rich=false" --exclude-newer-package "lib-layered-config=false" --exclude-newer-package "lib-cli-exit-tools=false" sercomm-printserver
```

- `--managed-python --python 3.15`: uv downloads its own Python 3.15. The Python of your system is
  not used or changed.
- `--compile-bytecode`: the `arp` commands run with `sudo`. Without this option root would leave
  files in the tool's folder that you cannot update or delete.
- `--exclude-newer "7 days"`: a cooldown. Packages released in the last seven days are skipped, so a
  hijacked release that is pulled within that time never reaches you.
- `--exclude-newer-package "...=false"`: the cooldown does not apply to this program and to the four
  libraries by the same author. A new release often needs an equally new version of them; without
  the exemptions uv then installs an older `sercomm-printserver` and does not say so.

This registers two commands for the same program, `sercomm-printserver` and `sercomm_printserver`.
If the shell does not find them, run `uv tool update-shell` and open a new shell. Check it:

```bash
sercomm-printserver --version
```

Try it without installing:

```bash
uvx --managed-python --python 3.15 --exclude-newer "7 days" --exclude-newer-package "sercomm-printserver=false" --exclude-newer-package "ipscout=false" --exclude-newer-package "lib-log-rich=false" --exclude-newer-package "lib-layered-config=false" --exclude-newer-package "lib-cli-exit-tools=false" sercomm-printserver --help
```

The state of the `main` branch instead of the latest release (needs git):

```bash
uv tool install --managed-python --python 3.15 --compile-bytecode --exclude-newer "7 days" --exclude-newer-package "sercomm-printserver=false" --exclude-newer-package "ipscout=false" --exclude-newer-package "lib-log-rich=false" --exclude-newer-package "lib-layered-config=false" --exclude-newer-package "lib-cli-exit-tools=false" "sercomm-printserver @ git+https://github.com/bitranox/sercomm-printserver"
```

To work on the program itself, see [DEVELOPMENT.md](DEVELOPMENT.md).

## Use sercomm-printserver as a library

A new project with uv's own Python 3.15:

```bash
uv init --managed-python --python 3.15 myproject
```

Add the cooldown to its `pyproject.toml`:

```toml
[tool.uv]
exclude-newer = "7 days"
exclude-newer-package = { sercomm-printserver = false, ipscout = false, lib-log-rich = false, lib-layered-config = false, lib-cli-exit-tools = false }
python-preference = "only-managed"
```

Then, in the project folder:

```bash
uv add sercomm-printserver
```

Commit the `uv.lock` this writes: it pins every package to one version and the hashes of its files.
Update with `uv lock --upgrade-package sercomm-printserver` and `uv sync`, remove with
`uv remove sercomm-printserver`. The reference is [docs/python-api.md](docs/python-api.md).

## Executables without Python

Each [GitHub release](https://github.com/bitranox/sercomm-printserver/releases/latest) carries the
program as a single file for x86_64 computers. Nothing has to be installed first.

| File name ends in         | Runs on                                                      |
|---------------------------|--------------------------------------------------------------|
| `-linux-x86_64-glibc2.28` | Linux with glibc 2.28 or newer (Debian 10, RHEL 8 and later) |
| `-linux-x86_64-glibc2.41` | Linux with glibc 2.41 or newer (Debian 13 and later)         |
| `-windows-x86_64.exe`     | Windows                                                      |

`ldd --version` shows the glibc of your Linux. The first file also runs where the second one does.
There is no executable for macOS or for ARM processors; use uv there.

Linux: download the latest release, check it and install it into `~/.local/bin`:

```bash
(
set -e
repo=bitranox/sercomm-printserver
tag=$(curl -fsSLo /dev/null -w '%{url_effective}' "https://github.com/$repo/releases/latest")
tag=${tag##*/}
file="sercomm-printserver-${tag#v}-linux-x86_64-glibc2.28"
curl -fLO --no-progress-meter "https://github.com/$repo/releases/download/$tag/$file"
curl -fLO --no-progress-meter "https://github.com/$repo/releases/download/$tag/SHA256SUMS"
sha256sum --check --ignore-missing SHA256SUMS
mkdir -p ~/.local/bin
install -m 755 "$file" ~/.local/bin/sercomm-printserver
)
```

Windows (PowerShell):

```powershell
& {
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$release = Invoke-RestMethod "https://api.github.com/repos/bitranox/sercomm-printserver/releases/latest"
$exe = $release.assets | Where-Object name -Like "*-windows-x86_64.exe"
$sums = $release.assets | Where-Object name -EQ "SHA256SUMS"
Invoke-WebRequest $exe.browser_download_url -OutFile $exe.name -UseBasicParsing
Invoke-WebRequest $sums.browser_download_url -OutFile SHA256SUMS -UseBasicParsing
$line = Select-String -Path SHA256SUMS -Pattern $exe.name -SimpleMatch
$expected = ($line.Line -split "\s+")[0]
if ((Get-FileHash $exe.name -Algorithm SHA256).Hash -ne $expected) { throw "Checksum mismatch: delete $($exe.name)" }
New-Item -ItemType Directory -Force "$HOME\.local\bin" | Out-Null
Move-Item -Force $exe.name "$HOME\.local\bin\sercomm-printserver.exe"
}
```

If the shell does not find the program afterwards, add `~/.local/bin` (Windows:
`%USERPROFILE%\.local\bin`) to your `PATH`.

- The checksum proves that the download is complete and is the released file. It does not prove who
  made it.
- The Windows program is not signed. Started from the Explorer it can raise a warning ("Windows
  protected your PC"); "More info" shows the button that runs it anyway.

## Update

```bash
uv tool upgrade sercomm-printserver
```

The Python version, the cooldown and the exemptions you installed with are kept. For an executable,
run its download block again; it replaces the file.

## Uninstall

```bash
uv tool uninstall sercomm-printserver
```

Installed as an executable: delete `~/.local/bin/sercomm-printserver` (Windows:
`%USERPROFILE%\.local\bin\sercomm-printserver.exe`).

Settings files stay behind if you made any, for example with `config-deploy`:
[CONFIG.md](CONFIG.md#file-locations) lists where they are.
