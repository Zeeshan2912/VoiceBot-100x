## VoiceBot — 100x

VoiceBot — 100x is a lightweight FastAPI web application that showcases a voice-enabled interview assistant. The bot answers behavioural interview questions in the tone of *Mohammed Zeeshan Khan* and can run entirely in demo mode (no external APIs) or connect to OpenAI when credentials are available.

### Features
- **Web UI:** Single-page experience with recording controls, text input, live logs, and optional speech synthesis for responses.
- **Dual Modes:**
  - **Demo mode (default):** Uses curated answers and fuzzy matching so anyone can test without keys.
  - **OpenAI mode:** If `OPENAI_API_KEY` is present and `openai` is installed, the bot calls GPT-3.5-turbo using the same persona.
- **Voice and Text Inputs:** Uses the Web Speech API (when available) or allows manual typing; speech synthesis can read responses aloud.
- **Graceful Fallbacks:** Automatically falls back to demo responses on any OpenAI error.

### Requirements
- **Python:** 3.9+
- **Dependencies:** `fastapi`, `uvicorn[standard]`, `pydantic`, `python-dotenv`, optional `openai`

Install packages with:
```bash
pip install -r requirements.txt
```
If you do not have a `requirements.txt`, install the essentials:
```bash
pip install fastapi uvicorn[standard] pydantic python-dotenv
```
Add `openai` only if you plan to use your API key:
```bash
pip install openai
```

### Configuration
- Demo mode is automatic when no OpenAI key is configured.
- To enable OpenAI API calls, create a `.env` file in the project root with:
  ```
  OPENAI_API_KEY=sk-...
  ```

### Running the App
1. Open a terminal and change into the project directory:
   ```bash
   cd Voicebot 100x
   ```
2. (Optional) Activate your virtual environment.
3. Start the development server:
   ```bash
   uvicorn voicebot_app:app --host 0.0.0.0 --port 8000
   ```
4. Visit the app in your browser:
   ```
   http://127.0.0.1:8000/
   ```

### Using the Web App
1. **Check mode:** The interface shows whether you’re in `DEMO` or `OPENAI (API)` mode.
2. **Ask a question:**
   - Click **Start Recording** to capture audio (uses browser support for speech recognition) or type your question in the textarea.
   - Press **Send**.
3. **Hear/Read the response:**
   - The bot replies onscreen and optionally speaks the answer if *Auto speak response* is enabled.
4. **Toggle demo mode:** Use the checkbox to force demo answers even when the API key is available. You can also prefix input with `[demo]` to force demo behavior for a single request.

### API Endpoints
- `GET /` — Serves the HTML UI.
- `GET /api/health` — Returns application mode (`DEMO` or `OPENAI (API)`).
- `POST /api/respond` — Accepts `{"text": "...", "demo": bool}` and returns `{"reply": "...", "ok": true}`. Automatically falls back to demo responses if `openai` is unavailable or errors.

### Error Handling & Logs
- Requests with invalid JSON or missing `text` receive structured error responses.
- When API mode is enabled, any OpenAI exceptions are logged and surfaced as demo replies with a note.
- Run `uvicorn` in the foreground to view request logs and error traces.

### Troubleshooting
- **Browser cannot connect:** Ensure the `uvicorn` server is running and the terminal shows `Uvicorn running on http://0.0.0.0:8000`.
- **Port already in use:** Kill stray processes with `netstat -ano | findstr :8000` and `taskkill /PID <pid> /F`.
- **Missing dependencies:** Install the packages listed above; lint warnings disappear once modules are available.
- **Speech recognition unavailable:** The Web Speech API is browser dependent; typing still works everywhere.

### Roadmap Ideas
- Host the demo publicly (e.g., Render, Railway, Azure) for zero-install testing.
- Package the app as a desktop executable for one-click demos.
- Add analytics or logging to monitor usage patterns.

---
Questions or ideas? Open an issue or reach out so we can improve the experience.
# Voicebot 100x Project

Run locally:

1. python -m venv venv
2. source venv/bin/activate   # or venv\Scripts\activate on Windows
3. pip install -r requirements.txt
4. uvicorn voicebot_app:app --reload --host 0.0.0.0 --port 8000

Open http://localhost:8000 in your browser.

To use OpenAI mode, add OPENAI_API_KEY to a .env file.
