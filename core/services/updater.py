# -*- coding: utf-8 -*-
"""앱 내 업데이트 (반자동, Windows·macOS). GitHub Releases 기반, 별도 서버 불필요.

흐름(가드레일 포함):
  1) 감지: 플랫폼별 레포의 releases/latest tag_name을 APP_VERSION과 비교
  2) 다운로드: 설치 자산을 임시폴더에 받고 크기·헤더 검증
       · Windows → Setup.exe (PE 헤더 'MZ')
       · macOS   → MyBookshelf-*-mac.zip (zip 헤더 'PK')
  3) 설치: 분리형 헬퍼가 앱 종료를 기다린 뒤(백업으로 강제종료)
       · Windows → PowerShell 헬퍼가 Setup.exe /SILENT 실행 → 앱 재실행
       · macOS   → bash 헬퍼가 zip을 풀어 .app 번들을 교체(ditto) → open 재실행
  ★Windows 는 부품이 그대로면 코드만 받는 작은 업데이트를 먼저 쓴다(services/small_update).
  4) 어느 단계든 실패하면 호출부가 '릴리스 페이지 열기'(안내형 A)로 폴백

두 플랫폼 모두 브라우저가 아니라 urllib로 직접 내려받으므로, 받은 파일에
격리 속성(Windows MOTW / macOS com.apple.quarantine)이 붙지 않는다 →
SmartScreen·Gatekeeper 재경고 없이 곧바로 실행된다.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
import webbrowser
from pathlib import Path

import config as cfg
from services import small_update
from services.common import append_log

try:
    from version import APP_VERSION
except Exception:
    APP_VERSION = "v0.0.0"

REPO_WIN = "Brightinyou/my-bookshelf"
REPO_MAC = "Brightinyou/my-bookshelf"


def _repo() -> str:
    return REPO_MAC if sys.platform == "darwin" else REPO_WIN


def _api_latest() -> str:
    return f"https://api.github.com/repos/{_repo()}/releases/latest"


# 이전 이름 호환(외부에서 참조할 수 있어 유지)
REPO = REPO_WIN
API_LATEST = f"https://api.github.com/repos/{REPO_WIN}/releases/latest"


def _mac_app_bundle() -> Path | None:
    """macOS에서 현재 코드가 담긴 .app 번들 경로. 번들 밖(개발 실행)이면 None."""
    for parent in Path(cfg.__file__).resolve().parents:
        if parent.suffix == ".app":
            return parent
    return None


def _parse_ver(s: str) -> tuple:
    s = (s or "").strip().lstrip("vV")
    parts = []
    for chunk in s.split("."):
        digits = "".join(c for c in chunk if c.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts) or (0,)


def _app_root() -> Path:
    """설치 루트(=코드가 있는 곳). 설치본은 {localappdata}\\My Bookshelf."""
    return Path(cfg.__file__).resolve().parent.parent


def _pick_asset_url(assets: list) -> str:
    """플랫폼별 설치 자산의 download URL. 없으면 빈 문자열."""
    if sys.platform == "darwin":
        # 자동 업데이트는 zip을 쓴다(dmg 마운트 없이 ditto로 바로 풀 수 있음).
        # 'mac'이 이름에 든 zip을 우선, 없으면 아무 .zip.
        cand = ""
        for a in assets:
            name = (a.get("name", "") or "").lower()
            if name.endswith(".zip"):
                url = a.get("browser_download_url", "")
                if "mac" in name:
                    return url
                cand = cand or url
        return cand
    for a in assets:
        if (a.get("name", "") or "").lower() == "setup.exe":
            return a.get("browser_download_url", "")
    return ""


def check_for_update(timeout: int = 4) -> dict | None:
    """None means current; failures return an unavailable result with an error."""
    if sys.platform not in ("win32", "darwin"):
        return None
    # macOS는 설치된 .app 번들에서 실행 중일 때만 자동 교체가 가능하다(개발 실행 제외).
    if sys.platform == "darwin" and _mac_app_bundle() is None:
        return {"available": False, "error": "개발 실행에서는 자동 업데이트를 확인하지 않습니다."}
    try:
        req = urllib.request.Request(
            _api_latest(),
            headers={"Accept": "application/vnd.github+json",
                     "User-Agent": "MyBookshelf-Updater"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.load(r)
    except Exception as e:
        append_log(f"업데이트 확인 실패(무시): {type(e).__name__} {str(e)[:80]}")
        return {"available": False, "error": f"업데이트 정보를 확인하지 못했습니다: {str(e)[:160]}"}
    tag = data.get("tag_name", "")
    if _parse_ver(tag) <= _parse_ver(APP_VERSION):
        return None
    asset_url = _pick_asset_url(data.get("assets", []))
    return {
        "available": True,
        "current": APP_VERSION,
        "latest": tag,
        "notes": (data.get("body") or "").strip(),
        "page_url": data.get("html_url", ""),
        "asset_url": asset_url,
        **small_update.pick_asset(data.get("assets", [])),
    }


def list_releases(timeout: int = 6, limit: int = 20) -> tuple[list[dict], str]:
    """최근 정식 릴리스 목록(새 버전 먼저). 반환: (목록, 오류문구).

    이전 버전으로 되돌리기(롤백)에 쓴다 (2026-10-30 연구자 요청 — "잘 안되면 이전
    버전으로 롤백할 수도 있게"). 설치 파일은 업데이트와 똑같은 길로 받아 깐다:
    Windows 설치 프로그램은 버전 비교 없이 같은 AppId 위에 덮어쓰고, macOS 헬퍼는
    번들을 통째로 바꾸므로 낮은 버전도 그대로 들어간다. 초안·시험판은 뺀다."""
    if sys.platform not in ("win32", "darwin"):
        return [], "앱 내 업데이트는 Windows·macOS에서만 지원됩니다."
    try:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{_repo()}/releases?per_page={limit}",
            headers={"Accept": "application/vnd.github+json",
                     "User-Agent": "MyBookshelf-Updater"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = json.load(r)
    except Exception as e:
        append_log(f"릴리스 목록 확인 실패: {type(e).__name__} {str(e)[:80]}")
        return [], f"릴리스 목록을 불러오지 못했습니다: {str(e)[:160]}"
    out = []
    for rel in data if isinstance(data, list) else []:
        if rel.get("draft") or rel.get("prerelease"):
            continue
        out.append({
            "tag": rel.get("tag_name", ""),
            "published": (rel.get("published_at") or "")[:10],
            "notes": (rel.get("body") or "").strip(),
            "page_url": rel.get("html_url", ""),
            "asset_url": _pick_asset_url(rel.get("assets", [])),
            **small_update.pick_asset(rel.get("assets", [])),
        })
    out.sort(key=lambda r: _parse_ver(r["tag"]), reverse=True)
    return out, ""


def notes_for(text: str, lang: str) -> str:
    """릴리스 노트는 한국어 다음에 영어(«## What's changed»)를 이어 쓴다 — 화면 언어 쪽만 고른다."""
    parts = re.split(r"(?mi)^## What['’]s changed[ \t]*\r?$", text or "", maxsplit=1)
    if len(parts) == 2:
        picked = parts[1] if lang == "en" else parts[0]
        if picked.strip():
            return re.sub(r"(?m)^\*\*Full Changelog\*\*.*$", "", picked).strip()
    return (text or "").strip()


def earlier_releases(latest: str, count: int = 3) -> list[dict]:
    """새 버전 바로 앞의 릴리스 몇 개 — 업데이트 안내에 함께 보여 준다 (2026-12-15 연구자 요청)."""
    rels, _err = list_releases(limit=12)
    top = _parse_ver(latest)
    return [r for r in rels if _parse_ver(r["tag"]) < top][:count]


def rollback_candidates(releases: list[dict]) -> list[dict]:
    """지금 버전보다 낮고 설치 파일이 붙어 있는 릴리스(가까운 것 먼저)."""
    cur = _parse_ver(APP_VERSION)
    return [r for r in releases if r.get("asset_url") and _parse_ver(r.get("tag", "")) < cur]


def install_target(rel: dict) -> dict:
    """릴리스 하나를 설치 흐름(_do_update)이 받는 모양으로 바꾼다."""
    return {"available": True, "current": APP_VERSION, "latest": rel.get("tag", ""),
            "notes": rel.get("notes", ""), "page_url": rel.get("page_url", ""),
            "asset_url": rel.get("asset_url", ""),
            **{k: rel[k] for k in ("small_url", "small_sha", "small_size") if k in rel}}


def download_installer(asset_url: str, progress_cb=None) -> tuple[Path | None, str]:
    """설치 자산을 임시폴더에 받고 검증. 반환: (경로 또는 None, 오류문구).
    Windows=Setup.exe(MZ), macOS=업데이트 zip(PK)."""
    if not asset_url:
        return None, "설치 파일 주소를 찾을 수 없습니다."
    if sys.platform == "darwin":
        dest = Path(tempfile.gettempdir()) / "MyBookshelf-update.zip"
        magic, min_size, bad_msg = b"PK", 100_000, "받은 파일이 올바른 업데이트 파일(zip)이 아닙니다."
    else:
        dest = Path(tempfile.gettempdir()) / "MyBookshelf-Setup-update.exe"
        magic, min_size, bad_msg = b"MZ", 200_000, "받은 파일이 올바른 설치 파일이 아닙니다."
    try:
        req = urllib.request.Request(asset_url, headers={"User-Agent": "MyBookshelf-Updater"})
        with urllib.request.urlopen(req, timeout=30) as r:
            total = int(r.headers.get("Content-Length") or 0)
            got = 0
            with open(dest, "wb") as f:
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
                    got += len(chunk)
                    if progress_cb and total:
                        progress_cb(min(1.0, got / total))
    except Exception as e:
        return None, f"다운로드 실패: {type(e).__name__} {str(e)[:80]}"
    # 무결성 검증: 크기 + 매직 헤더(Win=MZ / mac=PK). 브라우저 경유가 아니라
    # 격리 속성이 없어 SmartScreen·Gatekeeper 위험도 낮음.
    try:
        if dest.stat().st_size < min_size:
            return None, "다운로드가 불완전합니다(파일 크기 이상)."
        with open(dest, "rb") as f:
            if f.read(2) != magic:
                return None, bad_msg
    except Exception as e:
        return None, f"검증 실패: {str(e)[:80]}"
    return dest, ""


_HELPER_PS1 = r"""
param([string]$Root, [string]$Setup, [string]$Relaunch, [string]$RelaunchArgs)
$ErrorActionPreference = 'SilentlyContinue'
$Log = Join-Path $env:TEMP 'mybookshelf_update.log'
function Log($m) { "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')  $m" | Out-File -FilePath $Log -Append -Encoding utf8 }
Log "helper start (Root=$Root)"
function AppProcs {
  # ★'mybookshelf'도 봐야 한다 (2026-08-27). 앱은 이제 venv 안의 MyBookshelf.exe로
  #   도는데, 'python'만 찾으면 **앱이 떠 있는데도 없는 줄 알고** 파일 잠금이
  #   풀리기 전에 설치를 시작하고, 나중엔 «안 떴다»며 하나를 더 띄운다.
  # ★Get-CimInstance 를 쓰면 안 된다 (2026-09-30 Windows Sandbox 실측). WMI 가
  #   «액세스가 거부되었습니다»로 막힌 PC 에서는 아무것도 못 찾아, 앱이 떠 있는데
  #   설치를 시작하고 설치 뒤엔 «안 떴다»며 하나를 더 띄운다. Get-Process 의 Path
  #   (실행 파일 경로)는 WMI 없이 읽힌다.
  Get-Process | Where-Object {
    $_.Path -and $_.Path.ToLower().StartsWith($Root.ToLower()) -and $_.ProcessName -match 'python|mybookshelf'
  }
}
# 1) 앱(설치 폴더의 python) 종료 대기 — 파일 잠금 해제 목적 (짧게)
$deadline = (Get-Date).AddSeconds(10)
while ((Get-Date) -lt $deadline -and (AppProcs)) { Start-Sleep -Milliseconds 300 }
# 2) 백업: 남아 있으면 강제 종료
foreach ($p in AppProcs) { try { Log "force-kill $($p.Id)"; Stop-Process -Id $p.Id -Force } catch {} }
Start-Sleep -Seconds 2
# 3) 설치 (per-user, UAC 없음; /SILENT = 진행바 표시, 클릭 불필요)
Log "install start: $Setup"
try {
  $pr = Start-Process -FilePath $Setup -ArgumentList '/SILENT','/NORESTART' -PassThru -Wait
  Log "install exit code: $($pr.ExitCode)"
} catch { Log "install error: $_" }
Log "install done"
# 4) MyBookshelf.iss의 [Run]에 이미 postinstall 항목(start-app.vbs)이 있고,
#    이건 skipifsilent가 붙어 있어도 우리가 쓰는 /SILENT(=/VERYSILENT 아님)
#    에서는 실제로 실행된다는 걸 로그로 확인했다(Setup.exe /LOG=... 로 뜬
#    두 번째 "-- Run entry --"가 wscript.exe start-app.vbs). 즉 보통은
#    Setup.exe 자신이 이미 앱을 띄운다 — 예전처럼 이 헬퍼가 항상 추가로
#    MyBookshelf.exe를 또 실행하면 두 인스턴스가 동시에 부트스트랩하며
#    충돌해 "Failed to load Python DLL" 오류 창이 두 개씩 뜨는 문제가 있었다.
#    다만 중첩된 프로세스 체인(hidden PowerShell → Setup.exe → wscript.exe)
#    안에서는 그 자동 실행이 창 세션 접근 등의 이유로 가끔 늦거나 아예 안
#    뜨는 것도 확인됨 — 그래서 넉넉히 기다려 보고, 정말 안 떴을 때만
#    보조로 딱 한 번 수동 실행한다 (2026-07-25).
$deadline2 = (Get-Date).AddSeconds(20)
$cameUp = $false
while ((Get-Date) -lt $deadline2) {
  if (AppProcs) { $cameUp = $true; break }
  Start-Sleep -Milliseconds 500
}
if ($cameUp) {
  Log "app came up on its own (via Setup.exe's own postinstall launch)"
} else {
  Log "app did not come up on its own within 20s - launching it as a fallback"
  if (Test-Path $Relaunch) {
    # MyBookshelf.exe는 인터프리터 복사본이라 스크립트를 함께 줘야 한다.
    # ★따옴표로 감싼다 (2026-09-21 실측). -ArgumentList 에 문자열을 그대로 주면
    #   «…\Local\My Bookshelf\core\desktop.py» 가 공백에서 갈라져
    #   "can't open file '…\Local\My'" 로 곧장 죽었고, 그래서 v1.3.4 업데이트 뒤
    #   앱이 다시 뜨지 않았다. os.execv 때(2026-08-27)와 같은 자리다.
    if ($RelaunchArgs) {
      Start-Process -FilePath $Relaunch -ArgumentList ('"' + $RelaunchArgs + '"') -WorkingDirectory $Root
    } else {
      Start-Process -FilePath $Relaunch -WorkingDirectory $Root
    }
    Log "fallback relaunch: $Relaunch [$RelaunchArgs]"
    Start-Sleep -Seconds 6
    if (AppProcs) { Log "fallback relaunch: app is up" } else { Log "fallback relaunch: app still not running" }
  } else {
    Log "fallback relaunch target missing: $Relaunch"
  }
}
Log "helper done"
"""


def _write_helper() -> Path:
    helper = Path(tempfile.gettempdir()) / "mybookshelf_update_helper.ps1"
    helper.write_text(_HELPER_PS1, encoding="utf-8")
    return helper


# ── macOS 설치 헬퍼 ────────────────────────────────────────
# 앱(streamlit + pywebview 창)이 종료되길 기다린 뒤, 내려받은 zip을 풀어
# .app 번들을 통째로 교체(ditto)하고 open으로 재실행한다. 실패하면 백업(.old)을
# 되돌려 최소한 이전 버전이라도 다시 뜨게 한다.
_MAC_HELPER_SH = r"""#!/bin/bash
APP_PATH="$1"     # 교체 대상 .app 번들
ZIP_PATH="$2"     # 내려받은 업데이트 zip
SUPPORT="$HOME/Library/Application Support/MyBookshelf"
LOG="$SUPPORT/update.log"
RESULT="$SUPPORT/update_result.json"
mkdir -p "$SUPPORT" 2>/dev/null
log(){ echo "$(date '+%Y-%m-%d %H:%M:%S')  $*" >> "$LOG" 2>/dev/null; }
# 교체 결과를 파일로 남긴다. 헬퍼는 앱이 죽은 뒤에 도는 별도 프로세스라
# 실패해도 화면에 알릴 길이 없어, 예전 버전은 옛 앱을 그대로 다시 띄우고
# 조용히 끝났다 — 사용자에겐 «눌러도 그대로»로만 보였다. 다음 실행 때
# 앱이 이 파일을 읽어 알린다 (2026-09-07).
result(){ printf '{"ok": %s, "reason": "%s", "target": "%s", "at": "%s"}\n' \
  "$1" "$2" "$TARGET_VER" "$(date '+%Y-%m-%d %H:%M:%S')" > "$RESULT" 2>/dev/null; }
TARGET_VER=""
log "helper start APP=$APP_PATH ZIP=$ZIP_PATH"

# 1) 앱 프로세스(streamlit pipeline_app.py + 창 desktop.py) 종료 대기(최대 ~10초)
for i in $(seq 1 33); do
  pgrep -f "pipeline_app.py" >/dev/null 2>&1 || break
  sleep 0.3
done
# 2) 남아 있으면 강제 종료(파일 잠금 해제)
pkill -f "streamlit run.*pipeline_app.py" 2>/dev/null
pkill -f "MyBookshelf.app/Contents/Resources/desktop.py" 2>/dev/null
sleep 1

# 3) zip 해제
TMPD="$(mktemp -d)"
if ! /usr/bin/ditto -x -k "$ZIP_PATH" "$TMPD" >>"$LOG" 2>&1; then
  log "extract failed"; result false "내려받은 파일을 풀지 못했습니다"
  /usr/bin/open "$APP_PATH" 2>/dev/null; exit 1
fi
NEWAPP="$TMPD/MyBookshelf.app"
if [ ! -d "$NEWAPP" ]; then
  NEWAPP="$(/usr/bin/find "$TMPD" -maxdepth 3 -name 'MyBookshelf.app' -type d 2>/dev/null | head -1)"
fi
if [ ! -d "$NEWAPP" ]; then
  log "new .app not found in zip"; result false "내려받은 파일 안에 앱이 없습니다"
  /usr/bin/open "$APP_PATH" 2>/dev/null; exit 1
fi

TARGET_VER="$(/usr/bin/sed -n 's/^APP_VERSION *= *"\(.*\)"/\1/p' \
  "$NEWAPP/Contents/Resources/version.py" 2>/dev/null | head -1)"

# 4) 번들 교체(백업 후 ditto). 실패하면 백업 복원.
#    .old 를 고정 이름으로 쓰면, 앞선 실패가 남긴 root 소유 .old 를 지우지 못해
#    mv 가 «Directory not empty» 로 막히고, 그 뒤 ditto 가 원본 위에 덮어쓰려다
#    파일마다 Permission denied 를 낸다. pkg 로 깔면 번들이 root:wheel 이라
#    실제로 그렇게 됐다. 매번 다른 이름을 써서 충돌을 없앤다. (2026-08-30)
OLD_PATH="$APP_PATH.old.$(date +%s)"
rm -rf "$APP_PATH".old 2>/dev/null
if [ -d "$APP_PATH" ]; then
  if ! mv "$APP_PATH" "$OLD_PATH" 2>>"$LOG"; then
    log "cannot move old bundle aside (owned by another user?) - abort"
    result false "설치 폴더에 쓸 권한이 없습니다(관리자로 설치된 앱일 수 있습니다)"
    /usr/bin/open "$APP_PATH" 2>/dev/null
    exit 1
  fi
fi
if /usr/bin/ditto "$NEWAPP" "$APP_PATH" >>"$LOG" 2>&1; then
  rm -rf "$OLD_PATH" 2>/dev/null
  log "swap ok -> $APP_PATH"; result true ""
else
  log "swap failed - restoring backup"
  result false "앱 파일을 바꾸지 못했습니다(권한 문제일 수 있습니다)"
  rm -rf "$APP_PATH" 2>/dev/null
  [ -d "$OLD_PATH" ] && mv "$OLD_PATH" "$APP_PATH"
fi

# 5) 격리 속성 제거(방어) + 재실행
/usr/bin/xattr -dr com.apple.quarantine "$APP_PATH" 2>/dev/null
rm -rf "$TMPD" 2>/dev/null
sleep 1
/usr/bin/open "$APP_PATH" 2>>"$LOG"
log "relaunched; helper done"
"""


def take_last_update_result() -> dict | None:
    """직전 업데이트 시도의 결과를 한 번 읽고 지운다(macOS).

    헬퍼는 앱이 종료된 뒤 도는 별도 프로세스라 실패를 화면에 알릴 수 없다.
    파일로 남겨 두고 다음 실행 때 앱이 여기서 집어 간다 (2026-09-07)."""
    if sys.platform == "win32":
        return small_update.take_result(_app_root())
    if sys.platform != "darwin":
        return None
    marker = Path.home() / "Library/Application Support/MyBookshelf/update_result.json"
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except Exception:
        return None
    finally:
        try:
            marker.unlink()
        except Exception:
            pass
    return data if isinstance(data, dict) else None


def install_preflight() -> str:
    """Conservative permissions check before downloading or terminating the app."""
    if sys.platform != "darwin":
        return ""
    bundle = _mac_app_bundle()
    if bundle is None:
        return "설치된 .app에서 업데이트를 실행하세요."
    if not os.access(bundle.parent, os.W_OK | os.X_OK):
        return "응용 프로그램 폴더의 교체 권한이 없습니다. Finder에서 직접 설치해 주세요. 앱은 종료하지 않았습니다."
    try:
        with tempfile.TemporaryDirectory(prefix=".mybookshelf-check-", dir=bundle.parent):
            pass
    except OSError as exc:
        return f"설치 폴더에 쓸 수 없습니다. 앱은 종료하지 않았습니다: {exc}"
    return ""


def _mac_launch_helper_and_exit(zip_path: Path) -> bool:
    error = install_preflight()
    if error:
        append_log(error)
        return False
    bundle = _mac_app_bundle()
    if not bundle:
        append_log("업데이트 헬퍼 실행 실패(mac): .app 번들을 찾지 못함")
        return False
    try:
        helper = Path(tempfile.gettempdir()) / "mybookshelf_update_helper.sh"
        helper.write_text(_MAC_HELPER_SH, encoding="utf-8")
        helper.chmod(0o755)
        # start_new_session=True → setsid(2) 로 세션 분리. 부모(streamlit)가
        # 종료돼도 헬퍼는 계속 살아 번들을 교체한다.
        subprocess.Popen(
            ["/bin/bash", str(helper), str(bundle), str(zip_path)],
            start_new_session=True, close_fds=True,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        append_log(f"업데이트 헬퍼 실행(mac): {zip_path.name} → {bundle.name}")
    except Exception as e:
        append_log(f"업데이트 헬퍼 실행 실패(mac): {type(e).__name__} {str(e)[:80]}")
        return False

    _terminate_parent_tree()
    import threading
    threading.Timer(0.8, lambda: os._exit(0)).start()
    return True


def launch_helper_and_exit(installer_path: Path) -> bool:
    """대기/설치/재실행 헬퍼를 백그라운드로 실행하고 앱을 종료한다.
    성공 시 곧 프로세스가 종료된다. 실행 자체가 실패하면 False(→ 호출부는 A로 폴백)."""
    if sys.platform == "darwin":
        return _mac_launch_helper_and_exit(installer_path)
    root = _app_root()
    relaunch, relaunch_args = _relaunch_target(root)
    try:
        helper = _write_helper()
        cmd = ["powershell", "-NoProfile", "-WindowStyle", "Hidden",
               "-ExecutionPolicy", "Bypass", "-File", str(helper),
               "-Root", str(root), "-Setup", str(installer_path), "-Relaunch", str(relaunch),
               "-RelaunchArgs", relaunch_args]
    except OSError as e:
        append_log(f"업데이트 헬퍼 실행 실패: {type(e).__name__} {str(e)[:80]}")
        return False
    return _spawn_and_exit(cmd, installer_path.name)


def prepare_small(info: dict, progress_cb=None) -> tuple[Path | None, str]:
    """코드만 바꾸는 작은 업데이트를 준비한다. 쓸 수 없으면 (None, 까닭) → 전체 설치."""
    if sys.platform != "win32":
        return None, "Windows 전용"
    return small_update.prepare(info, _app_root(), progress_cb)


def launch_small_and_exit(stage: Path, version: str) -> bool:
    """준비된 작은 업데이트를 헬퍼에 맡기고 앱을 끈다. 실행 자체가 실패하면 False."""
    root = _app_root()
    try:
        cmd = small_update.helper_command(small_update.write_helper(), root, stage, version, *_relaunch_target(root))
    except OSError as e:
        append_log(f"업데이트 헬퍼 실행 실패: {type(e).__name__} {str(e)[:80]}")
        return False
    return _spawn_and_exit(cmd, f"작은 업데이트 {version}")


def _relaunch_target(root: Path) -> tuple[Path, str]:
    # ★venv 안의 MyBookshelf.exe 를 먼저 본다 (2026-08-27). 루트의 같은 이름은
    #   PyInstaller 통짜 실행 파일이라 열 때마다 _MEI…\ 에 압축을 풀고, 그 정리가
    #   실패하면 "Failed to remove temporary directory" 창이 뜬다.
    relaunch = root / ".venv" / "Scripts" / "MyBookshelf.exe"
    relaunch_args = str(root / "core" / "desktop.py")
    if not relaunch.exists():
        relaunch, relaunch_args = root / "MyBookshelf.exe", ""
    if not relaunch.exists():
        relaunch, relaunch_args = root / "start-app.vbs", ""
    return relaunch, relaunch_args


def _spawn_and_exit(cmd: list[str], what: str) -> bool:
    try:
        # CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP.
        # ⚠ DETACHED_PROCESS(0x08)는 pythonw(무콘솔)에서 프로세스 생성을 막으므로 쓰지 않는다.
        # 부모가 죽어도 자식은 Windows 기본상 살아남는다.
        subprocess.Popen(cmd, creationflags=0x08000000 | 0x00000200, close_fds=True)
        append_log(f"업데이트 헬퍼 실행: {what}")
    except Exception as e:
        append_log(f"업데이트 헬퍼 실행 실패: {type(e).__name__} {str(e)[:80]}")
        return False

    # 앱(창=desktop.py 및 자신=streamlit)을 정리하고 종료 → 헬퍼가 즉시 설치 진행
    _terminate_parent_tree()
    import threading
    threading.Timer(0.8, lambda: os._exit(0)).start()
    return True


def _terminate_parent_tree() -> None:
    """창 런처(desktop.py의 pythonw 등) 부모 python 프로세스를 정리한다(헬퍼 대기 단축)."""
    try:
        import psutil
        me = psutil.Process()
        for p in me.parents():
            try:
                if "python" in p.name().lower():
                    p.terminate()
            except Exception:
                pass
    except Exception:
        pass


def open_release_page(url: str) -> None:
    """안내형(A) 폴백 — 릴리스 페이지를 기본 브라우저로 연다."""
    try:
        webbrowser.open(url or f"https://github.com/{_repo()}/releases/latest")
    except Exception:
        pass
