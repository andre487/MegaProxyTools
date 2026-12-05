"""Identify the source commit used by a subscription client."""

import pathlib
import subprocess as sp


def commit_timestamp():
    package = pathlib.Path(__file__).resolve().parent
    stamp = (package / "COMMIT_TIMESTAMP").read_text(encoding="ascii").strip()
    if stamp.isascii() and stamp.isdecimal():
        return stamp

    checkout = package.parents[2]
    if stamp.startswith("$Format:") and (checkout / ".git").exists():
        try:
            return sp.check_output(
                [
                    "git",
                    "-C",
                    str(checkout),
                    "log",
                    "-1",
                    "--no-show-signature",
                    "--format=%ct",
                    "HEAD",
                ],
                stderr=sp.DEVNULL,
                text=True,
            ).strip()
        except (OSError, sp.CalledProcessError):
            pass
    return "0+unreleased"


if __name__ == "__main__":
    print(commit_timestamp())
