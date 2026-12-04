import io
import json
import os
import pathlib
import subprocess as sp
import sys
import tempfile
import unittest
import unittest.mock as mock

sys.path.insert(
    0, str(pathlib.Path(__file__).resolve().parents[1] / "lib/megaproxy-tools")
)

import megaproxy_tools.upgrade as upgrade

ROOT = pathlib.Path(__file__).resolve().parents[1]


class Upgrade(unittest.TestCase):
    def test_checkout_without_config_skips_network(self):
        with (
            mock.patch.dict(os.environ, {}, clear=True),
            mock.patch.object(upgrade.urllib.request, "urlopen") as download,
        ):
            self.assertEqual(upgrade.run(ROOT / "bin/proxy487ctl"), 0)
        download.assert_not_called()

    def test_recorded_copy_and_managed_git(self):
        with tempfile.TemporaryDirectory() as temporary:
            prefix = pathlib.Path(temporary)
            for mode in ("copy", "git"):
                windows = mock.Mock(return_value=7)
                settings = {
                    "mode": mode,
                    "ref": "release-test",
                    "source": str(prefix / "src/MegaProxyTools"),
                }
                (prefix / "megaproxy-tools-install.json").write_text(
                    json.dumps(settings)
                )
                with (
                    mock.patch.dict(os.environ, {}, clear=True),
                    mock.patch.object(
                        upgrade.urllib.request,
                        "urlopen",
                        return_value=io.BytesIO(b"installer"),
                    ) as download,
                    mock.patch.object(
                        upgrade.sp, "run", return_value=sp.CompletedProcess([], 7)
                    ) as execute,
                    mock.patch.object(
                        upgrade.runpy, "run_path", return_value={"run": windows}
                    ) as load_windows,
                ):
                    self.assertEqual(upgrade.run(prefix / "bin/proxy487ctl"), 7)
                    if os.name == "nt":
                        load_windows.assert_called_once_with(
                            str(prefix.resolve() / "win/remote_install.py")
                        )
                        windows.assert_called_once()
                        self.assertEqual(
                            windows.call_args.args[:3],
                            (prefix, "release-test", mode == "git"),
                        )
                        self.assertEqual(
                            windows.call_args.args[3]["PREFIX"], str(prefix)
                        )
                        execute.assert_not_called()
                        download.assert_not_called()
                        continue
                    args = execute.call_args
                    load_windows.assert_not_called()
                    self.assertEqual(args.kwargs["env"]["PREFIX"], str(prefix))
                    self.assertEqual(
                        args.kwargs["env"]["INSTALL_FROM_GIT"],
                        "1" if mode == "git" else "0",
                    )
                    self.assertEqual(
                        args.kwargs["env"]["MEGAPROXY_TOOLS_REF"], "release-test"
                    )
                    download.assert_called_once()

    def test_missing_or_invalid_metadata_fails_without_network(self):
        with tempfile.TemporaryDirectory() as temporary:
            prefix = pathlib.Path(temporary)
            with (
                mock.patch.dict(os.environ, {}, clear=True),
                mock.patch.object(upgrade.urllib.request, "urlopen") as download,
            ):
                with self.assertRaises(ValueError):
                    upgrade.run(prefix / "bin/proxy487ctl")
                (prefix / "megaproxy-tools-install.json").write_text(
                    '{"mode":"shell","ref":"main"}'
                )
                with self.assertRaises(ValueError):
                    upgrade.run(prefix / "bin/proxy487ctl")
            download.assert_not_called()

    @unittest.skipIf(os.name == "nt", "POSIX installer")
    def test_installer_records_prefix_mode_and_ref(self):
        with tempfile.TemporaryDirectory() as temporary:
            prefix = pathlib.Path(temporary)
            env = dict(
                os.environ,
                PREFIX=str(prefix),
                INSTALL_FROM_GIT="0",
                MEGAPROXY_TOOLS_REF="test-ref",
            )
            result = sp.run(
                ["bash", str(ROOT / "install.sh")],
                env=env,
                capture_output=True,
                text=True,
                timeout=15,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            settings = json.loads((prefix / "megaproxy-tools-install.json").read_text())
            self.assertEqual(settings["mode"], "copy")
            self.assertEqual(settings["ref"], "test-ref")
            self.assertTrue(
                (prefix / "lib/megaproxy-tools/megaproxy_tools/upgrade.py").is_file()
            )

    def test_control_upgrade_without_configuration(self):
        env = {k: v for k, v in os.environ.items() if k != "MEGAPROXY_TOOLS_PREFIX"}
        result = sp.run(
            [sys.executable, str(ROOT / "bin/proxy487ctl"), "upgrade"],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("upgrade skipped", result.stdout)
