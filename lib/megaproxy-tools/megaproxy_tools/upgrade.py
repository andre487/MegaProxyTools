"""Repeat the recorded installation without requiring proxy configuration."""

import json
import os
import pathlib
import runpy
import subprocess as sp
import tempfile
import urllib.parse
import urllib.request


def run(command):
    # Preserve the invocation path: resolving symlinks would lose the install prefix.
    script = pathlib.Path(command).absolute()
    prefix = pathlib.Path(
        os.environ.get("MEGAPROXY_TOOLS_PREFIX") or script.parent.parent
    )
    marker = prefix / "megaproxy-tools-install.json"
    if not marker.is_file():
        source = script.resolve().parent.parent
        if (source / "install.sh").is_file() and (source / "win/install.py").is_file():
            print("Source checkout: upgrade skipped; update the working copy manually.")
            return 0
        raise ValueError("Installation metadata missing; run the installer again")

    settings = json.loads(marker.read_text(encoding="utf-8"))
    if (
        not isinstance(settings, dict)
        or settings.get("mode") not in ("copy", "git")
        or not isinstance(settings.get("ref"), str)
        or not settings["ref"]
        or settings["ref"].startswith("-")
    ):
        raise ValueError("Invalid installation metadata")
    env = dict(
        os.environ,
        PREFIX=str(prefix),
        INSTALL_FROM_GIT="1" if settings["mode"] == "git" else "0",
        MEGAPROXY_TOOLS_REF=settings["ref"],
    )
    if settings["mode"] == "git" and settings.get("source") != str(
        prefix / "src" / "MegaProxyTools"
    ):
        print("Source checkout: upgrade skipped; update the working copy manually.")
        return 0

    if os.name == "nt":
        installer = runpy.run_path(
            str(script.resolve().parent.parent / "win/remote_install.py")
        )
        return installer["run"](prefix, settings["ref"], settings["mode"] == "git", env)

    relative = "install.sh"
    ref = urllib.parse.quote(settings["ref"], safe="")
    url = f"https://raw.githubusercontent.com/andre487/MegaProxyTools/{ref}/{relative}"
    with tempfile.TemporaryDirectory(prefix="megaproxy-upgrade-") as temporary:
        installer = pathlib.Path(temporary) / pathlib.Path(relative).name
        with urllib.request.urlopen(url, timeout=30) as response:
            installer.write_bytes(response.read(1024 * 1024 + 1))
        if installer.stat().st_size > 1024 * 1024:
            raise ValueError("Installer exceeds 1 MiB")
        return sp.run(["bash", str(installer)], env=env, check=False).returncode
