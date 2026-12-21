# Friday v2.9 — Advanced 3D AI Voice Assistant

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0078D6?logo=windows)](https://www.microsoft.com)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python)](https://www.python.org/)
[![Three.js](https://img.shields.io/badge/Three.js-r160-black?logo=three.js)](https://threejs.org/)
[![LLM](https://img.shields.io/badge/LLM-Groq%20Cloud%20120B-orange?logo=groq)](https://groq.com/)
[![Languages](https://img.shields.io/badge/Languages-English%20%7C%20Telugu%20%7C%20Hindi-green)](#-trilingual-voice-system)

**Friday v2.9** is a local-first, voice-operated desktop AI assistant engineered for Windows. It couples a cloud-accelerated Large Language Model (Groq 120B) with an offline system automation layer and dual visual interfaces:
1. **A Procedural 3D Holographic Avatar** rendered in real time using Three.js with morph-target (blendshape) lip synchronization, emotional presets, and camera post-processing (UnrealBloom, FXAA).
2. **A 2D Particle Sphere Canvas Widget** driven by Fibonacci sphere distribution, Hooke’s Law spring physics, audio waveforms, and radial HUD diagnostics.

---

## 🌟 Key Features

- **3D Holographic Avatar Engine**: Built on Three.js with real-time procedural lip-sync, dynamic lighting, emotion presets, and state animations.
- **2D Particle Sphere Widget**: Integrated audio-responsive canvas orb with state transitions, Fibonacci distribution, radial HUD rings, and a hologram laser scanner.
- **Multilingual Support**: Real-time voice interaction and natural neural synthesis in **English**, **Telugu (`te-IN`)**, and **Hindi (`hi-IN`)**.
- **High-Speed Cloud LLM Integration**: Powered by Groq ultra-fast 120B parameter model with streaming agentic tool calling.
- **Bi-directional WebSocket Bus**: Real-time state broadcasting (`idle`, `listening`, `thinking`, `speaking`) between Python backend and WebGL frontend.
- **Security Passcode Gateway**: Voice-authenticated pin check requiring a specific passcode (`0010`) before granting system access.
- **Offline System Controllers**:
  - Alarms & Clock integration (Windows Clock automation with improved AM/PM & multilingual NLP parsing).
- **WhatsApp Messaging & Calling (Desktop Version):**
  - **Save or Update Contact (Two Ways):**
    - **One-Shot Save:** Say `"save contact Mom with number 9876543210"`.
    - **Step-by-Step Guided Save (Both Desktop & Web):** Say `"save contact number"` or `"save phone number"`.
      - **Step 1 — Contact Name** (accepts single-word names like `"Chaitanya"` or multi-word names like `"Chaitanya school friend"`, with Indian English recognition turned on during contact saving for better accuracy): **`read contact name`**, **`undo contact name`**, **`clear contact name`**, **`cancel contact name`**, **`save contact name`**.
      - **Step 2 — Contact Number** (speak digits all at once or in parts, including `"double nine"` / `"triple zero"`): **`read contact number`**, **`undo contact number`**, **`clear contact number`**, **`cancel contact number`**, **`save contact number`**.
      - Automatically adds India country code `91` for 10-digit numbers, updates duplicates instead of creating copies, and speaks a confirmation message once saved.
  - **One-Shot Send:** Say `"send whatsapp message to Mom saying I will be late"` to open the chat and send immediately.
  - **Listen-Until-Send Dictation Mode:** Say `"send a whatsapp message to Mom"`, speak as many lines as you want, and control the draft with:
    - **`read message`** — reads back everything you spoke so far before sending.
    - **`undo message`** — removes only the last line you spoke.
    - **`clear message`** — erases the whole draft and lets you start over.
    - **`cancel message`** — cancels sending completely and returns to normal listening.
    - **`send message`** — opens WhatsApp and sends the full message (can also be spoken at the end of a sentence).
  - **Voice Call & Video Call:** Opens the person's chat and automatically clicks the real Voice Call or Video Call button inside WhatsApp Desktop (no blind screen-coordinate clicking).
  - **Reject or End Call:** Checks all WhatsApp windows (including minimized or floating call popups), restores them if minimized, and clicks Decline or End Call automatically.
  - App launcher and system controllers (Volume, WiFi, Bluetooth, Hotspot).
  - Web browsing, Chrome tab cycling, currency conversion, maps, weather, and news.
  - Code generator that exports cleanly formatted syntax PDFs directly to Desktop.
- **Web Cloud Edition (`web/`):** Zero-install browser experience (Vercel + Render) with the 3D lip-sync avatar, hands-free microphone, project & Chaitanya profile questions, open and close websites, live weather/news/currency/maps, downloadable Code PDFs, and browser-safe WhatsApp features:
  - Private contacts saved only in your own browser (other visitors cannot see them).
  - All draft controls (**`read message`**, **`undo message`**, **`clear message`**, **`cancel message`**, **`send message`**) plus one-shot messaging that opens WhatsApp with the message already typed in so you just click Send.
  - Voice and video calls open the person's chat so you can tap Call in one click, plus a normal Phone Call button for voice calls. (Browsers block websites from clicking Send, Call, or Reject inside WhatsApp automatically — full automatic calling and rejecting work in the Windows Desktop version.)
- **Real-Time Terminal Session Log**: Hacker-themed HUD stream showing live queries, responses, and timestamps.
- **Strict Trilingual Voice System**: Choose **English**, **Telugu (`te-IN`)**, or **Hindi (`hi-IN`)** — Friday keeps every reply, prompt, local date/time/day, and tool result strictly in your chosen language (never mixing English `"sir"` or English month/day names into Telugu/Hindi replies). Unrecognized/colloquial Telugu & Hindi commands are normalized to canonical English intents so all 20 Desktop tools work reliably across every language while translating answers back to fluent Telugu/Hindi, alongside zero-token spelling normalization (such as `చెయ్`/`చేయి`, `క్యాన్సిల్`/`క్యాన్సల్`, `నంబర్`/`నెంబర్`, `నోట్ పాడ్`/`నోట్ప్యాడ్`, `कर दो`/`करो`, `नम्बर`/`नंबर`, `मेसेज`/`मैसेज`, `wi-fi`/`wifi`). While saving a WhatsApp contact name/number in Telugu or Hindi mode, recognition temporarily switches to Indian English (`en-IN`) so English names save cleanly.
- **Real Audio-Driven 3D Lip-Sync & Thinking Expression**: Both Desktop and Web animate the 3D avatar's lips directly from the real audio loudness (mouth closes naturally during pauses). On Desktop, the face also shows the `thinking` expression while processing.
- **Reliable 2-/3-Word Interrupt Controls**: Hard Stop (*"stop speaking"*, *"stop talking"*, *"please stop"*, *"ఆపు ఆపు"*, *"మాట్లాడటం ఆపు"*, *"बोलना बंद करो"*, *"रुको रुको"*) and Soft Cancel (*"cancel command"*, *"cancel that"*, *"cancel it"*, *"never mind"*, *"క్యాన్సల్ చేయి"*, *"రద్దు చేయి"*, *"कैंसिल करो"*, *"रद्द करो"*). Single-word *"cancel"* is disabled so it never triggers by mistake. *(Reminders are currently disabled.)*

---

## 🚀 Setup & Installation

### 1. Prerequisites
- **Operating System:** Windows 10 or Windows 11
- **Python:** Version 3.10 or higher
- **Microsoft Edge WebView2 Runtime** (pre-installed on Windows 10/11)
- **Active Internet Connection** (for speech recognition, Groq LLM, and cloud APIs)

### 2. Setup Virtual Environment
Open PowerShell inside the repository root:
```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 3. Configure API Keys
Copy `.env.example` to `.env` in the `backend/` directory and supply your credentials:
```env
GROQ_API_KEY=your_groq_api_key_here
WEATHER_API_KEY=your_openweather_or_weatherapi_key_here
NEWS_API_KEY=your_newsapi_org_key_here
CURRENCY_API_KEY=your_currencyapi_key_here
MAPBOX_API_KEY=your_mapbox_key_here
FIREBASE_CREDENTIALS_PATH=friday-4069f-firebase-adminsdk-fbsvc-2df7994540.json
```

### 4. Run Friday
```powershell
python main.py
```
Say **"Hello Friday"** or your wake word to boot up and authenticate!

---

## 📁 Repository Structure

```text
Friday_v2.9/
├── README.md                          # Main Project Documentation
├── assets/
│   ├── facecap.bin                    # 3D Binary Geometry & 52 Blendshape Target Model
│   └── friday_logo.png                # App Branding Graphic
├── backend/
│   ├── controllers/                   # 12 Specialized Automation Controllers
│   │   ├── alarm_controller.py        # Windows Clock UI automation & time NLP
│   │   ├── app_controller.py          # Start Menu indexer, fuzzy launch & process kill
│   │   ├── browser_controller.py      # Chrome tab search, cycling & URL handling
│   │   ├── code_controller.py         # FPDF2 syntax-highlighted Desktop PDF generator
│   │   ├── currency_controller.py     # Real-time exchange rates via CurrencyAPI
│   │   ├── map_controller.py          # OSM Nominatim geocoding & Google Maps launch
│   │   ├── news_controller.py         # Category top headlines via NewsAPI
│   │   ├── productivity_controller.py # psutil CPU/RAM/Battery metrics & clipboard
│   │   ├── system_controller.py       # pycaw volume, netsh WiFi, Bluetooth & Hotspot
│   │   ├── vision_controller.py       # Screen capture + Ollama Moondream vision LLM
│   │   ├── weather_controller.py      # WeatherAPI weather conditions & temperature
│   │   └── whatsapp_controller.py     # Firebase contacts & WhatsApp desktop macros
│   ├── core/                          # Brain & Speech Processing Engine
│   │   ├── command_listener.py        # Dual-mode microphone listener & interrupt STT
│   │   ├── groq_engine.py             # Cloud Groq 120B LLM interface & chat memory
│   │   ├── mode_manager.py            # Query router (Fast 0ms -> Offline -> Groq Tools)
│   │   ├── offline_engine.py          # System command executor & multilingual responses
│   │   └── wake_word.py               # Voice wake word detector
│   ├── services/                      # Background Support Services
│   │   ├── app_indexer.py             # Windows Start Menu .lnk scanner
│   │   ├── language_manager.py        # Interactive trilingual voice selector
│   │   ├── translator.py              # Fallback deep-translator module
│   │   ├── tts.py                     # Edge-TTS neural speech + gTTS fallback + Pygame
│   │   └── ui_server.py               # Asyncio WebSockets event bus (Port 8765)
│   ├── utils/                         # Configuration & Helper Utilities
│   │   ├── config.py                  # Environment variable validation
│   │   ├── constants.py               # Word dictionaries, stop words & regex predicates
│   │   ├── firebase_util.py           # Central Firebase Firestore client
│   │   └── helpers.py                 # Time and date formatting utilities
│   ├── main.py                        # Orchestrator & PyWebview transparent host
│   ├── requirements.txt               # Python package dependencies
│   └── friday_commands.html           # Interactive visual command guide
├── frontend/
│   ├── 2d_widget/                     # 2D Canvas Particle Sphere Overlay Widget
│   │   ├── index.html                 # Widget DOM host
│   │   ├── style.css                  # HUD animations & styling
│   │   ├── app.js                     # WebSocket receiver & typewriter animator
│   │   └── particle_engine.js         # Fibonacci sphere physics, waveforms & lasers
│   └── 3d_avatar/                     # Three.js 3D Holographic Avatar UI
│       ├── index.html                 # Main PyWebview application page
│       ├── style.css                  # Dark glassmorphic aesthetic & terminal HUD
│       └── app.js                     # WebGL rendering, blendshapes, lip-sync & log
└── web/                               # Cloud Web Edition (Vercel + Render)
    ├── DEPLOYMENT_GUIDE.md            # Local run & cloud deploy guide
    ├── backend/                       # FastAPI WebSocket backend (Render)
    │   ├── main.py                    # /ws endpoint, rate limits & session state
    │   ├── controllers/               # Browser, code, weather, news, currency, maps, whatsapp
    │   ├── core/                      # web_mode_manager.py & groq_engine.py
    │   └── services/                  # web_tts.py (Edge-TTS + gTTS fallback)
    └── frontend/                      # Static 3D Web UI (Vercel)
        ├── index.html                 # 3D avatar HUD, quick chips, code & action toasts
        ├── app.js                     # Hands-free mic, lip-sync, tab tracker & localStorage contacts
        └── friday_commands.html       # Interactive Web command guide & tester
```

---

## 🏛️ System Architecture

The application runs in two parallel execution planes: a **Python Backend Process** and a **PyWebview Frontend Window** communicating over local WebSockets.

```mermaid
flowchart TD
    subgraph Frontend["Frontend Layer (pywebview / Edge Chromium)"]
        UI_3D["3D Holographic Avatar (Three.js)"]
        UI_2D["2D Particle Orb Widget (Canvas)"]
        HUD["Hacker Terminal Session Log"]
        WS_Client["WebSocket Client (ws://localhost:8765)"]
        UI_3D --- WS_Client
        UI_2D --- WS_Client
        HUD --- WS_Client
    end

    subgraph Backend["Backend Layer (Python 3.10+)"]
        MainThread["main.py (PyWebview Window Host)"]
        DaemonThread["Background Worker Thread (main_loop)"]
        WSServer["ui_server.py (WebSocket Server Port 8765)"]
        
        WakeWord["wake_word.py (Voice Trigger)"]
        AuthModule["Passcode Verification ('0010')"]
        LangManager["language_manager.py (EN / TE / HI)"]
        CommandListener["command_listener.py (Dual-Mode STT)"]
        ModeManager["mode_manager.py (Router)"]
        
        OfflineEng["offline_engine.py (Local Commands)"]
        GroqEng["groq_engine.py (Groq Cloud 120B LLM)"]
        TTSModule["tts.py (Edge-TTS / gTTS + Pygame)"]
    end

    subgraph Controllers["Automation & Integration Controllers"]
        AlarmC["alarm_controller.py"]
        AppC["app_controller.py"]
        BrowserC["browser_controller.py"]
        CodeC["code_controller.py"]
        CurrC["currency_controller.py"]
        MapC["map_controller.py"]
        NewsC["news_controller.py"]
        ProdC["productivity_controller.py"]
        SysC["system_controller.py"]
        VisionC["vision_controller.py"]
        WeatherC["weather_controller.py"]
        WhatsAppC["whatsapp_controller.py"]
    end

    MainThread -->|Spawns Window| Frontend
    DaemonThread --> WSServer
    WSServer <-->|Bi-directional State: idle, listening, thinking, speaking| WS_Client
    DaemonThread --> WakeWord --> AuthModule --> LangManager --> CommandListener
    CommandListener --> ModeManager
    ModeManager -->|Direct Local Match| OfflineEng
    ModeManager -->|Query & Tools| GroqEng
    OfflineEng --> Controllers
    GroqEng --> Controllers
    ModeManager --> TTSModule
    OfflineEng --> TTSModule
    TTSModule -->|State Broadcast| WSServer
```

---

## 🔒 Startup & Security Gateway

When Friday boots up, it executes a strict startup sequence:
1. **PyWebview Launch**: Launches a 1400x900 frameless, transparent window running the Three.js avatar.
2. **WebSocket Handshake**: The backend blocks until the frontend connects to `ws://localhost:8765`. A 1.5s pause allows WebGL shaders to compile smoothly before speaking:  
   > *"Friday is running. Say hello friday to wake me up."*
3. **Voice Wake Word**: Listens for *"hello friday"*, *"hi friday"*, *"hey friday"*, *"friday"*, or *"ok friday"*.
4. **Security Passcode Verification**:
   - Friday speaks: *"Hello Chaitanya. Please say the secret code."*
   - Listens for passcode **`0010`**. Accepted spoken variations include:  
     `"0010"`, `"zero zero one zero"`, `"double zero one zero"`, `"zero zero ten"`, `"00ten"`, `"oo10"`, `"001"`.
   - **Attempt Counter:** The user has **3 attempts**. If incorrect, Friday states *"Wrong code. X attempts left."* If all attempts fail: *"Access denied. Going back to sleep."*
5. **Language Selection**:
   - Friday prompts: *"Please choose language. English, Telugu, or Hindi."*
   - Once chosen, Friday acknowledges natively and enters **Active Command Mode**.

---

## 🎙️ Dual-Mode Speech Listener & Interrupts

Friday implements dynamic microphone sensitivity in `command_listener.py` to allow the user to interrupt Friday even while she is speaking through the speakers:

| Parameter | Normal Mode (Friday is Silent) | Interrupt Mode (Friday is Speaking) |
| :--- | :--- | :--- |
| **Energy Threshold** | `200` (Sensitive to subtle voice) | `240` (Balances speech vs speaker echo) |
| **Pause Threshold** | `0.75` seconds | `0.45` seconds |
| **Non-speaking Duration** | `0.40` seconds | `0.30` seconds |
| **Listen Timeout** | `6.0` seconds | `2.0` seconds |
| **Phrase Time Limit** | `10.0` seconds | `2.2` seconds |
| **Command Acceptance** | Full vocabulary & complex queries | **Strictly** Interrupts: Stop, Cancel, Exit |

### Interrupt Word Classes (2- or 3-Word Phrases):
- **🛑 Hard Stop (`is_stop_command` + echo-aware interrupt matching)**:  
  *"stop speaking"*, *"stop talking"*, *"please stop"*, *"just stop"*, *"stop now"*, *"stop it"*, *"stop stop"*, *"shut up"*, *"be quiet"*, *"that's enough"*, *"ఆపు ఆపు"*, *"మాట్లాడటం ఆపు"*, *"చాలు ఆపు"*, *"ఆపండి"*, *"बोलना बंद करो"*, *"बंद करो"*, *"चुप रहो"*, *"बस करो"*, *"रुको रुको"*.  
  *Immediately stops audio playback (even before audio finishes generating) and clears any pending action.*
- **🔄 Soft Cancel (`is_cancel_command`)**:  
  *"cancel command"*, *"cancel that"*, *"cancel it"*, *"cancel now"*, *"please cancel"*, *"never mind"*, *"ignore that"*, *"forget it"*, *"my mistake"*, *"that's wrong"*, *"క్యాన్సల్ చేయి"*, *"రద్దు చేయి"*, *"వద్దు ఆపు"*, *"అవసరం లేదు"*, *"कैंसिल करो"*, *"रद्द करो"*, *"माफ करना"*, *"छोड़ दो"*, *"रहने दो"*.  
  *Single-word `"cancel"` is disabled so it never triggers by mistake. Clears pending confirmations/drafts and returns to listening.*
- **💤 Sleep / Exit (`is_exit_command`)**:  
  *"go to sleep"*, *"goodbye friday"*, *"good night friday"*, *"sleep now"*, *"exit"*, *"వెళ్ళు"*, *"నిద్ర"*, *"గుడ్ నైట్"*, *"सो जाओ"*, *"गुड नाइट"*.  
  *Shuts down the active session and re-arms wake word detection.*
- **🛡️ Self-Voice Echo Filter**:  
  Contains 30+ spoken prompt substrings across EN, TE, HI. If the microphone picks up Friday's own voice from speakers, it is automatically discarded.

---

## 🧠 Query Routing Hierarchy

Every voice command traverses an intelligent priority pipeline:

```mermaid
flowchart TD
    Q["User Voice Input (Query, Lang)"] --> Step1{"1. Fast Response Layer?"}
    Step1 -- Yes --> FastResp["Instant Spoken Reply (0ms Latency)"]
    Step1 -- No --> Step2{"2. Offline Engine Match?"}
    
    Step2 -- Handled --> Done["Execution Finished"]
    Step2 -- Unhandled --> Step3["3. Groq Cloud LLM (openai/gpt-oss-120b)"]
    
    Step3 --> Step4{"Contains Code Blocks (```)?"}
    Step4 -- Yes --> CodePDF["Intercept -> Prompt Language -> Save PDF to Desktop"]
    Step4 -- No --> Step5{"Contains Tool Tags [TAG]?"}
    
    Step5 -- [VISION] --> VisionAct["capture_and_describe() (Moondream/Ollama)"]
    Step5 -- [SEARCH] --> SearchAct["search_query() (Google Chrome)"]
    Step5 -- [WEATHER] --> WeatherAct["get_weather() (WeatherAPI)"]
    Step5 -- [NEWS] --> NewsAct["get_news() (NewsAPI)"]
    Step5 -- [MAPS] --> MapsAct["open_map() (OSM Nominatim)"]
    Step5 -- [CURRENCY] --> CurrAct["convert_currency() (CurrencyAPI)"]
    Step5 -- [WHATSAPP_*] --> WAAct["WhatsApp Chat / Call / Contact"]
    Step5 -- [SYSTEM] --> SysAct["get_system_status() (psutil)"]
    Step5 -- [CODE] --> CodeFlow["Set PENDING_CODE_DATA -> Prompt Language"]
    Step5 -- Pure Text --> DirectSpeak["Speak Native Fluent Text"]
```

1. **Fast Response Layer (0ms Latency)**: Instant replies for greetings and pleasantries (*"hi"*, *"hello"*, *"how are you"*, *"what can you do"*, *"thank you"*, *"bye"*).
2. **Offline System Engine**: Directly handles local actions (time, date, day, alarms, applications, website shortcuts, volume, WiFi, Bluetooth, hotspot, screenshots).
3. **Groq Cloud 120B Model**: Handles world knowledge, reasoning, and context. Friday speaks directly from internal knowledge and only triggers search when explicitly commanded.
4. **Agentic Tool Tags**: Emits structured tags (`[VISION]`, `[SEARCH]`, `[WEATHER]`, `[NEWS]`, `[MAPS]`, `[CURRENCY]`, `[WHATSAPP_*]`, `[SYSTEM]`, `[CODE]`) which trigger local Python controllers.
5. **Code Silencing & PDF Generation**: Markdown code blocks (` ``` `) are automatically intercepted and suppressed from being read aloud; instead, a polished syntax PDF is compiled directly to the Desktop.

---

## 🛠️ Deep Dive: The 12 Automation Controllers

| Controller | Source File | Description & Technical Implementation |
| :--- | :--- | :--- |
| **Alarm** | `alarm_controller.py` | Multi-lingual NLP time parser (EN, TE, HI numbers, no-space `7:30pm`, dot/colon-less times, TE/HI AM/PM transliterations). Automates native Windows Clock (`ms-clock:`) with discrete `p`/`a` key presses so AM/PM is set reliably. |
| **App Launcher** | `app_controller.py` | Scans Windows Start Menu `.lnk` files on launch. Supports spoken aliases (*"vs code"* -> *"visual studio code"*) and multi-lingual names (*"వాట్సాప్"* -> *"whatsapp"*). Uses `difflib.get_close_matches` (cutoff 0.6) for fuzzy matching. Closes processes safely using PowerShell COM for Explorer and `taskkill` for Win32 apps with safety confirmation prompts. |
| **Browser** | `browser_controller.py` | Manages Chrome web navigation. Maps 12+ top websites, supports custom domains, performs Google searches, and iterates through up to 20 Chrome tabs using `Ctrl+Tab` to locate and close specific website tabs with `Ctrl+W`. |
| **Code PDF** | `code_controller.py` | Custom `FPDF2` engine formatting generated code into dark-mode syntax sheets. Features language accent banners (Python Blue, JS Yellow, Java Orange, C++ Steel Blue, HTML Red, PHP Purple), alternating line background fills, Courier line numbering, continuation wrap arrows, and desktop file export. |
| **Currency** | `currency_controller.py` | Converts live rates via CurrencyAPI. **Desktop** supports `USD, INR, EUR, GBP, JPY` (5 currencies). **Web** supports `USD, INR, EUR, GBP, JPY, AUD, CAD, AED, SGD, CHF, CNY, SAR, KRW` (13 currencies). |
| **Maps** | `map_controller.py` | Uses OpenStreetMap Nominatim Geocoding API to resolve coordinates without requiring an API key. Uses a Chrome user-agent header to bypass bot blocks, then opens Google Maps directly at the exact latitude/longitude. |
| **News** | `news_controller.py` | Queries NewsAPI for top 3 headlines across 7 categories (`business`, `entertainment`, `general`, `health`, `science`, `sports`, `technology`). Strips publisher tags and reads headlines as spoken numbers. |
| **Productivity** | `productivity_controller.py` | Inspects system hardware diagnostics via `psutil` (CPU percentage, RAM utilization, Battery level). Reads text from the Windows clipboard via `pyperclip.paste()` with length-capping safety. |
| **System** | `system_controller.py` | Adjusts master Windows audio using Windows Core Audio API (`pycaw` `.EndpointVolume`). Controls WiFi state via `netsh` interface queries (with confirmation for disabling, and reports cleanly if Windows Administrator permission is needed), and opens Windows Bluetooth and Mobile Hotspot settings URIs. |
| **Vision** | `vision_controller.py` | Screen inspection via `pyautogui.screenshot()`. Encodes the image to Base64 and sends it to a local Ollama instance running the `moondream` vision model at `http://localhost:11434/api/generate` (with friendly offline/timeout feedback). Deletes temporary files immediately. |
| **Weather** | `weather_controller.py` | Fetches live weather conditions, city name, and Celsius temperatures from WeatherAPI.com. |
| **WhatsApp** | `whatsapp_controller.py` | **Windows Desktop Version:** Saves/updates contacts in Firebase (with caching and automatic `+91` formatting for 10-digit numbers). Supports one-shot sending and listen-until-send multi-line dictation (`read message`, `undo message`, `clear message`, `cancel message`, `send message`). Safely locates the real WhatsApp Desktop window and clicks the real Send, Voice Call, Video Call, Decline, or End Call button (including restoring minimized or floating call windows). No hardcoded screen clicks or blind `Escape` key presses. **Web Version (`web/backend/controllers/whatsapp_controller.py`):** Saves contacts privately inside the user's browser, supports all 5 draft commands, opens WhatsApp with the message already typed in, and opens the chat (+ normal Phone Call button for voice) for 1-click calling. |

---

## 🔊 Speech Synthesis & Audio Engine

Friday's audio pipeline in `tts.py` provides natural neural speech with interruptibility and echo safety:
- **Neural Voices:**
  - English (`en`): `en-US-GuyNeural`
  - Telugu (`te`): `te-IN-MohanNeural`
  - Hindi (`hi`): `hi-IN-MadhurNeural`
- **Fallback:** If `edge-tts` is unavailable, gracefully falls back to `gTTS`.
- **Text Cleaner:** Cleans markdown syntax (`**bold**`, `*italic*`, `### headers`, bullets) before synthesis so Friday speaks naturally.
- **Resource Management:** Automatically calls `pygame.mixer.music.unload()` and deletes temporary MP3 files to prevent Windows audio handle locks.
- **Echo-Settle Buffer:** Enforces a 1.2-second settling pause after speaking to ensure speaker reverberations do not trigger the microphone.

---

## 🎨 Frontend Visual Engines

### 1. 3D Holographic Avatar Engine (`frontend/3d_avatar/`)
- Built on Three.js (v0.160.0) with an OrbitControls camera framed in portrait composition.
- Loads binary geometry model `assets/facecap.bin` containing Apple ARKit standard 52 facial blendshapes.
- Post-processing pipeline with `EffectComposer`, `UnrealBloomPass` (emissive cyan edge glow), and `FXAAShader`.
- **Procedural Blendshape Lip-Sync:** Multi-frequency sine waves drive `jawOpen` and mouth shape morphs (`mouthFunnel`, `mouthPucker`, `mouthSmile`, `mouthStretch`) scaled to speech duration.
- **Idle Lifelike Behaviors:** Automatic eye blinking (every 2–5s) and random micro-saccade eye gaze shifts.
- **Emotional Presets:** 6 emotional states (`neutral`, `happy`, `sad`, `surprised`, `angry`, `thinking`) with smooth lerp interpolation.
- **Hacker Terminal HUD:** Real-time scrolling session log showing all user prompts and assistant replies.

### 2. 2D Particle Sphere Widget (`frontend/2d_widget/`)
- Dual-layer HTML5 Canvas embedded inside the 3D viewport.
- **Fibonacci Uniform Distribution:** 1,800 particles distributed evenly across a 3D sphere using the Golden Ratio spiral.
- **Physics Engine:** Hooke's Law spring physics (`spring: 0.04`, `damping: 0.88`) with rotation inertia and interactive mouse ripple shockwaves.
- **Dynamic State Morphing:**
  - `idle`: Deep Indigo-Blue aurora (`hue: 220`), radius 1.25x, calm waveform.
  - `listening`: Vibrant Green aurora (`hue: 150`), radius 1.0x, responsive audio waves.
  - `thinking`: Electric Cyan aurora (`hue: 185`), radius 0.8x, gentle pulsing.
  - `speaking`: Teal-Green aurora (`hue: 160`), radius 1.55x, active audio waves; triggers a particle explosion burst on entry.
- **Sci-Fi HUD Elements:** Radial rings, rotating dashed arcs, system battery/power meters, and a holographic laser scanner sweeping across the orb.

---

## 📖 Multilingual Command Directory

| Domain | Action / Intent | English (`en`) | Telugu (`te`) | Hindi (`hi`) |
| :--- | :--- | :--- | :--- | :--- |
| **Startup** | Wake Word | *"hello friday"*, *"hi friday"*, *"friday"* | *"హలో ఫ్రైడే"* | *"हेलो फ्राइडे"* |
| **Startup** | Security Passcode | *"0010"*, *"zero zero one zero"*, *"001"* | *"0010"* | *"0010"* |
| **Control** | Hard Stop Speech | *"stop speaking"*, *"stop talking"*, *"please stop"*, *"stop now"*, *"shut up"*, *"be quiet"* | *"ఆపు ఆపు"*, *"మాట్లాడటం ఆపు"*, *"చాలు ఆపు"*, *"ఆపండి"* | *"बोलना बंद करो"*, *"बंद करो"*, *"चुप रहो"*, *"बस करो"*, *"रुको रुको"* |
| **Control** | Soft Cancel | *"cancel command"*, *"cancel that"*, *"cancel it"*, *"please cancel"*, *"never mind"*, *"ignore that"* | *"క్యాన్సల్ చేయి"*, *"రద్దు చేయి"*, *"వద్దు ఆపు"*, *"అవసరం లేదు"* | *"कैंसिल करो"*, *"रद्द करो"*, *"माफ करना"*, *"छोड़ दो"*, *"रहने दो"* |
| **Control** | Deactivate / Sleep | *"go to sleep"*, *"goodbye friday"*, *"exit"* | *"వెళ్ళు"*, *"నిద్ర"*, *"ముగించు"* | *"सो जाओ"*, *"गुड नाइट"* |
| **Identity** | Who Are You | *"who are you"*, *"what is your name"* | *"నువ్వు ఎవరు"*, *"నీ పేరు ఏమిటి"* | *"तुम कौन हो"*, *"तुम्हारा नाम क्या है"* |
| **Identity** | Who Created You | *"who created you"*, *"who made you"* | *"నిన్ను ఎవరు సృష్టించారు"* | *"तुम्हें किसने बनाया"* |
| **Clock** | Spoken Time | *"what time is it"*, *"time"* | *"సమయం ఎంత"*, *"టైమ్"* | *"क्या समय हुआ है"*, *"समय"* |
| **Clock** | Calendar Date | *"what is today's date"*, *"date"* | *"ఈ రోజు తేదీ ఎంత"*, *"తేదీ"* | *"आज क्या तारीख है"*, *"तारीख"* |
| **Clock** | Day of the Week | *"what day is it today"* | *"ఈ రోజు ఏ వారం"* | *"आज कौन सा दिन है"* |
| **Clock** | Set Windows Alarm | *"set alarm for 7:00 AM"*, *"wake me at 6 AM"* | *"7 గంటలకు అలారం పెట్టు"* | *"7 बजे अलार्म लगाओ"* |
| **Apps** | Launch App | *"open chrome"*, *"open notepad"*, *"open vs code"* | *"ఓపెన్ క్రోమ్"*, *"ఓపెన్ వాట్సాప్"* | *"क्रोम खोलो"*, *"कैलकुलेटर खोलो"* (also *"खोलो क्रोम"*) |
| **Apps** | Terminate App | *"close chrome"*, *"close notepad"* | *"క్లోజ్ క్రోమ్"*, *"క్లోజ్ వాట్సాప్"* | *"क्रोम बंद करो"*, *"व्हाट्सएप बंद करो"* |
| **Web** | Open Website | *"open youtube website"*, *"open github.com website"* | *"ఓపెన్ గూగుల్ వెబ్‌సైట్"* | *"यूट्यूब वेबसाइट खोलो"* |
| **Web** | Close Web Tab | *"close youtube website"* | *"క్లోజ్ యూట్యూబ్ వెబ్‌సైట్"* | *"यूट्यूब वेबसाइट बंद करो"* |
| **Web** | Google Search | *"search for AI news"*, *"google python tutorials"* | *"సెర్చ్ చేయి తాజా వార్తలు"* | *"गूगल पर सर्च करो"* |
| **Hardware** | Master Volume | *"set volume to 50 percent"*, *"increase volume"*, *"decrease volume"* | *"వాల్యూమ్ 80 శాతం"*, *"వాల్యూమ్ 80 శాతానికి పెట్టు"*, *"వాల్యూమ్ పెంచు"* | *"वॉल्यूम 50 प्रतिशत करो"*, *"आवाज़ बढ़ाओ"*, *"आवाज़ कम करो"* |
| **Hardware** | WiFi Toggle | *"wifi on"*, *"wifi off"* (requires confirmation) | *"వైఫై ఆన్ చేయి"*, *"వైఫై ఆఫ్ చేయి"* | *"वाईफाई चालू करो"*, *"बंद करो"* |
| **Hardware** | Bluetooth / Hotspot | *"bluetooth"*, *"hotspot"* | *"బ్లూటూత్"*, *"హాట్‌స్పాట్"* | *"ब्लूटूथ"*, *"हॉटस्पॉट"* |
| **Hardware** | Take Screenshot | *"take a screenshot"*, *"screenshot"* | *"స్క్రీన్ షాట్ తీయి"* | *"स्क्रीनशॉट लो"* |
| **Diagnostics**| System Health | *"system status"*, *"how is my CPU"* | *"సిస్టమ్ స్టేటస్"* | *"सिस्टम स्थिति"* |
| **Diagnostics**| Read Clipboard | *"read my clipboard"*, *"clipboard"* | *"క్లిప్‌బోర్డ్ చదువు"* | *"क्लिपबोर्ड में क्या है"* |
| **Internet** | Live Weather | *"weather in Hyderabad"* | *"హైదరాబాద్ లో వాతావరణం ఎలా ఉంది"* | *"दिल्ली में मौसम कैसा है"* |
| **Internet** | Top Headlines | *"technology news"*, *"sports news"* | *"క్రీడా వార్తలు"* | *"टेक्नोलॉजी न्यूज़"* |
| **Internet** | Map Location | *"show Hyderabad on map"*, *"navigate to airport"* | *"మ్యాప్స్ లో చార్మినార్ చూపించు"* | *"नक्शे पर ताजमहल दिखाओ"* |
| **Internet** | Currency Rates | *"convert 50 USD to INR"* | *"50 డాలర్లను రూపాయల్లోకి మార్చు"* | *"100 डॉलर को रुपये में बदलो"* |
| **WhatsApp** | Save Contact (Step-by-Step) | *"save contact number"* or *"save phone number"* → Step 1 Name (`read contact name`, `undo contact name`, `clear contact name`, `cancel contact name`, `save contact name`) → Step 2 Number (`read contact number`, `undo contact number`, `clear contact number`, `cancel contact number`, `save contact number`) | *"కాంటాక్ట్ నెంబర్ సేవ్ చేయి"* | *"कॉन्टैक्ट नंबर सेव करो"* |
| **WhatsApp** | Save Contact (One-Shot) | *"save contact Mom with number 9876543210"* | *"కాంటాక్ట్ సేవ్ చేయి చైతన్య నెంబర్..."* | *"नया नंबर सेव करो..."* |
| **WhatsApp** | Send Message Immediately | *"send whatsapp message to Mom saying I am home"* | *"చైతన్య కి వాట్సాప్ మెసేజ్ పంపు..."* | *"राहुल को व्हाट्सएप संदेश भेजो..."* |
| **WhatsApp** | Start Multi-Line Draft | *"send a whatsapp message to Mom"* (Friday keeps listening until you say *"send message"*) | *"చైతన్య కి వాట్సాప్ మెసేజ్ పంపు"* | *"राहुल को व्हाट्सएप मैसेज भेजो"* |
| **WhatsApp** | Read Draft Aloud | *"read message"* (reads back everything you spoke so far) | *"మెసేజ్ చదువు"* | *"मैसेज पढ़ो"* |
| **WhatsApp** | Undo Last Line | *"undo message"* (removes only the last sentence you spoke) | *"మెసేజ్ అండూ"* / *"చివరి లైన్ తొలగించు"* | *"मैसेज अनडू"* / *"आखिरी लाइन हटाओ"* |
| **WhatsApp** | Clear Entire Draft | *"clear message"* (erases the whole draft so you can start again) | *"మెసేజ్ క్లియర్ చేయి"* | *"मैसेज साफ करो"* |
| **WhatsApp** | Cancel Message | *"cancel message"* (stops sending completely and returns to normal listening) | *"మెసేజ్ క్యాన్సల్ చేయి"* | *"मैसेज कैंसिल करो"* |
| **WhatsApp** | Send Finished Draft | *"send message"* (sends on Desktop; opens WhatsApp pre-filled on Web) | *"మెసేజ్ పంపు"* | *"मैसेज भेजो"* |
| **WhatsApp** | Voice Call / Video Call | *"call Mom on whatsapp"*, *"video call Mom on whatsapp"* *(Desktop calls automatically; Web opens the chat for 1-click calling plus a normal Phone Call button for voice)* | *"చైతన్య కి వాట్సాప్ కాల్ చేయి"* | *"राहुल को व्हाट्सएप वीडियो कॉल करो"* |
| **WhatsApp** | Reject / End Call | *"reject call"*, *"end call"*, *"decline call"*, *"hang up"*, *"cancel call"*, *"disconnect"* *(Desktop ends automatically, even if minimized; Web explains browser limit)* | *"వాట్సాప్ కాల్ కట్ చేయి"* | *"कॉल कट करो"* |
| **Vision** | Screen OCR / Vision | *"what is on my screen"*, *"describe my screen"* | *"నా స్క్రీన్ మీద ఏముంది"* | *"मेरी स्क्रीन पर क्या है"* |
| **Coding** | Generate Code to PDF | *"write code for bubble sort"*, *"fibonacci in python"* | *"ఫిబొనాచీ సిరీస్ కోసం కోడ్ రాయి"* | *"फाइबोनैचि कोड लिखो"* |

---

## 📄 License & Attribution

- **Creator:** Chaitanya
- **Frontend Engine:** Three.js, HTML5 Canvas
- **LLM Engine:** Groq Cloud (`openai/gpt-oss-120b`)
- **Speech Engine:** Microsoft Edge Neural TTS & Google Speech Recognition
- **Vision Model:** Moondream via Ollama
- **Database:** Google Firebase Firestore
