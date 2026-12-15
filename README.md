# My Bookshelf

**책·논문·원고를 넣으면, 번역하고 요약해서 읽기 좋은 노트와 전자책으로 만들어 주는 프로그램입니다.**

PDF·Word(.docx)·한글(.hwp/.hwpx)·텍스트(.txt) 파일을 넣으면 → **요약 노트(Obsidian 위키) · Word 문서 · 한글 문서 · 전자책(EPUB)** 으로 받아 볼 수 있습니다.

[![Windows 내려받기](https://img.shields.io/badge/Windows-Setup.exe-0078D4?style=for-the-badge&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI%2BPHBhdGggZmlsbD0iI2ZmZiIgZD0iTTMgM2g4LjJ2OC4ySDNWM3ptOS44IDBIMjF2OC4yaC04LjJWM3pNMyAxMi44aDguMlYyMUgzdi04LjJ6bTkuOCAwSDIxVjIxaC04LjJ2LTguMnoiLz48L3N2Zz4K)](https://github.com/Brightinyou/my-bookshelf/releases/latest/download/Setup.exe)
[![macOS 내려받기](https://img.shields.io/badge/macOS-.pkg-000000?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/Brightinyou/my-bookshelf/releases/latest/download/MyBookshelf.pkg)

> 🖼️ **그림으로 보는 설치: [Windows](docs/INSTALL-windows.md) · [macOS](docs/INSTALL-mac.md)**
>
> 🇬🇧 English: [README.en.md](README.en.md) · 📘 화면별 자세한 설명: [사용 설명서](docs/MANUAL.md)

---

## 이렇게 씁니다 (한눈에 보기)

```
① 설치  →  ② AI 연결  →  ③ 파일 넣기  →  ④ 결과 받기
```

1. 위 버튼으로 **설치 파일을 받아 설치**합니다. (아래 [설치하기](#설치하기))
2. 앱을 처음 열면 나오는 **«AI 연결»** 안내를 따라 AI를 연결합니다. (아래 [AI 연결하기](#ai-연결하기))
3. **텍스트 변환** 화면에 파일을 끌어다 놓고 **[▶ 시작]** 을 누릅니다.
4. 한 단계가 끝날 때마다 **다음 단계로 갈지 물어봅니다.** [예]를 누르며 따라가면 마지막에 결과 파일이 만들어집니다.

---

## 목차

1. [설치하기](#설치하기) — [Windows](#windows) · [macOS](#macos)
2. [AI 연결하기](#ai-연결하기)
3. [사용하기](#사용하기)
4. [옵시디언 연결하기](#옵시디언-연결하기)
5. [결과 파일은 어디에?](#결과-파일은-어디에)
6. [자주 묻는 질문 · 문제 해결](#자주-묻는-질문--문제-해결)
7. [꼭 알아 두실 점 (저작권·개인정보)](#꼭-알아-두실-점-저작권개인정보)
8. [고급 · 개발자용](#고급--개발자용)

---

## 설치하기

<a id="windows"></a>

### <img src="docs/img/windows.svg" width="15" align="top" alt="Windows"> Windows

📄 이 부분만 따로 보기: [Windows에 설치하기](docs/INSTALL-windows.md)

**1. 설치 파일 내려받기**

[**Setup.exe 내려받기 ⬇️**](https://github.com/Brightinyou/my-bookshelf/releases/latest/download/Setup.exe) 를 누릅니다 (약 100MB). 다 받으면 브라우저 오른쪽 위에 `Setup.exe` 가 나타납니다. 그것을 누르면 실행됩니다.

<img src="docs/img/install/win-ko-0-download.png" width="324" alt="브라우저의 내려받기 목록에 나타난 Setup.exe">

> 목록이 사라졌으면 **다운로드** 폴더에서 `Setup.exe` 를 더블클릭하세요.

> 브라우저가 내려받기를 막으면 [릴리스 페이지](https://github.com/Brightinyou/my-bookshelf/releases/latest) 아래쪽 **Assets** 에서 `MyBookshelf-Setup-v….zip` 을 받아 압축을 푸세요. 같은 `Setup.exe` 가 들어 있습니다.

**2. 파란 경고 창 — [추가 정보] → [실행]**

파란 창(*"Windows의 PC 보호"*)이 뜹니다. 개인이 만든 프로그램이라 뜨는 안내입니다. 처음에는 **[실행 안 함]** 단추만 보입니다. 창 안의 **[추가 정보]** 글자를 누릅니다.

<img src="docs/img/install/win-ko-0a-smartscreen.png" width="400" alt="Windows의 PC 보호 창 — 추가 정보">

그러면 **[실행]** 단추가 새로 나타납니다. **[실행]** 을 누릅니다.

<img src="docs/img/install/win-ko-0b-smartscreen-run.png" width="400" alt="Windows의 PC 보호 창 — 실행">

**3. 언어 고르기**

목록에서 **한국어**를 고르고 **[OK]** 를 누릅니다.

<img src="docs/img/install/win-ko-1-language.png" width="358" alt="설치 언어 고르는 창">

**4. 설치할 곳 — 그대로 [다음]**

아무것도 바꾸지 않고 **[다음]** 을 누릅니다.

<img src="docs/img/install/win-ko-2-folder.png" width="598" alt="설치 위치 화면">

**5. 바로 가기 — 그대로 [다음]**

바탕화면에 바로 가기를 만들지 묻습니다. 그대로 두고 **[다음]** 을 누릅니다.

<img src="docs/img/install/win-ko-3-options.png" width="598" alt="추가 작업 선택 화면">

**6. [설치] 누르기**

<img src="docs/img/install/win-ko-4-ready.png" width="598" alt="설치 준비 완료 화면">

**7. 기다리기 (1~2분)**

초록 막대가 끝까지 찰 때까지 기다립니다. 창을 닫지 마세요. 막대가 잠시 멈춘 것처럼 보여도 정상입니다.

<img src="docs/img/install/win-ko-5-installing.png" width="598" alt="설치 중 화면">

> 파이썬 같은 프로그램을 따로 설치하실 필요가 없습니다. 컴퓨터에 **Microsoft WebView2** 가 없으면 설치 중에 자동으로 받아 설치합니다(1분 안팎, 인터넷 필요).

**8. [마침] 누르기**

**[마침]** 을 누르면 앱이 열립니다. 다음부터는 **바탕화면이나 시작 메뉴의 «My Bookshelf»** 를 누르세요.

<img src="docs/img/install/win-ko-6-finish.png" width="598" alt="설치 완료 화면">

이제 [AI 연결하기](#ai-연결하기)로 넘어가세요.

---

<a id="macos"></a>

### <img src="docs/img/apple.svg" width="14" align="top" alt="macOS"> macOS

📄 이 부분만 따로 보기: [macOS에 설치하기](docs/INSTALL-mac.md)

**1. 설치 파일 내려받기**

[**MyBookshelf.pkg 내려받기 ⬇️**](https://github.com/Brightinyou/my-bookshelf/releases/latest/download/MyBookshelf.pkg) 를 누릅니다. 파일이 수백 KB로 작은 것이 정상입니다. 내려받은 파일은 **다운로드** 폴더에 있습니다.

**2. 더블클릭 — 경고 창이 뜨면 [완료]**

`MyBookshelf.pkg` 를 더블클릭하면 *"열지 않음"* 경고 창이 뜹니다. 개인이 만든 프로그램이라 뜨는 안내입니다. **[완료]** 를 누릅니다.

> ⚠️ **[휴지통으로 이동]** 은 누르지 마세요. 파일이 지워집니다.

<img src="docs/img/install/mac-1-warning.png" width="260" alt="맥 보안 경고 창">

**3. 시스템 설정에서 [그래도 열기]**

1. 화면 왼쪽 위 **Apple 메뉴 → 시스템 설정 → 개인정보 보호 및 보안** 을 엽니다.
2. 맨 아래로 내려가 **보안** 칸을 찾습니다.
3. *"MyBookshelf.pkg을(를) 차단했습니다"* 옆의 **[그래도 열기]** 를 누릅니다.

<img src="docs/img/install/mac-2-open-anyway.png" width="491" alt="시스템 설정의 그래도 열기 단추">

4. 확인 창이 한 번 더 뜹니다. 가운데 **[그래도 열기]** 를 누르고, 맥 암호(또는 Touch ID)를 넣습니다.

<img src="docs/img/install/mac-2b-confirm.png" width="260" alt="열겠습니까 확인 창 — 그래도 열기">

> 이 줄은 2번에서 경고 창을 본 직후에만 나타납니다. 안 보이면 `MyBookshelf.pkg` 를 다시 더블클릭한 뒤 돌아오세요.

> 예전 macOS(14 이하)에서는 경고 창 대신 **control-클릭 → 열기 → 열기** 로도 됩니다.

**4. [계속] 누르기**

설치 창이 열립니다. **[계속]** 을 누릅니다.

<img src="docs/img/install/mac-3-continue.png" width="620" alt="설치 프로그램 첫 화면">

**5. [설치] 누르기**

<img src="docs/img/install/mac-4-install.png" width="620" alt="설치 유형 화면">

**6. 맥 암호 넣기**

Touch ID를 대거나, **[암호 사용…]** 을 눌러 맥을 켤 때 쓰는 암호를 넣습니다.

<img src="docs/img/install/mac-5-password.png" width="260" alt="암호 입력 창">

**7. 끝 — [닫기]**

*"성공적으로 설치되었습니다"* 가 나오면 **[닫기]** 를 누릅니다. 앱은 자동으로 열립니다. 처음 설치할 때는 필요한 것을 받아 오느라 **몇 분** 걸릴 수 있으니 설치 창을 닫지 말고 기다리세요.

<img src="docs/img/install/mac-6-done.png" width="620" alt="설치 완료 화면">

다음부터는 **Launchpad** 나 **응용 프로그램** 폴더의 **My Bookshelf** 를 누르세요.

이제 [AI 연결하기](#ai-연결하기)로 넘어가세요.

---

## AI 연결하기

번역과 요약은 AI가 합니다. 앱을 처음 열면 **«AI 연결»** 안내가 나옵니다. 둘 중 **편한 쪽 하나**를 고르세요.

| | 구독 계정 | API 키 |
|---|---|---|
| **이런 분께** | ChatGPT Plus/Pro 나 Claude Pro/Max 를 **이미 구독 중**인 분 | 구독은 없고 **쓴 만큼만** 내고 싶은 분 |
| **요금** | 추가 요금 없음 (구독에 포함) | 쓴 만큼 나옴 |
| **준비** | 앱이 도구 설치와 로그인을 안내 | 키를 받아 붙여 넣기 |

### 구독 계정으로 연결 (추천)

1. **구독 계정** 이 골라진 채로 **[설정 창 열기]** 를 누릅니다.
2. 검은 창이 새로 뜹니다. 쓰는 구독의 **번호를 누르고 Enter** 를 칩니다: **1** Claude · **2** Codex(ChatGPT) · **3** 둘 다 · **4** 나중에

   <img src="docs/img/install/win-ko-8-ai-menu.png" width="600" alt="AI 연결 설정 창 — 번호 고르기">

   맥에서는 같은 내용이 **터미널** 창으로 뜹니다.
3. 필요한 도구를 자동으로 설치합니다(1~2분). 도중에 *"옵시디언도 설치할까요?"* 라고 물으면, 잘 모르겠으면 그냥 **Enter** 를 칩니다.
4. 로그인합니다. 고른 번호에 따라 아래 둘 중 하나입니다.
5. 로그인을 마쳤으면 앱으로 돌아와 **[다시 확인]** 을 누릅니다.

#### Claude를 골랐다면 (1번)

브라우저에 Claude 로그인 화면이 저절로 열립니다. 평소 쓰는 계정으로 로그인하고, 연결을 허락할지 물으면 허락합니다.

<img src="docs/img/install/ai-claude-1-login.png" width="560" alt="Claude 로그인 화면">

#### ChatGPT(Codex)를 골랐다면 (2번)

검은 창에 **주소**와 **일회용 코드**가 나옵니다(코드는 15분 동안만 쓸 수 있습니다).

<img src="docs/img/install/ai-codex-1-address-and-code.png" width="720" alt="Codex 로그인 안내 — 주소와 일회용 코드">

1. 브라우저에서 그 주소(`https://auth.openai.com/codex/device`)를 엽니다.
2. ChatGPT 계정으로 로그인합니다.

   <img src="docs/img/install/ai-codex-2-login.png" width="520" alt="ChatGPT(OpenAI) 로그인 화면">

3. 코드를 넣으라는 칸에 검은 창에 나온 **일회용 코드**를 그대로 적습니다.

> **설정 창이 안 열리면** 안내 아래의 **«Claude 직접 설치 (명령 복사)»** 를 펼쳐 보세요. 복사 버튼으로 명령을 복사해 PowerShell(맥은 터미널)에 한 줄씩 붙여 넣으면 됩니다.

> **옵시디언(Obsidian)은?** 설정 창이 옵시디언도 설치할지 묻습니다. 옵시디언은 요약 노트를 서로 링크로 이어 보여 주는 **무료 메모 앱**입니다. 없어도 괜찮습니다 — 결과는 Word 문서로 받으실 수 있고, 나중에 [옵시디언 연결하기](#옵시디언-연결하기)를 보고 언제든 켤 수 있습니다.

### API 키로 연결

1. «AI 연결» 안내에서 **API 키** 를 고릅니다.
2. AI 서비스(Gemini·OpenAI·Anthropic)를 고르면 **키 발급 주소**가 나옵니다. 거기서 키를 받으세요.
3. 키를 붙여 넣고 **[저장]** 을 누르면 끝입니다. 키는 이 컴퓨터에만 저장됩니다.

### 나중에 바꾸려면

**⚙️ 설정 → AI 설정 → «AI 연결»** 한 칸에서 AI와 모델을 함께 고릅니다. **고르면 바로 적용**됩니다.

> 💡 **구독이 둘 다 있다면** «사용량 한도에 걸리면 다른 구독 AI로 이어받기» 를 켜 두세요. 한쪽이 한도에 걸려도 다른 쪽이 이어서 처리합니다. 화면 위쪽에 `1순위 › 2순위` 로 표시됩니다.

---

## 사용하기

화면 위쪽 메뉴에서 차례대로 진행합니다. 파일은 **끌어다 놓거나 [파일 선택]** 으로 넣습니다.

| 순서 | 메뉴 | 하는 일 |
|:---:|---|---|
| 1 | 📄 **텍스트 변환** | 파일에서 글자를 뽑아냅니다. 스캔한 PDF는 글자 인식(OCR)이 된 것이어야 합니다. |
| 2 | ✂️ **챕터 분할** | 책을 장(챕터)별로 나눕니다. |
| 3 | 🌐 **번역** | 외국어 문서를 한국어(또는 설정한 언어)로 옮깁니다. 한국어 문서는 건너뜁니다. |
| 4 | 📝 **문서요약** | 장마다 요약 노트를 만듭니다. 핵심 개념과 논증 흐름을 그린 **내용 흐름도**도 함께 넣습니다(끌 수 있음). |
| 5 | 📖 **문서출력** | Word · 한글 · 전자책(EPUB) · Obsidian 위키 중 원하는 형식으로 내보냅니다. |

- 각 단계는 **[▶ 시작]** 으로 시작하고, **[■ 중단]** 을 누르면 지금 하던 것까지만 하고 멈춥니다.
- 멈춘 작업은 **[▶ 시작]** 을 다시 누르면 **이어서** 합니다. 처음부터 다시 하지 않습니다.
- 한 단계가 끝나면 다음 단계로 갈지 묻습니다. **[예, 바로 진행]** 을 누르면 됩니다.

📘 버튼 하나하나의 설명은 [사용 설명서](docs/MANUAL.md)에 있습니다.

---

## 옵시디언 연결하기

[옵시디언(Obsidian)](https://obsidian.md/download)은 요약 노트를 서로 이어서 보여 주는 무료 메모 앱입니다. 연결해 두면 요약 노트와 도식을 옵시디언에서 바로 볼 수 있습니다. **쓰지 않으셔도 됩니다.** 그때는 Word나 한글 문서로 받으세요.

1. 앱의 **⚙️ 설정** 에서 **[Obsidian 보관함 설정]** 을 누릅니다.

   <img src="docs/img/obsidian/ko-1-settings.png" width="560" alt="설정 화면 — Obsidian 보관함 설정 단추">

2. 노트를 모아 둘 폴더(보관함)를 정합니다. 옵시디언을 이미 쓰고 있으면 목록에서 보관함을 고르고 **[이 보관함 사용]** 을 누르세요. 처음이면 **[폴더 찾아보기]** 로 폴더를 고릅니다. 그다음 **[저장하고 적용]** 을 누릅니다.

   <img src="docs/img/obsidian/ko-2-folder.png" width="560" alt="보관함 설정 화면 — 폴더 찾아보기와 저장하고 적용">

3. 옵시디언을 켭니다. 아래 화면이 나오면 **보관함 폴더 열기** 옆의 **[열기]** 를 누르고 2번에서 고른 폴더를 선택합니다. 다른 보관함이 먼저 열리면 왼쪽 아래의 보관함 이름을 눌러 바꿀 수 있습니다.

   <img src="docs/img/obsidian/ko-3-obsidian-open.png" width="480" alt="옵시디언 첫 화면 — 보관함 폴더 열기">

4. 앱의 📖 **문서출력** 에서 **Obsidian** 스위치를 켜고, 요약한 책을 골라 **[시작]** 을 누릅니다.

   <img src="docs/img/obsidian/ko-4-export.png" width="560" alt="문서출력 화면 — Obsidian 스위치">

5. 옵시디언에 노트가 나타납니다. 앞쪽에 책 전체를 담은 **«전체 내용 흐름도»**가, 장마다 **«1장 내용 흐름도»** 같은 그림이 들어 있습니다. Word·한글 문서에도 똑같은 그림이 들어갑니다. 그림 대신 `![[…]]` 같은 글자가 보이면 `Ctrl+E`(맥은 `⌘E`)를 눌러 읽기 보기로 바꾸세요.

   <img src="docs/img/obsidian/ko-5-note.png" width="600" alt="옵시디언에서 본 요약 노트와 도식">

> ⚠️ 같은 책을 다시 내보내면 그 책의 노트를 **새로 만듭니다.** 옵시디언에서 직접 고친 내용이 있으면 먼저 다른 곳에 복사해 두세요.

---

## 결과 파일은 어디에?

**문서** 폴더 안의 **My Bookshelf** 폴더에 저장됩니다.

| 폴더 | 들어 있는 것 |
|---|---|
| `3_챕터/책이름/` | 장별 원문 · 번역본 · 요약 |
| `5_위키문서(DOCX)/` | Word 문서 |
| `5_위키문서(HWPX)/` | 한글 문서 |
| `5_전자책(EPUB)/` | 전자책 |

Obsidian 위키 노트는 설정에서 고른 **옵시디언 보관함(Vault)** 폴더에 저장됩니다. 문서출력 화면의 **[폴더 열기]** 버튼으로 바로 열 수 있습니다.

---

## 자주 묻는 질문 · 문제 해결

**Q. «사용 가능한 AI가 없습니다» 라고 나와요.**
[AI 연결하기](#ai-연결하기)를 다시 따라 해 주세요. 구독 계정이라면 **[다시 확인]** 을 눌러 보세요.

**Q. 앱 창이 하얗게 비어 있어요. (Windows)**
앱 화면을 그리는 Microsoft WebView2 가 없는 경우입니다. 새 판(v1.5.0 이후)은 설치할 때 자동으로 넣어 주고, 그래도 없으면 **기본 브라우저로 앱을 엽니다.** 안내 창에 나온 주소로 [WebView2](https://go.microsoft.com/fwlink/p/?LinkId=2124703)를 설치하면 다음부터 앱 창으로 열립니다.

**Q. 새 판으로 올리고 싶어요.**
**⚙️ 설정 → 업데이트 확인** 을 누르면 됩니다. (아주 옛 판 v1.2.33 이전이라면 위 버튼으로 새 설치 파일을 받아 설치하세요.)

**Q. 업데이트했는데 예전 화면이 보여요.**
앱을 완전히 닫았다가 다시 여세요. 그래도 그대로면 시작 메뉴의 **«Stop My Bookshelf»** 를 누른 뒤 다시 여세요.

**Q. 스캔한 PDF도 되나요?**
글자 인식(OCR)이 된 스캔본은 됩니다. 글자가 이상하게 나오면 텍스트 변환 화면의 **«🔬 본문 품질 검사»** 를 눌러 AI로 다시 읽게 하세요(쪽수에 따라 몇 분~수십 분). 글자 인식이 전혀 안 된 스캔본(그림뿐인 PDF)은 *«OCR 사전 처리가 필요합니다»* 라고 알리고 건너뜁니다 — 다른 프로그램으로 OCR을 먼저 해서 넣어 주세요.

**Q. (맥) 앱 안에서 «업데이트 확인» 을 눌러도 판이 안 올라가요.**
v1.2.74 이전 `.pkg` 로 설치한 경우입니다. 터미널에서 아래를 한 번만 실행하거나, 최신 `.pkg` 로 다시 설치하세요.
```
sudo chown -R "$(whoami):staff" /Applications/MyBookshelf.app
```

**Q. 문제가 생겼을 때 어디를 보면 되나요?**
- Windows: `C:\Users\<사용자>\AppData\Local\My Bookshelf` 폴더의 `install.log`(설치), `launch-error.log`(실행)
- macOS: `~/Library/Application Support/MyBookshelf/` 폴더의 `install.log`, `app.log`

---

## 꼭 알아 두실 점 (저작권·개인정보)

- 이 프로그램은 **내가 이용할 권리가 있는 문서**를 **개인적으로** 읽기 쉽게 바꾸는 도구입니다. 만든 번역본·요약·전자책을 **다른 사람에게 나누거나 배포할 권리가 생기지는 않습니다.**
- **전자책(EPUB)에는 요약이 아니라 원문 전체**가 들어갑니다. 개인적인 용도로만 쓰세요.
- AI를 쓰면 문서 내용이 **외부 AI 서비스로 전송**됩니다. 민감한 개인정보나 공개되지 않은 원고는 넣지 마세요.
- AI가 만든 번역·요약·도식은 **틀릴 수 있습니다.** 인용하거나 제출하기 전에는 반드시 원문과 대조해 확인하세요.

<details>
<summary><b>저작권 및 면책 전문</b></summary>

**My Bookshelf** — © 2026 Brightinyou. 개인·비상업 연구 보조 용도로 제공됩니다.

**프로그램에 대하여**
- 이 프로그램의 저작권은 Brightinyou에게 있습니다. 개인적·학술적 용도로 사용·복제할 수 있으나, Brightinyou의 서면 동의 없이 재판매하거나 상업적으로 배포할 수 없습니다.
- 프로그램은 "있는 그대로(as-is)" 제공되며, 특정 목적 적합성이나 무결성을 보증하지 않습니다. 사용으로 인한 데이터 손실·손해에 대해 Brightinyou는 책임지지 않습니다.

**이용자 문서·생성 결과에 대하여**
- 이 프로그램은 **이용자가 이미 적법하게 이용할 권한을 가진 문서**를 변환·번역·요약하기 위한 개인용 도구입니다. 이 프로그램을 사용한다고 해서 원래 없던 권한이 생기지는 않으며, 생성된 EPUB·번역본·요약본을 제3자에게 배포·공유할 권한도 부여되지 않습니다. 어디까지 허용되는지는 나라와 그 문서를 얻은 경위에 따라 다릅니다.
- 원문 문서의 저작권·번역권·요약·재배포 가능 여부는 이용자 본인의 책임으로 확인해야 합니다. 이 프로그램은 법률·출판·학술 제출 요건을 자동 판정하지 않습니다.
- AI API 또는 CLI 도구를 활성화하면 문서의 일부 또는 전체가 외부 AI 서비스로 전송됩니다. 민감정보, 비공개 원고, 배포 권한이 불명확한 자료는 넣지 마세요.
- 생성된 번역·요약·위키 노트의 정확성·완전성은 보장되지 않습니다. 출판·제출·인용·대외 배포 전에는 반드시 원문과 결과물을 직접 대조해 검토하세요.

</details>

---

## 고급 · 개발자용

아래는 몰라도 앱을 쓰는 데 지장이 없습니다.

<details>
<summary><b>⚡ 명령 한 줄로 설치하기 (PowerShell·터미널이 익숙한 분)</b></summary>

**Windows (PowerShell)**
```powershell
irm https://github.com/Brightinyou/my-bookshelf/releases/latest/download/install-mybookshelf.ps1 -OutFile install-mybookshelf.ps1
powershell -ExecutionPolicy Bypass -File .\install-mybookshelf.ps1 -AI codex -Launch
```
`-AI codex`(기본) · `-AI claude` · `-AI both` · `-AI none` · `-NoLogin` · `-Obsidian` · `-TargetLang en` 을 쓸 수 있습니다.

**macOS (터미널)**
```bash
curl -fsSL https://github.com/Brightinyou/my-bookshelf/releases/latest/download/install-mybookshelf.sh -o install-mybookshelf.sh
bash install-mybookshelf.sh --ai codex --launch
```
`--ai codex`(기본) · `--ai claude` · `--ai both` · `--ai none` · `--obsidian` · `--target-lang en` 은 `bash install-mybookshelf.sh --help` 에서 볼 수 있습니다. 이 방법은 macOS 보안 경고를 만나지 않습니다.

</details>

<details>
<summary><b>🌐 화면 언어와 번역 언어</b></summary>

- `⚙️ 설정 → 언어` 는 **화면에 보이는 글자**의 언어(한국어/English)만 바꿉니다.
- 번역 결과의 언어는 `⚙️ 설정 → 🎯 번역 도착언어` 에서 따로 고릅니다. 번역본·요약·위키 노트에 함께 적용됩니다.
- 이미 만든 번역·요약은 도착언어를 바꿔도 자동으로 바뀌지 않습니다. 결과 파일을 지운 뒤 다시 실행하세요.

</details>

<details>
<summary><b>📂 데이터 폴더 전체 구조</b></summary>

설치 언어에 따라 폴더 이름이 한글/영문입니다.

```
0_업로드대기/            업로드·다운로드 대기 (처리 전)
1_원본PDF/               원본 PDF 보관
2_변환TXT/               변환된 TXT (완료/ = 분할 끝난 원본 보관)
3_챕터/<책>/              챕터·번역(_ko 등)·대역(_bilingual)·요약(_wiki.md)·전체요약
5_전자책(EPUB)/          EPUB (본문 전체)
5_위키문서(DOCX)/        Word 문서
5_위키문서(HWPX)/        한글 문서
실패/, 로그/              실패 파일·로그
```

설정은 `~/.config/mybookshelf/` 에 저장됩니다.

</details>

<details>
<summary><b>📖 용어집 — 요약 노트의 «한글(원어)» 표기 통일</b></summary>

용어집은 보관함의 `_glossary.json` 에 저장되어, 보관함을 여러 기기에서 공유하면 함께 따라갑니다.

```
Windows   glossary.bat            현황  /  --apply 수정  /  --check 사전 대조
macOS     cd core && python3 -m services.glossary          (--apply 로 수정)
          cd core && python3 -m services.termcheck         (사전 대조)
```

- `--apply` 는 보관함을 통째로 백업한 뒤 고칩니다. 손대는 범위는 **«## 핵심 키워드» 구획의 대소문자·공백 차이뿐**입니다.
- 원어 자체가 다른 것(`책임` → responsibility / responsabilité / Verantwortung)은 자동으로 손대지 않고 검토 목록으로만 보여 줍니다.
- `termcheck` 가 못 찾은 용어는 «미확인»이지 «오류»가 아닙니다.

</details>

<details>
<summary><b>🛠 개발자용 — 코드 구조와 빌드</b></summary>

```
core/                앱 핵심 코드
  pipeline_app.py    Streamlit UI (전 단계)
  desktop.py         앱 창(PyWebView) 실행기
  services/          처리 로직 (convert/translate/chapters/wiki/i18n …)
  chapter_wiki.py    챕터 분할 + 요약 생성
  llm_providers.py   AI 공급자 (Gemini/OpenAI/Anthropic/Claude CLI/Codex CLI) · 구독 CLI 이어받기
dev/                 빌드 스크립트 (build_mac_app.sh, bump_version.py …)
dev/installer/       Windows 설치 스크립트(MyBookshelf.iss) · 런타임/WebView2 준비 스크립트
```

- Windows 배포본: `.github/workflows/build-windows.yml` — 파이썬 런타임(`fetch-runtime.ps1`)과 WebView2 부트스트래퍼(`fetch-webview2.ps1`)를 받아 `Setup.exe` 로 묶습니다. 태그 푸시 때 릴리스에 첨부됩니다.
- macOS 빌드: `dev/build_mac_app.sh` → `.app`, `dev/build_mac_pkg.sh` → `MyBookshelf.pkg`
- macOS 설치 자동화: `dev/installer/mac_postinstall.sh` (파이썬·venv)
- 무인 설치 스크립트: `install-mybookshelf.sh` (macOS) · `install-mybookshelf.ps1` (Windows)
- 개발 실행: `streamlit run core/pipeline_app.py`
- 테스트: `PYTHONPATH=core python -m unittest discover -s core/tests`

</details>
