"""The npm package runs the full installer, and the installed copy survives removal of the npx cache."""
import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import venv
from pathlib import Path

from codex_copilot import VERSION

ROOT = Path(__file__).parents[1]
NODE = shutil.which("node")
NPM = shutil.which("npm")
PACKAGE = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))


def overrides(root):
    base = Path(root) / "npm home"
    return {"CODEX_HOME": str(base / "codex"), "CODEX_COPILOT_SKILLS_HOME": str(base / "skills"),
            "CODEX_COPILOT_BIN_DIR": str(base / "bin"), "CODEX_COPILOT_SHARE_DIR": str(base / "share"),
            "CODEX_COPILOT_STATE_DIR": str(base / "state")}


def run(args, env, cwd):
    child = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    child.update(env)
    return subprocess.run(args, env=child, cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True,
                          text=True, encoding="utf-8", timeout=120)


class PackageMetadata(unittest.TestCase):
    def test_bin_is_the_node_launcher(self):
        launcher = ROOT / PACKAGE["bin"]["codex-copilot"]
        self.assertTrue(launcher.read_text(encoding="utf-8").startswith("#!/usr/bin/env node\n"))
        self.assertIn(PACKAGE["bin"]["codex-copilot"], PACKAGE["files"])
        self.assertEqual(PACKAGE["version"], VERSION)

    @unittest.skipUnless(NPM, "npm is not installed")
    def test_packed_files_cover_every_tracked_product_file(self):
        with tempfile.TemporaryDirectory() as cache:
            packed = run([NPM, "pack", "--dry-run", "--json"], {"npm_config_cache": cache}, ROOT)
        self.assertEqual(packed.returncode, 0, packed.stderr)
        files = {item["path"] for item in json.loads(packed.stdout)[0]["files"]}
        tracked = subprocess.run(["git", "ls-files", "src", "skill", "agents", "bin", "VERSION"], cwd=ROOT,
                                 capture_output=True, text=True, check=True).stdout.split()
        self.assertTrue(tracked)
        self.assertEqual(set(tracked) - files, set())
        self.assertFalse([name for name in files if name.startswith(("tests/", "docs/", "videos/", ".codex-copilot/"))
                          or name.endswith((".pyc", ".pyo"))])


@unittest.skipUnless(NODE, "node is not installed")
class NodeLauncher(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.env = overrides(self.temp.name)

    def test_version_runs_the_bundled_cli(self):
        result = run([NODE, str(ROOT / "npm" / "codex-copilot.js"), "--version"], self.env, self.temp.name)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(VERSION, result.stdout)

    def test_symlink_install_is_refused_before_python_runs(self):
        for args in (["--mode", "symlink"], ["--mode=symlink"], ["--mo", "symlink"], ["--yes", "--mode", "symlink"],
                     ["--mode", "copy", "--mode", "symlink", "--dry-run"]):
            with self.subTest(args=args):
                result = run([NODE, str(ROOT / "npm" / "codex-copilot.js"), "install", *args], self.env, self.temp.name)
                self.assertEqual(result.returncode, 2)
                self.assertIn("npx installs use copy mode", result.stderr)
                self.assertFalse(Path(self.env["CODEX_COPILOT_STATE_DIR"]).exists())

    @unittest.skipUnless(NPM, "npm is not installed")
    def test_install_from_packed_tarball_outlives_the_package(self):
        packed = run([NPM, "pack", "--pack-destination", self.temp.name, "--json"],
                     {"npm_config_cache": str(Path(self.temp.name) / "npm-cache")}, ROOT)
        self.assertEqual(packed.returncode, 0, packed.stderr)
        tarball = Path(self.temp.name) / json.loads(packed.stdout)[0]["filename"]
        cache = Path(self.temp.name) / "npx cache"
        with tarfile.open(tarball) as archive:
            archive.extractall(cache, filter="data")
        Path(self.env["CODEX_HOME"]).mkdir(parents=True)
        install_env = self.env
        if os.name == "nt":
            # Force the last Windows candidate while retaining native where.exe.
            scripts = Path(self.temp.name) / "python fallback" / "Scripts"
            venv.EnvBuilder(with_pip=False).create(scripts.parent)
            shutil.copyfile(scripts / "python.exe", scripts / "python3.exe")
            system32 = Path(os.environ["SystemRoot"]) / "System32"
            for name in ("py.exe", "python.exe"):
                shutil.copyfile(system32 / "where.exe", scripts / name)
            install_env = {**self.env, "PATH": os.pathsep.join(map(str, (scripts, system32)))}
        result = run([NODE, str(cache / "package" / "npm" / "codex-copilot.js"), "install", "--yes"],
                     install_env, self.temp.name)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("copy distribution:", result.stdout)
        shutil.rmtree(cache)
        launcher = Path(self.env["CODEX_COPILOT_BIN_DIR"]) / ("codex-copilot.cmd" if os.name == "nt" else "codex-copilot")
        installed = run([str(launcher), "--version"], self.env, self.temp.name)
        self.assertEqual(installed.returncode, 0, installed.stderr)
        self.assertIn(VERSION, installed.stdout)
        invalid = run([str(launcher), "--invalid-option"], self.env, self.temp.name)
        self.assertEqual(invalid.returncode, 2)
        if os.name == "nt":
            fallback = run([str(launcher), "--version"], install_env, self.temp.name)
            self.assertEqual(fallback.returncode, 0, fallback.stderr)
            self.assertIn(VERSION, fallback.stdout)
            invalid = run([str(launcher), "--invalid-option"], install_env, self.temp.name)
            self.assertEqual(invalid.returncode, 2, invalid.stderr)
        if os.name != "nt":
            direct = run([sys.executable, str(launcher), "--version"], self.env, self.temp.name)
            self.assertEqual(direct.returncode, 0, direct.stderr)
            path = Path(self.temp.name) / "python path"
            path.mkdir()
            (path / "python").symlink_to(sys.executable)
            for old_python3 in (False, True):
                if old_python3:
                    stub = path / "python3"
                    stub.write_text("#!/bin/sh\nexit 1\n")
                    stub.chmod(0o755)
                fallback = run([str(launcher), "--version"], {**self.env, "PATH": str(path)}, self.temp.name)
                self.assertEqual(fallback.returncode, 0, fallback.stderr)
                self.assertIn(VERSION, fallback.stdout)
        manifest = json.loads((Path(self.env["CODEX_COPILOT_STATE_DIR"]) / "install.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["mode"], "copy")
        self.assertEqual(manifest["version"], VERSION)


if __name__ == "__main__":
    unittest.main()
