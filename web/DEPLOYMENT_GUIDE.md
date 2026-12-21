# Friday v2.9 — Complete Web Deployment Guide (Vercel + Render)

This guide walks you through deploying Friday as a live, shareable web application that anyone (including recruiters) can test directly in their desktop or mobile browser.

---

## 🏗️ Architecture Summary

- **Frontend (Vercel):** Hosts the Three.js 3D Holographic Avatar, 2D Canvas Particle Widget, Web Speech API microphone listener, and audio visualizer.
- **Backend (Render):** Hosts the FastAPI WebSocket server (`/ws`), Groq 120B AI brain, Edge-TTS neural speech generator, and APIs (Weather, News, Currency, Code PDF generator).

---

## 🧪 Step 1: Test Locally on Your Machine

Before deploying to the cloud, you can test the web version right now on your PC:

### 1. Start the Web Backend
Open PowerShell in `web/backend`:
```powershell
cd web/backend
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```
You will see:
```text
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

### 2. Launch the Web Frontend
Open `web/frontend/index.html` in Google Chrome or Microsoft Edge.
- The 3D avatar will render immediately.
- The status indicator at the top will turn **ONLINE** (green).
- Tap the microphone button or type a query in the text box.
- Friday will respond with voice, animated blendshape lip-sync, and live terminal logging!

---

## ☁️ Step 2: Deploy Backend to Render (Free)

Render provides free hosting for Python FastAPI WebSocket services:

1. Push your repository to GitHub:
   ```powershell
   git add .
   git commit -m "feat: add web deployment directory for Vercel and Render"
   git push origin main
   ```
2. Go to [render.com](https://render.com) and sign in with GitHub.
3. Click **New +** -> **Web Service**.
4. Select your **Friday_v2.9** repository.
5. Configure the service settings:
   - **Name:** `friday-ai-backend` (or your choice)
   - **Region:** Any (e.g., Oregon or Frankfurt)
   - **Branch:** `main`
   - **Root Directory:** `web/backend`
   - **Runtime:** `Python 3`
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Instance Type:** `Free`
6. Under **Environment Variables**, add:
   - `GROQ_API_KEY`: *(your Groq API key)*
   - `WEATHER_API_KEY`: *(your WeatherAPI key)*
   - `NEWS_API_KEY`: *(your NewsAPI key)*
   - `CURRENCY_API_KEY`: *(your CurrencyAPI key)*
7. Click **Create Web Service**.
8. Once built, Render will give you a public URL like:
   `https://friday-ai-backend.onrender.com`

---

## ⚡ Step 3: Deploy Frontend to Vercel (Free)

Vercel provides free, instant global hosting for static web frontends:

1. Go to [vercel.com](https://vercel.com) and sign in with GitHub.
2. Click **Add New...** -> **Project**.
3. Import your **Friday_v2.9** repository.
4. In the configuration screen:
   - **Project Name:** `friday-ai`
   - **Framework Preset:** `Other`
   - **Root Directory:** Click **Edit** and choose `web/frontend`
5. Click **Deploy**.
6. Within 30 seconds, Vercel will give you a live shareable URL like:
   `https://friday-ai.vercel.app`

---

## 🔗 Step 4: Connect Vercel to Your Render Backend

In `web/frontend/app.js` (line 331), update the backend URL with your Render domain:
```javascript
const host = window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1'
  ? 'localhost:8000'
  : 'friday-ai-backend.onrender.com'; // <-- Put your Render service URL here
```
Push the commit, and Vercel will automatically redeploy in seconds!

---

## 🎯 What Recruiters Will Experience
- **Interactive 3D Avatar:** Real-time portrait rendering with ARKit blendshapes and Bloom lighting.
- **Microphone Interaction:** They can tap the glowing mic button and talk directly to Friday in English, Telugu, or Hindi.
- **Voice Replies:** High-fidelity Microsoft Neural TTS plays naturally with animated lip-sync visemes.
- **Instant Code PDF:** When they ask Friday to write code, a syntax-highlighted PDF is generated on the fly and downloaded directly to their browser!
- **Browser-Safe WhatsApp Integration:** Private `localStorage` contacts, multi-line draft dictation (`send message`, `read message`, `undo message`, `clear message`, `cancel message`), pre-filled `wa.me` / `whatsapp://` message links, and direct chat + `tel:` dialer buttons for voice/video calls (with honest browser-security messaging compared to the Windows Desktop Edition's UI Automation auto-call/reject).
- **Zero Installation:** Works across modern browsers on laptops, tablets, and smartphones.

