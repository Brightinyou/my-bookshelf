# My Bookshelf — Windows에 설치하기

화면 그림을 보면서 차례대로 따라 하시면 됩니다. **빨간 네모**가 눌러야 할 곳입니다.

> 🍎 맥을 쓰신다면: [macOS에 설치하기](INSTALL-mac.md) · 🇬🇧 English: [INSTALL-windows.en.md](INSTALL-windows.en.md) · 처음으로: [README](../README.md)

---

## Windows에 설치하기

### 1. 설치 파일 내려받기

[**Setup.exe 내려받기 ⬇️**](https://github.com/Brightinyou/my-bookshelf/releases/latest/download/Setup.exe) 를 누릅니다 (약 100MB). 다 받으면 브라우저 오른쪽 위에 `Setup.exe` 가 나타납니다. 그것을 누르면 실행됩니다.

<img src="img/install/win-ko-0-download.png" width="324" alt="브라우저의 내려받기 목록에 나타난 Setup.exe">

> 목록이 사라졌으면 **다운로드** 폴더에서 `Setup.exe` 를 더블클릭하세요.

### 2. 파란 경고 창 — [추가 정보] → [실행]

파란 창(*"Windows의 PC 보호"*)이 뜹니다. 개인이 만든 프로그램이라 뜨는 안내입니다. 처음에는 **[실행 안 함]** 단추만 보입니다. 창 안의 **[추가 정보]** 글자를 누릅니다.

<img src="img/install/win-ko-0a-smartscreen.png" width="400" alt="Windows의 PC 보호 창 — 추가 정보">

그러면 **[실행]** 단추가 새로 나타납니다. **[실행]** 을 누릅니다.

<img src="img/install/win-ko-0b-smartscreen-run.png" width="400" alt="Windows의 PC 보호 창 — 실행">

### 3. 언어 고르기

목록에서 **한국어**를 고르고 **[OK]** 를 누릅니다.

<img src="img/install/win-ko-1-language.png" width="358" alt="설치 언어 고르는 창">

### 4. 설치할 곳 — 그대로 [다음]

아무것도 바꾸지 않고 **[다음]** 을 누릅니다.

<img src="img/install/win-ko-2-folder.png" width="598" alt="설치 위치 화면">

### 5. 바로 가기 — 그대로 [다음]

바탕화면에 바로 가기를 만들지 묻습니다. 그대로 두고 **[다음]** 을 누릅니다.

<img src="img/install/win-ko-3-options.png" width="598" alt="추가 작업 선택 화면">

### 6. [설치] 누르기

<img src="img/install/win-ko-4-ready.png" width="598" alt="설치 준비 완료 화면">

### 7. 기다리기 (1~2분)

초록 막대가 끝까지 찰 때까지 기다립니다. 창을 닫지 마세요. 막대가 잠시 멈춘 것처럼 보여도 정상입니다.

<img src="img/install/win-ko-5-installing.png" width="598" alt="설치 중 화면">

### 8. [마침] 누르기

**[마침]** 을 누르면 앱이 열립니다. 다음부터는 **바탕화면이나 시작 메뉴의 «My Bookshelf»** 를 누르세요.

<img src="img/install/win-ko-6-finish.png" width="598" alt="설치 완료 화면">

이제 [AI 연결하기](#설치-뒤--ai-연결하기)로 넘어가세요.

---

## 설치 뒤 — AI 연결하기

앱이 처음 열리면 아래 화면이 나옵니다. 번역과 요약은 AI가 하므로 한 번 연결해 주어야 합니다.

<img src="img/install/win-ko-7-ai.png" width="466" alt="앱을 처음 열었을 때의 AI 연결 화면">

**ChatGPT나 Claude를 구독 중이라면**

1. **구독 계정** 이 골라진 채로 **[설정 창 열기]** 를 누릅니다.
2. 검은 창이 새로 뜹니다. 쓰는 구독의 **번호를 누르고 Enter** 를 칩니다: **1** Claude · **2** Codex(ChatGPT) · **3** 둘 다 · **4** 나중에

   <img src="img/install/win-ko-8-ai-menu.png" width="600" alt="AI 연결 설정 창 — 번호 고르기">

   맥에서는 같은 내용이 **터미널** 창으로 뜹니다.
3. 필요한 도구를 자동으로 설치합니다(1~2분). 도중에 *"옵시디언도 설치할까요?"* 라고 물으면, 잘 모르겠으면 그냥 **Enter** 를 칩니다.
4. 로그인합니다. 고른 번호에 따라 아래 둘 중 하나입니다.
5. 로그인을 마쳤으면 앱으로 돌아와 **[다시 확인]** 을 누릅니다.

#### Claude를 골랐다면 (1번)

브라우저에 Claude 로그인 화면이 저절로 열립니다. 평소 쓰는 계정으로 로그인하고, 연결을 허락할지 물으면 허락합니다.

<img src="img/install/ai-claude-1-login.png" width="560" alt="Claude 로그인 화면">

#### ChatGPT(Codex)를 골랐다면 (2번)

검은 창에 **주소**와 **일회용 코드**가 나옵니다(코드는 15분 동안만 쓸 수 있습니다).

<img src="img/install/ai-codex-1-address-and-code.png" width="720" alt="Codex 로그인 안내 — 주소와 일회용 코드">

1. 브라우저에서 그 주소(`https://auth.openai.com/codex/device`)를 엽니다.
2. ChatGPT 계정으로 로그인합니다.

   <img src="img/install/ai-codex-2-login.png" width="520" alt="ChatGPT(OpenAI) 로그인 화면">

3. 코드를 넣으라는 칸에 검은 창에 나온 **일회용 코드**를 그대로 적습니다.

**구독이 없다면** **API 키** 를 고르고, 안내에 나오는 주소에서 키를 받아 붙여 넣은 뒤 **[저장]** 을 누릅니다.

더 자세한 설명은 [README의 «AI 연결하기»](../README.md#ai-연결하기)에 있습니다.
