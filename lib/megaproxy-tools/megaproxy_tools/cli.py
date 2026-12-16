"""Shared configuration startup and safe error reporting."""

import json
import sys

from . import config as configuration
from . import sync


def command_config(folder, no_sync=False):
    with sync.config_lock(folder):
        config = configuration.load_config(folder)
        return config if no_sync else sync.sync_config(folder, config)


def initialize(no_sync=False):
    folder = configuration.directory()

    with sync.config_lock(folder):
        if (folder / "config.json").exists():
            config = configuration.load_config(folder)

            if not no_sync:
                sync.sync_config(folder, config)

            print(f"Configuration: {folder / 'config.json'}")
        else:
            print(f"Configuration directory: {folder}; use proxy487ctl import FILE")


def run(main):
    try:
        sys.exit(main())
    except (OSError, ValueError, RecursionError) as error:
        # Do not echo URLs or arbitrary OS errors: they can contain credentials.
        print(
            str(error)
            if isinstance(error, ValueError) and not isinstance(error, UnicodeError)
            else "Cannot read configuration or execute command",
            file=sys.stderr,
        )
        sys.exit(1)


def profile_options(parser):
    group = parser.add_mutually_exclusive_group()
    group.add_argument("-n", "--profile-name", help="select by exact profile name")
    group.add_argument(
        "-i", "--profile-index", type=int, help="select by 1-based profile index"
    )
    return group


def select_profile(config, value=None, name=None, index=None):
    profiles = config["profiles"]
    hint = "Use --profile-name (-n) or --profile-index (-i) to select explicitly"
    if name is not None:
        matches = [p for p in profiles if p.get("name") == name]
    elif index is not None:
        if not 1 <= index <= len(profiles):
            raise ValueError("Proxy number is out of range; " + hint)
        return profiles[index - 1]
    elif value is not None:
        matches = [p for p in profiles if p.get("name") == value]
        if not matches and value.isascii() and value.isdigit():
            return select_profile(config, index=int(value))
        if not matches:
            matches = [p for p in profiles if p["id"] == value]
        if not matches:
            matches = [
                p
                for p in profiles
                if p["proxy"]["host"].lower() == value.lower().rstrip(".")
            ]
    else:
        return configuration.active_profile(config)
    if len(matches) != 1:
        raise ValueError("Unknown or ambiguous profile; " + hint)
    return matches[0]


def profile_description(profile):
    proxy = profile["proxy"]
    host = proxy["host"]
    host = f"[{host}]" if ":" in host else host
    label = json.dumps(profile.get("name", ""), ensure_ascii=True)
    identifier = json.dumps(profile["id"], ensure_ascii=True)
    return f"{proxy['type']}://{host}:{proxy['port']} {label} [{identifier}]"
