#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""설치된 앱에서 작은 업데이트를 실제로 해 본다 — 깨끗한 윈도우 러너용 (2026-12-15).

  python dev/installer/test_small_update_e2e.py "C:\\…\\My Bookshelf"

앱을 바로가기와 같은 방법으로 켠 채로 ① 정상 업데이트 ② 켜지지 않는 새 버전(되돌리기)을 한다.
★설치 폴더 밖의 파이썬으로 돌려야 한다 — 헬퍼가 설치 폴더의 파이썬을 모두 끈다.
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build_update_zip as b  # noqa: E402

root = Path(sys.argv[1]).resolve()
exe, desktop = root / ".venv/Scripts/MyBookshelf.exe", root / "core/desktop.py"
work = Path(tempfile.mkdtemp(prefix="small e2e "))


def version() -> str:
    return re.search(r'"(v[^"]+)"', (root / "core/version.py").read_text(encoding="utf-8")).group(1)


def running() -> int:
    ps = ("(Get-Process | Where-Object { $_.Path -and $_.Path.ToLower().StartsWith('%s\\') } | Measure-Object).Count"
          % str(root).lower())
    return int(subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout or 0)


def update(new: str, break_it: bool) -> dict:
    core = work / new / "core"
    shutil.copytree(b.REPO / "core", core, ignore=shutil.ignore_patterns("tests", "__pycache__"))
    (core / "version.py").write_text(re.sub(r'"v[^"]+"', f'"{new}"', (core / "version.py").read_text(encoding="utf-8"), count=1),
                                     encoding="utf-8")
    if break_it:          # 시험 실행(import)은 통과하지만 켜면 바로 끝나는 버전
        text = (core / "desktop.py").read_text(encoding="utf-8")
        assert text.count("def main() -> int:\n") == 1
        (core / "desktop.py").write_text(text.replace("def main() -> int:\n", "def main() -> int:\n    return 1\n"), encoding="utf-8")
    b.build(work / f"{new}.zip", core)
    stage = work / f"stage {new}" / "new"
    code = ("import sys; sys.path.insert(0, sys.argv[1]); from pathlib import Path; from services import small_update as s, updater as u; "
            "root, stage, v = Path(sys.argv[2]), Path(sys.argv[4]), sys.argv[5]; "
            "why = s.unpack(Path(sys.argv[3]), stage, v, s.installed_runtime_id(root)) or s.trial_run(stage, v, root / '.venv/Scripts/python.exe'); "
            "assert not why, why; import json; "
            "print('CMD' + json.dumps(s.helper_command(s.write_helper(), root, stage, v, *u._relaunch_target(root))))")
    r = subprocess.run([str(root / ".venv/Scripts/python.exe"), "-X", "utf8", "-c", code, str(root / "core"), str(root),
                        str(work / f"{new}.zip"), str(stage), new], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-2000:]
    cmd = json.loads(r.stdout[r.stdout.index("CMD") + 3:].splitlines()[0])
    t = time.time()
    subprocess.run(cmd, timeout=240)
    print(f"helper {new}: {time.time() - t:.0f}s")
    return json.loads((root / "update_result.json").read_text(encoding="utf-8"))


def check(name, ok):
    print(("ok   " if ok else "FAIL ") + name, flush=True)
    if not ok:
        log = Path(tempfile.gettempdir()) / "mybookshelf_update.log"
        print(log.read_text(encoding="utf-8-sig", errors="replace")[-4000:] if log.exists() else "(no log)")
        raise SystemExit(1)


start = version()
check("runtime_id is installed", (root / "runtime_id.txt").read_text(encoding="utf-8").strip() == b.runtime_id())
subprocess.Popen([str(exe), str(desktop)], cwd=root)
time.sleep(25)
check("installed app is running", running() > 0)
res = update("v9.9.1", False)
check(f"update {start} -> v9.9.1 {res}", res["ok"] and version() == "v9.9.1")
check("app came back", running() > 0)
check("no leftovers", not (root / "_update_prev").exists() and not (root / "_update_pending.txt").exists())
res = update("v9.9.2", True)
check(f"broken v9.9.2 rolled back {res}", not res["ok"] and res["reason"] == "start" and version() == "v9.9.1")
time.sleep(20)
check("previous version is running again", running() > 0)
subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(root / "stop-app.ps1"), "-Root", str(root)])
print("small update e2e OK")
