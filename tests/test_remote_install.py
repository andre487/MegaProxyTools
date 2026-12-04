import io
import stat
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "win"))

import remote_install


class ArchiveValidation(unittest.TestCase):
    def test_rejects_oversized_expanded_archive(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary).resolve()
            entry = zipfile.ZipInfo("root/huge")
            entry.file_size = 101 * 1024 * 1024
            with mock.patch.object(remote_install.zipfile, "ZipFile") as package:
                package.return_value.__enter__.return_value.infolist.return_value = [
                    entry
                ]
                with self.assertRaisesRegex(ValueError, "too large"):
                    remote_install.unpack(folder / "source.zip", folder / "destination")
            self.assertFalse((folder / "destination").exists())

    def test_invalid_ref_and_missing_git_do_not_install(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaisesRegex(ValueError, "Invalid Git ref"):
                remote_install.run(temporary, "--bad")
            with mock.patch.object(remote_install.shutil, "which", return_value=None):
                with self.assertRaisesRegex(ValueError, "Git is required"):
                    remote_install.run(temporary, "main", git=True)
            self.assertEqual(list(Path(temporary).iterdir()), [])

    def test_rejects_traversal_and_symlinks_before_extracting(self):
        for name in ("../outside", "/outside", "root/../../outside", "root/evil"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                folder = Path(temporary).resolve()
                archive = folder / "source.zip"
                with zipfile.ZipFile(archive, "w") as package:
                    package.writestr("root/win/install.py", "raise SystemExit(0)")
                    entry = zipfile.ZipInfo(name)
                    if name == "root/evil":
                        entry.external_attr = (stat.S_IFLNK | 0o777) << 16
                    package.writestr(entry, "outside")
                destination = folder / "unpacked"
                destination.mkdir()
                with self.assertRaises(ValueError):
                    remote_install.unpack(archive, destination)
                self.assertEqual(list(destination.iterdir()), [])

    def test_download_limit(self):
        with (
            tempfile.TemporaryDirectory() as temporary,
            mock.patch.object(remote_install, "ARCHIVE_LIMIT", 8),
            mock.patch.object(
                remote_install.urllib.request,
                "urlopen",
                return_value=io.BytesIO(b"x" * 9),
            ),
        ):
            with self.assertRaisesRegex(ValueError, "exceeds"):
                remote_install.download(
                    "https://example.invalid/archive", Path(temporary) / "source.zip"
                )
