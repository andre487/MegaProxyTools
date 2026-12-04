"""Install Windows sources from GitHub without a PowerShell bootstrap."""

import argparse
import os
import shutil
import stat
import subprocess as sp
import sys
import tempfile
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

REPOSITORY = "https://github.com/andre487/MegaProxyTools.git"
ARCHIVE_LIMIT = 50 * 1024 * 1024


def download(url, path):
    with urllib.request.urlopen(url, timeout=30) as response:
        with path.open("wb") as output:
            remaining = ARCHIVE_LIMIT
            while chunk := response.read(min(65536, remaining + 1)):
                remaining -= len(chunk)
                if remaining < 0:
                    raise ValueError("Source archive exceeds 50 MiB")
                output.write(chunk)


def unpack(archive, destination):
    destination = destination.resolve()
    with zipfile.ZipFile(archive) as package:
        entries = package.infolist()
        if (
            len(entries) > 10000
            or sum(e.file_size for e in entries) > 100 * 1024 * 1024
        ):
            raise ValueError("Source archive is too large")
        for entry in entries:
            name = entry.filename.replace("\\", "/")
            target = (destination / name).resolve()
            if (
                target != destination
                and destination not in target.parents
                or stat.S_ISLNK(entry.external_attr >> 16)
                or ":" in name
            ):
                raise ValueError("Unsafe source archive path")
        package.extractall(destination)
    roots = list(destination.iterdir())
    if len(roots) != 1 or not (roots[0] / "win/install.py").is_file():
        raise ValueError("Invalid source archive")
    return roots[0]


def run(prefix, ref, git=False, env=None):
    if not isinstance(ref, str) or not ref or ref.startswith("-"):
        raise ValueError("Invalid Git ref")
    prefix = Path(prefix).resolve()
    environment = dict(
        os.environ if env is None else env, PREFIX=str(prefix), MEGAPROXY_TOOLS_REF=ref
    )
    if git:
        if not shutil.which("git", path=environment.get("PATH")):
            raise ValueError("Git is required: winget install --id Git.Git --exact")
        source = prefix / "src/MegaProxyTools"

        def execute(*args):
            return sp.run(
                ["git", *args],
                env=environment,
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
            ).stdout.strip()

        try:
            if source.exists():
                root = execute("-C", str(source), "rev-parse", "--show-toplevel")
                origin = execute(
                    "-C", str(source), "config", "--get", "remote.origin.url"
                )
                if Path(root).resolve() != source.resolve() or origin != REPOSITORY:
                    raise ValueError(
                        "Source directory is not a MegaProxyTools checkout"
                    )
                if execute("-C", str(source), "status", "--porcelain"):
                    raise ValueError(
                        "Source checkout has local changes; update it manually"
                    )
            else:
                source.parent.mkdir(parents=True, exist_ok=True)
                execute("clone", "--", REPOSITORY, str(source))
            execute("-C", str(source), "fetch", "origin", ref)
            execute("-C", str(source), "checkout", ref, "--")
            execute("-C", str(source), "merge", "--ff-only", "FETCH_HEAD")
        except sp.CalledProcessError:
            raise ValueError(
                "Git update failed; update the checkout manually"
            ) from None
        return sp.run(
            [sys.executable, str(source / "win/install.py"), "--git"], env=environment
        ).returncode

    with tempfile.TemporaryDirectory(prefix="megaproxy-install-") as temporary:
        folder = Path(temporary).resolve()
        archive = folder / "source.zip"
        url = (
            "https://codeload.github.com/andre487/MegaProxyTools/zip/"
            + urllib.parse.quote(ref, safe="")
        )
        download(url, archive)
        destination = folder / "source"
        destination.mkdir()
        try:
            source = unpack(archive, destination)
        except zipfile.BadZipFile:
            raise ValueError("Invalid source archive") from None
        return sp.run(
            [sys.executable, str(source / "win/install.py")], env=environment
        ).returncode


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    if os.name != "nt":
        parser.error("Use install.sh on POSIX")
    if sys.version_info < (3, 10):
        parser.exit(1, "Python 3.10+ is required\n")
    parser.add_argument("--git", action="store_true")
    arguments = parser.parse_args()
    mode = os.environ.get("INSTALL_FROM_GIT", "0")
    try:
        if mode not in ("0", "1"):
            raise ValueError("INSTALL_FROM_GIT must be 0 or 1")
        prefix = (
            os.environ.get("PREFIX")
            or Path(os.environ["LOCALAPPDATA"]) / "MegaProxyTools"
        )
        raise SystemExit(
            run(
                prefix,
                os.environ.get("MEGAPROXY_TOOLS_REF") or "main",
                arguments.git or mode == "1",
            )
        )
    except (OSError, ValueError) as error:
        parser.exit(1, f"Installation failed: {error}\n")
