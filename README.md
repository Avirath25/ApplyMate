# ApplyMate – Smart Student Placement & Application Assistant

> **"Enter Once. Apply Everywhere."**

ApplyMate is an end-to-end student placement and application productivity platform consisting of:
1. **Web Application** (`frontend/`): React + TypeScript + Vite + Tailwind CSS
2. **Backend API** (`backend/`): Python + FastAPI + MongoDB (`motor`) + JWT Auth + AI/Rule-Based Extraction Engine
3. **Chrome Extension** (`extension/`): Manifest V3 extension for Google Forms & standard HTML job application autofill

---

## Project Structure

```
AI_DOST/
├── backend/
│   ├── app/
│   │   ├── core/          # Config, MongoDB connection & indexes, JWT/bcrypt security
│   │   ├── routers/       # Auth, Profile, Resumes, Autofill, Opportunities, Messages, Assistant, Applications, Notifications, Integrations
│   │   ├── schemas/       # Pydantic request/response models
│   │   ├── services/      # Profile completion, Resume parser, Autofill matcher, AI provider
│   │   └── main.py        # FastAPI app & Swagger docs (/api/docs)
│   ├── tests/             # Pytest unit & integration tests
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/           # Axios client with JWT refresh interceptor
│   │   ├── components/    # Responsive Sidebar Layout (12 modules + Dark Mode)
│   │   ├── context/       # AuthContext & Theme state
│   │   └── pages/         # Dashboard, Profile, Resumes, Smart Apply, Autofill, Messages, AI Assistant, Applications, Notifications, Integrations, Settings, Help
│   └── package.json
├── extension/
│   ├── manifest.json      # Chrome Extension Manifest V3
│   ├── background.js      # Service worker communicating with ApplyMate API
│   ├── content.js         # Google Forms & HTML form detector + safe autofill (never auto-submits)
│   ├── popup.html/css/js  # Review & confirmation UI
├── .env.example
├── DEVELOPMENT_STATUS.md
└── README.md
```

---

## Prerequisites

- **Python 3.11+**
- **Node.js 18+**
- **MongoDB** (local `mongodb://localhost:27017` or MongoDB Atlas URI)

---

## Local Setup & Running

### 1. Backend (FastAPI + MongoDB)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
# Configure backend\.env (see ..\.env.example)
uvicorn app.main:app --reload --port 8000
```
- Swagger API Docs: `http://localhost:8000/api/docs`

### 2. Frontend (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
- Web App: `http://localhost:5173`

### 3. Chrome Extension (Manifest V3)
1. Open Chrome and go to `chrome://extensions`.
2. Enable **Developer mode**.
3. Click **Load unpacked** and select the `extension/` directory.
4. Click the ApplyMate extension icon, sign in with your ApplyMate account, and click **Scan Form** on any Google Form or job application page.

---

## Running Tests

### Backend Unit & Integration Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

### Frontend Production Build Check
```powershell
cd frontend
npm run build
```

---

## Optional External Integrations

Core functionality (authentication, profile, resumes, rule-based autofill, Smart Apply, message extraction, AI assistant fallback, application tracker, notifications) works **out-of-the-box without external API keys**.

To enable enhanced AI or messaging integrations, set these variables in `backend/.env`:
- **AI Provider**: `AI_PROVIDER=openai` (with `OPENAI_API_KEY`) or `AI_PROVIDER=gemini` (with `GEMINI_API_KEY`)
- **WhatsApp Business Cloud API**: `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN`
- **SMTP Email**: `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`
