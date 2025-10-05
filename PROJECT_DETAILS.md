## Email Marketing with Email Tracking — Project Details

### Overview
- Backend: Flask API (`flask_api.py`) with APScheduler and SQLAlchemy
- DB: Defaults to local SQLite (`app.db`) with optional MySQL
- Frontend: React (Create React App) in `frontend/`
- AI: Groq via `langchain-groq` to generate email content
- SMTP: Zoho SMTP for sending emails

### Requirements
- Python 3.10+
- Node.js 18+ and npm

### Environment Variables
Create a `.env` at the project root. You can copy from `.env.example`.
- GROQ_API_KEY: Groq API key
- ZOHO_EMAIL: Zoho sender email address
- ZOHO_APP_PASSWORD: Zoho app password
- USE_SQLITE: `1` to use local SQLite (recommended locally)
- SQLITE_URL: Optional, default `sqlite:///app.db`
- MySQL (optional): `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` (set `USE_SQLITE=0` to use)

### Backend Setup (Windows PowerShell)
1) Create and activate a virtual environment
```powershell
cd "C:\Users\mrdar\Email-Marketing-with-Email-Tracking-main\Email-Marketing-with-Email-Tracking-main"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2) Install dependencies
```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

3) Start the backend
```powershell
python .\flask_api.py
```
- Backend runs at: `http://localhost:8000`

### Frontend Setup (new PowerShell tab)
```powershell
cd "C:\Users\mrdar\Email-Marketing-with-Email-Tracking-main\Email-Marketing-with-Email-Tracking-main\frontend"
npm ci
npm start
```
- Frontend runs at: `http://localhost:3000`

### API Endpoints
- GET `/api/email-records`
  - Query params: `start_date`, `end_date` (YYYY-MM-DD), `sector`, `state`
- POST `/api/email-records`
  - Body: `{ recipient_email, company_name?, contact_person?, mobile_number?, profile?, sector?, state?, success?, error_message?, attachment_name? }`
- POST `/send-emails`
  - Multipart form: `recipients_csv` (CSV), optional `attachment`, `prompt`, `sector`, `state`
- POST `/schedule-emails`
  - Multipart form: `recipients_csv`, optional `attachment`, `ai_prompt`, `sector`, `state`, `scheduled_time` (ISO8601)

### CSV Columns (expected)
- Minimum: `Email`
- Better results: `Email`, `Contact Person`, `Name of the Exhibitor`, `Sector`, `State`, `Profile`

### Timezones and Date Filters
- Records are stored with naive datetimes in IST.
- Backend converts incoming `start_date`/`end_date` to naive IST for filtering.

### Troubleshooting
- Network errors on Email Tracking:
  - Ensure backend is running at `http://localhost:8000` and CORS is enabled (it is by default).
  - Ensure `.env` is present and `USE_SQLITE=1` for local runs without MySQL.
- 500 on `/send-emails` or `/schedule-emails`:
  - Provide valid `GROQ_API_KEY`, `ZOHO_EMAIL`, `ZOHO_APP_PASSWORD` in `.env`.
- DB issues:
  - Delete `app.db` if schema changed and restart; or use MySQL by setting `USE_SQLITE=0` and DB env vars.

### Scheduling Storage
- APScheduler uses `scheduler.db` SQLite for job storage.
- Email records are stored in `app.db` by default.

### Development Tips
- Frontend base URL is set in `frontend/src/config.ts` (`http://localhost:8000`).
- To change ports, update `config.ts` and the backend run port together.
