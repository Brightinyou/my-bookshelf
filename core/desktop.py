#!/usr/bin/env python3
"""My Bookshelf Windows desktop launcher."""
from __future__ import annotations

import os
import shutil
import socket
import struct
import subprocess
import sys
import time
import traceback
import urllib.request
from pathlib import Path
from services.ui_layout import window_geometry


def _remember_window_size(width, height):
    if width >= 320 and height >= 240:
        try:
            from llm_providers import set_pref
            set_pref("window_size", {"width": int(width), "height": int(height)})
        except (OSError, ValueError):
            pass  # A settings error must not prevent closing the app.

APP_TITLE = "My Bookshelf"
DEFAULT_PORT = 8501
HERE = Path(__file__).resolve().parent
APP_SCRIPT = HERE / "pipeline_app.py"
APP_ROOT = HERE.parent
# 업로드 상한(MB). core/.streamlit/config.toml 의 maxUploadSize 와 같은 값 — 스캔 PDF 등
# 큰 원본을 바로 넣을 수 있게 Streamlit 기본 200MB에서 올린 것 (2026-07-25).
MAX_UPLOAD_MB = 1024
LAUNCH_LOG = APP_ROOT / "launch-error.log"


def _find_app_icon() -> str:
    for base in (HERE, HERE.parent, HERE.parent / "platform" / "windows"):
        p = base / "MyBookshelf.ico"
        if p.exists():
            return str(p)
    return str(HERE.parent / "MyBookshelf.ico")


APP_ICON = _find_app_icon()


# 작업표시줄에서 «Python»으로 묶이던 것을 고친다 (2026-08-27 연구자 지적 — 재발).
# 창 아이콘(WM_SETICON)과 AppUserModelID를 붙여도 소용이 없었던 까닭은 프로세스
# 자체가 pythonw.exe 였기 때문이다. Windows는 작업표시줄 항목을 **실행 파일**로
# 묶으므로, 다른 파이썬 앱과 한 덩어리가 되고 아이콘도 파이썬 것을 따라간다.
# 그래서 venv 안의 pythonw.exe 를 «MyBookshelf.exe» 라는 이름으로 복사해 두고,
# 그 이름으로 자기 자신을 다시 띄운다. 복사본도 같은 폴더의 pyvenv.cfg 를 보므로
# 인터프리터 동작은 완전히 같다.
OWN_EXE_NAME = "MyBookshelf.exe"


def _stamp_icon(exe: Path, ico: Path) -> bool:
    """복사한 실행 파일 안의 아이콘 리소스를 앱 아이콘으로 바꿔 넣는다.

    ★2026-08-27. MyBookshelf.exe 는 파이썬 인터프리터를 그대로 복사한 것이라
    **파이썬 아이콘과 «Python Software Foundation» 이라는 신원을 안고 있다.**
    그래서 작업표시줄에 고정하면 파이썬으로 보였다(방화벽 창에도 «Python» 이라
    떴다). 창 아이콘(WM_SETICON)은 창에만 붙으므로 고정된 바로가기까지는 못 간다.
    실행 파일의 RT_ICON/RT_GROUP_ICON 자원 자체를 바꿔야 한다.

    .ico 파일 구조 — 머리 6바이트(예약·형식·개수) + 항목 16바이트씩. 실행 파일
    안에 넣을 때는 항목이 14바이트로 바뀐다(4바이트 오프셋 자리에 2바이트 자원
    번호가 들어간다). 그 변환이 이 함수가 하는 일의 전부다.
    """
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes

        raw = ico.read_bytes()
        if len(raw) < 6:
            return False
        reserved, kind, count = struct.unpack("<HHH", raw[:6])
        if reserved != 0 or kind != 1 or count == 0:
            return False

        images: list[tuple[bytes, bytes]] = []      # (항목 12바이트, 그림 데이터)
        for i in range(count):
            off = 6 + i * 16
            entry = raw[off:off + 16]
            if len(entry) < 16:
                return False
            size, data_off = struct.unpack("<II", entry[8:16])
            images.append((entry[:12], raw[data_off:data_off + size]))

        grp = struct.pack("<HHH", 0, 1, count)
        for i, (head, data) in enumerate(images, start=1):
            grp += head + struct.pack("<H", i)      # 오프셋 자리에 자원 번호

        k32 = ctypes.windll.kernel32
        k32.BeginUpdateResourceW.restype = wintypes.HANDLE
        k32.BeginUpdateResourceW.argtypes = [wintypes.LPCWSTR, wintypes.BOOL]
        k32.UpdateResourceW.argtypes = [wintypes.HANDLE, wintypes.LPCWSTR, wintypes.LPCWSTR,
                                        wintypes.WORD, wintypes.LPVOID, wintypes.DWORD]
        k32.EndUpdateResourceW.argtypes = [wintypes.HANDLE, wintypes.BOOL]

        h = k32.BeginUpdateResourceW(str(exe), False)
        if not h:
            return False
        RT_ICON, RT_GROUP_ICON, LANG = 3, 14, 0
        ok = True
        for i, (_head, data) in enumerate(images, start=1):
            if not k32.UpdateResourceW(h, wintypes.LPCWSTR(RT_ICON), wintypes.LPCWSTR(i),
                                       LANG, data, len(data)):
                ok = False
                break
        if ok:
            ok = bool(k32.UpdateResourceW(h, wintypes.LPCWSTR(RT_GROUP_ICON),
                                          wintypes.LPCWSTR(1), LANG, grp, len(grp)))
        return bool(k32.EndUpdateResourceW(h, not ok)) and ok
    except Exception:
        return False


def prepare_own_exe(exe: Path | None = None) -> Path | None:
    """venv 안에 «MyBookshelf.exe»(아이콘까지 박은 인터프리터 복사본)를 마련한다.

    설치 프로그램도 이 함수를 부른다 — 바로가기가 이 파일을 가리키기 때문에
    **첫 실행 전에 이미 있어야** 한다. 없으면 앱이 스스로 만들어 쓴다.
    Returns: 쓸 수 있는 실행 파일 경로, 못 만들었으면 None.
    """
    if sys.platform != "win32":
        return None
    exe = exe or Path(sys.executable)
    # ★venv의 pythonw.exe 를 복사하면 안 된다 (2026-08-27 실측). 그것은 **중계
    #   stub**(251KB)이라 기본 인터프리터(105KB)를 자식 프로세스로 다시 띄운다.
    #   그래서 stub 이름만 바꿔 봐야 정작 창을 든 프로세스는 여전히 pythonw.exe
    #   였고 작업표시줄은 그대로 «Python» 이었다. **기본 인터프리터**를 Scripts    #   안에 복사해야 한다. 그 자리에 두면 한 단계 위의 pyvenv.cfg 를 읽어 venv 가
    #   그대로 살아난다(venv 의 원래 구조다).
    _base = Path(getattr(sys, "_base_executable", None) or sys.executable)
    _want = _base.with_name("pythonw.exe")
    if _want.exists():
        _base = _want
    if not _base.exists():
        return None
    target = exe.parent / OWN_EXE_NAME
    if _base.resolve() == target.resolve():
        return target
    # ★어떤 인터프리터에서 떠 왔는지 표식으로 남긴다. 크기·시각으로 견주면 안 된다
    #   — 아이콘을 박는 순간 둘 다 달라져서 **열 때마다 다시 복사**하게 된다
    #   (실측: 104,672 → 496,640바이트). 파이썬을 판올림하면 표식이 어긋나
    #   저절로 새로 만들어진다.
    stamp = target.with_suffix(".exe.src")
    try:
        want = "%s|%d|%d" % (_base, _base.stat().st_size, int(_base.stat().st_mtime))
        have = stamp.read_text(encoding="utf-8") if stamp.exists() else ""
        if not target.exists() or have != want:
            shutil.copy2(_base, target)
            # 파이썬 아이콘을 그대로 두면 작업표시줄에 고정할 때 파이썬으로 보인다
            if os.path.exists(APP_ICON):
                _stamp_icon(target, Path(APP_ICON))
            stamp.write_text(want, encoding="utf-8")
        # ★인터프리터 DLL도 옆에 둔다 (2026-09-30 실측). 복사본은 python314.dll 을
        #   자기 폴더 → PATH 순으로 찾는데, Scripts 에는 그것이 없어서 PATH 의
        #   C:\Python314\python314.dll 을 잡았다. 그러자 base_prefix 가 번들
        #   runtime 이 아닌 C:\Python314 가 되어 runtime 의 site-packages 를 못 보고
        #   «No module named 'webview'» 로 창이 안 떴다.
        #   이름을 박지 않고 원본 폴더의 *.dll 을 다 옮겨 판올림을 따라간다.
        #   .exe.src 표식과 따로 DLL 마다 크기·시각을 견준다 — 표식이 맞아도
        #   DLL 이 빠졌거나 원본만 바뀐 경우를 놓치지 않는다(copy2 는 시각도 옮긴다).
        for dll in _base.parent.glob("*.dll"):
            dst = target.parent / dll.name
            src_st = dll.stat()
            if dst.exists():
                dst_st = dst.stat()
                if (dst_st.st_size == src_st.st_size
                        and int(dst_st.st_mtime) == int(src_st.st_mtime)):
                    continue
            shutil.copy2(dll, dst)
    except OSError:
        return target if target.exists() else None
    return target


def _relaunch_under_own_name() -> bool:
    """pythonw.exe로 떠 있으면 MyBookshelf.exe라는 이름으로 자신을 다시 띄운다.

    바로가기가 이미 MyBookshelf.exe 를 가리키면 이 길은 그냥 지나간다 — 설치본이
    낡아 여전히 pythonw 로 뜰 때를 위한 안전망이다.
    Returns: 다시 띄웠으면 True (그러면 이 프로세스는 조용히 끝나야 한다).
    """
    if sys.platform != "win32":
        return False
    if os.environ.get("MYBOOKSHELF_NO_RELAUNCH"):
        return False                            # 콘솔에서 오류를 보며 고칠 때
    exe = Path(sys.executable)
    if exe.name.lower() == OWN_EXE_NAME.lower():
        return False                            # 이미 우리 이름으로 돌고 있다
    if exe.stem.lower() not in ("python", "pythonw"):
        return False                            # 얼린 실행 파일 등 — 건드리지 않는다
    target = prepare_own_exe(exe)
    if target is None or target.resolve() == exe.resolve():
        return False
    try:
        # ★os.execv 를 쓰면 안 된다 (2026-08-27 실측). Windows의 execv 는 argv 를
        #   그대로 이어 붙여 명령줄을 만들 뿐 인용을 하지 않아서, 설치 경로
        #   «...\My Bookshelf\...» 의 공백에서 잘렸다. 실제 오류:
        #     can't open file '...\My Bookshelf\Bookshelf\.venv\...'
        #   Popen 은 목록을 받아 인용까지 해 주므로 공백이 있어도 안전하다.
        subprocess.Popen([str(target), str(Path(__file__).resolve()), *sys.argv[1:]],
                         cwd=str(APP_ROOT))
    except OSError:
        return False                            # 못 띄우면 하던 대로 계속한다
    return True


def _write_launch_log(message: str, details: str = "") -> None:
    try:
        body = message.strip()
        if details.strip():
            body = f"{body}\n\n{details.strip()}\n"
        LAUNCH_LOG.write_text(body + "\n", encoding="utf-8")
    except Exception:
        pass


def _show_error(message: str) -> None:
    if sys.platform == "win32":
        try:
            import ctypes

            ctypes.windll.user32.MessageBoxW(0, message, APP_TITLE, 0x10)
            return
        except Exception:
            pass
    sys.stderr.write(message + "\n")


def _fail(message: str, details: str = "") -> int:
    log_hint = f"\n\nCheck this file for details:\n{LAUNCH_LOG}"
    _write_launch_log(message, details)
    _show_error(message + log_hint)
    return 1


def _port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


# ─── WMI 없이 우리 프로세스 찾기 (2026-09-30) ─────────────────────────────
# Get-CimInstance Win32_Process 가 «액세스가 거부되었습니다»로 막힌 PC 가 있다(Windows
# Sandbox 실측). 그러면 옛 서버·옛 창 정리가 조용히 실패해 서버가 쌓이거나 포트가
# 부딪친다. 명령줄은 WMI 로만 읽히지만 **실행 파일 경로**는 권한 없이 읽힌다. 앱의
# 파이썬은 모두 {app}\.venv\Scripts(껍데기·MyBookshelf.exe) 와 {app}\runtime(껍데기가
# 띄우는 실제 인터프리터) 에서 뜨므로, 경로로 우리 것만 고를 수 있다.
_CIM_BLOCKED = 3          # 아래 PowerShell 이 WMI 를 못 읽으면 돌려주는 종료 코드


def _app_exe_dirs(root: Path | None = None) -> list[Path]:
    root = root or APP_ROOT
    return [root / ".venv" / "Scripts", root / "runtime"]


def _is_app_exe(exe: str, dirs: list[Path]) -> bool:
    """exe 가 dirs 중 한 곳 **바로 아래**의 파이썬·MyBookshelf.exe 인가."""
    p = Path(exe)
    if p.name.lower() not in ("python.exe", "pythonw.exe", OWN_EXE_NAME.lower()):
        return False
    parent = os.path.normcase(str(p.parent))
    return any(parent == os.path.normcase(str(d)) for d in dirs)


def _process_image_paths() -> dict[int, str]:
    """떠 있는 프로세스 {PID: 실행 파일 전체 경로}. Toolhelp 스냅숏 +
    QueryFullProcessImageNameW — 둘 다 WMI 없이, 관리자 권한 없이 된다."""
    import ctypes
    from ctypes import wintypes

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD),
                    ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                    ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD),
                    ("th32ParentProcessID", wintypes.DWORD), ("pcPriClassBase", ctypes.c_long),
                    ("dwFlags", wintypes.DWORD), ("szExeFile", wintypes.WCHAR * 260)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    k32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    k32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    k32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    k32.OpenProcess.restype = wintypes.HANDLE
    k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    k32.QueryFullProcessImageNameW.argtypes = [wintypes.HANDLE, wintypes.DWORD,
                                               wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
    k32.CloseHandle.argtypes = [wintypes.HANDLE]
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    if not snap or snap == wintypes.HANDLE(-1).value:
        return {}
    pids: list[int] = []
    try:
        entry = PROCESSENTRY32W()
        entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = k32.Process32FirstW(snap, ctypes.byref(entry))
        while ok:
            pids.append(int(entry.th32ProcessID))
            ok = k32.Process32NextW(snap, ctypes.byref(entry))
    finally:
        k32.CloseHandle(snap)
    paths: dict[int, str] = {}
    buf = ctypes.create_unicode_buffer(32768)
    for pid in pids:
        h = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            continue                      # 남의 권한·시스템 프로세스 — 우리 것이 아니다
        try:
            size = wintypes.DWORD(len(buf))
            if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(size)):
                paths[pid] = buf.value
        finally:
            k32.CloseHandle(h)
    return paths


def _kill_app_processes_by_path(skip: set[int], dirs: list[Path] | None = None) -> list[int]:
    """WMI 가 막혔을 때의 대안 — 앱 폴더에서 뜬 파이썬을 skip 빼고 모두 끈다.
    명령줄이 없어 서버·창을 가를 수 없지만, 부르는 곳(앱 시작·창 닫기)에서는 어차피
    둘 다 끄려는 것이다. Returns: 끈 PID."""
    dirs = dirs or _app_exe_dirs()
    killed = []
    for pid, exe in _process_image_paths().items():
        if pid in skip or not _is_app_exe(exe, dirs):
            continue
        try:
            os.kill(pid, 9)                   # Windows 에서는 TerminateProcess
            killed.append(pid)
        except (OSError, SystemError):
            pass
    return killed


def _self_and_parent() -> set[int]:
    skip = {os.getpid()}
    try:
        skip.add(os.getppid())
    except (OSError, AttributeError):
        pass
    return skip


def _run_cim_kill(filter_expr: str) -> bool:
    """WMI 로 골라 끈다. WMI 를 못 읽었으면 False(→ 경로 대안)."""
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "try { $ps = Get-CimInstance Win32_Process -ErrorAction Stop } "
         f"catch {{ exit {_CIM_BLOCKED} }}; "
         f"$ps | Where-Object {{ {filter_expr} }} | "
         "ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }"],
        capture_output=True,
        creationflags=0x08000000,
    )
    return r.returncode != _CIM_BLOCKED


def _kill_all_streamlit_procs() -> None:
    """실행 중인 My Bookshelf 서버(streamlit pipeline_app.py)를 전부 종료한다.

    streamlit이 내부적으로 watcher 등 자식 프로세스를 추가로 띄우는 경우가 있어,
    Popen 핸들 하나만 terminate()해서는 프로세스가 완전히 안 죽고 포트에 남을 수 있다.
    커맨드라인 패턴으로 전부 찾아 강제 종료해야 확실하다.
    """
    try:
        if sys.platform == "win32":
            # ★Name 조건이 반드시 있어야 한다 (2026-08-27 실측). 이 필터를
            #   실행하는 powershell 자신의 **명령줄에 그 패턴이 그대로 들어
            #   있어서**, 진짜 서버를 죽이기 전에 자기를 먼저 죽이고 끝났다.
            #   그래서 «옛 서버를 정리한다»는 말과 달리 서버가 쌓여 갔다.
            if not _run_cim_kill(
                    "$_.Name -in @('python.exe','pythonw.exe','MyBookshelf.exe') -and "
                    "$_.CommandLine -like '*streamlit*pipeline_app.py*'"):
                _kill_app_processes_by_path(_self_and_parent())
        else:
            subprocess.run(["pkill", "-f", "streamlit run.*pipeline_app.py"],
                           capture_output=True)
    except Exception:
        pass


def _kill_stale_windows() -> None:
    """이전 실행에서 남은 **앱 창**(desktop.py)을 닫는다. 자기 자신은 뺀다.

    ★2026-08-27. 서버만 죽이고 창을 남겨 둔 것이 «화면이 깜빡이고 체크박스가
    안 보인다»의 원인이었다. 흐름은 이랬다.

      1. 앱이 이미 떠 있다(창 A + 서버 A).
      2. 앱을 다시 연다 → _kill_stale_servers()가 **서버 A를 죽인다**.
      3. **창 A는 그대로 남는다.** 붙어 있던 웹소켓이 끊겼으니 Streamlit 화면이
         끝없이 재접속을 시도하며 다시 그린다 → 깜빡임. 그 사이 위젯은 세션이
         없어 안 그려지고, 목록도 비어 보인다.
      4. 새 서버 B가 같은 포트를 잡으면 창 A가 거기 붙는데, 세션이 달라
         체크 상태가 사라지고 다시 그려진다.

    실측(2026-08-27): 창 6개 · 서버 2개가 동시에 떠 있었다. 창을 함께 정리하지
    않으면 앱을 열 때마다 창이 하나씩 쌓인다.
    """
    # ★자기 자신뿐 아니라 **부모까지** 빼야 한다 (2026-08-27 실측).
    #   venv의 python.exe/pythonw.exe 는 껍데기(stub) 프로세스가 먼저 뜨고 그 밑에
    #   **명령줄이 완전히 같은** 실제 인터프리터가 자식으로 붙는다. 그래서 자기
    #   PID만 빼면 껍데기 부모가 목록에 남고, 그것을 죽이는 순간 자식인 나까지
    #   함께 죽었다. 증상은 «앱이 아무 소리 없이 안 뜬다»였고 오류 기록도 없었다.
    _skip = _self_and_parent()
    _self_list = ",".join(str(_p) for _p in sorted(_skip))
    try:
        if sys.platform == "win32":
            # 이 앱 venv 폴더에서 뜬 desktop.py만 고른다 — 이름만 같은 남의
            # 스크립트를 죽이지 않도록. 실행 파일 이름이 아니라 **폴더**로 맞추는
            # 까닭은 pythonw.exe로 뜬 옛 창과 MyBookshelf.exe로 뜬 새 창을 함께
            # 잡아야 하기 때문이다 (2026-08-27).
            _exe = str(Path(sys.executable).parent).replace("'", "''")
            if not _run_cim_kill(
                    "$_.Name -in @('python.exe','pythonw.exe','MyBookshelf.exe') -and "
                    f"$_.CommandLine -like '*desktop.py*' -and $_.CommandLine -like '*{_exe}*' "
                    f"-and $_.ProcessId -notin @({_self_list})"):
                # WMI 가 막혔다 — 앱 폴더에서 뜬 것을 나와 부모만 빼고 끈다 (2026-09-30).
                _kill_app_processes_by_path(_skip)
        else:
            _out = subprocess.run(["ps", "-eo", "pid=,command="],
                                  capture_output=True, text=True,
                                  encoding="utf-8", errors="replace").stdout
            for _line in _out.splitlines():
                _line = _line.strip()
                if not _line:
                    continue
                _pid, _, _cmd = _line.partition(" ")
                if "desktop.py" not in _cmd or str(Path(sys.executable).parent) not in _cmd:
                    continue
                try:
                    if int(_pid) not in _skip:
                        os.kill(int(_pid), 9)
                except (ValueError, ProcessLookupError, PermissionError):
                    pass
    except Exception:
        pass


def _kill_stale_servers() -> None:
    """이전 실행에서 남은 My Bookshelf 서버(streamlit pipeline_app.py)를 종료한다.

    앱을 강제 종료하거나 다시 열 때 옛 스트림릿이 포트를 잡은 채 붙어 있어
    창이 옛 서버에 연결되거나 좀비 프로세스가 쌓이던 문제를 근본 차단한다.
    실행 시 항상 이전 서버를 정리하고 최신 정본으로 새로 띄운다 (단일 실행, 2026-07-24).
    ★창도 함께 닫는다 — 서버만 죽이면 남은 창이 깜빡인다 (2026-08-27).
    """
    _kill_stale_windows()
    _kill_all_streamlit_procs()
    # 포트(8501)가 풀릴 때까지 최대 ~6초 대기 — 새 서버가 같은 포트를 잡도록
    for _ in range(20):
        if not _port_in_use(DEFAULT_PORT):
            break
        time.sleep(0.3)


def _find_free_port(start: int = DEFAULT_PORT) -> int:
    for p in range(start, start + 50):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    raise RuntimeError("No free local port available for My Bookshelf.")


def _server_ready(port: int) -> bool:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1) as r:
            return r.status == 200
    except Exception:
        return False


def _start_streamlit(port: int) -> subprocess.Popen | None:
    if _port_in_use(port) and _server_ready(port):
        return None
    cmd = [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(APP_SCRIPT),
        "--server.port",
        str(port),
        # ★127.0.0.1 로 묶는다 (2026-08-27). 기본값은 0.0.0.0 이라 서버가 랜 전체에
        #   열렸고, 그래서 «공용 및 프라이빗 네트워크에서 이 앱에 액세스하도록
        #   허용하시겠습니까?» 방화벽 창이 떴다. 창이 붙는 곳은 127.0.0.1 뿐이니
        #   밖으로 열 까닭이 없다 — 방화벽 창도 함께 사라지고 더 안전하다.
        "--server.address",
        "127.0.0.1",
        "--server.headless",
        "true",
        "--browser.gatherUsageStats",
        "false",
        "--global.developmentMode",
        "false",
        # ★설정 파일에 기대지 않고 플래그로 못박는다 (2026-09-21). v1.3.0에서 cwd를
        #   앱 루트 → runtime 폴더로 옮기자 Streamlit이 {app}\.streamlit\config.toml을
        #   더는 찾지 못했고, 업로드 상한이 기본 200MB로 조용히 되돌아갔다
        #   (2026-08-11 에 이어 두 번째 재발). 파일 감시 끄기도 같은 파일에 있었다.
        "--server.maxUploadSize",
        str(MAX_UPLOAD_MB),
        "--server.fileWatcherType",
        "none",
        # 개발자 툴바 숨김 → 'Clear caches' 등 개발 단축키·메뉴 제거 (2026-07-10)
        "--client.toolbarMode",
        "minimal",
        # 항상 라이트(흰 배경·검은 글씨) + 무채색(B&W) 강조색
        "--theme.base",
        "light",
        "--theme.primaryColor",
        "#111827",
    ]
    support = (Path.home() / "Library" / "Application Support" if sys.platform == "darwin"
               else Path(os.environ.get("LOCALAPPDATA") or Path.home()))
    runtime_dir = support / "MyBookshelf" / "runtime"
    runtime_dir.mkdir(parents=True, exist_ok=True)
    return subprocess.Popen(
        cmd,
        cwd=str(runtime_dir),
        creationflags=0x08000000 if sys.platform == "win32" else 0,
    )


def _popup_args(argv: list[str]) -> tuple[str, str] | None:
    """`--popup <url> [--title <제목>]` 이면 (url, 제목), 아니면 None."""
    if "--popup" not in argv:
        return None
    i = argv.index("--popup")
    if i + 1 >= len(argv):
        return None
    title = APP_TITLE
    if "--title" in argv and argv.index("--title") + 1 < len(argv):
        title = argv[argv.index("--title") + 1]
    return argv[i + 1], title


# ─── WebView2 (2026-09-30) ──────────────────────────────────────────────
# pywebview 는 WebView2 가 없으면 옛 IE 엔진(mshtml)으로 떨어지는데, 그것은
# Streamlit 화면을 그리지 못해 **아무 안내 없는 빈 창**이 된다(Windows Sandbox
# 실측 — Edge·WebView2 가 없는 윈도우). 설치 프로그램이 부트스트래퍼로 깔지만,
# 오프라인 등으로 실패했을 때를 위해 앱도 확인하고 기본 브라우저로 대신 연다.
WEBVIEW2_GUID = "{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}"
WEBVIEW2_DOWNLOAD = "https://go.microsoft.com/fwlink/p/?LinkId=2124703"


def _read_reg_pv(hive: str, path: str) -> str:
    import winreg
    root = {"HKLM": winreg.HKEY_LOCAL_MACHINE, "HKCU": winreg.HKEY_CURRENT_USER}[hive]
    # 32·64비트 보기를 모두 본다 — 설치 스크립트(HKLM32·HKLM64)와 맞춘다.
    for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
        try:
            with winreg.OpenKey(root, path, 0, winreg.KEY_READ | view) as k:
                pv = str(winreg.QueryValueEx(k, "pv")[0] or "")
                if pv:
                    return pv
        except OSError:
            continue
    return ""


def webview2_version(read_pv=None) -> str:
    """설치된 WebView2 런타임 버전, 없으면 "". MS 공식 판정법 — EdgeUpdate\\Clients
    의 pv 값이 비었거나 0.0.0.0 이면 미설치. 기계 단위(HKLM, WOW6432Node)와 사용자
    단위(HKCU)를 모두 본다. 설치 프로그램이 관리자 권한 없이 돌면 HKCU 에 깔린다."""
    read_pv = read_pv or _read_reg_pv
    for hive, path in (
        ("HKLM", rf"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{WEBVIEW2_GUID}"),
        ("HKLM", rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{WEBVIEW2_GUID}"),
        ("HKCU", rf"SOFTWARE\Microsoft\EdgeUpdate\Clients\{WEBVIEW2_GUID}"),
    ):
        try:
            pv = (read_pv(hive, path) or "").strip()
        except Exception:
            pv = ""
        if pv and pv != "0.0.0.0":
            return pv
    return ""


def _no_webview2_message(url: str) -> str:
    # 주소도 적는다 — 브라우저가 아예 없는 PC 에서는 «열었습니다»가 거짓이 된다
    # (2026-09-30 오프라인 Sandbox 실측: Windows 가 «'http' 링크를 열 수 없습니다»를 띄움).
    try:
        from services.i18n import get_lang
        ko = get_lang() == "ko"
    except Exception:
        ko = True
    if ko:
        return ("이 컴퓨터에는 앱 창을 그리는 Microsoft WebView2 가 없어서 "
                "My Bookshelf 를 기본 브라우저에서 열었습니다.\n"
                f"열리지 않았으면 브라우저 주소창에 다음 주소를 입력하세요:\n{url}\n\n"
                "이 안내 창을 닫으면 My Bookshelf 가 종료됩니다. 쓰는 동안에는 열어 두세요.\n\n"
                f"WebView2 를 설치하면 다음부터 앱 창으로 열립니다:\n{WEBVIEW2_DOWNLOAD}")
    return ("Microsoft WebView2, which draws the app window, is not installed on this "
            "computer, so My Bookshelf opened in your default browser.\n"
            f"If it did not open, type this address in your browser's address bar:\n{url}\n\n"
            "Closing this message quits My Bookshelf. Keep it open while you work.\n\n"
            f"Install WebView2 to use the app window next time:\n{WEBVIEW2_DOWNLOAD}")


def _open_in_browser(url: str) -> bool:
    try:
        import webbrowser
        return bool(webbrowser.open(url))
    except Exception:
        return False


def _pywebview_renderer() -> str | None:
    """pywebview 가 실제로 고를 엔진("edgechromium"|"mshtml"|"cef"). 못 알면 None.

    ★레지스트리만 보면 안 된다 (2026-09-30 맥 세션 검토). pywebview 는 .NET 4.6.2
    이상인지, WebView2 Beta·Dev·Canary 채널까지 보고 고른다. 우리 판정이 어긋나면
    WebView2 로 잘 그려질 PC 까지 브라우저로 떨어진다 — 지금보다 나빠지는 쪽이다.
    그래서 빈 창의 직접 원인인 «mshtml 로 떨어짐»을 pywebview 에게 그대로 묻는다."""
    try:
        from webview.platforms import winforms
        return str(winforms.renderer)
    except Exception:
        return None


def _needs_browser_fallback() -> bool:
    if sys.platform != "win32":
        return False
    renderer = _pywebview_renderer()
    if renderer is not None:
        return renderer == "mshtml"
    # pywebview 를 못 불러오면 창은 어차피 못 뜬다 — WebView2 도 없으면 브라우저로.
    return not webview2_version()


def run_popup(url: str, title: str) -> int:
    """앱의 한 화면을 **별도의 넓은 창**으로 띄운다 (2026-09-21 연구자 요청).

    앱 본창은 480×760 남짓한 좁은 창이라 장 목록 같은 표 편집이 어렵다. 그래서
    Streamlit 서버는 그대로 두고, 같은 서버의 다른 화면(?view=…)을 가리키는 창을
    **새 프로세스**로 하나 더 연다. pywebview는 GUI 루프가 프로세스마다 하나라
    본창 프로세스에 창을 더 붙일 수 없고, 서버 쪽(스트림릿)에서는 창을 만들 수 없다.

    본창을 만드는 main()과 달리 옛 서버를 죽이지도, 새 서버를 띄우지도 않는다 —
    그랬다가는 본창이 붙어 있는 서버가 끊긴다."""
    if _needs_browser_fallback():
        return 0 if _open_in_browser(url) else 1     # 본창과 같이 브라우저 탭으로
    try:
        import webview
    except ImportError as exc:
        return _fail("The desktop window runtime is incomplete.", f"{type(exc).__name__}: {exc}")
    try:
        # ★가장 넓은 화면 기준 (screens[0]이 세로 보조 모니터인 기기에서 972px짜리
        #   창이 떴다 — 2026-09-21 실측). 창은 어차피 주 모니터에 뜬다.
        _scr = max(webview.screens, key=lambda s: int(s.width))
        _sw, _sh = int(_scr.width), int(_scr.height)
    except Exception:
        _sw, _sh = 1366, 768
    w, h = min(1400, int(_sw * 0.9)), min(960, int(_sh * 0.9))
    webview.create_window(title, url, width=w, height=h, min_size=(720, 480), text_select=True)
    icon = APP_ICON if os.path.exists(APP_ICON) else None
    try:
        webview.start(icon=icon)
        return 0
    except Exception:
        return _fail("The popup window could not be created.", traceback.format_exc())


def _stop_server(proc) -> None:
    """창 닫기(X) 시 서버를 확실히 종료한다. Popen 핸들 하나만 정리하면
    streamlit이 띄운 자식 프로세스가 남을 수 있어, 커맨드라인 기준으로도
    한 번 더 정리한다 (기본 동작, 2026-07-25)."""
    if proc and proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
    _kill_all_streamlit_procs()


def _run_in_browser(url: str, proc) -> int:
    """WebView2 없이 — 기본 브라우저로 열고, 안내 창이 떠 있는 동안 서버를 살려 둔다.
    안내 창을 닫으면 창을 닫은 것과 같이 서버를 끈다."""
    try:
        if not _open_in_browser(url):
            return _fail("The desktop window could not be created.",
                         "Microsoft WebView2 is missing and the browser did not open.\n"
                         f"Open {url} manually or install WebView2: {WEBVIEW2_DOWNLOAD}")
        _write_launch_log("Microsoft WebView2 is missing - opened in the default browser.", url)
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, _no_webview2_message(url), APP_TITLE, 0x40)
        except Exception:
            while proc and proc.poll() is None:      # 안내 창을 못 띄우면 서버가 끝날 때까지
                time.sleep(1)
        return 0
    finally:
        _stop_server(proc)


def main() -> int:
    # ★맨 처음에 한다 — 창을 만든 뒤에 이름을 바꿔 봐야 작업표시줄은 이미
    #   pythonw.exe로 묶은 뒤다. 성공하면 이 프로세스는 여기서 끝난다.
    if _relaunch_under_own_name():
        return 0

    _popup = _popup_args(sys.argv[1:])
    if _popup:
        return run_popup(*_popup)

    try:
        if LAUNCH_LOG.exists():
            LAUNCH_LOG.unlink()
    except Exception:
        pass

    try:
        import webview
    except ImportError as exc:
        return _fail(
            "The desktop window runtime is incomplete.",
            f"{type(exc).__name__}: {exc}\n\n"
            "Run setup.bat again to repair pywebview and pythonnet.",
        )

    # 이전 실행에서 남은 서버를 먼저 정리한다 (좀비 방지·항상 최신 로드, 2026-07-24)
    _kill_stale_servers()

    try:
        port = _find_free_port(DEFAULT_PORT)
    except RuntimeError as exc:
        return _fail(str(exc), "Close other running My Bookshelf windows and try again.")
    proc = _start_streamlit(port)

    url = f"http://127.0.0.1:{port}/"
    deadline = time.time() + 60
    while time.time() < deadline:
        if _server_ready(port):
            break
        time.sleep(0.4)
    else:
        if proc:
            proc.terminate()
        return _fail(
            "The app server did not start in time.",
            "Run setup.bat again or check whether security software blocked Python.",
        )

    from services.small_update import mark_started
    from version import APP_VERSION
    mark_started(APP_VERSION)          # 작은 업데이트 직후라면 «떴다»고 알린다 — 안 뜨면 헬퍼가 되돌린다

    # WebView2 가 없으면 창이 비어 버린다 — 기본 브라우저로 대신 연다 (2026-09-30).
    if _needs_browser_fallback():
        return _run_in_browser(url, proc)

    # Compact UI: 380×600 minimum, 480×760 initial size. Restore the last size,
    # clamped to the current display so unplugging a monitor cannot hide the window.
    try:
        _scr = webview.screens[0]
        _sw, _sh = int(_scr.width), int(_scr.height)
    except Exception:
        _sw, _sh = 1366, 768
    from llm_providers import get_pref
    _win_w, _win_h, _min_w, _min_h = window_geometry(_sw, _sh, get_pref("window_size", {}))
    # 작업표시줄 신원(AppUserModelID) — **MyBookshelf.exe 로 돌 때는 손대지 않는다.**
    #
    # 2026-08-26에는 이 값을 밝히는 것이 옳았다. 그때는 프로세스가 pythonw.exe 라
    # 작업표시줄이 다른 파이썬 앱과 한 덩어리가 됐기 때문이다. 그런데 지금은 앱이
    # 제 이름을 가진 실행 파일로 돌므로 신원이 이미 또렷하고, **명시한 값이 오히려
    # 고정을 망친다** (2026-08-27 연구자 지적 — "고정하면 파이선으로 아이콘이
    # 바뀌어"). 까닭은 이렇다.
    #
    #   · 값을 밝히지 않으면 Windows 는 창을 **대상 경로가 같은 시작 메뉴
    #     바로가기**에 맞춰 준다. 우리 바로가기는 IconLocation 이 MyBookshelf.ico
    #     이므로 고정해도 그 아이콘이 그대로 간다.
    #   · 값을 밝히면 그 맞춤이 **건너뛰어지고**, 같은 AppUserModelID 를 지닌
    #     바로가기를 찾는다. 그런 바로가기가 없으니(.lnk 에 그 값을 넣으려면
    #     IPropertyStore 를 써야 한다) 고정된 항목이 우리 바로가기를 놓친다.
    #
    # 그래서 낡은 설치본에서 여전히 pythonw 로 뜰 때만 예전처럼 신원을 밝힌다.
    if sys.platform == "win32" and Path(sys.executable).name.lower() != OWN_EXE_NAME.lower():
        try:
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "Brightinyou.MyBookshelf")
        except Exception:
            pass                      # 못 해도 앱은 그대로 뜬다 — 아이콘만 아쉬울 뿐

    window = webview.create_window(
        APP_TITLE,
        url,
        width=_win_w,
        height=_win_h,
        min_size=(_min_w, _min_h),
        text_select=True,
    )
    # The GUI owns resize ordering; keep the latest size in memory and persist it
    # synchronously when closing, instead of writing the key store on every pixel.
    _last_size = [_win_w, _win_h]
    def on_resize(width, height):
        if width >= 320 and height >= 240:
            _last_size[:] = [int(width), int(height)]
    def on_closing():
        _remember_window_size(*_last_size)
    window.events.resized += on_resize
    window.events.closing += on_closing
    icon = APP_ICON if os.path.exists(APP_ICON) else None

    def _apply_win32_icon() -> None:
        if sys.platform != "win32" or not icon:
            return
        try:
            import ctypes
            from ctypes import wintypes

            # ctypes의 기본 restype/argtypes는 c_int(32비트)라서 64비트 HWND/HICON
            # 포인터가 잘려 WM_SETICON에 쓰레기 값이 전달되던 문제 수정 (2026-07-23).
            user32 = ctypes.windll.user32
            user32.FindWindowW.restype = wintypes.HWND
            user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
            user32.LoadImageW.restype = wintypes.HICON
            user32.LoadImageW.argtypes = [
                wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                ctypes.c_int, ctypes.c_int, wintypes.UINT,
            ]
            user32.SendMessageW.restype = ctypes.c_void_p
            user32.SendMessageW.argtypes = [
                wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM,
            ]

            LR_LOADFROMFILE, LR_DEFAULTSIZE = 0x10, 0x40
            WM_SETICON = 0x0080
            ICON_SMALL, ICON_BIG = 0, 1

            hwnd = None
            for _ in range(20):  # pywebview가 창 제목을 늦게 붙이는 경우 대비 재시도
                hwnd = user32.FindWindowW(None, APP_TITLE)
                if hwnd:
                    break
                time.sleep(0.25)
            if not hwnd:
                return
            h_big = user32.LoadImageW(None, icon, 1, 0, 0, LR_LOADFROMFILE | LR_DEFAULTSIZE)
            h_small = user32.LoadImageW(None, icon, 1, 16, 16, LR_LOADFROMFILE)
            if h_big:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, h_big)
            if h_small:
                user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, h_small)
        except Exception:
            pass

    try:
        webview.start(icon=icon, func=_apply_win32_icon)
        return 0
    except Exception:
        return _fail(
            "The desktop window could not be created.",
            traceback.format_exc(),
        )
    finally:
        _stop_server(proc)


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception:
        raise SystemExit(
            _fail("Unexpected startup error.", traceback.format_exc())
        )
