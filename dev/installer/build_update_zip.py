#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""작은 업데이트 zip 과 부품 번호표를 만든다 — 앱 쪽은 core/services/small_update.py (2026-12-15).

  python dev/installer/build_update_zip.py id  <쓸 파일>                # Setup.exe 에 넣을 번호표
  python dev/installer/build_update_zip.py zip <쓸 파일> [--core 폴더]   # 작은 업데이트

번호표는 «코드만 바꿔서는 따라갈 수 없는 것»의 지문이다: 부품 목록, 파이썬·poppler 준비
스크립트, setup.bat, 실행 파일·아이콘, 설치 스크립트(.iss, 버전 줄 제외). 하나라도 바뀌면
앱은 Setup.exe 전체를 받는다.
"""
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
PARTS = ("core/requirements.txt", "dev/installer/fetch-runtime.ps1", "dev/installer/fetch-poppler.ps1",
         "dev/installer/fetch-webview2.ps1", "dev/installer/MyBookshelf.iss", "setup.bat",
         "MyBookshelf.exe", "MyBookshelf.ico")
ROOT_FILES = ("start-app.vbs", "start.bat", "stop-app.bat", "stop-app.ps1", "install-obsidian.bat", "glossary.bat",
              "dev/installer/windows_setup_extras.ps1", "THIRD-PARTY-LICENSES.md", "LICENSE")


def runtime_id() -> str:
    h = hashlib.sha256()
    for name in PARTS:
        data = (REPO / name).read_bytes()
        if not name.endswith((".exe", ".ico")):
            data = data.replace(b"\r", b"")
        if name.endswith(".iss"):
            data = re.sub(rb"(?m)^#define MyAppVersion .*$", b"", data)
        h.update(name.encode() + b"\0" + hashlib.sha256(data).digest())
    return h.hexdigest()[:32]


def build(dest: Path, core: Path) -> dict:
    version = re.search(r'APP_VERSION\s*=\s*"(v[^"]+)"', (core / "version.py").read_text(encoding="utf-8")).group(1)
    files = {f"core/{p.name}": p for p in sorted(core.glob("*.py"))}
    files |= {f"core/services/{p.name}": p for p in sorted((core / "services").glob("*.py"))}
    files["core/requirements.txt"] = core / "requirements.txt"
    files[".streamlit/config.toml"] = REPO / "core/.streamlit/config.toml"
    files |= {Path(n).name: REPO / n for n in ROOT_FILES}
    manifest = {"format": 1, "version": version, "runtime_id": runtime_id(),
                "files": {n: hashlib.sha256(p.read_bytes()).hexdigest() for n, p in files.items()}}
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("manifest.json", json.dumps(manifest, indent=1))
        for n, p in files.items():
            z.writestr(n, p.read_bytes())
    return manifest


if __name__ == "__main__":
    what, dest = sys.argv[1], Path(sys.argv[2])
    if what == "id":
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_text(runtime_id() + "\n", encoding="utf-8")
        print("runtime_id", runtime_id())
    else:
        core = Path(sys.argv[sys.argv.index("--core") + 1]) if "--core" in sys.argv else REPO / "core"
        m = build(dest, core)
        print(m["version"], m["runtime_id"], len(m["files"]), "files", dest.stat().st_size, "bytes")
