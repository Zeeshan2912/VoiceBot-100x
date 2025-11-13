
import logging

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os, difflib, json
from dotenv import load_dotenv

# Try to import OpenAI if available (for API mode)
try:
    import openai
    OPENAI_AVAILABLE = True
except Exception:
    OPENAI_AVAILABLE = False

logger = logging.getLogger("voicebot_app")

load_dotenv()
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if OPENAI_API_KEY and OPENAI_AVAILABLE:
    openai.api_key = OPENAI_API_KEY

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Persona and canned replies
PERSONA = (
    "You are Mohammed Zeeshan Khan, a concise, human, and authentic speaker. "
    "When answering behavioural interview questions, keep tone natural, confident, and humble. "
    "Keep replies between 20-80 words unless the user asks for more detail. "
    "Use first-person, include an example when possible, and close with a sentence about growth."
)

CANNED_QA = {
    "what should we know about your life story in a few sentences": (
        "I grew up curious about computers and built small projects from an early age, which led me to specialize in AI and ML. "
        "I love building tools that help people, and I push myself by taking on problems that require learning new technologies. "
        "I’m always focused on impact and continuous growth."
    ),
    "what's your number 1 superpower": (
        "My number one superpower is rapid learning — I take unfamiliar concepts, break them down, and apply them quickly in real projects. "
        "That helps me ship working prototypes and learn from real feedback."
    ),
    "what are the top 3 areas you'd like to grow in": (
        "1) Systems design for scalable ML production; 2) Advanced prompt & agent orchestration; 3) Leadership & cross-team communication. "
        "I prioritize hands-on projects and mentorship to grow in these areas."
    ),
    "what misconception do your coworkers have about you": (
        "Sometimes colleagues assume I'm reserved because I listen a lot, but I’m actually processing ideas and will speak up with concrete suggestions when it's time. "
        "I work to be more proactive in sharing progress."
    ),
    "how do you push your boundaries and limits": (
        "I deliberately take projects that force me to learn — I split hard problems into focused sprints, seek feedback frequently, and iterate quickly."
    ),
}

CANNED_QUESTIONS = list(CANNED_QA.keys())

def json_error(message: str, status_code: int = 500) -> JSONResponse:
    return JSONResponse({'ok': False, 'error': message}, status_code=status_code)

def fuzzy_answer(user_text: str) -> str:
    text = user_text.lower().strip()
    for q in CANNED_QUESTIONS:
        if q in text:
            return CANNED_QA[q]
    matches = difflib.get_close_matches(text, CANNED_QUESTIONS, n=1, cutoff=0.5)
    if matches:
        return CANNED_QA[matches[0]]
    return (
        "I’m Mohammed Zeeshan Khan — I approach problems by learning quickly, building small experiments, and iterating based on results. "
        "If you’d like, ask me a specific behavioural question and I’ll answer it in detail."
    )

async def call_openai_chat(user_text: str) -> str:
    if not (OPENAI_API_KEY and OPENAI_AVAILABLE):
        return "ERROR_OPENAI_NOT_CONFIGURED"
    messages = [
        {"role": "system", "content": PERSONA},
        {"role": "user", "content": user_text},
    ]
    try:
        resp = openai.ChatCompletion.create(
            model="gpt-3.5-turbo",
            messages=messages,
            max_tokens=250,
            temperature=0.6,
        )
        text = resp.choices[0].message.content.strip()
        return text
    except Exception as e:
        return f"ERROR_OPENAI_API: {str(e)}"

class Query(BaseModel):
    text: str

@app.get("/", response_class=HTMLResponse)
async def index():
    html = r"""<!doctype html>
<html>
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>VoiceBot — 100x Assessment (Demo)</title>
  <style>
    body { font-family: Inter, system-ui, Arial; max-width:800px; margin:30px auto; padding:20px; }
    .card{ border:1px solid #e6e6e6; padding:18px; border-radius:12px; box-shadow:0 6px 18px rgba(0,0,0,0.04)}
    button{ padding:10px 14px; border-radius:8px; }
    .log{white-space:pre-wrap; background:#fafafa; padding:12px; border-radius:8px; margin-top:12px}
    .hint{ color:#666; font-size:13px }
  </style>
</head>
<body>
  <div class="card">
    <h2>VoiceBot — 100x</h2>
    <p class="hint">Mode: <span id="mode">Checking...</span></p>
    <p>Click <strong>Start Recording</strong>, speak one of the behavioural questions (or type), then click <strong>Send</strong>.</p>

    <div>
      <button id="recordBtn">Start Recording</button>
      <button id="stopBtn" disabled>Stop</button>
      <button id="sendBtn">Send</button>
    </div>

    <div style="margin-top:12px">
      <textarea id="textInput" rows="3" style="width:100%" placeholder="Or type your question here"></textarea>
    </div>

    <div style="margin-top:12px; display:flex; gap:8px; align-items:center">
      <label><input type="checkbox" id="autoSpeak" checked> Auto speak response</label>
      <label style="margin-left:auto">Demo mode: <input type="checkbox" id="demoMode"></label>
    </div>

    <div class="log" id="logArea">Logs will appear here...</div>
  </div>

<script>
let mediaRecorder;
let audioChunks = [];
let recognition;
const recordBtn = document.getElementById('recordBtn');
const stopBtn = document.getElementById('stopBtn');
const sendBtn = document.getElementById('sendBtn');
const textInput = document.getElementById('textInput');
const logArea = document.getElementById('logArea');
const modeSpan = document.getElementById('mode');
const demoModeCheckbox = document.getElementById('demoMode');

async function checkMode(){
  try{
    const res = await fetch('/api/health');
    const j = await res.json();
    modeSpan.textContent = j.mode;
    demoModeCheckbox.checked = j.mode.includes('DEMO');
  }catch(e){ modeSpan.textContent = 'Unknown'; }
}
checkMode();

if ('webkitSpeechRecognition' in window || 'SpeechRecognition' in window) {
  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  recognition = new SpeechRecognition();
  recognition.lang = 'en-IN';
  recognition.interimResults = false;
  recognition.maxAlternatives = 1;
  recognition.onresult = (e) => {
    const transcript = e.results[0][0].transcript;
    textInput.value = transcript;
    log('Transcribed: ' + transcript);
  };
  recognition.onerror = (e) => { log('Recognition error: '+ e.error); };
}

recordBtn.onclick = async () => {
  if (recognition) {
    try{ recognition.start(); log('Listening via Web Speech API...'); }catch(e){ log('Speech start error'); }
  } else {
    try{
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      mediaRecorder = new MediaRecorder(stream);
      audioChunks = [];
      mediaRecorder.ondataavailable = event => audioChunks.push(event.data);
      mediaRecorder.start();
      recordBtn.disabled = true; stopBtn.disabled = false;
      log('Recording (raw) — press Stop when done.');
    }catch(e){ log('Microphone access denied or not available.'); }
  }
};

stopBtn.onclick = () => {
  if (recognition) { try{ recognition.stop(); log('Stopped listening.'); }catch(e){} }
  if (mediaRecorder) {
    mediaRecorder.stop();
    mediaRecorder.onstop = () => {
      const audioBlob = new Blob(audioChunks, { type: 'audio/webm' });
      log('Recorded audio (not uploaded). You can type or re-record using the browser speech recognizer if available.');
      recordBtn.disabled = false; stopBtn.disabled = true;
    };
  }
};

sendBtn.onclick = async () => {
  const text = textInput.value.trim();
  if (!text) { log('Type or record a question first.'); return; }
  const demoMode = demoModeCheckbox.checked;
  log('Sending: ' + text + (demoMode? ' (demo mode)': ''));
  const res = await fetch('/api/respond', {
    method: 'POST', headers: {'Content-Type':'application/json'},
    body: JSON.stringify({text, demo: demoMode})
  });
  const j = await res.json();
  if (j.error){ log('Error: ' + j.error); return; }
  log('Reply: ' + j.reply);
  if (document.getElementById('autoSpeak').checked){ speak(j.reply); }
};

function log(msg){
  const t = new Date().toLocaleTimeString();
  logArea.textContent = `[${t}] ${msg}\n` + logArea.textContent;
}

function speak(text){
  if (!('speechSynthesis' in window)) { log('No speech synthesis available in browser.'); return; }
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = 'en-US';
  speechSynthesis.cancel();
  speechSynthesis.speak(utter);
}
</script>
</body>
</html>"""
    return HTMLResponse(content=html)

@app.get('/api/health')
async def health():
    mode = 'DEMO'
    if OPENAI_API_KEY and OPENAI_AVAILABLE:
        mode = 'OPENAI (API)'
    return JSONResponse({'ok': True, 'mode': mode})

@app.post('/api/respond')
async def respond(request: Request):
    try:
        body = await request.json()
    except Exception as exc:
        logger.exception("Failed to parse JSON body for /api/respond")
        return json_error("Invalid JSON payload", status_code=400)

    if not isinstance(body, dict):
        logger.error("Request body for /api/respond is not a JSON object: %s", type(body).__name__)
        return json_error("Request body must be a JSON object", status_code=400)

    try:
        text = (body.get('text') or "").strip()
        if not text:
            return json_error("Question text is required", status_code=400)

        demo_flag = body.get('demo', None)
        use_demo = not (OPENAI_API_KEY and OPENAI_AVAILABLE)
        if demo_flag is True:
            use_demo = True
        if text.lower().startswith('[demo]'):
            text = text[len('[demo]'):].strip()
            use_demo = True

        if use_demo:
            reply = fuzzy_answer(text)
            return JSONResponse({'ok': True, 'reply': reply})

        reply = await call_openai_chat(text)
        if reply.startswith('ERROR_OPENAI'):
            reply = fuzzy_answer(text)
            return JSONResponse(
                {
                    'ok': True,
                    'reply': reply,
                    'note': 'Fell back to demo mode because OpenAI error or not configured.',
                }
            )
        return JSONResponse({'ok': True, 'reply': reply})
    except Exception as exc:
        logger.exception("Unhandled error while processing /api/respond")
        return json_error("Failed to process request", status_code=500)
