# -*- coding: utf-8 -*-
"""작은 업데이트 — 바뀌는 앱 코드(1MB 안팎)만 받아 바꾼다. Windows 전용 (2026-12-15 연구자 요청).

Setup.exe 는 108MB 인데 대부분이 파이썬과 부품이고 거의 바뀌지 않는다. 릴리스마다 코드만
담은 MyBookshelf-win-update-vX.zip 을 함께 올리고(dev/installer/build_update_zip.py),
**부품 번호표(runtime_id)가 지금 깔린 것과 같을 때만** 그것으로 바꾼다.

안전 순서
  1) 내려받은 zip 을 GitHub 이 알려 준 SHA-256 과 대조하고, 안의 파일도 하나하나 대조한다.
  2) **앱을 끄기 전에** 새 코드를 격리된 설정으로 한 번 띄워 본다(첫 화면까지).
  3) 헬퍼가 앱을 끄고, 지금 코드를 _update_prev 에 보관한 뒤 바꾸고 다시 켠다.
  4) 새 버전이 서버까지 뜨지 않으면 보관해 둔 코드로 되돌려 다시 켠다.
1·2 에서 걸리면 부르는 쪽이 예전처럼 Setup.exe 전체를 받는다.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import config as cfg
import llm_providers as llm
from services.common import append_log

RUNTIME_ID = "runtime_id.txt"
PENDING, STARTED, RESULT = "_update_pending.txt", "_update_started.txt", "update_result.json"
MAX_BYTES = 30_000_000
_NAME = re.compile(r"^mybookshelf-win-update-v[\d.]+\.zip$", re.I)
# 담을 수 있는 자리 — 이 밖의 경로가 들어 있으면 받지 않는다
_PATH_OK = re.compile(r"^(?:core/(?:services/)?[A-Za-z0-9_]+\.py|core/requirements\.txt|\.streamlit/config\.toml|"
                      r"[A-Za-z0-9_.\-]+\.(?:bat|ps1|vbs|md)|LICENSE)$")


def pick_asset(assets: list) -> dict:
    """릴리스 자산에서 작은 업데이트를 고른다 → {"small_url", "small_sha", "small_size"} 또는 {}."""
    if sys.platform != "win32":
        return {}
    for a in assets or []:
        digest = str(a.get("digest") or "")
        if _NAME.match(a.get("name") or "") and digest.startswith("sha256:"):
            return {"small_url": a.get("browser_download_url", ""), "small_sha": digest[7:].lower(),
                    "small_size": int(a.get("size") or 0)}
    return {}


def installed_runtime_id(root: Path) -> str:
    try:
        return (root / RUNTIME_ID).read_text(encoding="utf-8").strip()
    except OSError:
        return ""                     # 이 기능이 없던 때의 설치본 — 전체를 받아야 한다


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def unpack(zip_path: Path, dest: Path, version: str, runtime_id: str) -> str:
    """검증하며 dest 에 푼다. 문제가 있으면 까닭을, 없으면 빈 문자열을 돌려준다."""
    with zipfile.ZipFile(zip_path) as z:
        manifest = json.loads(z.read("manifest.json").decode("utf-8"))
        files = manifest.get("files") or {}
        if manifest.get("format") != 1:
            return "모르는 형식"
        if manifest.get("version") != version:
            return f"버전이 다름({manifest.get('version')})"
        if not runtime_id or manifest.get("runtime_id") != runtime_id:
            return "부품이 바뀐 버전"
        if set(z.namelist()) != set(files) | {"manifest.json"} or "core/desktop.py" not in files \
                or "core/pipeline_app.py" not in files:
            return "파일 목록이 맞지 않음"
        if sum(i.file_size for i in z.infolist()) > MAX_BYTES * 3:
            return "너무 큼"
        for name, want in files.items():
            if not _PATH_OK.match(name):
                return f"허용되지 않은 자리({name[:60]})"
            data = z.read(name)
            if _sha(data) != want:
                return f"내용이 다름({name})"
            out = dest / name
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
    (dest / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return ""


_TRIAL = ("import sys; sys.path.insert(0, r'{core}'); "
          "from streamlit.testing.v1 import AppTest; "
          "import desktop, version; assert version.APP_VERSION == '{version}', version.APP_VERSION; "
          "at = AppTest.from_file(r'{core}\\pipeline_app.py', default_timeout=120).run(); "
          "sys.stderr.write(' '.join(e.value[:300] for e in at.exception)); "
          "raise SystemExit(1 if at.exception else 0)")


def trial_run(stage: Path, version: str, python: Path) -> str:
    """새 코드를 격리된 설정으로 첫 화면까지 띄워 본다. 실패하면 까닭을 돌려준다."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(("MYBOOKSHELF_", "STREAMLIT_", "PYTHONPATH"))}
    env.update(MYBOOKSHELF_TEST_ISOLATE="1", PYTHONDONTWRITEBYTECODE="1", PYTHONIOENCODING="utf-8")
    try:
        r = subprocess.run([str(python), "-c", _TRIAL.format(core=stage / "core", version=version)],
                           env=env, cwd=str(stage), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=180, creationflags=0x08000000 if sys.platform == "win32" else 0)
    except (OSError, subprocess.TimeoutExpired) as e:
        return f"시험 실행 실패({type(e).__name__})"
    return "" if r.returncode == 0 else f"시험 실행 실패({(r.stderr or '').strip()[-200:]})"


def prepare(info: dict, root: Path, progress_cb=None) -> tuple[Path | None, str]:
    """내려받아 검증하고 시험 실행까지 마친 폴더. 쓸 수 없으면 (None, 까닭) → 전체 설치로 간다."""
    version, url = info.get("latest", ""), info.get("small_url", "")
    if not url:
        return None, "작은 업데이트가 없는 버전"
    runtime_id = installed_runtime_id(root)
    if not runtime_id:
        return None, "부품 번호표가 없는 설치본"
    if llm.get_pref("small_update_failed", "") == version:
        return None, "지난번에 되돌린 버전"
    python = root / ".venv" / "Scripts" / "python.exe"
    if not python.exists():
        return None, "설치본이 아님"
    work = Path(tempfile.mkdtemp(prefix="mybookshelf-small-"))
    try:
        zip_path = work / "update.zip"
        req = urllib.request.Request(url, headers={"User-Agent": "MyBookshelf-Updater"})
        digest, got = hashlib.sha256(), 0
        with urllib.request.urlopen(req, timeout=30) as r, open(zip_path, "wb") as f:
            total = int(r.headers.get("Content-Length") or info.get("small_size") or 0)
            while chunk := r.read(65536):
                got += len(chunk)
                if got > MAX_BYTES:
                    raise ValueError("너무 큼")
                digest.update(chunk)
                f.write(chunk)
                if progress_cb and total:
                    progress_cb(min(1.0, got / total))
        why = "" if digest.hexdigest() == info.get("small_sha") else "내려받은 파일의 검증값이 다름"
        why = why or unpack(zip_path, work / "new", version, runtime_id)
        why = why or trial_run(work / "new", version, python)
    except Exception as e:
        why = f"{type(e).__name__} {str(e)[:100]}"
    if why:
        shutil.rmtree(work, ignore_errors=True)
        append_log(f"작은 업데이트를 쓰지 않음 — {why}")
        return None, why
    return work / "new", ""


# ★WMI(Get-CimInstance)·Get-FileHash 를 쓰지 않는다 — 막히거나 없는 PC 가 있었다.
# ★결과의 까닭은 영문 부호로만 남긴다(한글 윈도우 PowerShell 5.1 의 글자 깨짐을 피한다).
_HELPER = r"""
param([string]$Root, [string]$Stage, [string]$Version, [string]$Relaunch, [string]$RelaunchArgs, [int]$Wait = 75)
$ErrorActionPreference = 'Continue'
$LogFile = Join-Path $env:TEMP 'mybookshelf_update.log'
$Prev = Join-Path $Root '_update_prev'
$Pending = Join-Path $Root '_update_pending.txt'
$Started = Join-Path $Root '_update_started.txt'
$Result = Join-Path $Root 'update_result.json'
$Utf8 = New-Object System.Text.UTF8Encoding $false
function Log($m) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  [small] $m" | Out-File -FilePath $LogFile -Append -Encoding utf8 }
function Done($ok, $reason) {
  $json = '{"ok": ' + $ok.ToString().ToLower() + ', "reason": "' + $reason + '", "target": "' + $Version + '", "small": true}'
  try { [IO.File]::WriteAllText($Result, $json, $Utf8) } catch { Log "result write failed: $_" }
  Log "result ok=$ok $reason"
}
function AppProcs {
  Get-Process | Where-Object {
    $_.Path -and $_.Path.ToLower().StartsWith($Root.ToLower() + '\') -and $_.ProcessName -match 'python|mybookshelf'
  }
}
function StopApp($seconds) {
  $deadline = (Get-Date).AddSeconds($seconds)
  while ((Get-Date) -lt $deadline -and (AppProcs)) { Start-Sleep -Milliseconds 300 }
  foreach ($p in AppProcs) { Log "force-kill $($p.Id)"; Stop-Process -Id $p.Id -Force -ErrorAction SilentlyContinue }
  Start-Sleep -Seconds 1
  return -not (AppProcs)
}
function StartApp {
  if ($RelaunchArgs) { Start-Process -FilePath $Relaunch -ArgumentList ('"' + $RelaunchArgs + '"') -WorkingDirectory $Root }
  else { Start-Process -FilePath $Relaunch -WorkingDirectory $Root }
}
function Sha($path) {
  $h = [Security.Cryptography.SHA256]::Create()
  try { return ([BitConverter]::ToString($h.ComputeHash([IO.File]::ReadAllBytes($path))) -replace '-', '').ToLower() } finally { $h.Dispose() }
}
function Mirror($from, $to) {
  & "$env:SystemRoot\System32\robocopy.exe" $from $to /MIR /IS /IT /R:5 /W:1 /XD __pycache__ /NJH /NJS /NFL /NDL /NP | Out-Null
  return $LASTEXITCODE -lt 8
}
function Restore {
  Log 'restoring previous code'
  [void](StopApp 3)
  $ok = Mirror (Join-Path $Prev 'core') (Join-Path $Root 'core')
  foreach ($n in $others) {
    $b = Join-Path $Prev $n
    if (Test-Path -LiteralPath $b) { Copy-Item -LiteralPath $b -Destination (Join-Path $Root $n) -Force }
  }
  Remove-Item -LiteralPath $Pending, $Started -Force -ErrorAction SilentlyContinue
  Log "restored=$ok"
  return $ok
}

Log "start Root=$Root Version=$Version"
Remove-Item -LiteralPath $Pending, $Started, $Result -Force -ErrorAction SilentlyContinue
$files = (([IO.File]::ReadAllText((Join-Path $Stage 'manifest.json'), $Utf8)) | ConvertFrom-Json).files.PSObject.Properties
$others = @($files | Where-Object { -not $_.Name.StartsWith('core/') } | ForEach-Object { $_.Name })

if (-not (StopApp 10)) { Done $false 'busy'; StartApp; exit 1 }

# 1) keep the current code
Remove-Item -LiteralPath $Prev -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force -Path $Prev | Out-Null
if (-not (Mirror (Join-Path $Root 'core') (Join-Path $Prev 'core')) -or -not (Test-Path (Join-Path $Prev 'core\desktop.py'))) {
  Done $false 'backup'; StartApp; exit 1
}
foreach ($n in $others) {
  $cur = Join-Path $Root $n
  if (Test-Path -LiteralPath $cur) {
    $keep = Join-Path $Prev $n
    New-Item -ItemType Directory -Force -Path (Split-Path $keep) | Out-Null
    Copy-Item -LiteralPath $cur -Destination $keep -Force
  }
}

# 2) swap and verify every file on disk
[IO.File]::WriteAllText($Pending, $Version, $Utf8)
$ok = Mirror (Join-Path $Stage 'core') (Join-Path $Root 'core')
foreach ($n in $others) {
  $to = Join-Path $Root $n
  New-Item -ItemType Directory -Force -Path (Split-Path $to) | Out-Null
  Copy-Item -LiteralPath (Join-Path $Stage $n) -Destination $to -Force
}
foreach ($f in $files) {
  try { if ((Sha (Join-Path $Root $f.Name)) -ne $f.Value) { Log "mismatch $($f.Name)"; $ok = $false } } catch { Log "missing $($f.Name)"; $ok = $false }
}
if (-not $ok) { [void](Restore); Done $false 'copy'; StartApp; exit 1 }
Log 'swapped'

# 3) the new version must bring its server up
StartApp
$deadline = (Get-Date).AddSeconds($Wait)
$up = $false
while ((Get-Date) -lt $deadline) {
  if ((Test-Path -LiteralPath $Started) -and ([IO.File]::ReadAllText($Started).Trim() -eq $Version)) { $up = $true; break }
  Start-Sleep -Milliseconds 500
}
if (-not $up) { [void](Restore); Done $false 'start'; StartApp; exit 1 }

Remove-Item -LiteralPath $Pending, $Started -Force -ErrorAction SilentlyContinue
Remove-Item -LiteralPath $Prev -Recurse -Force -ErrorAction SilentlyContinue
# 4) «installed apps» shows the new version too
$num = $Version.TrimStart('v')
Get-ChildItem 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall' -ErrorAction SilentlyContinue | ForEach-Object {
  $k = Get-ItemProperty $_.PSPath -ErrorAction SilentlyContinue
  if ($k.InstallLocation -and $k.InstallLocation.TrimEnd('\') -eq $Root) {
    Set-ItemProperty $_.PSPath DisplayVersion $num -ErrorAction SilentlyContinue
    if ($k.DisplayName) { Set-ItemProperty $_.PSPath DisplayName ($k.DisplayName -replace '\d+(\.\d+)+', $num) -ErrorAction SilentlyContinue }
  }
}
Done $true ''
Remove-Item -LiteralPath (Split-Path $Stage) -Recurse -Force -ErrorAction SilentlyContinue
"""

_REASONS = {"busy": "앱이 완전히 닫히지 않아 바꾸지 못했습니다", "backup": "지금 버전을 보관하지 못해 바꾸지 않았습니다",
            "copy": "파일을 바꾸지 못해 이전 버전으로 되돌렸습니다",
            "start": "새 버전이 켜지지 않아 이전 버전으로 되돌렸습니다"}


def write_helper(folder: Path | None = None) -> Path:
    helper = (folder or Path(tempfile.gettempdir())) / "mybookshelf_small_update.ps1"
    helper.write_text(_HELPER, encoding="utf-8-sig")
    return helper


def helper_command(helper: Path, root: Path, stage: Path, version: str, relaunch: Path, relaunch_args: str) -> list[str]:
    return ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-ExecutionPolicy", "Bypass", "-File", str(helper),
            "-Root", str(root), "-Stage", str(stage), "-Version", version, "-Relaunch", str(relaunch),
            "-RelaunchArgs", relaunch_args]


def mark_started(version: str, root: Path | None = None) -> None:
    """앱 서버가 떴음을 헬퍼에 알린다 — 작은 업데이트 직후의 첫 실행에서만 (desktop.py)."""
    root = root or Path(cfg.__file__).resolve().parent.parent
    try:
        if (root / PENDING).exists():
            (root / STARTED).write_text(version, encoding="utf-8")
    except OSError:
        pass


def take_result(root: Path) -> dict | None:
    """헬퍼가 남긴 결과를 한 번 읽고 지운다. 되돌린 버전은 적어 두어 다음에는 전체를 받는다."""
    path = root / RESULT
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    finally:
        path.unlink(missing_ok=True)
    if not isinstance(data, dict):
        return None
    if not data.get("ok"):
        llm.set_pref("small_update_failed", data.get("target", ""))
        data["reason"] = (_REASONS.get(data.get("reason"), "업데이트하지 못했습니다")
                          + ". 다시 누르면 전체 설치 파일로 업데이트합니다")
    return data
