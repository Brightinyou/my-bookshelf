# My Bookshelf — Install on Windows

Follow the screens in order. The **red box** shows where to click.

> 🍎 On a Mac? [Install on macOS](INSTALL-mac.en.md) · 🇰🇷 한국어: [INSTALL-windows.md](INSTALL-windows.md) · Back to the [README](../README.en.md)

---

## Install on Windows

### 1. Download the installer

Click [**Download Setup.exe ⬇️**](https://github.com/Brightinyou/my-bookshelf/releases/latest/download/Setup.exe) (about 100 MB). When it finishes, `Setup.exe` appears at the top right of the browser. Click it to run it.

<img src="img/install/win-ko-0-download.png" width="324" alt="Setup.exe in the browser's download list">

> If the list has gone, double-click `Setup.exe` in your **Downloads** folder.

### 2. The blue warning — [More info] → [Run anyway]

A blue window (*"Windows protected your PC"*) appears. It shows up because the app comes from an individual developer. At first only **[Don't run]** is offered. Click the **More info** text. (The pictures of this window were taken on a Korean PC; the layout is the same.)

<img src="img/install/win-ko-0a-smartscreen.png" width="400" alt="Windows protected your PC — More info">

A **[Run anyway]** button now appears. Click it.

<img src="img/install/win-ko-0b-smartscreen-run.png" width="400" alt="Windows protected your PC — Run anyway">

### 3. Choose a language

Pick **English** and click **[OK]**.

<img src="img/install/win-en-1-language.png" width="358" alt="Setup language dialog">

### 4. Destination — just click [Next]

Leave everything as it is and click **[Next]**.

<img src="img/install/win-en-2-folder.png" width="598" alt="Destination location page">

### 5. Shortcuts — just click [Next]

Setup offers to create desktop shortcuts. Leave them as they are and click **[Next]**.

<img src="img/install/win-en-3-options.png" width="598" alt="Additional tasks page">

### 6. Click [Install]

<img src="img/install/win-en-4-ready.png" width="598" alt="Ready to install page">

### 7. Wait (1–2 minutes)

Wait until the green bar fills up. Do not close the window. The bar may seem to pause for a while; that is normal.

<img src="img/install/win-en-5-installing.png" width="598" alt="Installing page">

### 8. Click [Finish]

Click **[Finish]** and the app opens. From now on, start it from **My Bookshelf** on the desktop or in the Start menu.

<img src="img/install/win-en-6-finish.png" width="598" alt="Setup finished page">

Now go to [connect an AI](#after-installing--connect-an-ai).

---

## After installing — connect an AI

The first time the app opens you see the screen below. Translation and summaries are done by an AI, so connect one once.

<img src="img/install/win-en-7-ai.png" width="466" alt="AI connection screen on first launch">

**If you subscribe to ChatGPT or Claude**

1. With **Subscription** selected, click **[Open setup window]**.
2. A black window opens. **Type the number** of your subscription and press **Enter**: **1** Claude · **2** Codex (ChatGPT) · **3** both · **4** later

   <img src="img/install/win-ko-8-ai-menu.png" width="600" alt="AI connection setup window — choose a number">

   On a Mac the same choices appear in a **Terminal** window. (The picture is from a Korean install.)
3. The tools you need are installed automatically (1–2 minutes). If it asks *"Install Obsidian too?"* and you are not sure, just press **Enter**.
4. Sign in. Depending on the number you chose, it is one of the two below.
5. When you have signed in, return to the app and click **[Check again]**.

#### If you chose Claude (1)

The Claude sign-in page opens in your browser by itself. Sign in with your usual account and allow the connection when asked.

<img src="img/install/ai-claude-1-login.png" width="560" alt="Claude sign-in page">

#### If you chose ChatGPT / Codex (2)

The black window shows an **address** and a **one-time code** (valid for 15 minutes).

<img src="img/install/ai-codex-1-address-and-code.png" width="720" alt="Codex sign-in instructions — address and one-time code">

1. Open that address (`https://auth.openai.com/codex/device`) in your browser.
2. Sign in with your ChatGPT account.

   <img src="img/install/ai-codex-2-login.png" width="520" alt="ChatGPT (OpenAI) sign-in page">

3. Where it asks for a code, type the **one-time code** from the black window.

**If you have no subscription**, choose **API keys**, get a key from the address shown, paste it and click **[Save]**.

More detail is in [“Connect an AI” in the README](../README.en.md#connect-an-ai).
