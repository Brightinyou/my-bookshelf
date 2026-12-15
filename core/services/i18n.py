"""UI 언어 (2026-07-03) — 기본 한국어(ko), 영어(en) 지원.

언어 결정 우선순위:
  1. 환경변수 MYBOOKSHELF_LANG (테스트/강제용)
  2. {app}/app_lang.txt — 인스톨러가 기록한 **방금 설치하며 고른 언어**.
     읽는 즉시 config.json으로 옮겨 적고 파일을 지운다 (그 설치에 한 번만 듣는다,
     2026-08-26 — 설치할 때 한국어를 골랐는데 예전 config.json의 en이 이겨서
     영어로 뜨던 문제).
  3. config.json의 "lang" (앱 설정 화면에서 저장)
  4. "ko"

번역 방식: 한국어 원문 문자열 자체를 키로 쓰는 사전(_EN).
사전에 없는 문자열은 원문 그대로 반환하므로, 누락돼도 깨지지 않고
한국어로 표시될 뿐이다. 서식 문자열은 tf("... %d개", n)를 쓴다.
"""

import json
import os
from pathlib import Path

import config as cfg

_APP_LANG_FILE = Path(cfg.__file__).resolve().parent.parent / "app_lang.txt"

_lang_cache: str | None = None


def _read_config_lang() -> str:
    try:
        d = json.loads(cfg.CONFIG_FILE.read_text(encoding="utf-8")) if cfg.CONFIG_FILE.exists() else {}
        return str(d.get("lang", "")).strip().lower()
    except Exception:
        return ""


def _consume_installer_lang() -> str:
    """인스톨러가 남긴 언어 선택을 **그 설치에 한 번만** 반영한다 (2026-08-26).

    ★사고: 설치 중 한국어를 골랐는데 영어로 떴다. config.json의 "lang"이
    app_lang.txt보다 우선이었는데, config.json은 설치 폴더 밖(~/.config/mybookshelf/)에
    있어 **재설치해도 남는다.** 그래서 예전에 앱에서 고른 언어가 방금 설치하며 고른
    언어를 계속 눌렀다.

    설치는 사용자가 방금 한 명시적 선택이므로 예전 설정보다 우선해야 한다. 다만
    계속 우선하면 앱에서 언어를 바꿔도 재시작마다 되돌아가므로, 읽어서 config.json에
    옮겨 적고 **파일을 지운다** — 그 설치에 한 번만 듣는다.

    config.json에 옮겨 적지 못하면 파일을 지우지 않는다. 지웠는데 저장이 안 되면
    선택이 통째로 사라진다."""
    if not _APP_LANG_FILE.exists():
        return ""
    try:
        lang = _APP_LANG_FILE.read_text(encoding="utf-8", errors="ignore").strip().lower()
    except Exception:
        return ""
    if lang not in ("ko", "en"):
        return ""
    if lang != _read_config_lang() and not _write_config_lang(lang):
        return lang                       # 저장 실패 — 파일은 남겨 다음에 다시 시도
    try:
        _APP_LANG_FILE.unlink()
    except Exception:
        pass
    return lang


def get_lang() -> str:
    global _lang_cache
    if _lang_cache in ("ko", "en"):
        return _lang_cache
    lang = (os.environ.get("MYBOOKSHELF_LANG") or "").strip().lower()
    if lang not in ("ko", "en"):
        lang = _consume_installer_lang()   # 방금 설치하며 고른 언어가 가장 최신이다
    if lang not in ("ko", "en"):
        lang = _read_config_lang()
    _lang_cache = lang if lang in ("ko", "en") else "ko"
    return _lang_cache


def _write_config_lang(lang: str) -> bool:
    f = cfg.CONFIG_FILE
    try:
        d = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    except Exception:
        d = {}
    d["lang"] = lang
    try:
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        return True
    except Exception:
        return False


def set_lang(lang: str) -> None:
    """config.json에 언어 저장 — 앱에서 고른 것이 이후 실행에서 계속 쓰인다."""
    global _lang_cache
    if lang not in ("ko", "en"):
        return
    _write_config_lang(lang)
    _lang_cache = lang


def t(s: str) -> str:
    """한국어 원문 → 현재 언어. 사전에 없으면 원문 그대로."""
    if get_lang() == "ko":
        return s
    return _EN.get(s, s)


def tf(s: str, *args) -> str:
    """서식 문자열 번역 후 % 포매팅. 예: tf("총 %d개", n)"""
    return t(s) % args


_EN: dict[str, str] = {
    # 업데이트 안내·되돌리기·오류 보고 (2026-10-30)
    '새 버전 있음': 'new version available',
    '%s 설치 중': 'Installing %s',
    "지금 쓰는 버전": "your current version",
    "바뀐 부분만 내려받아 확인하는 중입니다…": "Downloading and checking only the changed parts…",
    "확인 완료 — 앱을 닫고 업데이트합니다. 잠시 후 자동으로 다시 열립니다.":
        "Checked — closing the app to update. It will reopen automatically in a moment.",
    "위쪽 «오류 보고» 칸이 열려 있습니다.": "The report panel is already open at the top of this screen.",
    "메일 창이 보이지 않으면 쓰시는 메일에서 %s 앞으로 새 메일을 쓰고 위 zip 파일을 붙여 주세요.":
        "If no mail window appears, write a new email to %s in your usual mail service and attach the zip file above.",
    '오류가 기록되었습니다. 로그와 함께 개발자에게 알릴 수 있습니다.': 'An error was logged. You can report it to the developer together with the logs.',
    '오류 보고하기': 'Report error',
    '새 버전 %s 이(가) 나왔습니다': 'New version %s is available',
    '지금 쓰는 버전: %s · 업데이트는 원할 때만 설치됩니다.': 'Current version: %s · Updates are installed only when you choose.',
    '바뀐 내용': "What's new",
    '이 버전에는 변경 내용 설명이 없습니다.': 'This version has no release notes.',
    '업데이트하면 앱이 닫혔다가 자동으로 다시 열립니다. 문제가 생기면 아래 «이전 버전으로 되돌리기»로 돌아갈 수 있습니다.': 'Updating closes the app and reopens it automatically. If something goes wrong, use «Roll back to an earlier version» below.',
    '이전 버전으로 되돌리기': 'Roll back to an earlier version',
    '새 버전에서 문제가 생기면 예전 버전을 다시 설치합니다. 책·번역본·설정·API 키는 그대로 두고 프로그램만 바뀝니다.': 'If the new version causes problems, reinstall an earlier one. Your books, translations, settings and API keys stay as they are; only the program changes.',
    '이전 버전 목록 불러오기': 'Load earlier versions',
    '되돌릴 수 있는 이전 버전이 없습니다.': 'No earlier version is available to roll back to.',
    '되돌릴 버전': 'Version to roll back to',
    '%s 의 변경 내용': 'Release notes for %s',
    '이전 버전은 새 버전에서 추가된 기능·설정을 모를 수 있습니다. 문제가 고쳐진 새 버전이 나오면 «업데이트 확인»으로 다시 올릴 수 있습니다.': 'An earlier version may not know features or settings added later. When a fixed version is released, use «Check for updates» to upgrade again.',
    '%s 으(로) 되돌리는 것을 확인합니다': 'I confirm rolling back to %s',
    '%s 으(로) 되돌리기': 'Roll back to %s',
    '오류 보고': 'Error report',
    '개발자에게 오류 알리기 (로그 첨부)': 'Report an error to the developer (logs attached)',
    '최근 오류 기록': 'Recent errors',
    '최근 기록된 오류가 없습니다. 그래도 이상한 점이 있으면 알려 주세요.': 'No recent errors were logged. If something still seems wrong, please tell us.',
    '로그 묶음에는 앱 로그·업데이트 기록만 들어가고 책 본문은 들어가지 않습니다. 컴퓨터 사용자 이름·메일·전화번호는 가립니다. 받는 사람: %s': 'The log bundle contains only app and update logs, never book text. Computer user names, e-mail addresses and phone numbers are masked. Recipient: %s',
    '로그 묶음 만들고 메일 쓰기': 'Create log bundle and write e-mail',
    '로그 묶음을 만들지 못했습니다: %s': 'Could not create the log bundle: %s',
    '로그 묶음을 저장했습니다: %s': 'Log bundle saved: %s',
    '메일 창이 열렸습니다. 탐색기에서 골라 둔 zip 파일을 메일에 끌어다 붙인 뒤 [보내기]를 누르세요.': 'Your mail app has opened. Drag the zip file selected in the file browser into the e-mail, then press Send.',
    '메일 프로그램을 열지 못했습니다. %s 앞으로 직접 메일을 쓰고 위 zip 파일을 붙여 주세요.': 'Could not open your mail app. Please write to %s yourself and attach the zip file above.',
    '메일 다시 열기': 'Open e-mail again',
    # 문제 도우미 (2026-10-13)
    '답을 받지 못했습니다.': 'No answer received.',
    'AI 연결 문제 — 로그인·사용량·모델 설정 때문에 AI 가 답하지 못했습니다.': 'AI connection problem — the AI could not answer because of sign-in, usage limits or model settings.',
    '설정 탭에서 AI 연결과 모델을 확인한 뒤 다시 시도하세요. 단락 탓이 아닙니다.': 'Check the AI connection and model in Settings, then try again. The paragraphs are not the cause.',
    '도중에 멈춘 장입니다.': 'This chapter was stopped midway.',
    '다시 시작하면 번역한 단락은 그대로 쓰고 남은 곳부터 이어 합니다.': 'Starting again reuses the translated paragraphs and continues from where it stopped.',
    '짧은 줄 %d개(소제목·숫자·이름 등)가 번역 검사에 걸렸습니다. 다시 해도 같은 결과가 나오기 쉽습니다.': '%d short lines (headings, numbers, names…) failed the translation check. Retrying is likely to give the same result.',
    '이런 줄은 원문 그대로 두어도 읽는 데 지장이 없습니다. [짧은 줄 모두 원문 유지]를 누르면 나머지는 그대로 두고 장을 완성합니다.': 'Leaving such lines in the original does not hurt reading. Press [Keep all short lines as original] to finish the chapter with them unchanged.',
    '본문 단락 %d개가 번역되지 않았습니다.': '%d body paragraphs were not translated.',
    '한 번 더 시도해 보고, 같은 단락이 또 실패하면 AI 상담에 물어보거나 번역을 직접 넣으세요.': 'Try once more; if the same paragraphs fail again, ask the AI helper or enter the translation yourself.',
    '단락 %d에 이 번역 넣기': 'Use this translation for paragraph %d',
    '단락 %s 원문 유지': 'Keep paragraph %s as original',
    '%d단락에 적용했습니다 — 장을 다시 완성합니다': 'Applied to %d paragraphs — finishing the chapter again',
    '적용할 단락이 없습니다 — 이미 처리됐거나 목록이 바뀌었습니다.': 'Nothing to apply — already handled or the list has changed.',
    '문제 도우미 — 왜 실패했는지 보고 바로 풀기 (%d개)': 'Problem helper — see why it failed and fix it here (%d)',
    '살펴볼 장': 'Chapter to inspect',
    '##### 1. 원인': '##### 1. Cause',
    '##### 2. 실패한 단락 (%d개) — 하나씩 정하기': '##### 2. Failed paragraphs (%d) — decide one by one',
    '##### 3. AI 상담': '##### 3. Ask the AI',
    '##### 4. 개발자에게 알리기': '##### 4. Tell the developer',
    '설정한 AI 에게 이 장의 상태와 실패한 단락을 보여 주고 묻습니다. AI 는 설명과 제안만 하고, 적용은 [적용]을 눌러야 됩니다. 파일을 직접 고치지는 못합니다.': 'Shows your configured AI this chapter’s status and failed paragraphs. The AI only explains and suggests; nothing changes until you press [Apply]. It cannot edit files.',
    '물어볼 말': 'Your question',
    'AI 에게 묻기': 'Ask the AI',
    '무슨 일이 있었나요 (선택)': 'What happened? (optional)',
    '책 원문 조각 포함 (단락마다 80자까지)': 'Include source text snippets (up to 80 characters per paragraph)',
    '보내기 전에 아래 내용을 확인하세요. 컴퓨터 사용자 이름·메일·전화번호는 가렸습니다.': 'Check the content below before sending. Your computer user name, e-mail addresses and phone numbers are masked.',
    'GitHub 이슈로 보내기': 'Send as a GitHub issue',
    '보고서 파일로 저장': 'Save report as a file',
    '알려진 원인에 해당하지 않습니다. 아래 AI 상담에 물어보세요.': 'No known cause matched. Ask the AI below.',
    '예: 왜 이 단락들은 계속 실패하나요? 어떻게 하면 되나요?': 'e.g. Why do these paragraphs keep failing? What should I do?',
    'AI 판단: 프로그램 결함으로 보입니다. 보고해 주시면 다음 판에서 고칩니다.': 'The AI thinks this is a program defect. Please report it so it can be fixed in the next version.',
    '기본은 빼 둡니다 — 책 내용은 저작권이 있고, 보고서는 공개 게시판에 올라갑니다. 원인을 찾는 데 꼭 필요할 때만 켜세요.': 'Off by default — book text is copyrighted and the report goes to a public board. Turn on only when it is needed to find the cause.',
    '브라우저에서 GitHub 새 이슈 화면이 열립니다(GitHub 계정 필요). [Submit]을 눌러야 보내집니다.': 'Opens a new GitHub issue in your browser (GitHub account needed). Nothing is sent until you press [Submit].',
    '메일에 붙이거나 메신저로 보낼 보고서 파일입니다. 위 상자 오른쪽 위 복사 단추로 내용만 복사해도 됩니다.': 'A report file to attach to an e-mail or send by messenger. You can also copy the text with the copy button at the top right of the box above.',
    '메일로 보내기': 'Send by e-mail',
    '메일 프로그램에서 %s 앞으로 새 메일이 열립니다. [보내기]를 눌러야 보내집니다. 보고서가 길면 앞부분만 들어가니, 저장한 보고서 파일을 붙여 주세요.': 'Opens a new e-mail to %s in your mail app. Nothing is sent until you press [Send]. Long reports are shortened, so please attach the saved report file.',
    '짧은 줄 모두 원문 유지하고 완성': 'Keep all short lines as original and finish',
    'AI 가 살펴보는 중…': 'The AI is looking…',
    '단락 %d · %s · %d자': 'Paragraph %d · %s · %d chars',
    '번역 직접 넣기': 'Enter translation yourself',
    '넣기': 'Use',
    '원문 유지': 'Keep original',
    '적용: ': 'Apply: ',
    'AI 에게 묻지 못했습니다: %s': 'Could not ask the AI: %s',
    "위키": "Wiki",
    "%s 생성": "Create %s",
    "기본": "Default",
    "winget 명령이 없다고 나오면 — 아래 주소에서 LTS 설치 파일(.msi)을 받아 실행": "If winget is not found — download and run the LTS installer (.msi) from the address below",
    "시작 메뉴에서 PowerShell을 열고 아래 명령을 한 줄씩 붙여 넣으세요.": "Open PowerShell from the Start menu and paste the commands below one line at a time.",
    "터미널(응용 프로그램 › 유틸리티)을 열고 아래 명령을 한 줄씩 붙여 넣으세요.": "Open Terminal (Applications › Utilities) and paste the commands below one line at a time.",
    "설치와 로그인을 마치면 앱으로 돌아와 [다시 확인]을 누르거나 설정에서 켜세요.": "After installing and signing in, come back and press [Check again] or turn it on in Settings.",
    "%s 직접 설치 (명령 복사)": "Install %s yourself (copy commands)",
    "설치 방법 (명령 복사)": "How to install (copy commands)",
    "설치": "Install",
    "로그인": "Sign in",
    "Node.js 설치 (이미 있으면 건너뛰기)": "Install Node.js (skip if already installed)",
    "PowerShell 창을 닫고 새로 연 뒤 설치": "Close and reopen PowerShell, then install",
    "Node.js 설치 (이미 있으면 건너뛰기) — 아래 주소에서 LTS 설치 파일(.pkg)을 받아 실행": "Install Node.js (skip if already installed) — download and run the LTS installer (.pkg) from the address below",
    "번역·요약·목차 판독에는 AI가 필요합니다. 텍스트 변환은 AI 없이도 됩니다.": "Translation, summaries and table-of-contents reading need AI. Text conversion works without it.",
    "연결 방법": "How to connect",
    "구독 계정 (Claude·ChatGPT)": "Subscription (Claude·ChatGPT)",
    "AI 서비스": "AI service",
    "키 발급: %s": "Get a key: %s",
    "API는 쓴 만큼 요금이 나옵니다. 키는 이 컴퓨터에만 저장됩니다.": "API use is billed by usage. The key is stored only on this computer.",
    "Claude Pro·Max 또는 ChatGPT Plus·Pro 구독이 있으면 추가 요금 없이 씁니다. 설정 창에서 번호를 고르면 설치와 로그인이 이어서 진행됩니다.": "With a Claude Pro/Max or ChatGPT Plus/Pro subscription there is no extra charge. Pick a number in the setup window and installation and sign-in follow.",
    "설치된 %s 사용": "Use installed %s",
    "설정 창 열기": "Open setup window",
    "다시 확인": "Check again",
    "설정 창을 열지 못했습니다: %s": "Could not open the setup window: %s",
    "설정 스크립트를 찾지 못했습니다.": "The setup script was not found.",
    "설정 창에서 설치와 로그인을 마친 뒤 [다시 확인]을 누르세요.": "Finish installation and sign-in in the setup window, then press [Check again].",
    "삭제 확정": "Confirm delete",
    "선택한 %d개를 삭제할까요?": "Delete %d selected?",
    "취소": "Cancel",
    "저장된 AI «%s»는 지금 꺼져 있거나 쓸 수 없습니다. 아래에서 다시 고르면 바로 저장됩니다.": "Saved AI “%s” is turned off or unavailable. Choose again below and it is saved right away.",
    "다시 고르세요": "Choose again",
    "저장된 AI «%s»는 지금 꺼져 있거나 쓸 수 없어 «%s»로 실행합니다. 아래에서 다시 고르면 바로 저장됩니다.": "Saved AI “%s” is turned off or unavailable, so “%s” is used instead. Choose again below and it is saved right away.",
    "2순위 — 1순위를 쓸 수 없을 때 쓸 AI": "Second choice — used when the first is unavailable",
    "1순위·2순위 바꾸기": "Swap first and second",
    "Claude CLI와 Codex CLI를 둘 다 켰습니다. 어느 것을 먼저 쓸까요? 1순위를 쓸 수 없으면 다른 하나로 실행합니다.": "Both Claude CLI and Codex CLI are on. Which should be used first? If the first is unavailable, the other is used.",
    "Claude 먼저": "Claude first",
    "Codex 먼저": "Codex first",
    "저장된 모델 «%s»는 이 컴퓨터의 CLI가 지원하는 목록에 없어 «CLI 기본 설정 따르기»로 실행합니다. 목록에서 다시 고르세요.": "Saved model “%s” is not supported by this computer's CLI, so the CLI default will be used. Please choose again.",
    "이 컴퓨터의 Codex CLI가 지원하는 모델만 보입니다. 실제 사용 권한은 ‘연결·모델 확인’으로 확인하세요.": "Only models supported by this computer's Codex CLI are shown. Use ‘Check connection/model’ to confirm access.",
    "%d / %d개 선택": "%d / %d selected",
    "챕터 %d개": "%d chapters",
    "%s 폴더 열기": "Open %s folder",
    "Wiki 저장 폴더 열기": "Open wiki output folder",
    "편집 방식": "Editor layout",
    "한 장씩 편집": "One chapter at a time",
    "표로 편집": "Table editor",
    "편집할 장": "Chapter to edit",
    "순번": "Number",
    "분량": "Length",
    "시작 부분": "Opening text",
    "%s자": "%s characters",
    "장 제목": "Chapter title",
    "제목 (고칠 수 있음)": "Title (editable)",
    "앞 장에 합치기": "Merge into previous chapter",
    "이 장부터 시작하는 부의 이름. 같은 부가 이어지면 비워 두세요": "Name of the part starting with this chapter. Leave blank if the same part continues.",
    "이 장을 지우고 본문을 바로 앞 장 뒤에 붙입니다": "Delete this chapter file and append its text to the previous chapter.",
    "좁은 창에서는 한 장씩 편집하세요. 방식이나 장을 바꿔도 수정 내용은 저장 전까지 유지됩니다.": "Use one chapter at a time in narrow windows. Draft edits are kept when switching chapters or editor layouts until you save.",
    "합치기로 선택한 장은 저장 시 앞 장에 붙고 기존 장 파일은 삭제됩니다.": "On save, chapters marked for merging are appended to the preceding chapter and their original chapter files are deleted.",
    "위키(Vault)": "Wiki vault",
    "실패": "Failed",
    "로그": "Logs",
    "이미지 재판독": "Image rereading",
    "목차 판독": "Contents recognition",
    "자간정리": "Text cleanup",
    "글자 크기": "Text size",
    "앱을 다시 열어도 유지됩니다. 기본값은 100%입니다.": "Saved between launches. The default is 100%.",
    "창 크기는 앱을 정상 종료할 때 저장됩니다.": "Window size is saved when you close the app normally.",
    "화면과 저장 위치": "Display and storage",
    "문서출력": "Export",
    "작업 단계": "Workflow navigation",
    "설정된 AI (연결 상태 아님)": "Configured AI (not a connection check)",
    "선택한 AI 연결을 사용할 수 없습니다. 설정을 확인하세요.": "The selected AI connection is unavailable. Check Settings.",
    "AI 작업은 문서 내용을 외부 서비스로 전송합니다. 민감정보와 이용허락을 확인하세요.":
        "AI tasks send document content to external services. Check sensitive information and permissions.",
    "실패 항목 %d개": "Failed items: %d",
    "현재 문서 실패 문단 %d개": "Failed paragraphs in current document: %d",
    "완료하지 못한 항목 %d개 — 결과를 확인하고 다시 시도하세요.": "%d unfinished items — review the results and retry.",
    "미번역 문단 %d개가 남았습니다. 완료본으로 확정하지 않았습니다.": "%d untranslated paragraphs remain. The result was not marked complete.",
    "실패 항목 다시 시도": "Retry failed items",
    "생성된 Wiki 없음": "No wiki notes yet",
    "0_업로드대기": "Upload queue",
    "1_원본PDF": "Source documents",
    "2_변환TXT": "Extracted text",
    "3_챕터": "Chapters",
    "구버전보관": "Legacy archive",
    "기본 AI 설정 사용": "Use default AI settings",
    "작업별 AI 설정": "AI settings by task",
    "AI 연결": "AI connection",
    "모델": "Model",
    "모델 ID": "Model ID",
    "모델 ID 직접 입력": "Enter a model ID",
    "모델 적용": "Apply model",
    "적용 AI": "Selected AI",
    "CLI 기본 설정 따르기": "Follow CLI defaults",
    "CLI 설정값": "CLI configuration",
    "Codex가 저장한 모델 목록입니다. 실제 사용 권한은 ‘연결·모델 확인’으로 확인하세요.":
        "Models cached by Codex. Use ‘Test connection and model’ to check account access.",
    "실행 시 결정": "Resolved at runtime",
    "연결·모델 확인": "Test connection and model",
    "연결과 모델을 함께 고릅니다. 고르면 바로 적용됩니다.": "Pick the connection and model together. It applies right away.",
    "사용량 한도에 걸리면 다른 구독 AI로 이어받기": "When one subscription AI hits its usage limit, continue with the other",
    "Claude CLI와 Codex CLI 사이에서만 넘겨받습니다. API 키(쓴 만큼 요금)로는 넘기지 않습니다.": "Only between Claude CLI and Codex CLI. It never switches to a pay-per-use API key.",
    "Claude CLI와 Codex CLI를 둘 다 켜야 쓸 수 있습니다.": "Turn on both Claude CLI and Codex CLI to use this.",
    "1순위가 API 키 연결이면 이어받기가 쓰이지 않습니다. 1순위를 구독 CLI로 고르세요.": "Takeover is not used when the first choice is an API key. Pick a subscription CLI as the first choice.",
    "2순위 — 이어받을 AI": "Second choice — AI that takes over",
    "이어받는 동안 앞 번역을 견본으로 넘겨 문체와 용어를 맞추고, 이어받은 구간은 번역 결과와 기록에 남깁니다. 한도에 걸린 AI는 1시간 동안 쉬게 합니다.": "While taking over, earlier translation is passed as a style sample to keep wording and terms consistent, and the taken-over range is noted in the result and log. An AI that hit its limit rests for an hour.",
    "한도": "limit",
    "우선순위": "Priority",
    "짧은 요청 1회로 사용 가능 여부를 확인합니다. 사용량이 소모됩니다.":
        "Sends one short test request. Uses your quota or API credits.",
    "선택한 설정으로 응답을 받았습니다.": "Received a response using the selected settings.",
    "모델 또는 로그인 설정을 확인하세요.": "Check the model and login settings.",
    "모델이 빈 응답을 반환했습니다.": "The model returned an empty response.",
    "현재 항목 후 중단": "Stop after current item",
    "중단 요청됨 — 현재 항목을 저장한 뒤 멈춥니다.": "Stop requested — the current item will be saved first.",
    "부분완료·실패 항목 재시도 (%d개)": "Retry partial or failed items (%d)",
    "성공한 문단은 재사용하고 실패한 문단부터 다시 번역합니다.":
        "Successful paragraphs are reused; failed paragraphs are retried.",
    "AI 모델 또는 로그인 문제로 멈췄습니다. 설정을 확인한 뒤 재시도하세요.":
        "Stopped due to a model or login problem. Check Settings and retry.",
    "이미지 재판독은 CLI 모델을 선택해 주세요.": "Select a CLI model for image rereading.",
    # ── 헤더 / 상태 배너 ──────────────────────────────────
    "PDF → TXT변환 → 장별 분할 → 번역 → 요약생성 → Obsidian Wiki":
        "PDF → Text → Chapter split → Translation → Summaries → Obsidian Wiki",
    "API 키": "API keys",
    "CLI 구독": "CLI tools",
    "위키 생성기": "Wiki builder",
    "Wiki 완성": "Wiki notes",
    "%d개": "%d",
    "❌ 없음": "❌ none",
    "없음": "none",
    "🔄 생성 중": "🔄 running",
    "대기": "idle",
    "⚠️ 사용 가능한 AI가 없습니다 — ⚙️ 설정 탭에서 API 키를 입력하거나 CLI 구독 도구를 활성화하세요.":
        "⚠️ No AI available — enter an API key or enable a CLI tool in ⚙️ Settings.",

    # ── 메뉴 ─────────────────────────────────────────────
    "#### 작업 메뉴": "#### Apps",
    "처음 사용 전 확인: 이 앱은 사용자가 제공한 PDF/TXT를 정리, 번역, 요약, 위키 노트로 재구성하는 개인 작업 도구입니다. "
    "원문 저작권과 이용허락은 사용자 책임으로 확인해야 하며, 외부 AI/CLI로 전송되는 텍스트에는 민감정보나 배포 권한이 불분명한 내용을 넣지 마세요.":
        "Before first use: this is a personal tool that organizes, translates, summarizes and turns your PDF/TXT into wiki notes. "
        "You are responsible for copyright and usage rights of the source material; do not submit sensitive or restricted content, as text is sent to external AI/CLI services.",
    "📄 TXT변환 앱": "📄 Text Converter",
    "PDF/TXT를 텍스트로 변환 · 업로드 대기 → 1_txt (원본은 pdf/ 보관)":
        "Convert PDF/TXT to text · upload queue → 1_txt (original kept in pdf/)",
    "📂 장분할 앱": "📂 Chapter Splitter",
    "책 TXT를 챕터 단위로 분리 · 1_txt → chapters":
        "Split book text into chapters · 1_txt → chapters",
    "🌐 번역 앱": "🌐 Translator",
    "챕터를 한국어로 번역 · chapters → 번역본(_ko.txt)":
        "Translate chapters into Korean · chapters → _ko.txt",
    "📝 문서요약 앱": "📝 Summarizer",
    "챕터별 요약 노트 생성 · chapters → 요약(_wiki.md)":
        "Generate per-chapter summaries · chapters → _wiki.md",
    "📖 위키반영 앱": "📖 Wiki Publisher",
    "요약을 Obsidian 노트로 저장 · 요약(_wiki.md) → 보관함(Vault)":
        "Publish summaries as Obsidian notes · _wiki.md → Vault",
    "⚙️ 설정": "⚙️ Settings",
    "API 키와 위키 생성 모델 설정": "API keys, wiki model and language",
    "🚀 전체 실행": "🚀 Run All",
    "TXT변환 → 장분할 → 번역 → 요약 → Wiki를 한 번에 실행":
        "Run convert → split → translate → summarize → wiki in one go",
    "🧭 메뉴": "🧭 Menu",
    "📄 TXT변환": "📄 Convert",
    "📂 장분할": "📂 Split",
    "🌐 번역": "🌐 Translate",
    "📝 문서요약": "📝 Summarize",
    "📖 위키반영": "📖 Publish",

    # ── 저장 위치 / 공용 ─────────────────────────────────
    "📁 저장 위치": "📁 Storage locations",
    "열기": "Open",
    "보기": "View",
    "✅ 전체 선택": "✅ Select all",
    "⬜ 해제": "⬜ Clear",
    "총 %d개": "Total %d",
    "다음 단계": "Next step",
    "결과 폴더 열기": "Open result folder",
    "DOCX 파일 열기": "Open DOCX file",
    "Obsidian에서 열기": "Open in Obsidian",
    "닫기": "Close",
    "완료": "Done",
    "📂 폴더 열기": "📂 Open folder",
    "번역 엔진": "Translation engine",
    "🤖 AI 모델": "🤖 AI model",
    "사용 가능한 AI 없음 — ⚙️ 설정 탭에서 API 키를 입력하세요.":
        "No AI available — enter an API key in ⚙️ Settings.",
    "정렬": "Sort",
    "최근 추가순": "Newest first",
    "이름순": "By name",
    "검색어 입력…": "Search…",
    "🗑 큐 비우기": "🗑 Clear queue",

    # ── 흐름 패널 ─────────────────────────────────────────
    "📄 TXT변환 앱 (Text Converter)": "📄 Text Converter",
    "PDF의 텍스트 레이어를 추출해 TXT로 저장합니다 (OCR 변환된 문서만 가능). 원본 PDF는 pdf/ 폴더에 보관됩니다.":
        "Extracts the text layer of a PDF and saves it as TXT (text-based PDFs only). The original PDF is kept in the pdf/ folder.",
    "① 처리전 · 업로드 대기": "① Input · Upload queue",
    "② 처리후 · 변환 TXT": "② Output · Converted TXT",
    "📄 원본 PDF 보관": "📄 Original PDFs",
    "%d개 대기": "%d waiting",
    "%d권 변환됨": "%d converted",
    "%d개 보관": "%d archived",
    "📂 장분할 앱 (Chapter Splitter)": "📂 Chapter Splitter",
    "책 TXT를 장(Chapter) 단위 파일로 분리해 책별 폴더에 저장합니다.":
        "Splits book text into one file per chapter, stored in a folder per book.",
    "① 처리전 · 변환 TXT": "① Input · Converted TXT",
    "② 처리후 · 챕터 폴더": "② Output · Chapter folders",
    "%d권": "%d books",
    "%d권 분할됨": "%d split",
    "🌐 번역 앱 (Translator)": "🌐 Translator",
    "챕터 TXT를 %s로 번역해 같은 폴더에 `_ko.txt`로 저장합니다. "
    "원문 언어(영어·독일어·네덜란드어·프랑스어·라틴어·일본어·중국어 등)는 자동으로 감지하며, "
    "도착언어는 설정에서 바꿉니다.":
        "Translates chapter text into %s, saved as `_ko.txt` in the same folder. "
        "The source language (English, German, Dutch, French, Latin, Japanese, Chinese and more) "
        "is detected automatically; change the target language in Settings.",

    # ── 도착언어 설정 (2026-08-15) ────────────────────────
    "화면에 쓰는 언어입니다 — 번역 결과물의 언어는 바로 아래에서 따로 고릅니다.":
        "This is the interface language — pick the language of the translated output just below.",
    "🎯 번역 도착언어": "🎯 Target language",
    "번역본(_ko.txt)·챕터 요약·위키 노트가 모두 이 언어로 만들어집니다. "
    "원문 언어는 자동으로 감지하므로 따로 고르지 않아도 됩니다.":
        "Translations (_ko.txt), chapter summaries and wiki notes are all produced in this "
        "language. The source language is detected automatically, so you never pick it.",
    "⚠️ 이미 만들어 둔 번역본·요약은 예전 도착언어 그대로 남아 있습니다 — "
    "새 언어로 바꾸려면 해당 파일을 지우고 다시 처리하세요.":
        "⚠️ Translations and summaries you already produced stay in the previous target "
        "language — delete those files and re-run to switch them over.",
    "① 처리전 · 원문 챕터": "① Input · Source chapters",
    "② 처리후 · 번역본 (_ko.txt)": "② Output · Translations (_ko.txt)",
    "%d개 번역됨": "%d translated",
    "📝 문서요약 앱 (Summarizer)": "📝 Summarizer",
    "챕터 TXT(번역본 우선)로 요약을 생성해 같은 폴더에 `_wiki.md`로 저장합니다. 위키반영 전에 열어서 손으로 고칠 수 있습니다.":
        "Generates a summary per chapter (translation preferred), saved as `_wiki.md`. You can open and edit it before publishing.",
    "① 처리전 · 챕터 (번역본 우선)": "① Input · Chapters (translation preferred)",
    "② 처리후 · 요약 (_wiki.md)": "② Output · Summaries (_wiki.md)",
    "원문 %d · 번역 %d": "source %d · translated %d",
    "%d개 요약됨": "%d summarized",
    "📖 위키반영 앱 (Wiki Publisher)": "📖 Wiki Publisher",
    "챕터 요약(_wiki.md)들을 합쳐 Obsidian 보관함(Vault)에 위키 노트로 저장합니다.":
        "Combines chapter summaries (_wiki.md) into wiki notes in your Obsidian vault.",
    "① 처리전 · 요약 (_wiki.md)": "① Input · Summaries (_wiki.md)",
    "② 처리후 · Obsidian 보관함": "② Output · Obsidian vault",
    "%d노트": "%d notes",

    # ── 1: TXT변환 ───────────────────────────────────────
    "처리 모드": "Mode",
    "📄 TXT저장만": "📄 Convert to TXT only",
    "🚀 전체 실행 (TXT변환→장별분할→번역(한국어가 아닌 경우)→Wiki)":
        "🚀 Run all (convert → split → translate if not Korean → wiki)",
    "번역 엔진 없음 — ⚙️ 설정 탭에서 API 키를 입력하세요.":
        "No translation engine — enter an API key in ⚙️ Settings.",
    "PDF 또는 TXT 업로드 (여러 파일 가능)": "Upload PDF or TXT (multiple files allowed)",
    "📥 처리 대기 목록에 추가됨: %s": "📥 Added to queue: %s",
    "🔎 논문 출처로 가져오기": "🔎 Fetch from paper source",
    "논문 출처": "Paper source",
    "URL, DOI(10.xxxx/...), doi:..., arXiv 번호 또는 arxiv.org 링크":
        "URL, DOI (10.xxxx/...), doi:..., arXiv id or arxiv.org link",
    "다운로드 확인 후 TXT 저장": "Verify download and save as TXT",
    "논문 출처 확인 중…": "Checking paper source…",
    "(%s) 때문에 가져올 수 없습니다.": "Could not fetch: %s",
    "✅ 다운로드 가능: `%s`": "✅ Downloadable: `%s`",
    "✅ TXT 저장 완료: %s": "✅ Saved as TXT: %s",
    "📄 원본 PDF 보관: `%s`": "📄 Original PDF stored: `%s`",
    "(%s) 때문에 TXT로 저장할 수 없습니다.": "Could not save as TXT: %s",
    "**🔎 최근 가져온 논문:** %s": "**🔎 Recently fetched paper:** %s",
    "✕ 닫기": "✕ Close",
    "📂 위치 열기": "📂 Reveal",
    "📝 변환 TXT: %s": "📝 Converted TXT: %s",
    "📄 원본 PDF: %s": "📄 Original PDF: %s",
    "— (TXT 출처라 PDF 없음)": "— (source was TXT, no PDF)",
    "#### 처리 대기 (%d개)": "#### Queue (%d)",
    "▶ 선택 처리 (%d개)": "▶ Process selected (%d)",
    "▶ 전체 처리 (%d개)": "▶ Process all (%d)",
    "대기 중인 파일 없음 — 위에서 PDF를 업로드하세요.": "Queue is empty — upload a PDF above.",
    "#### 완료 기록 (%d권)": "#### Completed (%d)",
    "해당 폴더에 완료된 TXT 없음": "No completed TXT in this folder",
    "⚠️ 실패 %d건": "⚠️ Failed: %d",
    "1-TXT변환 완료": "Text conversion finished",
    "%d개 파일 처리를 마쳤습니다. 다음 단계에서 장별 분할을 진행하세요.":
        "Processed %d file(s). Continue with chapter splitting in the next step.",
    "⚠️ 일부 문서는 처리 중 특이사항이 있었습니다 (자동 보정됨):":
        "⚠️ Some documents had issues during processing (auto-corrected):",
    "업데이트": "Updates",
    "현재 버전: %s": "Current version: %s",
    "업데이트 확인": "Check for updates",
    "최신 버전을 사용 중입니다.": "You are on the latest version.",
    "앱 내 업데이트는 Windows에서만 지원됩니다.": "In-app updates are supported on Windows only.",
    "앱 내 업데이트는 Windows·macOS에서만 지원됩니다.": "In-app updates are supported on Windows and macOS only.",
    "짧은 문서는 챕터로 나누기 애매합니다. 각 문서를 '보기'로 확인한 뒤, 아래에서 분할 처리·다음 단계 이동·삭제를 선택하세요.":
        "Short documents are hard to split into chapters. Preview each with 'View', then choose Split / Move to next / Delete below.",
    "삭제 (%d권)": "Delete (%d)",
    "%d권을 챕터로 분할했습니다.": "Split %d document(s) into chapters.",
    "%d건을 단일장으로 저장해 다음 단계로 보냈습니다.": "Saved %d document(s) as a single chapter and sent to the next step.",
    "%d개 문서를 삭제했습니다.": "Deleted %d document(s).",
    "업데이트 사용 가능": "Update available",
    "새 버전 **%s** 이(가) 나왔습니다. (현재 %s)": "A new version **%s** is available. (current %s)",
    "변경 내용 보기": "View changes",
    "업데이트하면 앱이 닫혔다가 자동으로 다시 열립니다.":
        "The app will close and reopen automatically after updating.",
    "지금 업데이트": "Update now",
    "브라우저로 받기": "Download in browser",
    "나중에": "Later",
    "업데이트 설치 중": "Installing update",
    "설치 파일을 내려받는 중입니다…": "Downloading the installer…",
    "자동 업데이트 실패": "Automatic update failed",
    "아래 '브라우저로 받기'로 직접 내려받아 설치해 주세요.":
        "Please download and install manually via 'Download in browser' below.",
    "다운로드 완료 — 앱을 닫고 업데이트를 설치합니다. 잠시 후 자동으로 다시 열립니다.":
        "Download complete — closing the app to install. It will reopen automatically shortly.",
    "업데이트 실행에 실패했습니다.": "Failed to start the update.",
    "OCR 필요": "OCR required",
    "PDF·DOCX·HWP·HWPX에서 텍스트를 추출해 TXT로 저장합니다 (스캔본은 «🔬 본문 품질 검사»로 AI에 다시 읽힐 수 있습니다).":
        "Extracts text from PDF/DOCX/HWP/HWPX and saves it as TXT "
        "(for scans, use «🔬 Text quality check» to re-read them with AI).",
    "분할 대기 없음 — 📄 텍스트 변환에서 TXT를 먼저 만들거나, 위에 TXT를 바로 올리세요":
        "Nothing queued - create a TXT in Text conversion first, or drop a TXT above.",
    "쓸 수 있는 AI가 없어 다시 읽을 수 없습니다 — :material/settings: 설정 탭에서 API 키를 넣거나 CLI 구독을 켜 주세요.":
        "No AI is available, so pages cannot be re-read - add an API key or turn on a "
        "CLI subscription in the :material/settings: Settings tab.",
    "판독에 쓸 AI: **%s** — 바꾸시려면 :material/settings: 설정 탭에서.":
        "Reading with: **%s** - change it in the :material/settings: Settings tab.",
    "OCR 사전 처리가 필요합니다": "OCR preprocessing required",
    "다음 문서는 이미지로만 되어 있어, TXT 분리를 위해서는 OCR 사전 처리 작업이 필요합니다:":
        "These documents are image-only. OCR preprocessing is required before text extraction:",
    "⚠️ 다음 %d개 문서는 이미지로만 되어 있어 OCR 사전 처리가 필요합니다: %s":
        "⚠️ %d document(s) are image-only and need OCR preprocessing first: %s",
    "💡 다음 단계: **📂 장분할 앱**으로 이동하세요": "💡 Next: go to **📂 Chapter Splitter**",

    # ── 2: 장분할 ────────────────────────────────────────
    "TXT 직접 업로드 (done/ 폴더로 저장)": "Upload TXT directly (saved into done/)",
    "%d개 TXT 저장 완료": "Saved %d TXT file(s)",
    "#### 분할 대기 (%d권)": "#### Split queue (%d)",
    "🤖 장 구조 감지에 설정된 AI 모델이 사용될 수 있습니다 (PDF 시각 판독·비정형 헤딩) — 현재: %s":
        "🤖 The configured AI model may be used to detect chapter structure (PDF visual reading, irregular headings) — current: %s",
    "개 챕터": " chapters",
    "🤖 AI 모델 사용됨: %s": "🤖 AI model used: %s",
    "📑 PDF 북마크": "📑 PDF bookmarks",
    "🤖 AI 시각판독": "🤖 AI visual reading",
    "패턴(MD 헤딩)": "pattern (MD headings)",
    "패턴(목차 복원)": "pattern (TOC reconstruction)",
    "패턴(번호 헤딩)": "pattern (numbered headings)",
    "🤖 AI 텍스트판정": "🤖 AI text analysis",
    "단일 본문": "single body",
    "(한국어 책 — 번역 생략, 문서요약으로 이동)":
        "(Korean book — translation skipped, continue to Summarizer)",
    "▶ 선택 분할 (%d권)": "▶ Split selected (%d)",
    "▶ 전체 분할 (%d권)": "▶ Split all (%d)",
    "짧은 문서가 감지되었습니다. 아래 '짧은 문서 확인'에서 분리 또는 단일장 유지를 선택하세요.":
        "Short documents detected. Choose split or keep-as-one under 'Short documents' below.",
    "분할 대기 없음 — 📄 TXT변환 앱에서 TXT를 먼저 생성하거나 아래에서 수동 추가하세요":
        "Nothing to split — create TXT in 📄 Text Converter first, or add manually below",
    "#### 짧은 문서 확인 (%d권)": "#### Short documents (%d)",
    "짧은 문서는 먼저 확인한 뒤, 실제 분리하거나 단일장으로 유지할 수 있습니다.":
        "Review short documents, then either split them or keep each as a single chapter.",
    "분리하기": "Split",
    "단일장 유지": "Keep as one",
    "#### 장 구조 미감지 (%d권)": "#### No chapter structure (%d)",
    "장 헤딩을 찾지 못한 문서입니다. 통째로 번역·요약하려면 단일장으로 저장하세요.":
        "No chapter headings were found. Save as a single chapter to translate/summarize whole.",
    "📄 단일장으로 저장": "📄 Save as single chapter",
    "➕ 수동으로 추가 (기존 책에서 선택)": "➕ Add manually (from existing books)",
    "책 이름 검색": "Search book title",
    "➕ 선택 항목 큐에 추가 (%d권)": "➕ Add selected to queue (%d)",
    "#### 분할 완료 (%d권)": "#### Split done (%d)",
    "📂 열기": "📂 Open",
    "🌐 합친 번역본": "🌐 Merged translation",
    "완료된 분할 없음": "No completed splits",
    "2-장별분할 완료": "Chapter split finished",
    "%d권 분할을 마쳤습니다. 다음 단계로 이동하세요.":
        "Split %d book(s). Continue to the next step.",
    "💡 다음 단계: **🌐 번역 앱**으로 이동하세요": "💡 Next: go to **🌐 Translator**",

    # ── 3: 번역 ─────────────────────────────────────────
    "번역 (_ko.txt)": "Translation (_ko.txt)",
    "원문 없이 한국어 번역문만 저장합니다.": "Saves only the Korean translation, without the source text.",
    "영한대역 (_bilingual.txt)": "Bilingual EN-KO (_bilingual.txt)",
    # ── 도착언어 중립 이름 (2026-08-26) ────────────────────
    # '영한대역'은 도착언어가 스페인어일 때 틀린 이름이다.
    # ── 간단해진 버튼들 (2026-08-26) ──────────────────────
    "이미 도착언어인 책은 **📝 문서요약**으로 이동하세요":
        "💡 Next: books not already in your target language (%s) go to "
        "**:material/translate: Translation**; the rest go to **📝 Summaries**",
    # ── 장 구분 확인 버튼 (2026-08-26) ────────────────────
    "확정하고 %s(으)로": "Confirm and go to %s",
    "저장만": "Save only",
    "표에서 고친 것을 저장하고 장 구분을 확정한 뒤 다음 단계로 넘어갑니다.":
        "Saves your table edits, marks the chapter split as confirmed, and moves on.",
    "고친 것만 저장하고 이 화면에 남습니다 — 계속 다듬을 때.":
        "Saves your edits and stays here - for when you want to keep adjusting.",
    "확정했습니다. 위 안내를 확인하고 한 번 더 누르면 다음 단계로 넘어갑니다.":
        "Confirmed. Read the note above, then press again to move on.",
    # ── 장 나누기 (2026-08-26, 채팅 대체) ──────────────────
    "장 나누기 — 한 장이 둘 이상 붙어 있을 때":
        "Split a chapter - when two or more chapters ended up as one",
    "나눌 장": "Chapter to split",
    "찾는 문구 (선택 — 후보가 많을 때 좁히기)":
        "Text to look for (optional - narrows a long candidate list)",
    "예: 정든 인공지능과": "e.g. the first words of the new chapter",
    "여기서부터 새 장이 시작됩니다": "The new chapter starts here",
    "새 장 제목 (비우면 그 줄을 제목으로)":
        "Title for the new chapter (leave empty to use that line)",
    "여기서 나누기": "Split here",
    "장을 나눴습니다.": "Chapter split.",
    "나누지 못했습니다 — 다른 자리를 골라 보세요.":
        "Could not split there - try another line.",
    "이 장에서는 새 장이 시작될 만한 줄을 찾지 못했습니다.":
        "No line in this chapter looks like the start of a new one.",
    "나눌 만한 자리를 찾지 못했습니다 — 검색어를 바꿔 보세요.":
        "Nothing matched - try different text.",
    "후보 %d개 중 %d개를 고르게 뽑아 보여 줍니다 — 찾는 줄이 없으면 "
    "위에 그 문구를 넣어 좁히세요.":
        "Showing %d of %d candidates, spread evenly - if the line you want is missing, "
        "type some of its text above to narrow the list.",
    "전자책 폴더 열어보기": "Open the e-book folder",
    "요약 문서 포맷": "Summary document formats",
    "본문 품질 검사": "Text quality check",
    "대상": "Targets",
    "자간정리 (%d권)": "Fix line breaks (%d books)",
    "변환된 본문이 쓸 만한지 봅니다. 두 가지를 따로 재요 — "
    "낱말 유실(수·것·될 같은 한 글자 낱말이 통째로 빠짐, 정상 7~25%)과 "
    "문자 깨짐(기合·디지!i처럼 글자가 뭉개짐). 실측상 둘은 서로 무관해서 "
    "각자 기준으로 재고 나쁜 쪽을 따릅니다. 불량으로 나온 책은 여기서 "
    "AI로 다시 읽을 수 있습니다.":
        "Checks whether the converted text is usable. Two things are measured "
        "separately - dropped words (single-syllable Korean words vanishing; 7-25% is "
        "normal) and garbled characters. In practice the two are unrelated, so each is "
        "judged on its own and the worse one wins. Books judged bad can be re-read here "
        "with AI.",
    "스캔 PDF에서 뽑은 한글 원문은 인쇄된 줄마다 어절이 쪼개져 있습니다. "
    "AI에 줄바꿈마다 '붙임/공백'만 물어 이어 붙입니다. 한 번 해두면 결과가 "
    "남아 다시 걸리지 않습니다. 선택 사항입니다 — 하지 않아도 EPUB은 "
    "만들어지며, 원문이 쪼개진 그대로 담깁니다.":
        "Korean text pulled from scanned PDFs is broken at every printed line. The AI "
        "is asked only join-or-space for each line break. Done once, the result is kept "
        "and will not be asked again. Optional - without it the EPUB is still produced, "
        "with the text left as extracted.",
    "번역문만": "Translation only",
    "원문·번역 나란히": "Source and translation side by side",
    "원문 없이 번역문만 저장합니다.": "Save only the translated text, without the source.",
    "번역문만 · 원문·번역 나란히 중 하나 이상 선택하세요.":
        "Select at least one: Translation only, or Source and translation side by side.",
    "출력 방식을 하나 이상 선택하세요": "Select at least one output format",
    "스캔 PDF에서 뽑은 한글 원문은 인쇄된 줄마다 어절이 쪼개져 있습니다. "
    "AI에 줄바꿈마다 '붙임/공백'만 물어 이어 붙입니다. 결과는 _clean.txt로 "
    "남아 다시 걸리지 않습니다. 선택 사항입니다 — 하지 않아도 EPUB은 "
    "만들어지며, 원문이 쪼개진 그대로 담깁니다.":
        "Korean text pulled from scanned PDFs is broken at every printed line. "
        "The AI is asked only join-or-space for each line break. The result is kept "
        "as _clean.txt and will not be asked again. Optional — without it the EPUB is "
        "still produced, with the text left as extracted.",
    "장별 요약 본문을 원문 글자수 대비 몇 %로 만들지 정합니다 (권장 15%). "
    "짧은 장은 최소 분량을 보장합니다. 다음 요약부터 적용됩니다. "
    "분량이 커질수록 요약이 길어져 출력 토큰 소비·API 비용이 늘어납니다 "
    "(원문을 보내는 입력 토큰은 분량과 무관하게 동일합니다). "
    "설정 탭과 문서요약 탭이 같은 값을 공유합니다.":
        "How long each chapter summary should be, as a % of the source length "
        "(15% recommended). Short chapters get a guaranteed minimum. Applies from the "
        "next summary on. A larger share makes summaries longer, raising output-token "
        "use and API cost (the input tokens for the source stay the same). "
        "The Settings tab and the Summary tab share this value.",
    "원문과 번역을 문단별로 나란히 저장합니다.": "Saves the source and translation side by side, paragraph by paragraph.",
    "번역 · 영한대역 중 하나 이상 선택하세요.": "Select at least one of Translation or Bilingual EN-KO.",
    "출력 방식(번역/영한대역)을 하나 이상 선택하세요": "Select at least one output (Translation/Bilingual EN-KO)",
    "TXT 직접 업로드 (즉시 번역)": "Upload TXT directly (translate now)",
    "⏸️ 번역 중 다른 버튼을 누르거나 화면을 이동하면 중단됩니다 — 진행분은 `_ko.partial.md`로 저장되고, 같은 챕터를 다시 실행하면 이어서 번역합니다.":
        "⏸️ Clicking anything or navigating during translation interrupts it — progress is kept in `_ko.partial.md`, and re-running the chapter resumes where it stopped.",
    "#### 번역 대기 (%d개) / 완료 %d개": "#### Translation queue (%d) / done %d",
    " · ♻️ 중단됨 — 이어하기 가능": " · ♻️ interrupted — resumable",
    "▶ 선택 번역 (%d개)": "▶ Translate selected (%d)",
    "▶ 전체 번역 (%d개)": "▶ Translate all (%d)",
    "번역 대기 없음 — 📂 장분할 앱에서 챕터를 먼저 분리하세요":
        "Nothing to translate — split chapters in 📂 Chapter Splitter first",
    "➕ 수동으로 추가 (기존 챕터에서 선택)": "➕ Add manually (from existing chapters)",
    "책/챕터 이름 검색": "Search book/chapter",
    "➕ 선택 항목 큐에 추가 (%d개)": "➕ Add selected to queue (%d)",
    "단락 %d/%d · 재사용 %d · API 호출 %d · 번역 %d · 보존 %d · 제외 %d · 실패 %d":
        "Paragraph %d/%d · reused %d · API calls %d · translated %d · preserved %d · dropped %d · failed %d",
    "3-번역 완료": "Translation finished",
    "%d개 챕터 번역을 마쳤습니다. 다음 단계에서 요약 MD를 생성하세요.":
        "Translated %d chapter(s). Generate summaries in the next step.",
    "💡 다음 단계: **📝 문서요약 앱**으로 이동하세요": "💡 Next: go to **📝 Summarizer**",

    # ── 4: 요약 ─────────────────────────────────────────
    "요약 API 없음 — ⚙️ 설정 탭에서 키를 입력하세요.":
        "No summarization API — enter a key in ⚙️ Settings.",
    "TXT 직접 업로드 (즉시 요약)": "Upload TXT directly (summarize now)",
    "#### 요약 대기 (%d개) / 완료 %d개": "#### Summary queue (%d) / done %d",
    "▶ 선택 요약 (%d개)": "▶ Summarize selected (%d)",
    "▶ 전체 요약 (%d개)": "▶ Summarize all (%d)",
    "요약 대기 없음 — 🌐 번역 앱 처리 후 자동 등록되거나 아래에서 수동 추가하세요":
        "Nothing to summarize — chapters register automatically after 🌐 Translator, or add manually below",
    "#### 요약 실패 (%d개)": "#### Failed summaries (%d)",
    "📚 책 전체요약 생성: %s": "📚 Generating book overview: %s",
    "전체요약 %s: %s": "Overview %s: %s",
    "📚 책 전체요약 (<책제목>_전체요약.md) — %d권": "📚 Book overviews (<title>_전체요약.md) — %d",
    "장별 요약을 합쳐 만든 책 전체 요약입니다. 위키반영 전에 열어서 고칠 수 있고, 수정본이 허브 노트에 그대로 반영됩니다.":
        "A whole-book overview built from the chapter summaries. You can edit it before publishing; your edits go into the hub note as-is.",
    "✅ 있음": "✅ exists",
    "— 없음": "— none",
    "↻ 재생성": "↻ Regenerate",
    "▶ 생성": "▶ Generate",
    "📦 분할이 끝난 원본 TXT는 완료 보관 폴더(%s)로 이동합니다 — 보관·열람용이며, 더 이상 필요 없으면 직접 삭제해도 됩니다.":
        "📦 After splitting, the source TXT moves to the archive folder (%s) — kept for reference; you may delete it manually when no longer needed.",
    "✅ 완료 보관 (원본 TXT)": "✅ Archive (source TXT)",
    "%d권 보관": "%d archived",
    "📦 원본 TXT → 완료 보관 폴더로 이동 (보관용)": "📦 Source TXT moved to the archive folder",
    "요약 준비 중…": "Preparing summaries…",
    "요약 %d/%d — %s": "Summarizing %d/%d — %s",
    "전체요약 ✓": "overview ✓",
    "전체요약 — (반영 시 자동 생성)": "overview — (auto-generated on publish)",
    "📚 허브 노트 생성 — 책 전체요약 + 챕터 링크·요약 포함":
        "📚 Building hub note — includes book overview + chapter links/summaries",
    "↻ 선택 재시도 대기 (%d개)": "↻ Retry selected (%d)",
    "🗑 실패 목록 비우기": "🗑 Clear failed list",
    "4-문서요약 완료": "Summaries finished",
    "%d개 챕터 요약을 마쳤습니다. 다음 단계에서 Wiki 반영을 진행하세요.":
        "Summarized %d chapter(s). Publish to the wiki in the next step.",
    "💡 다음 단계: **📖 위키반영 앱**으로 이동하세요": "💡 Next: go to **📖 Wiki Publisher**",

    # ── 5: 위키반영 ──────────────────────────────────────
    "📁 위키 저장 보관함(Vault): `%s`  (`%s`)": "📁 Wiki vault: `%s`  (`%s`)",
    "Obsidian 보관함(Vault) 선택": "Choose Obsidian vault",
    "✅ 이 보관함(Vault)로 변경 (즉시 적용)": "✅ Use this vault (applies now)",
    "또는 직접 경로 입력": "Or enter a path directly",
    "✅ 직접 입력 경로로 변경 (즉시 적용)": "✅ Use entered path (applies now)",
    "Obsidian 보관함(Vault) 목록을 가져올 수 없습니다. Obsidian이 설치·실행됐는지 확인하세요.":
        "Could not read the Obsidian vault list. Check that Obsidian is installed and has been run.",
    "Wiki 생성 API 없음 — ⚙️ 설정 탭에서 키를 입력하세요.":
        "No wiki-generation API — enter a key in ⚙️ Settings.",
    "#### 챕터 → %s (%d권 대기)": "#### Chapters → %s (%d waiting)",
    "#### 새 요약 있음 · 기존 Wiki 갱신 확인 (%d권)": "#### New summaries · Confirm existing Wiki updates (%d)",
    "기존 Wiki가 있습니다. 명시적으로 선택한 책만 새 요약으로 다시 반영합니다. 선택하지 않은 책은 기존 노트를 유지합니다.":
        "An existing Wiki was found. Only explicitly selected books will be updated with the new summaries; unselected books keep their existing notes.",
    "다시 반영 (%d권)": "Publish again (%d)",
    "이번 갱신 건너뛰기 (%d권)": "Skip this update (%d)",
    "**책 제목**": "**Book title**",
    "챕터": "chapters",
    "%d/%d챕터 요약됨": "%d/%d chapters summarized",
    "▶ 선택 Wiki생성 (%d권)": "▶ Publish selected (%d)",
    "▶ 전체 Wiki생성 (%d권)": "▶ Publish all (%d)",
    "Wiki 대기 없음 — 📝 문서요약 앱에서 요약 완료 후 자동 등록되거나 아래에서 수동 추가하세요":
        "Nothing to publish — books register automatically after 📝 Summarizer, or add manually below",
    "➕ 수동으로 추가 (요약 완료된 책에서 선택)": "➕ Add manually (from summarized books)",
    "%d챕터 요약": "%d chapter summaries",
    "➕ EPUB 대상 수동으로 추가 (챕터가 있는 책 — 번역·요약 여부 무관)":
        "➕ Add manually for EPUB (any book with chapters — translation/summary not required)",
    "%d챕터": "%d chapters",
    " · 요약 %d개": " · %d summarized",
    " · 요약 전": " · not summarized yet",
    "업로드한 TXT는 챕터 분할 없이 단일장으로 등록되어 바로 EPUB 대상이 됩니다.":
        "Uploaded TXT is registered as a single chapter (no splitting) and becomes an EPUB target right away.",
    "EPUB 대기에 %d개 등록됨": "%d added to the EPUB queue",
    "#### 단일 TXT → Wiki (%d권 · 챕터 분할 없음)": "#### Single TXT → Wiki (%d · no chapter split)",
    "전체 TXT를 Gemini에 넣어 백그라운드로 단일 위키 노트 생성":
        "Feeds the whole TXT to Gemini and builds a single wiki note in the background",
    "▶ 선택 단일 Wiki (%d권)": "▶ Publish selected as single note (%d)",
    "#### Wiki 완료": "#### Wiki notes",
    "📓 Obsidian 보관함(Vault) 열기": "📓 Open Obsidian vault",
    "5-Wiki 반영 완료": "Wiki publish finished",
    "%d권 Wiki 반영을 마쳤습니다.": "Published %d book(s) to the wiki.",

    # ── 설정 ─────────────────────────────────────────────
    "🌐 언어 / Language": "🌐 언어 / Language",
    "한국어": "한국어",
    "English": "English",
    "API 키는 이 화면에서 직접 저장한 값만 사용합니다. 저장 키는 `~/.config/mybookshelf/keys.json`에만 보관되며 저장소에 올라가지 않습니다.":
        "Only API keys saved on this screen are used. Keys are stored in `~/.config/mybookshelf/keys.json` and never leave this machine.",
    "저작권 및 사용 주의": "Copyright and usage notice",
    "위키 노트를 생성할 모델": "Model for wiki note generation",
    "사용 가능한 API 키나 활성화된 CLI가 없습니다. 아래에서 API 키를 입력하거나 CLI 사용을 켜세요.":
        "No API key or active CLI. Enter an API key below or enable a CLI tool.",
    "💾 저장": "💾 Save",
    "🗑 삭제": "🗑 Delete",
    "저장됨": "Saved",
    "키를 입력하세요.": "Enter a key.",
    "미설정": "not set",
}

# ── v0.9.2~v0.9.8 UI(버튼·메뉴·제목·설명) 영어 번역 보강 (2026-07-10) ──
_EN.update({
    # 상단 지표
    "AI 구독(CLI)": "AI subscription (CLI)",
    "AI API 키": "AI API keys",
    "✕ 없음": "✕ none",
    "생성 중": "running",
    # 내비 · 메뉴 · 탭 제목
    "메뉴": "Menu",
    "텍스트 변환": "Text",
    "챕터 분할": "Chapter split",
    "번역": "Translation",
    "문서요약": "Summaries",
    "위키반영": "Wiki",
    "설정": "Settings",
    ":material/description: 텍스트 변환": ":material/description: Text conversion",
    ":material/content_cut: 챕터 분할": ":material/content_cut: Chapter split",
    ":material/translate: 번역": ":material/translate: Translation",
    ":material/summarize: 문서요약": ":material/summarize: Summaries",
    ":material/menu_book: 위키반영": ":material/menu_book: Wiki",
    # 탭 설명
    "PDF의 텍스트 레이어를 추출해 TXT로 저장합니다 (OCR 변환된 문서만 가능).":
        "Extracts the text layer of a PDF and saves it as TXT (text-based PDFs only).",
    "책 TXT를 챕터(Chapter) 단위 파일로 분리해 책별 폴더에 저장합니다.":
        "Splits a book TXT into per-chapter files under a per-book folder.",
    "챕터 TXT를 한국어로 번역해 같은 폴더에 `_ko.txt`로 저장합니다.":
        "Translates chapter TXT into Korean, saved as `_ko.txt` in the same folder.",
    "챕터 TXT(번역본 우선)로 요약을 생성해 같은 폴더에 `_wiki.md`로 저장합니다.":
        "Summarizes chapter TXT (translation preferred), saved as `_wiki.md`.",
    "챕터 요약(_wiki.md)들을 합쳐 Obsidian 보관함(Vault)에 위키 노트로 저장합니다.":
        "Merges chapter summaries (_wiki.md) into Wiki notes in the Obsidian vault.",
    "PDF/TXT를 텍스트로 변환 · 업로드 대기 → 변환 TXT":
        "Convert PDF/TXT to text · upload queue → converted TXT",
    "책 TXT를 챕터 단위로 분리 · 변환 TXT → chapters":
        "Split a book TXT into chapters · converted TXT → chapters",
    "챕터를 한국어로 번역 · chapters → 번역본(_ko.txt)":
        "Translate chapters to Korean · chapters → translation (_ko.txt)",
    "챕터별 요약 노트 생성 · chapters → 요약(_wiki.md)":
        "Create per-chapter summaries · chapters → summary (_wiki.md)",
    "요약을 Obsidian 노트로 저장 · 요약(_wiki.md) → 보관함(Vault)":
        "Save summaries as Obsidian notes · summary (_wiki.md) → vault",
    "API 키와 위키 생성 모델 설정": "Set API keys and the Wiki model",
    # 흐름 카드 라벨
    "① 처리전 · 업로드 대기": "① Before · upload queue",
    "② 처리후 · 변환 TXT": "② After · converted TXT",
    "📄 원본 PDF 보관": "📄 Original PDF store",
    "① 처리전 · 변환 TXT": "① Before · converted TXT",
    "② 처리후 · 챕터 폴더": "② After · chapter folders",
    "✅ 완료 보관 (원본 TXT)": "✅ Archived (source TXT)",
    "① 처리전 · 원문 챕터": "① Before · source chapters",
    "② 처리후 · 번역본 (_ko.txt)": "② After · translation (_ko.txt)",
    "① 처리전 · 챕터 (번역본 우선)": "① Before · chapters (translation first)",
    "② 처리후 · 요약 (_wiki.md)": "② After · summaries (_wiki.md)",
    "① 처리전 · 요약 (_wiki.md)": "① Before · summaries (_wiki.md)",
    "② 처리후 · Obsidian 보관함": "② After · Obsidian vault",
    # 개수 문구
    "%d개 대기": "%d waiting",
    "%d권 변환됨": "%d converted",
    "%d개 보관": "%d stored",
    "%d권": "%d books",
    "%d권 분할됨": "%d split",
    "%d권 보관": "%d archived",
    "%d개 번역됨": "%d translated",
    "원문 %d · 번역 %d": "source %d · translated %d",
    "%d개 요약됨": "%d summarized",
    "%d노트": "%d notes",
    "총 %d권": "%d total",
    # 처리 중 경과시간 표시 (2026-08-11)
    "⏱ %s 경과": "⏱ %s elapsed",
    "%d시간 %d분 %d초": "%dh %dm %ds",
    "%d분 %d초": "%dm %ds",
    "%d초": "%ds",
    "처리 중…": "Working…",
    "%s — Wiki 노트 생성 중": "%s — generating Wiki note",
    "%s — DOCX 문서 생성 중": "%s — generating DOCX document",
    "%s — HWPX 문서 생성 중": "%s — generating HWPX document",

    # 버튼 (동작)
    "시작 (%d개)": "Start (%d)",
    "시작 (%d권)": "Start (%d)",
    "중단": "Stop",
    "삭제": "Delete",
    "삭제 (%d개)": "Delete (%d)",
    "삭제 (%d권)": "Delete (%d)",
    "분할 처리": "Split",
    "분할 처리 (%d권)": "Split (%d)",
    "다음단계로 이동": "Move to next step",
    "다음단계로 이동 (%d권)": "Move to next step (%d)",
    "텍스트 변환 처리 (%d개)": "Convert to text (%d)",
    "전체 선택": "Select all",
    "해제": "Clear",
    "폴더 열기": "Open folder",
    "위치 열기": "Open location",
    "재생성": "Regenerate",
    "생성": "Generate",
    "저장": "Save",
    "합친 번역본": "Merged translation",
    "단일장으로 저장": "Save as single chapter",
    "선택 항목 큐에 추가 (%d개)": "Add selected to queue (%d)",
    "선택 항목 큐에 추가 (%d권)": "Add selected to queue (%d)",
    "선택 재시도 대기 (%d개)": "Requeue selected (%d)",
    "실패 목록 비우기": "Clear failed list",
    "Wiki 생성 (%d권)": "Build Wiki (%d)",
    "선택 단일 Wiki (%d권)": "Build single Wiki (%d)",
    "이 모델로 위키 생성": "Use this model for Wiki",
    "이 보관함(Vault)로 변경 (즉시 적용)": "Switch to this vault (apply now)",
    "직접 입력 경로로 변경 (즉시 적용)": "Switch to entered path (apply now)",
    "위키 보관함(Vault) 저장 (즉시 적용)": "Save Wiki vault (apply now)",
    "DOCX 보관함 설정": "DOCX folder settings",
    "DOCX 보관함 저장 (즉시 적용)": "Save DOCX folder (apply now)",
    "경로를 입력하세요.": "Enter a path.",
    "Obsidian 보관함(Vault) 열기": "Open Obsidian vault",
    # 아이콘 전용 버튼 help
    "다시 합치기": "Merge again",
    "재분할": "Re-split",
    "재시도": "Retry",
    "목록에서 제거": "Remove from list",
    "글자 크기 줄이기": "Decrease font size",
    "글자 크기 키우기": "Increase font size",
    # 처리 화면(런패널)
    "%d/%d 처리 중": "Processing %d/%d",
    "챕터 분할 처리 중": "Splitting chapters",
    "번역 처리 중": "Translating",
    "문서요약 처리 중": "Summarizing",
    "위키반영 처리 중": "Building Wiki",
    "처리 중에는 다른 기능이 잠깁니다. '중단'을 누르면 현재 항목까지 마친 뒤 멈추고, 남은 작업은 다시 '시작'으로 이어집니다.":
        "Other actions are locked while processing. 'Stop' finishes the current item then halts; press 'Start' again to resume the rest.",
    # 섹션 헤더
    "### :material/hub: AI 구독 (CLI)": "### :material/hub: AI subscription (CLI)",
    "### :material/key: API 키 등록": "### :material/key: API keys",
    "### :material/book_2: 옵시디언(Obsidian) 보관함 설정": "### :material/book_2: Obsidian vault settings",
    "### ⚠️ 짧은 문서 확인 (%d권)": "### ⚠️ Short documents (%d)",
    # 설정 · AI 모델
    "AI 모델은 설정에서 선택합니다 · 현재: ": "AI model is chosen in Settings · current: ",
    "API 키 없이 구독으로 사용 — 설치·로그인 후 켜세요. AI 키 등록보다 우선합니다.":
        "Use via subscription without an API key — install, log in, then enable. Takes priority over API keys.",
    "위키 노트를 생성할 모델": "Model for generating Wiki notes",
    "미설치": "not installed",
    "미설치 · `npm i -g @anthropic-ai/claude-code`": "not installed · `npm i -g @anthropic-ai/claude-code`",
    "미설치 · `npm i -g @openai/codex`": "not installed · `npm i -g @openai/codex`",
    # 안내(대기 없음 등)
    "번역 대기 없음 — 📂 챕터 분할에서 챕터를 먼저 분리하세요":
        "No translation queue — split chapters in 📂 Chapter split first",
    "분할 대기 없음 — 📄 텍스트 변환에서 TXT를 먼저 생성하거나 아래에서 수동 추가하세요":
        "No split queue — create TXT in 📄 Text first, or add manually below",
    "요약 대기 없음 — 🌐 번역 처리 후 자동 등록되거나 위에서 TXT를 직접 업로드하세요":
        "No summary queue — auto-added after 🌐 Translation, or upload TXT above",
    "Wiki 대기 없음 — 📝 문서요약에서 요약 완료 후 자동 등록되거나 아래에서 수동 추가하세요":
        "No Wiki queue — auto-added after 📝 Summaries, or add manually below",
    "번역 대기에 %d개 등록됨 — 아래에서 [▶ 시작]": "Queued %d for translation — press [▶ Start] below",
    "요약 대기에 %d개 등록됨 — 아래에서 [▶ 시작]": "Queued %d for summary — press [▶ Start] below",
    "업로드한 TXT는 아래 '번역 대기'에 등록됩니다. [▶ 시작]을 눌러야 번역이 시작됩니다.":
        "Uploaded TXT is added to the translation queue below. Press [▶ Start] to begin.",
    "업로드한 TXT는 아래 '요약 대기'에 등록됩니다. [▶ 시작]을 눌러야 요약이 시작됩니다.":
        "Uploaded TXT is added to the summary queue below. Press [▶ Start] to begin.",
    "⚠️ 짧은 문서가 감지되었습니다. 아래 '짧은 문서 확인'에서 분할 처리 또는 다음단계로 이동을 선택하세요.":
        "⚠️ Short documents detected. In 'Short documents' below, choose Split or Move to next step.",
    "짧은 문서는 챕터로 나누기 애매합니다. 챕터로 분할하거나, 통째로 다음 단계(외국어→번역·한국어→문서요약)로 보낼 수 있습니다.":
        "Short docs are hard to split. Split into chapters, or send whole to the next step (EN→Translation, KO→Summaries).",
    "분할 없이 단일장으로 저장하고 한국어가 아니면 번역, 한국어면 문서요약으로 이동":
        "Save as a single chapter without splitting; EN→Translation, KO→Summaries",
    "아직 위키로 만들지 않은 단일 TXT입니다. 위키로 만들거나, 필요 없으면 원본 TXT를 삭제할 수 있습니다.":
        "Single TXTs not yet turned into Wiki. Build a Wiki, or delete the source TXT if not needed.",
    "TXT 직접 업로드": "Upload TXT directly",
    "📎 파일 선택 또는 이 영역으로 끌어다 놓기(Drag & Drop) 가능":
        "📎 Pick a file or drag & drop it here",
    # 완료 메시지 · 라우팅
    "2-챕터 분할 완료": "2 · Chapter split done",
    "2-단일장 저장 완료": "2 · Saved as single chapter",
    "분할을 마쳤습니다.": "Splitting done.",
    "%d건을 다음 단계로 보냈습니다.": "Sent %d to the next step.",
    "번역을 마쳤습니다. 다음 단계에서 요약을 생성하세요.": "Translation done. Generate summaries next.",
    "요약을 마쳤습니다. 다음 단계에서 Wiki 반영을 진행하세요.": "Summaries done. Build the Wiki next.",
    "Wiki 반영을 마쳤습니다.": "Wiki build done.",
    "외국어 → 번역": "Foreign → Translation",
    "한글 → 문서요약": "KO → Summaries",
    "외국어 문서 → 번역": "Foreign document → Translation",
    "한글 문서 → 문서요약": "KO document → Summaries",
    # 저작권/주의
    "API 키는 이 화면에서 직접 저장한 값만 사용합니다. ":
        "Only keys saved on this screen are used. ",
    "저장 키는 `~/.config/mybookshelf/keys.json`에만 보관되며 저장소에 올라가지 않습니다.":
        "Saved keys are stored only in `~/.config/mybookshelf/keys.json` and never committed.",
    # 다음 단계 안내 · 폴더 · 기타
    "📁 폴더 열기": "📁 Open folder",
    "💡 다음 단계: **📂 챕터 분할**으로 이동하세요": "💡 Next: go to **📂 Chapter split**",
    "💡 다음 단계: **🌐 번역**으로 이동하세요": "💡 Next: go to **🌐 Translation**",
    "💡 다음 단계: **📝 문서요약**으로 이동하세요": "💡 Next: go to **📝 Summaries**",
    "💡 다음 단계: **📖 위키반영**으로 이동하세요": "💡 Next: go to **📖 Wiki**",
    "외국어 책 → 번역": "Foreign book → Translation",
    "한글 책 → 문서요약": "KO book → Summaries",
    "%s 을(를) 단일장으로 저장했습니다.": "Saved %s as a single chapter.",
    "TXT 내용이 비어 있습니다.": "TXT content is empty.",
    "TXT/MD 내용이 비어 있습니다.": "TXT/MD content is empty.",
    "TXT/MD 파일이 없습니다.": "No TXT/MD file.",
    "기존 단일장 파일을 이어서 사용합니다.": "Reusing the existing single-chapter file.",
    "기존 장 파일을 다시 사용했습니다.": "Reused the existing chapter file.",
    "단일장 파일 생성에 실패했습니다.": "Failed to create the single-chapter file.",
    "단일장 파일을 저장했습니다.": "Saved the single-chapter file.",
    "이미 여러 장으로 분할된 책입니다. 2-장별분할 탭에서 처리하세요.":
        "This book is already split into chapters. Use the Chapter split tab.",
    "💡 URL이 잘 안 될 때: ① 로그인·구독이 필요한 페이지(대학도서관·유료 저널)나 ":
        "💡 If the URL fails: ① Pages needing login/subscription (library, paywalled journals) or ",
    "본문이 아닌 소개 페이지 링크는 받아올 수 없습니다 — PDF를 내려받아 위에서 직접 업로드하세요. ":
        "landing-page links (not the full text) can't be fetched — download the PDF and upload it above. ",
    "② DOI(10.xxxx/…)나 arXiv 번호(예: 2412.12107)가 있으면 그 값을 넣는 편이 가장 안정적입니다. ":
        "② A DOI (10.xxxx/…) or arXiv number (e.g. 2412.12107) is the most reliable input. ",
    "③ 링크 끝이 `.pdf`인 직접 주소를 쓰세요. ④ 그래도 안 되면 브라우저에서 PDF를 저장한 뒤 업로드하는 방법이 가장 확실합니다.":
        "③ Use a direct URL ending in `.pdf`. ④ Otherwise, saving the PDF in your browser and uploading it is the surest way.",
    "처음 사용 전 확인: 이 앱은 사용자가 제공한 PDF/TXT를 정리, 번역, 요약, 위키 노트로 재구성하는 개인 작업 도구입니다. ":
        "Before first use: this app organizes, translates, summarizes, and restructures your own PDF/TXT into Wiki notes for personal use. ",
    "생성된 번역·요약·위키 노트의 정확성·완전성은 보장되지 않습니다. ":
        "Accuracy and completeness of generated translations, summaries and Wiki notes are not guaranteed. ",
    "원문 문서의 저작권·번역권·요약·재배포 가능 여부는 이용자 본인이 확인해야 합니다. ":
        "You are responsible for confirming the source document's copyright, translation, summary and redistribution rights. ",
    "AI API 또는 CLI 구독 도구를 활성화하면 문서 일부 또는 전체가 외부 AI 서비스로 전송됩니다. ":
        "Enabling an AI API or CLI tool sends part or all of the document to an external AI service. ",
    "**My Bookshelf** · © 2026 Brightinyou — 개인·비상업 연구 보조 용도. ":
        "**My Bookshelf** · © 2026 Brightinyou — for personal, non-commercial research use. ",
    # AI 없음 경고 (아이콘 모노톤화, 2026-07-10)
    "사용 가능한 AI가 없습니다 — :material/settings: 설정 탭에서 API 키를 입력하거나 CLI 구독 도구를 활성화하세요.":
        "No AI available — enter an API key or enable a CLI tool in the :material/settings: Settings tab.",
    "사용 가능한 AI 없음 — :material/settings: 설정 탭에서 API 키를 입력하세요.":
        "No AI available — enter an API key in the :material/settings: Settings tab.",
    "요약 API 없음 — :material/settings: 설정 탭에서 키를 입력하세요.":
        "No summary API — enter a key in the :material/settings: Settings tab.",
    "Wiki 생성 API 없음 — :material/settings: 설정 탭에서 키를 입력하세요.":
        "No Wiki API — enter a key in the :material/settings: Settings tab.",
    # 설정 · 위키 생성 모델 (2026-07-10)
    "위키 생성 모델": "Wiki model",
    "현재": "current",
    "번역과 별개로, 위키 노트 생성에 쓸 모델입니다. 구조화 출력은 공급자별로 자동 처리됩니다.":
        "The model used to generate Wiki notes (separate from translation). Structured output is handled per provider.",
    # 설정 · 요약 분량 슬라이더 (2026-07-23)
    "요약 분량": "Summary length",
    "장마다 도식 넣기": "Add a diagram to each chapter",
    "장의 핵심 개념과 논증 흐름을 상자와 화살표로 그려 요약에 넣습니다. "
    "Obsidian·Word·한글에 똑같은 그림으로 들어갑니다. "
    "다음 요약부터 적용됩니다.":
        "Draws each chapter's key concepts and argument as boxes and arrows. "
        "The same picture goes into Obsidian, Word and HWPX. "
        "Applies from the next summary.",
    "요약 분량 (원문 대비 %)": "Summary length (% of source)",
    ":material/tune: 요약 분량 조절": ":material/tune: Adjust summary length",
    "설정 탭과 문서요약 탭이 같은 값을 공유합니다.": "The Settings tab and the Summary tab share the same value.",
    "장별 요약 본문을 원문 글자수 대비 몇 %로 만들지 정합니다 (권장 15%). 짧은 장은 최소 분량을 보장합니다. 다음 요약부터 적용됩니다.":
        "Sets each chapter note's body as a percentage of the source length (15% recommended). Short chapters keep a minimum length. Applies from the next summarization.",
    ":material/info: 분량(%)이 커질수록 생성되는 요약이 길어져 **출력 토큰 소비·API 비용이 늘어납니다.** (원문을 보내는 입력 토큰은 분량과 무관하게 동일합니다.)":
        ":material/info: A higher percentage produces longer summaries, so **output-token usage and API cost increase.** (Input tokens for sending the source text stay the same regardless of length.)",
    # 단계 완료 대화형 흐름 (2026-07-24)
    "예, 바로 진행": "Yes, proceed now",
    "직접 화면에서 선택": "Choose on the screen",
    "이어서 장별로 분할할까요?": "Split into chapters next?",
    "이어서 번역을 진행할까요?": "Translate to Korean next?",
    "이어서 장별 요약을 진행할까요?": "Summarize chapters next?",
    "번역을 마쳤습니다.": "Translation complete.",
    "요약을 마쳤습니다.": "Summarization complete.",
    "요약된 문서를 옵시디언 위키에 반영할까요?": "Reflect the summarized document into the Obsidian wiki?",
    "「%s」이(가) 이미 옵시디언 위키에 반영되어 있습니다. 방금 요약한 내용으로 교체할까요?":
        "\"%s\" is already in the Obsidian wiki. Replace it with the summary you just generated?",
    "요약한 %d권 중 일부가 이미 위키에 있습니다. 방금 요약으로 교체·반영할까요?":
        "Some of the %d books are already in the wiki. Replace them with the new summaries?",
    "장별로 요약된 「%s」 문서를 옵시디언 위키에 반영할까요?":
        "Reflect the chapter-summarized \"%s\" into the Obsidian wiki?",
    "요약된 %d권을 옵시디언 위키에 반영할까요?": "Reflect %d summarized books into the Obsidian wiki?",
    # 옵시디언 미사용 → Word(.docx) 내보내기 (Phase 2, 2026-07-24)
    "옵시디언 위키 사용": "Use Obsidian wiki",
    "끄면 옵시디언 대신 편집 가능한 Word(.docx) 문서로 내보냅니다.":
        "When off, exports an editable Word (.docx) document instead of Obsidian.",
    "Word 문서는 여기에 저장됩니다: `%s`": "Word documents are saved here: `%s`",
    "5-Word 문서 내보내기 완료": "5 - Word export complete",
    "Word(.docx) 문서로 내보냈습니다.": "Exported as a Word (.docx) document.",
    "Word 문서 내보내는 중": "Exporting Word document",
    ":material/description: Word 문서 내보내기": ":material/description: Word export",
    "챕터 요약을 합쳐 편집 가능한 Word(.docx) 문서로 내보냅니다 (옵시디언 미사용).":
        "Merges chapter summaries into an editable Word (.docx) document (no Obsidian).",
    "② 처리후 · Word 문서(DOCX)": "② After · Word document (DOCX)",
    "DOCX 생성": "Create DOCX",
    "요약을 편집 가능한 Word(.docx) 문서로 저장": "Save summaries as an editable Word (.docx) document",
    # 두 출력 토글(옵시디언 + DOCX, 둘 다 가능) (2026-07-24)
    "DOCX+위키": "DOCX + Wiki",
    "출력 선택": "Select output",
    "출력 미선택": "No output selected",
    "요약을 Obsidian 위키와 Word(.docx) 문서 둘 다로 저장": "Save summaries as both an Obsidian wiki and a Word (.docx) document",
    "출력 방식(위키/DOCX)을 하나 이상 선택하세요": "Select at least one output (Wiki / DOCX)",
    "5-출력 완료": "5 - Output complete",
    "완료: %s": "Done: %s",
    "출력 생성 중": "Generating output",
    "② 처리후 · DOCX+위키": "② After · DOCX + Wiki",
    "DOCX %d · 위키 %d": "DOCX %d · Wiki %d",
    "DOCX 문서 생성": "Create DOCX document",
    "EPUB 전자책 생성": "Create EPUB e-book",
    "챕터 원문·번역본 전체를 전자책(.epub) 한 권으로 묶어 저장합니다(요약이 아닌 본문 그대로).":
        "Bundles the full source/translated chapters into a single .epub e-book (full text, not a summary).",
    "출력 방식을 하나 이상 선택하세요 (위키·DOCX·HWPX·EPUB 중).":
        "Select at least one output (Wiki, DOCX, HWPX, or EPUB).",
    "출력 방식(위키/DOCX/HWPX/EPUB)을 하나 이상 선택하세요":
        "Select at least one output (Wiki/DOCX/HWPX/EPUB)",
    "EPUB 파일 열기": "Open EPUB file",
    "EPUB 보관함 저장 (즉시 적용)": "Save EPUB folder (applies immediately)",
    "요약 기반 (_wiki.md에서 생성)": "Summary-based (generated from _wiki.md)",
    "전문 그대로 (요약 아님 — 챕터 원문·번역본 전체)": "Full text (not a summary — the complete chapters/translation)",
    "챕터 원문·번역본 전체를 전자책(.epub) 한 권으로 묶어 저장합니다(요약이 아닌 본문 그대로). "
    "번역본(_ko.txt)이나 자간정리본(_clean.txt)이 있으면 그걸 쓰고, 없으면 원문 그대로 담습니다 — "
    "AI를 부르지 않으므로 항상 즉시 끝납니다. 한글 원문 책의 OCR 줄바꿈을 다듬으려면 "
    "아래 '자간정리 먼저 실행'을 한 번 돌려두세요. "
    "⚠️ 저작권이 있는 책 전체가 그대로 담기므로 개인적인 사용 목적으로만 쓰세요 — 배포·공유는 저작권법 위반이 될 수 있습니다.":
        "Bundles the full source/translated chapters into a single .epub e-book (full text, not a "
        "summary). It uses the translation (_ko.txt) or the repaired text (_clean.txt) when present, "
        "otherwise the source as-is — it never calls the AI, so it always finishes instantly. To tidy "
        "up OCR line breaks in Korean source books, run 'Repair line breaks first' below once. "
        "⚠️ This reproduces the entire copyrighted book. Use it only on documents you already "
        "have the right to use, and only within your own personal use — what is permitted "
        "varies by country, and this feature grants you no right to distribute or share it.",

    # ── 자간정리 (한글 원문 책의 OCR 줄바꿈 복원, 2026-08-15) ────────────
    "자간정리 처리 중": "Repairing line breaks",
    "자간정리 완료": "Line-break repair finished",
    "자간정리 결과": "Line-break repair results",
    "%d권 자간정리 완료 — 이제 EPUB 생성은 바로 끝납니다.":
        "Repaired %d book(s) — EPUB creation is instant from now on.",
    "자간정리된 책이 없습니다.": "No books were repaired.",
    "⚠️ %d권 실패:": "⚠️ %d book(s) failed:",
    "한글 원문 책 다듬기 (선택) — 스캔 PDF의 줄바꿈으로 쪼개진 어절을 AI가 이어 붙입니다. "
    "한 번 해두면 결과가 _clean.txt로 남아 다시 걸리지 않습니다.":
        "Tidy up Korean source books (optional) — the AI rejoins words that a scanned PDF's line "
        "breaks split apart. Do it once and the result is kept as _clean.txt, so it never costs you "
        "time again.",
    "✓ 대기 중인 책에 자간정리가 필요한 한글 원문 챕터가 없습니다.":
        "✓ No queued book has Korean source chapters needing repair.",
    "자간정리 대상: %d권 · %d챕터": "To repair: %d book(s) · %d chapter(s)",
    "자간정리 먼저 실행 (%d권)": "Repair line breaks first (%d)",
    "동시 실행": "Concurrency",
    "AI 판정 묶음을 동시에 몇 개까지 보낼지. 올리면 빨라지지만 사용량 한도에 걸릴 수 있습니다.":
        "How many AI batches to send at once. Higher is faster but may hit usage limits.",
    "사용 가능한 AI가 없어 자간정리를 실행할 수 없습니다 — 설정 탭을 확인하세요.":
        "No AI available, so line-break repair cannot run — check the Settings tab.",
    "⚠️ 저작권이 있는 책 전체 내용이 그대로 담깁니다 — 개인적인 사용 목적으로만 사용하세요.":
        "⚠️ This reproduces the entire copyrighted book — use it only on documents you have "
        "the right to use, and only for your own personal use.",
    "Obsidian 보관함에 위키 노트로 저장합니다.": "Saves as wiki notes in the Obsidian vault.",
    "편집 가능한 Word(.docx) 문서로 저장합니다.": "Saves as an editable Word (.docx) document.",
    "출력 방식을 하나 이상 선택하세요 (위키 또는 DOCX).": "Select at least one output (Wiki or DOCX).",
    "PDF → TXT변환 → 장별 분할 → 번역 → 요약생성 → %s":
        "PDF → Text → Chapter split → Translation → Summaries → %s",
    "요약된 「%s」을(를) %s(으)로 저장할까요?": "Save the summarized \"%s\" as %s?",
    "요약된 %d권을 %s(으)로 저장할까요?": "Save %d summarized books as %s?",
    "요약된 문서를 %s(으)로 저장할까요?": "Save the summarized document as %s?",
    "「%s」이(가) 이미 위키에 있습니다. 방금 요약으로 갱신해 %s(으)로 저장할까요?":
        "\"%s\" is already in the wiki. Update with the new summary and save as %s?",
    "요약한 %d권을 %s(으)로 저장할까요? (일부는 기존 위키 갱신)":
        "Save %d summarized books as %s? (some update existing wiki notes)",
    "요약한 「%s」을(를) Word(.docx) 문서로 내보낼까요?": "Export the summarized \"%s\" as a Word (.docx) document?",
    "요약된 %d권을 Word(.docx) 문서로 내보낼까요?": "Export %d summarized books as Word (.docx) documents?",
    "요약된 문서를 Word(.docx) 문서로 내보낼까요?": "Export the summarized document as a Word (.docx) file?",
})

# ── 설정 화면 재구성 (2026-08-30) ──────────────────────
# 설정을 «목록 → 개별 편집기»로 다시 짜면서 새로 생긴 문구들. 여기 없으면
# 영어 화면에서 한국어가 그대로 보인다.
_EN.update({
    "AI 설정": "AI settings",
    "필요한 항목을 선택하세요.": "Pick what you want to change.",
    "선택한 모델 적용": "Use this model",
    "설정 목록으로 돌아가기": "Back to settings",
    "API 키 등록": "API keys",
    "HWPX 보관함 설정": "HWPX folder settings",
    "EPUB 전자책 설정": "EPUB folder settings",
    "Obsidian 보관함 설정": "Obsidian vault settings",
    "번역본·챕터 요약·위키 노트가 모두 이 언어로 만들어집니다. "
    "원문 언어는 자동으로 감지하므로 따로 고르지 않아도 됩니다.":
        "Translations, chapter summaries, and wiki notes are all produced in this language. "
        "The source language is detected automatically, so you do not need to pick it.",

    # 목록 버튼 옆 설명
    "Gemini, OpenAI 등 API 키를 등록하고 삭제합니다.":
        "Add or remove API keys for Gemini, OpenAI, and others.",
    "Word 문서가 저장될 폴더를 정합니다.": "Choose the folder where Word documents are saved.",
    "한글 HWPX 문서가 저장될 폴더를 정합니다.": "Choose the folder where HWPX documents are saved.",
    "EPUB 전자책이 저장될 폴더를 정합니다.": "Choose the folder where EPUB ebooks are saved.",
    "Obsidian 위키 노트가 저장될 Vault를 정합니다.":
        "Choose the Obsidian vault where wiki notes are saved.",

    # 폴더 편집기
    "'DOCX 문서 생성'으로 만든 Word 문서가 여기 저장됩니다.":
        "Word documents made by 'Create DOCX document' are saved here.",
    "'HWPX 문서 생성'으로 만든 한글 문서가 여기 저장됩니다.":
        "HWPX documents made by 'Create HWPX document' are saved here.",
    "'EPUB 전자책 생성'으로 만든 전자책이 여기 저장됩니다.":
        "Ebooks made by 'Create EPUB ebook' are saved here.",
    "생성된 위키 노트가 여기 저장되고, Wiki 목록 탭의 "
    "[옵시디언에서 위키 보관함(Vault) 열기]도 이 폴더를 엽니다.":
        "Generated wiki notes are saved here, and [Open the wiki vault in Obsidian] "
        "on the Wiki tab opens this folder.",
    "등록된 보관함(Vault)에서 고르기": "Pick a vault registered in Obsidian",
    "이 보관함 사용": "Use this vault",
    "폴더 찾아보기": "Browse for a folder",
    "폴더 경로": "Folder path",
    "저장하고 적용": "Save and apply",
    "폴더를 선택하거나 경로를 입력하세요.": "Pick a folder or type a path.",
    "이미 이 폴더를 쓰고 있습니다.": "This folder is already in use.",
    "저장됨: `%s`": "Saved: `%s`",
    "ℹ️ 기존에 만든 파일은 자동으로 옮겨지지 않습니다. 옮기려면 폴더에서 직접 이동하세요.":
        "ℹ️ Existing files are not moved automatically — move them yourself if you want them there.",
    "폴더 선택 창을 열 수 없습니다: %s": "Could not open the folder picker: %s",

    "Codex 설정(~/.codex/config.toml)을 따릅니다": "follows your Codex config (~/.codex/config.toml)",
    "ChatGPT 구독은 모델 지정이 안 됩니다": "a ChatGPT subscription cannot pick the model",
    "미설치": "Not installed",
    "모델: `%s`": "Model: `%s`",
    "모델: %s": "Model: %s",
    "설치됨: %s": "Installed: %s",

    # 저작권 및 사용 주의
    "**My Bookshelf** · © 2026 Brightinyou — 개인·비상업 연구 보조 용도. "
    "이 프로그램의 저작권은 Brightinyou에게 있으며, 개인적·학술적 용도로 사용할 수 있으나 "
    "서면 동의 없는 재판매·상업적 배포는 허용되지 않습니다. 프로그램은 '있는 그대로' 제공되며 "
    "정확성·무결성을 보증하지 않습니다.":
        "**My Bookshelf** · © 2026 Brightinyou — a personal, non-commercial research aid. "
        "Brightinyou holds the copyright. You may use it for personal and academic purposes, "
        "but resale or commercial distribution without written consent is not permitted. "
        "The program is provided 'as is', with no warranty of accuracy or integrity.",
    "원문 문서의 저작권·번역권·요약·재배포 가능 여부는 이용자 본인이 확인해야 합니다. "
    "이 앱은 법률·출판·학술 제출 요건을 자동 판정하지 않습니다.":
        "You are responsible for checking the copyright, translation, summarization, and "
        "redistribution rights of your source documents. This app does not judge legal, "
        "publishing, or academic submission requirements for you.",
    "AI API 또는 CLI 구독 도구를 활성화하면 문서 일부 또는 전체가 외부 AI 서비스로 전송됩니다. "
    "개인정보, 비공개 원고, 배포 권한이 불명확한 자료는 넣지 마세요.":
        "Enabling an AI API or CLI subscription tool sends part or all of your document to an "
        "external AI service. Do not feed it personal data, unpublished manuscripts, or "
        "material whose distribution rights are unclear.",
    "생성된 번역·요약·위키 노트의 정확성·완전성은 보장되지 않습니다. "
    "출판·제출·인용·대외 배포 전에는 반드시 원문과 결과물을 직접 대조해 검토하세요.":
        "The accuracy and completeness of generated translations, summaries, and wiki notes "
        "are not guaranteed. Always check the output against the source yourself before "
        "publishing, submitting, citing, or sharing it.",
})

# 업데이트 실패 안내 (2026-09-07)
_EN.update({
    "업데이트 설치에 실패했습니다(%s). 지금은 이전 버전으로 실행 중입니다.":
        "The update to %s could not be installed. You are still running the previous version.",
    "새 버전": "the new version",
    "원인을 알 수 없습니다": "The cause is unknown",
    "자세한 기록: ~/Library/Application Support/MyBookshelf/update.log":
        "Details: ~/Library/Application Support/MyBookshelf/update.log",
    "내려받은 파일을 풀지 못했습니다": "The downloaded file could not be unpacked",
    "내려받은 파일 안에 앱이 없습니다": "The downloaded file did not contain the app",
    "설치 폴더에 쓸 권한이 없습니다(관리자로 설치된 앱일 수 있습니다)":
        "No permission to write to the install folder (the app may have been installed as administrator)",
    "앱 파일을 바꾸지 못했습니다(권한 문제일 수 있습니다)":
        "The app files could not be replaced (possibly a permissions problem)",
})

# ── 장 구분 편집 작업창 (2026-09-21) ──
_EN.update({
    "장 구분 편집": "Edit chapters",
    "넓은 창에서 편집": "Edit in a wide window",
    "장 목록 전체를 펴 놓고 제목 고치기 · 장 끼워 넣기(＋) · 앞 장에 합치기(−)를 하는 창을 엽니다.":
        "Opens a window listing every chapter, where you can rename, insert a chapter (+) or merge one into the previous (−).",
    "새로 고침": "Refresh",
    "편집 창에서 고친 것을 이 목록에 다시 읽어 옵니다.": "Reload this list with the changes made in the editor window.",
    "편집 창을 열었습니다.": "Editor window opened.",
    "편집 화면을 브라우저로 열었습니다.": "Editor opened in your browser.",
    "편집 창에서 고친 것은 바로 파일에 반영됩니다 — 다 고쳤으면 «새로 고침»으로 목록을 확인하고 확정하세요.":
        "Changes in the editor window are written to the files immediately — when done, press Refresh, check the list and confirm.",
    "쪽": "Pages",
    "%s쪽": "pp. %s",
    "인쇄": "printed",
    "자": " chars",
    "논문 안의 절 제목(들어가는 말·나가는 말 등)이 장으로 잡힌 것 — 편집 창에서 한 번에 앞 장에 합칠 수 있습니다.":
        "Section headings inside a paper (Introduction, Conclusion…) captured as chapters — the editor window can merge them all at once.",
    "장 구분을 확정한 뒤 다음 단계로 넘어갑니다.": "Confirms the chapter split and moves on to the next step.",
    "편집할 책을 찾지 못했습니다. 본창에서 «넓은 창에서 편집»을 다시 누르세요.":
        "Book not found. Press “Edit in a wide window” again in the main window.",
    "이 책에는 챕터가 없습니다.": "This book has no chapters.",
    "고친 것은 바로 파일에 반영됩니다. 다 고쳤으면 이 창을 닫고 본창에서 «확정»을 누르세요. "
    "제목은 칸에서 고치고 Enter · ＋ 는 그 장 안에 새 장 끼워 넣기 · − 는 그 장을 앞 장에 합치기":
        "Changes are written to the files immediately. When done, close this window and press Confirm in the main window. "
        "Edit a title and press Enter · + inserts a new chapter inside that one · − merges it into the previous chapter",
    "쪽 번호를 셀 수 없는 책입니다 (보관된 원본 TXT가 없거나 챕터와 글자 수가 어긋남).":
        "Page numbers unavailable for this book (no archived source TXT, or its text no longer matches the chapters).",
    "절 제목 장 %d개를 모두 앞 장에 합치기": "Merge all %d section-heading chapters into the previous ones",
    "「들어가는 말」·「나가는 말」처럼 논문 안의 절 제목이 장으로 잡힌 것을 한 번에 정리합니다.":
        "Cleans up chapters that are really section headings inside a paper (Introduction, Conclusion…) in one go.",
    "%d개 장을 앞 장에 합쳤습니다.": "Merged %d chapters into the previous ones.",
    "원본 PDF 열기": "Open source PDF",
    "챕터 폴더 열기": "Open chapters folder",
    "시작 부분": "Opening text",
    "장 제목": "Chapter title",
    "절 제목 — 앞 장에 합치는 것이 맞을 수 있습니다": "Section heading — probably belongs to the previous chapter",
    "본문이 거의 없음": "almost no text",
    "참고문헌·찾아보기 — 번역·요약에서 뺍니다": "references/index — excluded from translation and summaries",
    "이 장 안에서 새 장이 시작하는 자리를 골라 끼워 넣습니다": "Pick where a new chapter starts inside this one and insert it",
    "이 장을 없애고 본문을 앞 장 뒤에 붙입니다": "Remove this chapter and append its text to the previous one",
    "첫 장은 합칠 앞 장이 없습니다": "The first chapter has no previous chapter to merge into",
    "「%s」을(를) 앞 장에 합쳤습니다.": "Merged \"%s\" into the previous chapter.",
    "제목을 「%s」로 바꿨습니다.": "Renamed to \"%s\".",
    "파일 이름에 쓸 수 없는 글자를 «-»로 바꿔 「%s」로 저장했습니다.":
        "Characters not allowed in file names were replaced with “-”; saved as \"%s\".",
    "「%s」 안에서 새 장이 시작하는 줄을 고르세요": "Pick the line where a new chapter starts inside \"%s\"",
    "제목처럼 생긴 줄만 후보로 보입니다. 원하는 줄이 안 보이면 그 제목의 낱말로 찾으세요. "
    "고른 줄부터 끝까지가 새 장이 되고, 그 앞은 이 장에 남습니다.":
        "Only heading-like lines are listed. If the one you want is missing, search for a word from it. "
        "The new chapter runs from the chosen line to the end; everything before it stays here.",
    "찾기 — 새 장 제목에 든 낱말": "Search — a word from the new chapter's title",
    "예: 서론, Introduction, 3장": "e.g. Introduction, Chapter 3",
    "후보가 없습니다. 다른 낱말로 찾아보세요.": "No candidates. Try another word.",
    "후보 %d개 중 %d개만 고르게 보입니다 — 찾기로 좁히면 다 보입니다.":
        "Showing %d evenly sampled of %d candidates — narrow with search to see them all.",
    "후보 %d개 중 제목답게 생긴 %d개만 보입니다 — 다른 줄은 찾기로 찾으세요.":
        "Showing the %d heading-like lines of %d candidates — use search for any other line.",
    "새 장이 시작하는 줄": "Line where the new chapter starts",
    "새 장 제목": "New chapter title",
    "여기서 나누기": "Split here",
    "닫기": "Close",
    "그 자리에서는 나눌 수 없습니다 — 앞뒤 본문이 모두 있어야 합니다.": "Cannot split there — both parts need some text.",
    "「%s」 장을 끼워 넣었습니다.": "Inserted chapter \"%s\".",
})
