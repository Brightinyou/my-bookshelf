# My Bookshelf

**Put in a book, paper or manuscript — it translates and summarizes it into easy-to-read notes and e-books.**

Feed it PDF, Word (.docx), Hangul (.hwp/.hwpx) or text (.txt) files → get **summary notes (Obsidian wiki) · Word documents · Hangul documents · e-books (EPUB)**.

[![Download for Windows](https://img.shields.io/badge/Windows-Setup.exe-0078D4?style=for-the-badge&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI%2BPHBhdGggZmlsbD0iI2ZmZiIgZD0iTTMgM2g4LjJ2OC4ySDNWM3ptOS44IDBIMjF2OC4yaC04LjJWM3pNMyAxMi44aDguMlYyMUgzdi04LjJ6bTkuOCAwSDIxVjIxaC04LjJ2LTguMnoiLz48L3N2Zz4K)](https://github.com/Brightinyou/my-bookshelf/releases/latest/download/Setup.exe)
[![Download for macOS](https://img.shields.io/badge/macOS-.pkg-000000?style=for-the-badge&logo=apple&logoColor=white)](https://github.com/Brightinyou/my-bookshelf/releases/latest/download/MyBookshelf.pkg)

> 🖼️ **Installation in pictures: [Windows](docs/INSTALL-windows.en.md) · [macOS](docs/INSTALL-mac.en.md)**
>
> 🇰🇷 한국어: [README.md](README.md) · 📘 Every screen in detail: [User manual](docs/MANUAL.en.md)

---

## How it works (at a glance)

```
① Install  →  ② Connect an AI  →  ③ Add files  →  ④ Get the results
```

1. Use the buttons above to **download and install**. (See [Install](#install))
2. The first time you open the app, follow the **«AI connection»** guide. (See [Connect an AI](#connect-an-ai))
3. On the **Text** screen, drag your files in and press **[▶ Start]**.
4. After each step the app **asks whether to go on to the next one.** Keep pressing **[Yes, proceed now]** and your result files are made at the end.

---

## Contents

1. [Install](#install) — [Windows](#windows) · [macOS](#macos)
2. [Connect an AI](#connect-an-ai)
3. [Use the app](#use-the-app)
4. [Connect Obsidian](#connect-obsidian)
5. [Where are my results?](#where-are-my-results)
6. [FAQ and troubleshooting](#faq-and-troubleshooting)
7. [Please note (copyright and privacy)](#please-note-copyright-and-privacy)
8. [Advanced and developers](#advanced-and-developers)

---

## Install

<a id="windows"></a>

### <img src="docs/img/windows.svg" width="15" align="top" alt="Windows"> Windows

📄 This part on its own page: [Install on Windows](docs/INSTALL-windows.en.md)

**1. Download the installer**

Click [**Download Setup.exe ⬇️**](https://github.com/Brightinyou/my-bookshelf/releases/latest/download/Setup.exe) (about 100 MB). When it finishes, `Setup.exe` appears at the top right of the browser. Click it to run it.

<img src="docs/img/install/win-ko-0-download.png" width="324" alt="Setup.exe in the browser's download list">

> If the list has gone, double-click `Setup.exe` in your **Downloads** folder.

> If your browser blocks the download, open the [release page](https://github.com/Brightinyou/my-bookshelf/releases/latest), get `MyBookshelf-Setup-v….zip` under **Assets**, and unzip it. It contains the same `Setup.exe`.

**2. The blue warning — [More info] → [Run anyway]**

A blue window (*"Windows protected your PC"*) appears. It shows up because the app comes from an individual developer. At first only **[Don't run]** is offered. Click the **More info** text. (The pictures of this window were taken on a Korean PC; the layout is the same.)

<img src="docs/img/install/win-ko-0a-smartscreen.png" width="400" alt="Windows protected your PC — More info">

A **[Run anyway]** button now appears. Click it.

<img src="docs/img/install/win-ko-0b-smartscreen-run.png" width="400" alt="Windows protected your PC — Run anyway">

**3. Choose a language**

Pick **English** and click **[OK]**.

<img src="docs/img/install/win-en-1-language.png" width="358" alt="Setup language dialog">

**4. Destination — just click [Next]**

Leave everything as it is and click **[Next]**.

<img src="docs/img/install/win-en-2-folder.png" width="598" alt="Destination location page">

**5. Shortcuts — just click [Next]**

Setup offers to create desktop shortcuts. Leave them as they are and click **[Next]**.

<img src="docs/img/install/win-en-3-options.png" width="598" alt="Additional tasks page">

**6. Click [Install]**

<img src="docs/img/install/win-en-4-ready.png" width="598" alt="Ready to install page">

**7. Wait (1–2 minutes)**

Wait until the green bar fills up. Do not close the window. The bar may seem to pause for a while; that is normal.

<img src="docs/img/install/win-en-5-installing.png" width="598" alt="Installing page">

> You do not need to install Python or anything else. If **Microsoft WebView2** is missing, Setup downloads and installs it on the way (about a minute, needs internet).

**8. Click [Finish]**

Click **[Finish]** and the app opens. From now on, start it from **My Bookshelf** on the desktop or in the Start menu.

<img src="docs/img/install/win-en-6-finish.png" width="598" alt="Setup finished page">

Now go to [connect an AI](#connect-an-ai).

---

<a id="macos"></a>

### <img src="docs/img/apple.svg" width="14" align="top" alt="macOS"> macOS

📄 This part on its own page: [Install on macOS](docs/INSTALL-mac.en.md)

The pictures below were taken on a Mac set to Korean; the English button names are given in the text.

**1. Download the installer**

Click [**Download MyBookshelf.pkg ⬇️**](https://github.com/Brightinyou/my-bookshelf/releases/latest/download/MyBookshelf.pkg). The file is only a few hundred KB; that is expected. It lands in your **Downloads** folder.

**2. Double-click — when the warning appears, click [Done]**

Double-clicking `MyBookshelf.pkg` shows a *"Not Opened"* warning. It appears because the app comes from an individual developer. Click **[Done]** (the lower button).

> ⚠️ Do not click **[Move to Trash]** — that deletes the file.

<img src="docs/img/install/mac-1-warning.png" width="260" alt="macOS security warning">

**3. Click [Open Anyway] in System Settings**

1. Open **Apple menu → System Settings → Privacy & Security**.
2. Scroll to the bottom and find the **Security** section.
3. Next to *"MyBookshelf.pkg was blocked"*, click **[Open Anyway]**.

<img src="docs/img/install/mac-2-open-anyway.png" width="491" alt="Open Anyway button in System Settings">

4. One more confirmation appears. Click **[Open Anyway]** (the middle button) and enter your Mac password (or use Touch ID).

<img src="docs/img/install/mac-2b-confirm.png" width="260" alt="Confirmation dialog — Open Anyway">

> This line only appears right after you have seen the warning in step 2. If it is missing, double-click `MyBookshelf.pkg` again and come back.

> On older macOS (14 or earlier), **control-click → Open → Open** also works instead of the warning steps.

**4. Click [Continue]**

The installer opens. Click **[Continue]**.

<img src="docs/img/install/mac-3-continue.png" width="620" alt="Installer introduction">

**5. Click [Install]**

<img src="docs/img/install/mac-4-install.png" width="620" alt="Installation type page">

**6. Enter your Mac password**

Use Touch ID, or click **[Use Password…]** and enter the password you use to log in to your Mac.

<img src="docs/img/install/mac-5-password.png" width="260" alt="Password prompt">

**7. Done — click [Close]**

When you see *"The installation was successful"*, click **[Close]**. The app opens by itself. A first install may take **a few minutes** while it downloads what it needs, so keep the installer open and wait.

<img src="docs/img/install/mac-6-done.png" width="620" alt="Installation complete">

Later, start **My Bookshelf** from **Launchpad** or the **Applications** folder.

Now go on to [Connect an AI](#connect-an-ai).

---

## Connect an AI

Translation and summaries are done by an AI. The first time you open the app you see the **«AI connection»** guide. Pick **whichever suits you**:

| | Subscription | API key |
|---|---|---|
| **For you if** | you **already subscribe** to ChatGPT Plus/Pro or Claude Pro/Max | you have no subscription and want to **pay only for what you use** |
| **Cost** | no extra charge (included in your plan) | billed by usage |
| **Setup** | the app guides the tool install and sign-in | get a key and paste it |

### Connect with a subscription (recommended)

1. With **Subscription** selected, click **[Open setup window]**.
2. A black window opens. **Type the number** of your subscription and press **Enter**: **1** Claude · **2** Codex (ChatGPT) · **3** both · **4** later

   <img src="docs/img/install/win-ko-8-ai-menu.png" width="600" alt="AI connection setup window — choose a number">

   On a Mac the same choices appear in a **Terminal** window. (The picture is from a Korean install.)
3. The tools you need are installed automatically (1–2 minutes). If it asks *"Install Obsidian too?"* and you are not sure, just press **Enter**.
4. Sign in. Depending on the number you chose, it is one of the two below.
5. When you have signed in, return to the app and click **[Check again]**.

#### If you chose Claude (1)

The Claude sign-in page opens in your browser by itself. Sign in with your usual account and allow the connection when asked.

<img src="docs/img/install/ai-claude-1-login.png" width="560" alt="Claude sign-in page">

#### If you chose ChatGPT / Codex (2)

The black window shows an **address** and a **one-time code** (valid for 15 minutes).

<img src="docs/img/install/ai-codex-1-address-and-code.png" width="720" alt="Codex sign-in instructions — address and one-time code">

1. Open that address (`https://auth.openai.com/codex/device`) in your browser.
2. Sign in with your ChatGPT account.

   <img src="docs/img/install/ai-codex-2-login.png" width="520" alt="ChatGPT (OpenAI) sign-in page">

3. Where it asks for a code, type the **one-time code** from the black window.

> **If the setup window does not open**, expand **«Install Claude yourself (copy commands)»** below the guide. Copy each command with the copy button and paste them one by one into PowerShell (Terminal on a Mac).

> **What about Obsidian?** The setup window asks whether to install Obsidian too. Obsidian is a **free note-taking app** that shows your summary notes linked to one another. You do not need it — you can get your results as Word documents instead, and you can [connect Obsidian](#connect-obsidian) any time.

### Connect with an API key

1. In the «AI connection» guide, choose **API keys**.
2. Pick an AI service (Gemini · OpenAI · Anthropic) and the app shows **where to get a key**. Get one there.
3. Paste the key and click **[Save]**. The key is stored only on this computer.

### To change it later

Go to **⚙️ Settings → AI settings → «AI connection»** and pick the AI and model together in one box. **It applies as soon as you pick it.**

> 💡 **Subscribed to both?** Turn on «When one subscription AI hits its usage limit, continue with the other». If one reaches its limit, the other carries on. The top of the screen then shows `first › second`.

---

## Use the app

Work through the menu at the top from left to right. Add files by **dragging them in or with the file picker**.

| Step | Menu | What it does |
|:---:|---|---|
| 1 | 📄 **Text** | Pulls the text out of your files. Scanned PDFs need a text layer (OCR). |
| 2 | ✂️ **Chapter split** | Splits a book into chapters. |
| 3 | 🌐 **Translation** | Translates foreign-language documents into your target language. Documents already in that language are skipped. |
| 4 | 📝 **Summaries** | Writes a summary note for each chapter, with a **diagram** of its key concepts and argument (can be turned off). |
| 5 | 📖 **Export** | Exports to Word · Hangul · e-book (EPUB) · Obsidian wiki — whichever you turn on. |

- Each step starts with **[▶ Start]**. **[■ Stop]** finishes the item in progress and then stops.
- Press **[▶ Start]** again to **pick up where you left off** — it does not start over.
- When a step finishes, the app asks about the next one. Just click **[Yes, proceed now]**.

📘 Every button is explained in the [user manual](docs/MANUAL.en.md).

---

## Connect Obsidian

[Obsidian](https://obsidian.md/download) is a free note-taking app that shows your summary notes linked to one another. Once connected, you can read the notes and their diagrams there. **It is optional.** Without it, get your results as Word or Hangul documents.

1. In the app, open **⚙️ Settings** and click **[Obsidian vault settings]**.

   <img src="docs/img/obsidian/en-1-settings.png" width="560" alt="Settings — the Obsidian vault settings button">

2. Choose the folder (vault) that will hold your notes. If you already use Obsidian, pick a vault from the list and click **[Use this vault]**. If not, click **[Browse for a folder]** and choose one. Then click **[Save and apply]**.

   <img src="docs/img/obsidian/en-2-folder.png" width="560" alt="Vault settings — Browse for a folder, Save and apply">

3. Start Obsidian. If you see the screen below, click **[Open]** next to *Open folder as vault* and choose the folder from step 2. If another vault opens first, click the vault name at the bottom left to switch.

   <img src="docs/img/obsidian/en-3-obsidian-open.png" width="480" alt="Obsidian start screen — Open folder as vault">

4. In the app, open 📖 **Export**, turn on the **Obsidian** switch, pick a summarized book and click **[Start]**.

   <img src="docs/img/obsidian/en-4-export.png" width="560" alt="Export screen — the Obsidian switch">

5. The note appears in Obsidian, with one picture of the whole book at the front and a **“Chapter 1: Flow of Ideas”** picture for each chapter. Word and Hangul documents carry the same picture. (The sample note in the picture is in Korean.) If you see text such as `![[…]]` instead of a picture, press `Ctrl+E` (`⌘E` on a Mac) to switch to reading view.

   <img src="docs/img/obsidian/en-5-note.png" width="600" alt="A summary note with its diagram in Obsidian">

> ⚠️ Exporting the same book again **recreates** its notes. If you edited them in Obsidian, copy your changes elsewhere first.

---

## Where are my results?

In the **My Bookshelf** folder inside your **Documents** folder.

| Folder | Contents |
|---|---|
| `3_Chapters/<book>/` | chapters, translations and summaries |
| `5_위키문서(DOCX)/` | Word documents |
| `5_위키문서(HWPX)/` | Hangul documents |
| `5_전자책(EPUB)/` | e-books |

> The Word, Hangul and EPUB folders keep their Korean names even when the app is in English.

Obsidian wiki notes go to the **Obsidian vault** folder chosen in Settings. The **[Open folder]** buttons on the Export screen open these folders directly.

---

## FAQ and troubleshooting

**Q. It says «No AI available».**
Go through [Connect an AI](#connect-an-ai) again. If you use a subscription, try **[Check again]**.

**Q. The app window is completely blank. (Windows)**
Microsoft WebView2, which draws the app window, is missing. Recent versions (v1.5.0 and later) install it during setup, and if it is still missing the app **opens in your default browser** instead. Install [WebView2](https://go.microsoft.com/fwlink/p/?LinkId=2124703) from the address in the notice and the app window works from the next start.

**Q. How do I update?**
Click **⚙️ Settings → Check for updates**. (On a very old version, before v1.2.33, download the new installer with the button above instead.)

**Q. I updated but still see the old screen.**
Close the app completely and open it again. If nothing changes, click **«Stop My Bookshelf»** in the Start menu and open the app again.

**Q. Do scanned PDFs work?**
Scans that already have a text layer (OCR) work. If the text comes out garbled, use **«🔬 Text quality check»** on the Text screen to have the AI re-read it (a few minutes to tens of minutes, depending on the page count). A scan with no text layer at all (images only) is skipped with an *“OCR preprocessing required”* notice — run OCR on it with another tool first.

**Q. (Mac) «Check for updates» does not update the app.**
This happens if you installed with a `.pkg` older than v1.2.74. Run this once in Terminal, or reinstall with the latest `.pkg`:
```
sudo chown -R "$(whoami):staff" /Applications/MyBookshelf.app
```

**Q. Where can I look when something goes wrong?**
- Windows: `install.log` (install) and `launch-error.log` (startup) in `C:\Users\<you>\AppData\Local\My Bookshelf`
- macOS: `install.log` and `app.log` in `~/Library/Application Support/MyBookshelf/`

---

## Please note (copyright and privacy)

- This program turns documents **you have the right to use** into easier reading **for your own use**. It gives you **no right to share or distribute** the translations, summaries or e-books it makes.
- **An EPUB contains the full original text**, not a summary. Keep it for personal use.
- When you use an AI, the document's content is **sent to an external AI service**. Do not put in sensitive personal data or unpublished manuscripts.
- AI translations, summaries and diagrams **can be wrong.** Check them against the original before quoting or submitting them.

<details>
<summary><b>Full copyright and disclaimer</b></summary>

**My Bookshelf** — © 2026 Brightinyou. Provided for personal, non-commercial research use.

**About the program**
- Copyright in this program belongs to Brightinyou. You may use and copy it for personal and academic purposes, but you may not resell or commercially distribute it without Brightinyou's written consent.
- The program is provided "as-is", with no warranty of fitness for a particular purpose or integrity. Brightinyou is not liable for any data loss or damage from its use.

**About your documents and generated output**
- This is a personal tool for converting, translating, and summarizing documents **you already have the right to use**. Using it does not grant you any right you did not already have, and it does not authorize you to distribute or share the resulting EPUB, translation, or summary with third parties. What is permitted varies by country and by how you obtained the document. In particular, there is no general "personal copying" exemption in every jurisdiction — do not assume that private use is automatically lawful where you live.
- You are responsible for confirming the source document's copyright, translation, summary and redistribution rights. This program does not automatically judge legal, publishing or academic-submission requirements.
- Enabling an AI API or CLI tool sends part or all of your document to an external AI service. Do not input sensitive data, unpublished manuscripts, or material whose distribution rights are unclear.
- Accuracy and completeness of generated translations, summaries and Wiki notes are not guaranteed. Always compare against the source before publishing, submitting, citing or distributing.

</details>

---

## Advanced and developers

You do not need anything below to use the app.

<details>
<summary><b>⚡ Install with one command (for PowerShell / Terminal users)</b></summary>

**Windows (PowerShell)**
```powershell
irm https://github.com/Brightinyou/my-bookshelf/releases/latest/download/install-mybookshelf.ps1 -OutFile install-mybookshelf.ps1
powershell -ExecutionPolicy Bypass -File .\install-mybookshelf.ps1 -AI codex -Launch
```
Options: `-AI codex` (default) · `-AI claude` · `-AI both` · `-AI none` · `-NoLogin` · `-Obsidian` · `-TargetLang en`.

**macOS (Terminal)**
```bash
curl -fsSL https://github.com/Brightinyou/my-bookshelf/releases/latest/download/install-mybookshelf.sh -o install-mybookshelf.sh
bash install-mybookshelf.sh --ai codex --launch
```
`--ai codex` (default) · `--ai claude` · `--ai both` · `--ai none` · `--obsidian` · `--target-lang en` — see `bash install-mybookshelf.sh --help`. This way skips the macOS security warning.

</details>

<details>
<summary><b>🌐 Screen language and translation language</b></summary>

- The language setting in `⚙️ Settings` changes only the **text on screen** (한국어/English).
- The language translations are written in is chosen separately in `⚙️ Settings → 🎯 Target language`. It applies to translations, summaries and wiki notes.
- Existing translations and summaries are not converted when you change the target language. Delete the result files and run again.

</details>

<details>
<summary><b>📂 Full data folder layout</b></summary>

Folder names are Korean or English depending on the install language (English shown).

```
0_Inbox/                 uploads and downloads waiting to be processed
1_PDF_Originals/         original PDFs
2_Converted_TXT/         converted TXT (Done/ = originals already split)
3_Chapters/<book>/        chapters · translations (_ko etc.) · bilingual (_bilingual) · summaries (_wiki.md) · overview
5_전자책(EPUB)/          EPUB (full text)
5_위키문서(DOCX)/        Word documents
5_위키문서(HWPX)/        Hangul documents
Failed/, Logs/           failed files and logs
```

Settings are stored in `~/.config/mybookshelf/`.

</details>

<details>
<summary><b>📖 Glossary — unify «Korean (original)» terms in summary notes</b></summary>

The glossary is stored as `_glossary.json` in the vault, so it follows the vault if you share it across devices.

```
Windows   glossary.bat            status  /  --apply to fix  /  --check dictionary lookup
macOS     cd core && python3 -m services.glossary          (--apply to fix)
          cd core && python3 -m services.termcheck         (dictionary lookup)
```

- `--apply` backs up the whole vault first. It only touches **case and spacing differences in the «## 핵심 키워드» (key terms) section**.
- Terms whose original differs (`책임` → responsibility / responsabilité / Verantwortung) are never changed automatically; they are only listed for review.
- A term `termcheck` cannot find is «unconfirmed», not «wrong».

</details>

<details>
<summary><b>🛠 For developers — code layout and builds</b></summary>

```
core/                app core
  pipeline_app.py    Streamlit UI (all stages)
  desktop.py         app window (PyWebView) launcher
  services/          processing logic (convert/translate/chapters/wiki/i18n …)
  chapter_wiki.py    chapter split + summary generation
  llm_providers.py   AI providers (Gemini/OpenAI/Anthropic/Claude CLI/Codex CLI) · subscription CLI takeover
dev/                 build scripts (build_mac_app.sh, bump_version.py …)
dev/installer/       Windows installer (MyBookshelf.iss) · runtime / WebView2 fetch scripts
```

- Windows build: `.github/workflows/build-windows.yml` — fetches the Python runtime (`fetch-runtime.ps1`) and the WebView2 bootstrapper (`fetch-webview2.ps1`) and packs them into `Setup.exe`, attached to the release on tag push.
- macOS build: `dev/build_mac_app.sh` → `.app`, `dev/build_mac_pkg.sh` → `MyBookshelf.pkg`
- macOS install automation: `dev/installer/mac_postinstall.sh` (Python · venv)
- Unattended install scripts: `install-mybookshelf.sh` (macOS) · `install-mybookshelf.ps1` (Windows)
- Run from source: `streamlit run core/pipeline_app.py`
- Tests: `PYTHONPATH=core python -m unittest discover -s core/tests`

</details>
