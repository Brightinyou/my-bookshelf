# -*- coding: utf-8 -*-
"""작은 업데이트 — 코드만 바꾸고, 잘못되면 쓰지 않거나 되돌린다 (2026-12-15)."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))  # noqa: E401
import _isolation  # noqa: F401,E402
import hashlib
import importlib.util
import io
import json
import re
import shutil
import subprocess
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

import llm_providers as llm
from services import small_update as su
from services import updater

REPO = Path(__file__).resolve().parents[2]
BUILDER = REPO / "dev" / "installer" / "build_update_zip.py"


def builder():
    spec = importlib.util.spec_from_file_location("build_update_zip", BUILDER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@unittest.skipUnless(BUILDER.exists(), "저장소에서만 돈다")
class Package(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="small-"))
        cls.zip = cls.tmp / "u.zip"
        cls.manifest = builder().build(cls.zip, REPO / "core")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def unpack(self, path=None, version=None, rid=None):
        with tempfile.TemporaryDirectory() as d:
            why = su.unpack(path or self.zip, Path(d), version or self.manifest["version"],
                            self.manifest["runtime_id"] if rid is None else rid)
            return why, sorted(str(p.relative_to(d)).replace("\\", "/") for p in Path(d).rglob("*") if p.is_file())

    def altered(self, change):
        out = self.tmp / "bad.zip"
        with zipfile.ZipFile(self.zip) as a, zipfile.ZipFile(out, "w") as b:
            files = {n: a.read(n) for n in a.namelist()}
            change(files)
            for n, data in files.items():
                b.writestr(n, data)
        return out

    def test_everything_the_installer_ships_from_core_is_inside(self):
        why, got = self.unpack()
        self.assertEqual(why, "")
        want = {f"core/{p.name}" for p in (REPO / "core").glob("*.py")} | \
               {f"core/services/{p.name}" for p in (REPO / "core/services").glob("*.py")}
        self.assertFalse(want - set(got))
        self.assertLess(self.zip.stat().st_size, 5_000_000)

    def test_rejects_anything_unexpected(self):
        self.assertIn("부품", self.unpack(rid="다른 번호")[0])
        self.assertIn("부품", self.unpack(rid="")[0])
        self.assertIn("버전", self.unpack(version="v0.0.1")[0])
        self.assertIn("내용이 다름", self.unpack(self.altered(lambda f: f.update({"core/version.py": b"x"})))[0])
        self.assertIn("목록", self.unpack(self.altered(lambda f: f.update({"core/extra.py": b"x"})))[0])

        def escape(f):
            m = json.loads(f["manifest.json"])
            m["files"]["../evil.py"] = hashlib.sha256(b"x").hexdigest()
            f.update({"manifest.json": json.dumps(m).encode(), "../evil.py": b"x"})
        self.assertIn("허용되지 않은", self.unpack(self.altered(escape))[0])

    def test_runtime_id_ignores_the_version_line_only(self):
        b = builder()
        with tempfile.TemporaryDirectory() as d:
            for n in b.PARTS:
                (Path(d) / n).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(REPO / n, Path(d) / n)
            with mock.patch.object(b, "REPO", Path(d)):
                first = b.runtime_id()
                iss = Path(d) / "dev/installer/MyBookshelf.iss"
                data = iss.read_bytes()
                bumped = re.sub(rb'(#define MyAppVersion\s+)"[^"]+"', rb'\1"9.9.9"', data)
                self.assertNotEqual(data, bumped)
                iss.write_bytes(bumped)
                self.assertEqual(first, b.runtime_id())                       # 버전만 바뀐 것은 같은 부품이다
                iss.write_bytes(bumped + b"\n; new line\n")
                self.assertNotEqual(first, b.runtime_id())
                iss.write_bytes(bumped)
                with open(Path(d) / "core/requirements.txt", "ab") as req:
                    req.write(b"\nnewpart>=1\n")
                self.assertNotEqual(first, b.runtime_id())

    @unittest.skipUnless(sys.platform == "win32", "Windows 전용")
    def test_trial_run_opens_the_first_screen_and_catches_a_broken_build(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(su.unpack(self.zip, Path(d), self.manifest["version"], self.manifest["runtime_id"]), "")
            self.assertEqual(su.trial_run(Path(d), self.manifest["version"], Path(sys.executable)), "")
            app = Path(d) / "core/pipeline_app.py"
            app.write_text(app.read_text(encoding="utf-8").replace("import streamlit as st", "import streamlit as st\nraise RuntimeError('깨짐')", 1),
                           encoding="utf-8")
            self.assertIn("깨짐", su.trial_run(Path(d), self.manifest["version"], Path(sys.executable)))


class Prepare(unittest.TestCase):
    def test_assets(self):
        good = {"name": "MyBookshelf-win-update-v9.1.0.zip", "browser_download_url": "u", "digest": "sha256:AB", "size": 5}
        with mock.patch.object(su.sys, "platform", "win32"):
            self.assertEqual(su.pick_asset([{"name": "Setup.exe"}, good]), {"small_url": "u", "small_sha": "ab", "small_size": 5})
            self.assertEqual(su.pick_asset([{**good, "digest": None}]), {})         # 대조할 값이 없으면 쓰지 않는다
        with mock.patch.object(su.sys, "platform", "darwin"):
            self.assertEqual(su.pick_asset([good]), {})
            self.assertEqual(updater._pick_asset_url([good, {"name": "MyBookshelf-v9-mac.zip", "browser_download_url": "m"}]), "m")

    def test_falls_back_to_the_full_installer(self):
        info = {"latest": "v9.1.0", "small_url": "https://example.invalid/u.zip", "small_sha": "00"}
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            self.assertIn("번호표", su.prepare(info, root)[1])                         # 예전 설치본
            (root / su.RUNTIME_ID).write_text("id\n", encoding="utf-8")
            self.assertIn("설치본이 아님", su.prepare(info, root)[1])
            (root / ".venv/Scripts").mkdir(parents=True)
            (root / ".venv/Scripts/python.exe").write_bytes(b"")
            reply = mock.MagicMock()
            reply.__enter__.return_value = mock.Mock(headers={}, read=io.BytesIO(b"data").read)
            with mock.patch.object(su.urllib.request, "urlopen", return_value=reply):
                self.assertIn("검증값", su.prepare(info, root)[1])
            with mock.patch.object(su.urllib.request, "urlopen", side_effect=OSError("offline")):
                self.assertIn("offline", su.prepare(info, root)[1])
            (root / su.RESULT).write_text('{"ok": false, "reason": "start", "target": "v9.1.0"}', encoding="utf-8")
            self.assertIn("되돌렸습니다", su.take_result(root)["reason"])
            self.assertIsNone(su.take_result(root))
            self.assertIn("지난번", su.prepare(info, root)[1])                          # 다음에는 전체를 받는다
            llm.set_pref("small_update_failed", "")


@unittest.skipUnless(sys.platform == "win32", "PowerShell 헬퍼는 Windows 전용")
class Helper(unittest.TestCase):
    """실제 헬퍼를 돌려 본다 — 설치 경로에 공백이 있고, 앱 대신 작은 스크립트를 쓴다."""

    def run_helper(self, new_desktop, break_copy=False):
        tmp = Path(tempfile.mkdtemp(prefix="mb small "))
        self.addCleanup(shutil.rmtree, tmp, True)
        root, stage = tmp / "My Bookshelf", tmp / "work" / "new"
        old = "import pathlib\npathlib.Path(__file__).parents[1].joinpath('old_ran.txt').write_text('x', encoding='utf-8')\n"
        for base, files in ((root, {"core/desktop.py": old, "core/gone.py": "old", "core/services/a.py": "old", "stop.bat": "old"}),
                            (stage, {"core/desktop.py": new_desktop, "core/services/a.py": "new", "core/services/b.py": "new",
                                     "stop.bat": "new", ".streamlit/config.toml": "new"})):
            for n, text in files.items():
                (base / n).parent.mkdir(parents=True, exist_ok=True)
                (base / n).write_text(text, encoding="utf-8")
        sums = {str(p.relative_to(stage)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
                for p in stage.rglob("*") if p.is_file()}
        if break_copy:
            sums["core/services/b.py"] = "0" * 64
        (stage / "manifest.json").write_text(json.dumps({"files": sums}), encoding="utf-8")
        cmd = su.helper_command(su.write_helper(tmp), root, stage, "v9.1.0", Path(sys.executable), str(root / "core/desktop.py"))
        subprocess.run(cmd + ["-Wait", "12"], timeout=120, capture_output=True)
        return root, json.loads((root / su.RESULT).read_text(encoding="utf-8"))

    def test_success(self):
        root, res = self.run_helper("import pathlib\nr = pathlib.Path(__file__).parents[1]\n"
                                    "assert (r / '_update_pending.txt').read_text(encoding='utf-8') == 'v9.1.0'\n"
                                    "(r / '_update_started.txt').write_text('v9.1.0', encoding='utf-8')\n")
        self.assertEqual((res["ok"], res["target"]), (True, "v9.1.0"))
        self.assertEqual((root / "core/services/a.py").read_text(encoding="utf-8"), "new")
        self.assertTrue((root / "core/services/b.py").exists() and (root / ".streamlit/config.toml").exists())
        self.assertFalse((root / "core/gone.py").exists())                  # 없어진 코드는 남기지 않는다
        self.assertEqual((root / "stop.bat").read_text(encoding="utf-8"), "new")
        self.assertFalse((root / "_update_prev").exists() or (root / "_update_pending.txt").exists())

    def check_restored(self, root, res, reason):
        self.assertEqual((res["ok"], res["reason"]), (False, reason))
        self.assertEqual((root / "core/services/a.py").read_text(encoding="utf-8"), "old")
        self.assertEqual((root / "stop.bat").read_text(encoding="utf-8"), "old")
        self.assertTrue((root / "core/gone.py").exists())
        self.assertFalse((root / "core/services/b.py").exists() or (root / "_update_pending.txt").exists())
        import time
        for _ in range(40):
            if (root / "old_ran.txt").exists():
                break
            time.sleep(0.25)
        self.assertTrue((root / "old_ran.txt").exists(), "되돌린 앱을 다시 켜지 않았다")

    def test_new_version_that_does_not_start_is_rolled_back(self):
        self.check_restored(*self.run_helper("raise SystemExit(1)\n"), "start")

    def test_bad_copy_is_rolled_back_without_starting_it(self):
        self.check_restored(*self.run_helper("import pathlib; pathlib.Path(__file__).parents[1].joinpath('bad.txt').write_text('x', encoding='utf-8')", True), "copy")


if __name__ == "__main__":
    unittest.main()
