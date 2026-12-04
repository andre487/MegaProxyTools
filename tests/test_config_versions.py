import json
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(
    0, str(pathlib.Path(__file__).resolve().parents[1] / "lib/megaproxy-tools")
)

from megaproxy_tools import config


class ConfigVersions(unittest.TestCase):
    def document(self, version):
        return {
            "schema": config.SCHEMA_ID,
            "version": version,
            "profiles": [
                {
                    "id": "saved",
                    "name": "Saved",
                    "proxy": {
                        "type": "HTTPS",
                        "host": "proxy.example",
                        "port": 443,
                        "username": "user",
                        "password": "secret",
                    },
                }
            ],
            "activeProfileId": "saved",
            "routing": {"bypassLocalNetworks": False},
            "subscription": {
                "url": "https://config.example/feed",
                "password": "feed-secret",
            },
        }

    def test_import_accepts_both_versions_and_returns_v9(self):
        for version in (8, 9):
            with self.subTest(version=version):
                self.assertEqual(
                    config.parse_import(json.dumps(self.document(version))),
                    self.document(9),
                )

    def test_saved_v8_migrates_once_without_losing_supported_fields(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = pathlib.Path(temporary)
            path = folder / "config.json"
            config.atomic_write(path, self.document(8))
            self.assertEqual(config.load_config(folder), self.document(9))
            self.assertEqual(
                json.loads(path.read_text(encoding="utf-8")), self.document(9)
            )
            with mock.patch.object(config, "atomic_write") as write:
                self.assertEqual(config.load_config(folder), self.document(9))
                write.assert_not_called()

    def test_invalid_saved_v8_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = pathlib.Path(temporary)
            document = self.document(8)
            del document["profiles"][0]["proxy"]["port"]
            path = folder / "config.json"
            path.write_text(json.dumps(document))
            before = path.read_bytes()
            with self.assertRaises(ValueError):
                config.load_config(folder)
            self.assertEqual(path.read_bytes(), before)

    def test_failed_migration_keeps_original_file(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = pathlib.Path(temporary)
            path = folder / "config.json"
            config.atomic_write(path, self.document(8))
            before = path.read_bytes()
            with (
                mock.patch.object(
                    config.os, "replace", side_effect=OSError("write failed")
                ),
                self.assertRaises(OSError),
            ):
                config.load_config(folder)
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(folder.iterdir()), [path])
