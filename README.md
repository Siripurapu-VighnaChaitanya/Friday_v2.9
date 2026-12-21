<div align="center">

<img src="assets/friday_logo.png" alt="Friday v2.9 Logo" width="120" />

# ✨ Friday v2.9 — 3D Trilingual AI Voice Assistant

**A smart, voice-controlled Desktop & Web AI assistant with a real-time 3D talking avatar, 2D particle orb HUD, and full support for English, Telugu, and Hindi.**

[![Platform](https://img.shields.io/badge/Windows-Desktop%20Edition-0284C7?style=for-the-badge&logo=windows&logoColor=white)](#-two-editions-desktop-vs-web)
[![Web](https://img.shields.io/badge/Cloud-Web%20Edition-10B981?style=for-the-badge&logo=vercel&logoColor=white)](#-two-editions-desktop-vs-web)
[![AI](https://img.shields.io/badge/LLM-Groq%20Cloud%20AI-F97316?style=for-the-badge)](#-how-commands-work)
[![Languages](https://img.shields.io/badge/Languages-EN%20%7C%20TE%20%7C%20HI-8B5CF6?style=for-the-badge)](#-trilingual-voice-system)
[![3D](https://img.shields.io/badge/UI-Three.js%203D%20%2B%20Canvas-06B6D4?style=for-the-badge&logo=threedotjs&logoColor=white)](#-visual-interface)

---

### 📖 Jump Directly to Full Documentation

| Guide | What You Will Find Inside | Open Link |
| :--- | :--- | :--- |
| 🖥️ **Desktop Command Guide** | Full verified voice commands (EN, TE, HI) for Windows automation & WhatsApp | [**Open `backend/friday_commands.html`**](backend/friday_commands.html) |
| 🌐 **Web Command Guide** | Interactive guide for the browser version & recruiter demo commands | [**Open `web/frontend/friday_commands.html`**](web/frontend/friday_commands.html) |
| 🚀 **Web Deployment Guide** | Step-by-step instructions to run locally or deploy on Vercel & Render | [**Open `web/DEPLOYMENT_GUIDE.md`**](web/DEPLOYMENT_GUIDE.md) |

> *Tip: Open the `.html` command guides directly in Chrome or Edge for a styled dark-mode interactive reference.*

</div>

---

## 🌟 What is Friday v2.9?

Friday combines **fast local Windows controls** with **Cloud AI reasoning (Groq)** and speaks back using **natural neural voices** while animating a live **3D holographic face** (real audio-driven lip-sync + facial expressions).

```mermaid
flowchart LR
    V(["Visitor / User"]) --> D["Desktop Edition (Windows PC)"]
    V --> W["Web Cloud Edition (Browser)"]

    D --> D1["Full Windows App, Website & System Control"]
    D --> D2["Automatic WhatsApp Messaging, Calls & Declines"]
    D --> D3["Screen Vision + Code PDFs on Desktop"]

    W --> W1["Zero-Install 3D Avatar on Phone or Laptop"]
    W --> W2["Recruiter Project Q&A & Portfolio Mode"]
    W --> W3["Live Search, Weather, News, Maps & Code PDFs"]

    style V fill:#6366F1,stroke:#4338CA,color:#FFFFFF
    style D fill:#0284C7,stroke:#0369A1,color:#FFFFFF
    style W fill:#059669,stroke:#047857,color:#FFFFFF
    style D1 fill:#E0F2FE,stroke:#0284C7,color:#0C4A6E
    style D2 fill:#E0F2FE,stroke:#0284C7,color:#0C4A6E
    style D3 fill:#E0F2FE,stroke:#0284C7,color:#0C4A6E
    style W1 fill:#D1FAE5,stroke:#059669,color:#064E3B
    style W2 fill:#D1FAE5,stroke:#059669,color:#064E3B
    style W3 fill:#D1FAE5,stroke:#059669,color:#064E3B
```

---

## 🖥️ Two Editions: Desktop vs Web

| Feature | Windows Desktop (`backend/`) | Web Cloud Edition (`web/`) |
| :--- | :--- | :--- |
| **3D Avatar & Real Lip-Sync** | ✅ PyWebview + `ws://localhost:8765` | ✅ Browser Three.js + FastAPI `/ws` |
| **Voice Languages** | ✅ English, Telugu (`te-IN`), Hindi (`hi-IN`) | ✅ English, Telugu, Hindi |
| **Security Wake Word & PIN** | ✅ `"Hello Friday"` + PIN `0010` | ➖ Ready on load |
| **Apps & Windows Hardware** | ✅ Open/Close apps, Volume, WiFi, Alarm, Screenshot | ❌ Blocked by browser security |
| **Websites (Open & Close)** | ✅ Direct + 2-Step English mode, single-pass tab close | ✅ Opens & tracks/closes launched tabs |
| **Weather, News, Maps, Currency** | ✅ Live APIs (5 currencies) | ✅ Live APIs (13 currencies) |
| **Code Generation to PDF** | ✅ Always asks language, saves to Desktop | ✅ Generates downloadable PDF |
| **WhatsApp Contacts & Chat** | ✅ Full Firebase + UI auto-Send, Call, Video, Reject (English-only) | ⚠️ Browser-safe: local contacts, pre-filled draft & 1-click chat |
| **Screen Vision (`moondream`)** | ✅ Local Ollama screen analysis | ❌ Desktop-only |
| **Recruiter Q&A & Profile** | ➖ General AI Q&A | ✅ Dedicated Project & Chaitanya Portfolio mode |

---

## 🔐 How Startup & Voice Security Works

Every Desktop session follows a clean, safe voice flow:

```mermaid
flowchart LR
    A["1. Boot 3D UI"] --> B["2. Wake Word: Hello Friday"]
    B --> C{"3. Secret PIN: 0010 (3 Tries)"}
    C -- "Wrong x3" --> X["Access Denied -> Sleep"]
    C -- "Verified" --> D["4. Pick Language: EN / TE / HI"]
    D --> E["5. Ready! Speak Commands"]
    E --> F["Say: Sleep Friday / Goodbye Friday"]
    F --> B

    style A fill:#475569,stroke:#334155,color:#FFFFFF
    style B fill:#0284C7,stroke:#0369A1,color:#FFFFFF
    style C fill:#D97706,stroke:#B45309,color:#FFFFFF
    style X fill:#DC2626,stroke:#991B1B,color:#FFFFFF
    style D fill:#7C3AED,stroke:#5B21B6,color:#FFFFFF
    style E fill:#059669,stroke:#047857,color:#FFFFFF
    style F fill:#DB2777,stroke:#9D174D,color:#FFFFFF
```

- **Safe Interrupts Anytime:** Say clear 2- or 3-word phrases while Friday speaks to halt immediately (`"stop speaking"`, `"ఆపు ఆపు"`, `"बोलना बंद करो"`) or cancel an action (`"cancel command"`, `"క్యాన్సల్ చేయి"`, `"कैंसिल करो"`).
- **Safe Confirmations:** Closing apps, closing website tabs, or turning WiFi off always asks **"Are you sure?"** first.

---

## 🧠 How Commands Work

Friday combines offline speed with cloud intelligence while keeping replies clean in your chosen language:

```mermaid
flowchart TD
    Q["User Voice Input (EN / TE / HI)"] --> S0{"Pending Flow Active? (Confirm / Code / Website / WhatsApp)"}
    S0 -- "Yes" --> PFlow["Handle Step Directly (Uses en-IN for Names, Code Lang & Guided Sites)"]

    S0 -- "No" --> S1["Offline & Normalizer Check (Greetings, Time, Date, Alarm, Apps, Websites, Volume)"]
    S1 -- "Handled" --> Speak["Speak & Animate 3D Lips"]

    S1 -- "Needs Translation / AI" --> Norm{"Telugu or Hindi?"}
    Norm -- "Command" --> EnBrain["Convert Intent to Canonical English -> Run Offline / Tool"]
    Norm -- "General Question (CHAT)" --> Groq["Groq Cloud AI (Natural Pure TE / HI / EN Answer)"]
    EnBrain --> GroqTools["Tool Tags: Weather / News / Maps / Currency / Vision / Code / WhatsApp"]

    GroqTools --> LangOut["Translate Reply to Session Language (WhatsApp stays English-only)"]
    Groq --> Speak
    LangOut --> Speak

    style Q fill:#6366F1,stroke:#4338CA,color:#FFFFFF
    style S0 fill:#D97706,stroke:#B45309,color:#FFFFFF
    style PFlow fill:#0284C7,stroke:#0369A1,color:#FFFFFF
    style S1 fill:#059669,stroke:#047857,color:#FFFFFF
    style Norm fill:#7C3AED,stroke:#5B21B6,color:#FFFFFF
    style EnBrain fill:#0891B2,stroke:#0E7490,color:#FFFFFF
    style Groq fill:#EA580C,stroke:#C2410C,color:#FFFFFF
    style GroqTools fill:#0D9488,stroke:#0F766E,color:#FFFFFF
    style LangOut fill:#DB2777,stroke:#9D174D,color:#FFFFFF
    style Speak fill:#16A34A,stroke:#15803D,color:#FFFFFF
```

---

## 🎙️ Trilingual Voice System & Smart Modes

Friday supports **English**, **Telugu (`te-IN`)**, and **Hindi (`hi-IN`)**, with smart `en-IN` capture wherever English words matter most:

- **Natural Telugu & Hindi Parity:** Spoken dates, weekdays (`సోమవారం`, `सोमवार`), months, AM/PM times, and tool outputs stay cleanly in Telugu or Hindi (no stray `"sir"` or English dates).
- **2-Step Website Capture (`en-IN`):** Say `"open website"` / `"వెబ్సైట్ ఓపెన్ చేయి"` or `"close website"` / `"వెబ్సైట్ క్లోజ్ చేయి"` and speak the site name clearly in English — plus 1-pass Chrome tab closing (no infinite cycling).
- **Code PDF Always Prompts Language:** Naturally say a topic in English, Telugu/Tenglish (`"palindrome number ki code rayi"`), or Hindi (`"palindrome number ke liye code likho"`). Friday **always asks** which language (`python`, `java`, `cpp`, `javascript`, `html`, `php`, `c`), listens in `en-IN`, and saves a verified non-empty PDF to Desktop.
- **English-Only WhatsApp Mode:** Across EN, TE, and HI sessions, WhatsApp contact saving, multi-line dictation (`read`/`undo`/`clear`/`cancel`/`send message`), calls, and call declines run and speak **strictly in English** for 100% contact/message accuracy.
- **Accurate Volume & Sleep:** Supports **30%, 50%, 75%, 100%** (words & numbers) plus increase/decrease, and clean sleep triggers (`"sleep friday"`, `"goodbye friday"`, `"good night friday"`).

---

## 🎨 Visual Interface

- **3D Holographic Avatar ([`frontend/3d_avatar/`](frontend/3d_avatar/)):** Three.js head model (`assets/facecap.bin`, 52 ARKit blendshapes) with **real audio-driven lip synchronization**, idle eye blinks/gaze, `thinking` facial state, and bloom post-processing.
- **2D Particle Sphere HUD ([`frontend/2d_widget/`](frontend/2d_widget/)):** 1,800-particle Fibonacci orb with state colors (`idle` Indigo, `listening` Green, `thinking` Cyan, `speaking` Teal-Green burst) + live session terminal log.

---

## 🚀 Quick Setup & Run

### 1. Desktop Edition (Windows 10 / 11, Python 3.10+)
```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```
Create `backend/.env` with your API keys (`GROQ_API_KEY`, `WEATHER_API_KEY`, `NEWS_API_KEY`, `CURRENCY_API_KEY`, `FIREBASE_CREDENTIALS_PATH`), then launch:
```powershell
python main.py
```
> *Notes: Run PowerShell as **Administrator** if toggling Windows WiFi on/off. Start local **Ollama** (`moondream` model) for Screen Vision.*

### 2. Web Edition (Local Test or Vercel + Render)
```powershell
cd web/backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
Then open `web/frontend/index.html` in Chrome or Edge (see [**`web/DEPLOYMENT_GUIDE.md`**](web/DEPLOYMENT_GUIDE.md) for cloud hosting).

---

<details>
<summary><b>📁 Click to View Clean Project Structure</b></summary>

```text
Friday_v2.9/
├── README.md                              # Project Overview (this file)
├── assets/                                # facecap.bin (3D blendshapes) & friday_logo.png
├── backend/
│   ├── main.py                            # App entry point, security PIN & WebSocket/PyWebview boot
│   ├── friday_commands.html               # Full Desktop Command Guide (EN / TE / HI)
│   ├── controllers/                       # 12 Modules: Alarm, App, Browser, Code PDF, Currency,
│   │                                      # Maps, News, System, Productivity, Vision, Weather, WhatsApp
│   ├── core/                              # Wake word, dual-mode mic listener, mode_manager,
│   │                                      # offline_engine & Groq fallback engine (120B / 20B / Qwen)
│   ├── services/                          # Edge-TTS + gTTS, audio envelope lip-sync, WebSocket bus, Firebase
│   └── utils/                             # Config, constants, multi-language stop/cancel/sleep guards
├── frontend/
│   ├── 3d_avatar/                         # Three.js 3D Avatar + terminal HUD
│   └── 2d_widget/                         # 2D Fibonacci particle canvas orb
└── web/
    ├── DEPLOYMENT_GUIDE.md                # Vercel + Render deployment instructions
    ├── backend/                           # FastAPI WebSocket backend
    └── frontend/                          # Browser 3D UI + friday_commands.html
```

</details>

---

<div align="center">

### 👤 Built by **Chaitanya**
Powered by **Groq Cloud AI** &bull; **Three.js** &bull; **Microsoft Edge Neural TTS** &bull; **Ollama Moondream** &bull; **Firebase Firestore**

*Need exact voice examples? Open [**Desktop Guide**](backend/friday_commands.html) or [**Web Guide**](web/frontend/friday_commands.html).*

</div>
