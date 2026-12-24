# Command line

Every command, option, default and exit code of `sercomm-printserver`. The Python side is in
[python-api.md](python-api.md), the settings files are in [CONFIG.md](../CONFIG.md).

```bash
sercomm-printserver [GLOBAL OPTIONS] COMMAND [OPTIONS] [ARGUMENTS]
```

`sercomm_printserver` (with an underscore) is the same program. `-h` or `--help` works after every
command.

## Contents

- [Global options](#global-options)
- [Commands](#commands)
- [Options of the device commands](#options-of-the-device-commands)
- [Finding and reading devices](#finding-and-reading-devices)
- [Configuration of the device](#configuration-of-the-device)
- [Restart, password, factory settings](#restart-password-factory-settings)
- [Printing](#printing)
- [A wedged port](#a-wedged-port)
- [A device without a usable address](#a-device-without-a-usable-address)
- [Settings of the program](#settings-of-the-program)
- [JSON and exit codes](#json-and-exit-codes)

## Global options

They go before the command name.

| Option                           | Default                    | Meaning                                                            |
|----------------------------------|----------------------------|--------------------------------------------------------------------|
| `--version`                      |                            | show the version and exit                                          |
| `--profile NAME`                 | none                       | load the configuration of a [named profile](../CONFIG.md#profiles) |
| `--set SECTION.KEY=VALUE`        | none                       | override one setting for this call; repeatable                     |
| `--env-file FILE`                | search upward for a `.env` | read this `.env` file instead                                      |
| `--traceback` / `--no-traceback` | `--no-traceback`           | show the full Python traceback on errors                           |

## Commands

"Confirm" names what a command that changes the device needs; without it the command exits 77 and
changes nothing.

| Command                          | Does                                                    | Confirm                   | Its own options                                                             |
|----------------------------------|---------------------------------------------------------|---------------------------|-----------------------------------------------------------------------------|
| `discover`                       | find print servers on the network                       |                           | `--network CIDR` (repeatable)                                               |
| `device-info`                    | names, MAC, firmware, addresses                         |                           |                                                                             |
| `firmware`                       | firmware version                                        |                           |                                                                             |
| `status`                         | state and printer of each port                          |                           |                                                                             |
| `check`                          | tell a wedged port from a busy one                      | `--yes` with `--reset`    | `--reset`                                                                   |
| `queue [QUEUE]`                  | LPD queue state, `L1` by default                        |                           | `--long`                                                                    |
| `device-config show`             | the whole CONFIG                                        |                           |                                                                             |
| `device-config get KEY`          | one value, by token (`IP_ADDR`) or line number (`4000`) |                           |                                                                             |
| `device-config set KEY=VALUE...` | change values                                           | `--yes`                   | `--no-apply`                                                                |
| `device-config export PATH`      | save the CONFIG to a file                               |                           |                                                                             |
| `device-config import PATH`      | write an exported CONFIG                                | `--yes`                   | `--no-apply`                                                                |
| `reset`                          | restart the device                                      | `--yes`                   | `--no-wait`                                                                 |
| `password set`                   | set the login password                                  | `--yes`                   | `--from-file FILE`                                                          |
| `password clear`                 | clear the login password                                | `--yes`, `--confirm-name` |                                                                             |
| `store-ip`                       | keep the current address as the static one              | `--yes`, `--confirm-name` |                                                                             |
| `factory-default`                | factory settings                                        | `--yes`, `--confirm-name` |                                                                             |
| `print lpd QUEUE SOURCE`         | print a file (`-`: standard input) by LPD               |                           | `--job-name NAME` (`job`)                                                   |
| `print raw PRINTER SOURCE`       | print a file (`-`: standard input) to a RAW port        |                           | `--row base\|dsi` (`base`), `--verify`, `--verify-timeout` (30 s; 0.1-3600) |
| `arp reach`                      | read a device through its MAC address                   |                           | `--mac`, `--ip` (both required), `--interface`                              |
| `arp assign-ip`                  | give that device a static address                       | `--yes`                   | as `arp reach`, `--netmask`, `--gateway`                                    |
| `arp factory-reset`              | factory settings for that device                        | `--yes`, `--confirm-name` | as `arp reach`                                                              |
| `config`                         | show the merged settings of this program                |                           | `--format human\|json` (`human`), `--section`, `--profile`                  |
| `config-deploy`                  | write the default settings files                        |                           | see [CONFIG.md](../CONFIG.md#deploy-configuration-files)                    |
| `config-generate-examples`       | write one placeholder file per settings layer           |                           | `--destination DIR` (required), `--force`                                   |
| `info`                           | package metadata                                        |                           |                                                                             |

`--confirm-name NAME` takes the device's server name or its default name (`device-info` shows both),
in any case. `arp factory-reset` takes only the default name, `SC` plus the last six hex digits of
the MAC.

## Options of the device commands

| Option              | Default                            | Applies to                                                            |
|---------------------|------------------------------------|-----------------------------------------------------------------------|
| `--host ADDRESS`    | `[device] host` of the settings    | every device command except `discover` and `arp`                      |
| `--timeout SECONDS` | `[device] timeout`, 10 s (0.1-600) | one network operation; for `discover` the wait per host, 3 s (0.1-60) |
| `--json`            | off                                | answer as indented JSON                                               |
| `--json-bare`       | off                                | answer as one line of JSON                                            |

To avoid typing `--host` each time, set the address once:

```bash
export SERCOMM_PRINTSERVER___DEVICE__HOST=192.0.2.52
sercomm-printserver status
```

## Finding and reading devices

```bash
sercomm-printserver discover [--network 192.0.2.0/24]   # reads the FTP greeting only, never logs in
sercomm-printserver device-info                         # PSINF: names, MAC, firmware, addresses
sercomm-printserver firmware                            # firmware version, no login needed
sercomm-printserver status                              # port state and printer status
sercomm-printserver check                               # wedged ports (see "A wedged port"); exit 3 on one
sercomm-printserver queue L2 [--long]                   # LPD queue state (default L1); sends no print data
```

Without `--network`, `discover` searches this host's networks up to 4096 addresses in all and
lists the networks beyond that budget under `skipped`. Named networks (`--network` can be given
more than once) that hold more than 4096 host addresses together are refused (exit 22) before
anything is probed. `--timeout` is the wait for each host's greeting (default 3 s).

## Configuration of the device

```bash
sercomm-printserver device-config show                  # the whole CONFIG, typed
sercomm-printserver device-config get IP_ADDR           # one value, by token or line number
sercomm-printserver device-config set DHCP_MODE=Disable IP_ADDR=192.0.2.60          # shows the diff
sercomm-printserver device-config set DHCP_MODE=Disable IP_ADDR=192.0.2.60 --yes    # writes it
sercomm-printserver device-config export backup.cfg
sercomm-printserver device-config import backup.cfg --yes
```

A write restarts the device and waits until it answers again, at its new address when the
change moved it. The wait reads the device's SNMP uptime (community `public`): a device whose
SNMP agent does not answer fails after 120 s with exit 69, even though the change was applied.
With DHCP switched on nothing waits, because the new address is the DHCP server's choice.
`--no-apply` stores the change without the restart; it takes effect at the next `reset --yes`.
`reset --no-wait` returns without waiting.

`device-config import` takes a file as `device-config export` wrote it. A CONFIG is about 2 KB, so
a file larger than 64 KiB is refused (exit 22) without being read whole.

## Restart, password, factory settings

```bash
sercomm-printserver reset --yes
sercomm-printserver password set --yes                  # hidden prompt, or --from-file FILE
sercomm-printserver password clear --yes --confirm-name PS_EXAMPLE
sercomm-printserver store-ip --yes --confirm-name PS_EXAMPLE
sercomm-printserver factory-default --yes --confirm-name PS_EXAMPLE
```

`store-ip` stores the address the device answers on now as its static address.

`password set` never takes the password on the command line: it asks with a hidden prompt, or
reads the first line of `--from-file` (only that line is read; a line ends at `\n`, `\r\n` or
`\r`). The device stores at most 19 printable ASCII characters; anything else is refused
(exit 22).

After `factory-default` the device restarts with its stored address set to 0.0.0.0, DHCP
switched on and its name empty. It answers wherever a DHCP server puts it (measured: the old
address again, so the address alone does not show the reset happened). Without a DHCP server it
has no usable address: bring it back with `arp assign-ip`. Its login is then the default name
`SC` plus the last six hex digits of its MAC, and `--confirm-name` takes only that name. Export
its configuration first (`device-config export`) if you want to restore it afterwards.

A password does not protect these devices: the firmware lets anyone on the network clear it
without logging in. Keep them on a network you trust.

## Printing

```bash
sercomm-printserver print lpd L1 page.prn               # LPD queue L1..L8
cat page.prn | sercomm-printserver print lpd L2 -
sercomm-printserver print raw 1 page.prn                # RAW port of logical printer 1
sercomm-printserver print raw 3 page.prn --row dsi      # the same printer on port 4030
```

Only L1..L3 have a RAW port, and RAW data goes wherever that logical printer is routed, just like
an LPD job. Each of them has a RAW port in two rows, fixed by the firmware (no CONFIG key sets
them): `--row base` (the default) sends to `raw_port_base` + 0/1/2, 9100-9102 by default, and
`--row dsi` to the vendor's direct socket ports 4010/4020/4030. Firmware 6022 opens both rows,
firmware 6A10 only the DSI row: on 6A10, 9100-9102 refuse every connect (measured on a PS301).
`raw_port_rows(firmware)` in the Python API returns the rows of a measured firmware.

Data that no printer takes stays queued and keeps the port busy until a restart (`reset --yes`), so
never send a test job, LPD or RAW, to a port without a printer. An LPD job there fails after `--timeout` with exit 76, because the device holds back its acknowledgement.
`print lpd` names the job `job` unless `--job-name` says otherwise (1 to 99 printable ASCII
characters, no spaces). An empty job is refused (exit 22) before the device is contacted.

Both commands stream the data: a job of any size is read and sent in pieces of at most 64 KiB, so
it never sits in memory whole. LPD puts the size in front of the data, so `print lpd` from a pipe
first copies the data to a temporary file (in `TMPDIR`); when that fails, for example on a full disk,
it exits 74 before the device is contacted. A file that grows or shrinks while `print lpd` sends
it stops the job without its end-of-file byte and exits 65: an LPD server discards such a job, but
this device prints data as it arrives, so part of it may be on paper. The reported size is the
number of bytes sent, also for a pipe.

`print raw` succeeds as soon as the device took the bytes, whatever the port is doing: a port held
by another job accepts a new one, and a job that blocks the port afterwards goes unnoticed. With
`--verify` it waits for the port the printer is routed to to read `Idle`, sends, and waits again,
each for up to `--verify-timeout` seconds (default 30; raise it for a long job;
`--verify-timeout` without `--verify` is a usage error). A port still busy
before the send exits 75 with nothing sent, so sending later is safe. After the send it exits 110:
the data was sent, so do not resend it blindly. `Idle` means the port is free again, not that a
page came out.

```bash
sercomm-printserver print raw 3 label.dpl --verify
```

`print raw` reads the device's configuration first (one FTP session). A printer on the serial
port gets its data at the port's baud rate, and a RAW connection opened before the device has
passed the previous job on loses its data and wedges the port. So for a printer routed to `SP` the
connection stays open until the job has crossed the serial line (bytes / (baud / bits per frame),
plus 0.25 s), about 2.4 s for 2 KB at 9600 8N1. A printer on a parallel or USB port gets no wait.

## A wedged port

A port can be left reading `Printing`, occupied by `Direct Socket`, 0 bytes serviced, with no
client connected: a RAW connection that lost its data (another program opened one too early, or a
job was sent while the device still passed the previous one on). Every later job to it is
accepted and lost. `status` cannot tell this from a client that holds the port, since an open
connection reads the same. `check` can: it makes a bare connect, with no data, to each RAW port
routed there, in the base row unless the firmware opens only the DSI row (6A10). A wedged port
accepts it, a held one refuses it. A port counts as wedged only if every such connect got in, so a live job is never reported as one. A port that reads like a wedge
but has no RAW port routed to it (only L1..L3 have one) cannot be probed and is reported
`unprobed`; it does not count as wedged.

```bash
sercomm-printserver check                       # idle / printing / held / wedged / unprobed per port; exit 3 on a wedge
sercomm-printserver check --reset --yes         # restart only if a port is wedged, then check again
```

Only a restart clears a wedge, and it restarts every port, so `--reset` acts only when a port is
wedged and exits 0 only once the check after the restart finds none. `--reset` without `--yes` is
refused (exit 77). With `--json`, a found wedge gives an envelope with `"ok":false` and the full
answer under `data`. `print raw --verify` names a wedge, or another client, in its exit 75 and 110 messages. Not found by `check`: a RAW port that
refuses every connect while `status` reads it idle (`print raw` reports that one when it cannot
connect), and an idle port whose printer does not answer.

## A device without a usable address

The device answers any address this host maps to its MAC, which is how the vendor manuals
configure a new unit ("ARP trick"). `arp` borrows a free address in this host's subnet for the
call and removes the ARP entry afterwards. It needs root on Linux (or both `CAP_NET_ADMIN`, to
write the ARP entry, and `CAP_NET_RAW`, to check by an ARP request that the address is free), root
on macOS, or Administrator on Windows. An address another machine holds, or one this host cannot
check, is refused before anything is written (exit 22 and 13). `--interface` picks the network
interface; `assign-ip` keeps the device's netmask and gateway unless `--netmask` / `--gateway`
are given, and always switches DHCP off.

```bash
sudo "$(command -v sercomm-printserver)" arp reach --mac 00:c0:02:12:34:56 --ip 192.0.2.77
sudo "$(command -v sercomm-printserver)" arp assign-ip --mac 00:c0:02:12:34:56 --ip 192.0.2.77 --yes
sudo "$(command -v sercomm-printserver)" arp factory-reset --mac 00:c0:02:12:34:56 --ip 192.0.2.77 --yes --confirm-name SC123456
```

`sudo` searches only its own fixed list of folders, and uv installs into `~/.local/bin`, so a plain
`sudo sercomm-printserver` often ends in "command not found". `"$(command -v sercomm-printserver)"`
passes the full path. On Windows, open the terminal as Administrator instead.

## Settings of the program

These commands read and write the settings of `sercomm-printserver` itself, never the device.

```bash
sercomm-printserver config                         # the merged configuration
sercomm-printserver config --section device
sercomm-printserver config-deploy --target user    # Linux: ~/.config/sercomm-printserver/config.toml
sercomm-printserver --set device.host=192.0.2.52 status
sercomm-printserver config-generate-examples --destination ./examples   # one placeholder file per layer
sercomm-printserver info                           # package metadata (name, version, ...)
```

| Environment variable                     | Effect                                                                 |
|------------------------------------------|------------------------------------------------------------------------|
| `SERCOMM_PRINTSERVER___<SECTION>__<KEY>` | override one setting, for example `SERCOMM_PRINTSERVER___DEVICE__HOST` |
| `LOG_*`                                  | override one logging setting, for example `LOG_CONSOLE_LEVEL=DEBUG`    |
| `TMPDIR`                                 | where `print lpd` stores data from a pipe before it sends it           |

Every key, file location and the order in which they override each other:
[CONFIG.md](../CONFIG.md).

## JSON and exit codes

Every device command takes `--json` (indented) or `--json-bare` (one line). stdout then carries
only the envelope; anything meant for a person goes to stderr. Success and failure look like this:

```json
{"ok":true,"command":"firmware","data":{"host":"192.0.2.52","firmware":"6022"},"skipped":[]}
{"ok":false,"command":"firmware","error":"ConfigurationError","message":"no device given: pass --host or set [device] host in the configuration"}
```

A usage error (an unknown option, `print raw 4`) is reported by the command-line parser before
any JSON is written: exit 2 and a usage message on stderr. Exit codes do not depend on the format.

| Exit code | Meaning                                                                                                                                                           |
|-----------|-------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| 0         | done                                                                                                                                                              |
| 1         | any other failure, such as an ARP table this host could not change                                                                                                |
| 2         | usage error: a missing or invalid option or argument, a file to read that does not exist                                                                          |
| 3         | `check`: a port is wedged (with `--reset`: still wedged after the restart)                                                                                        |
| 13        | this host lacks a right (`arp`: the ARP table or sending an ARP request; `config-deploy`: a system dir)                                                           |
| 22        | invalid argument, such as an empty print job, a malformed address, a password the device cannot store, a CONFIG file over 64 KiB or an unknown `config --section` |
| 65        | `print lpd`: the file changed size while it was sent; do not resend blindly                                                                                       |
| 69        | the device did not answer, or did not come back after a restart; no print data reached it, so a resend is safe                                                    |
| 74        | `print lpd`: a pipe could not be spooled to `TMPDIR`, nothing was sent                                                                                            |
| 75        | `print raw --verify`: the port stayed busy before the send, nothing was sent                                                                                      |
| 76        | the device answered something this firmware family does not send, or stored a value other than the one sent (rare: run the command again)                         |
| 77        | refused: confirmation missing, the device wants a login, or a wrong password                                                                                      |
| 78        | configuration error: no device address, an invalid `[device]` or `[lib_log_rich]` setting, a file that is not valid TOML                                          |
| 110       | `print raw`: the data was sent and then the connection was lost, or (`--verify`) the port was not read as idle; do not resend blindly                             |

Interrupted runs end with the usual signal codes: 130 (Ctrl+C), 141 (the reader of the output closed
the pipe), 143 (SIGTERM).
