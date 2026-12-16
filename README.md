# MegaProxyTools

<p align="center">
  <img src="docs/assets/icon-radius.svg" width="160" alt="MPX — MegaProxyTools">
</p>

Run individual commands with or without a proxy. Python standard library only; macOS, Linux and Windows.
Part of [MegaProxy](https://github.com/andre487/MegaProxyServer).

Documentation: **[English](docs/en/README.md)** · **[Русский](docs/ru/README.md)**

## Quick start

Requires Python 3.10+, Bash, curl and tar on macOS or Linux. No Git, pip, virtualenv or background service.

```sh
curl -fsSL https://raw.githubusercontent.com/andre487/MegaProxyTools/main/install.sh | bash
```

```sh
proxy487ctl import /path/to/MegaProxy.json
proxy487ctl list
proxy487ctl choose
```

```sh
proxy487 curl https://example.com
noproxy487 curl https://example.com
```

Run the same install command to update; configuration is retained.
For a live Git checkout, use `./install.sh --git` or `INSTALL_FROM_GIT=1 ./install.sh`.
With a piped installer, `bash -s -- --git` clones into `~/.local/src/MegaProxyTools`
and links the commands from there. `PREFIX` changes the installation root.
Add `~/.local/bin` to PATH if needed. Settings use MegaProxyConfig v9 in
`~/.config/megaproxy-tools/config.json` (respects `XDG_CONFIG_HOME`).
Import accepts MegaProxy JSON v8 and v9; use `proxy487ctl import -` for stdin.
Saved v8 configurations are validated and atomically migrated to v9 on first load.
HTTPS and SOCKS5 are supported; incompatible protocols/settings produce a notice.
Stable IDs are merged, existing selection and omitted non-credential options are retained.
Omitted proxy credentials are cleared.
A root `subscription` in imported JSON enables startup refresh, at most once per hour.
Use `proxy487 --no-config-sync COMMAND` or `proxy487ctl --no-config-sync list` to skip it.
Refresh logs go to stderr before command execution; failures retain saved settings.
Configuration contains secrets: never commit it.

`proxy487` defaults `NODE_USE_ENV_PROXY=1` so supported Node.js clients read proxy
variables. Existing environment and `default.env` values take precedence;
`noproxy487` removes this flag. Node.js supports it for `fetch` from 22.21.0/24.0.0,
and for `http`/`https` from 22.21.0/24.5.0. Older versions need application-specific
configuration; built-in Node.js proxy support does not support SOCKS.
See [Node.js proxy configuration](https://nodejs.org/en/learn/http/enterprise-network-configuration)
and the runtime compatibility notes in the documentation.

## Windows installation

First install **Python 3.10+** following the [official Python installation guide for Windows](https://docs.python.org/3/using/windows.html). Reopen your terminal and check `python --version`.

In PowerShell, download and execute the installer through Python:

```powershell
irm 'https://raw.githubusercontent.com/andre487/MegaProxyTools/main/win/remote_install.py' | python -
```

For a persistent Git checkout (requires Git):

```powershell
irm 'https://raw.githubusercontent.com/andre487/MegaProxyTools/main/win/remote_install.py' | python - --git
```

Alternatively, download the Python installer, then run it from cmd or PowerShell:

```console
curl.exe -fL https://raw.githubusercontent.com/andre487/MegaProxyTools/main/win/remote_install.py -o megaproxy-install.py
python megaproxy-install.py
```

Run the Python installer with `--git` for a persistent Git checkout (Git must be installed):

```console
python megaproxy-install.py --git
```

The default root is `%LOCALAPPDATA%\MegaProxyTools`; `PREFIX` overrides it.
Copy mode downloads a ZIP and runs its `win/install.py` using the current Python.
Git mode clones into `PREFIX\src\MegaProxyTools`; repeated runs update through
fast-forward and reject dirty or unrelated checkouts. `MEGAPROXY_TOOLS_REF` selects
a branch, tag or commit (default `main`). Use the same ref in the download URL if
you also need that version of the bootstrap itself.

Commands are generated as `.cmd` wrappers that resolve Python through PATH. The
installer updates the user PATH without administrator privileges; reopen the
terminal afterward. Neither installation nor `proxy487ctl upgrade` invokes
PowerShell or changes its execution policy. Upgrade preserves configuration and
repeats the recorded installation mode using Python.

For a local checkout, run `python win/install.py` or `python win/install.py --git`.
Local Git installation does not fetch or change the checkout. Keep the checkout at
the same path while using it. Downloaded ZIPs have path and size validation; no
package signature is currently verified. For uninstalling, remove the installation
directory and its user PATH entry. Configuration remains separate.

## Diagnostics

```sh
proxy487ctl diagnose
proxy487ctl diagnose --speed --megabytes 10
proxy487ctl diagnose --speed --compare
```

Checks the selected proxy; speed measurement is optional (10, 25 or 50 MB each way).
`--compare` also tests a direct connection. Diagnostics require curl 8.4+ with TLS
and HTTPS-proxy support; HTTP/2 depends on the curl build.

## Development

```sh
python3 -m unittest discover -s tests -v
sh -n install.sh
uvx --from ruff==0.17.3 ruff check .
uvx --from ruff==0.17.3 ruff format --check .
```

On Windows, run the same suite with:

```powershell
python -m unittest discover -s tests -v
```

The suite tests installed commands by name in cmd and PowerShell, arguments and
exit codes, copy/Git installation, user PATH updates and process locking. Tests
use temporary directories and mock registry writes; your user PATH is unchanged.
POSIX installer tests are skipped on Windows. CI runs Python 3.10 and 3.14 on
Windows, Linux and macOS.

## License

See [LICENSE](LICENSE). Icon from [MegaProxyServer](https://github.com/andre487/MegaProxyServer).

`proxy487ctl refresh` performs a manual subscription refresh even while paused.
`proxy487ctl sync-status` shows local timestamps, successful source index and error status.

Run `proxy487ctl upgrade` to repeat the recorded installation method in the same
prefix and from the same branch/tag/commit. Managed Git installations retain their
clean-checkout and fast-forward checks. Direct working-copy runs and installations
linked to a developer checkout skip upgrades successfully without network access;
update that checkout manually. Older installations without installation metadata
must run the installer once before using `upgrade`. No proxy configuration is needed.

Choose by exact name before interpreting a number, then by ID or hostname:
`proxy487ctl choose "Work profile"`. Use `choose -n "Work profile"` or `choose -i 2`
to select explicitly. Duplicate names require an index. Selection prints the proxy
address, name and ID without credentials.

`proxy487 -n "Work profile" curl https://example.com` or `proxy487 -i 2 COMMAND`
selects a profile for that invocation without saving it. All proxy487 options must
precede COMMAND; everything after COMMAND belongs to the child program.

Run `proxy487ctl status` to show the current proxy without credentials and make one
HTTPS request through it to Cloudflare. Output includes exit IP, country and total
request time; failures return a nonzero exit code. Requires curl 8.4+ with support
for the selected proxy transport. Status does not refresh subscriptions, test a
direct route or run speed measurements.
