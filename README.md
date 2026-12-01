# CareerPilot AI

CareerPilot AI is a local-first career workspace for reviewing resumes, comparing them with a job description, preparing for interviews, and polishing resume writing. The React interface connects to a FastAPI backend, which analyzes documents locally and stores resume review history in SQLite.

> ATS scores and job match percentages are estimates from general resume signals and keyword overlap. They are not produced by a commercial applicant tracking system.

## Project Features

### Dashboard

View recent resume analyses, review history, and an ATS estimate trend based on saved reviews. The dashboard also links to the workspace tools. Its job match metric is currently a placeholder; job match results are not saved as dashboard history.

### Resume Analyzer

Upload a PDF or DOCX resume (up to 10 MB) to extract its text and receive local rule-based feedback. The analysis includes detected skills and resume sections, strengths, recommendations, and example project bullets. Scanned image-only PDFs may not provide enough extractable text to analyze.

### ATS Readiness Score

Each resume analysis includes an explainable score out of 100 with a breakdown for structure, keywords, readability, and impact. Treat this as general guidance, not a prediction of how a specific ATS will rank a resume.

### Job Matcher

Compare resume text with a job description to see matching and missing keywords, an estimated keyword match percentage, and suggestions. Matching uses local keyword and synonym rules; results are not persisted.

### Interview Preparation

Generate five practice questions for a selected role, difficulty (Beginner or Intermediate), and category (Technical or HR), with suggested answer frameworks. The backend uses an OpenAI-compatible provider when configured and otherwise uses curated prompts. Suggested answers are prompts to personalize, not claims about your experience.

### Writing Studio

Request a rewrite of a professional summary or experience bullet. With an AI provider configured, the backend requests a fact-preserving rewrite; without one, it returns a clearly labeled rule-based formatting suggestion. Review every suggestion and confirm it reflects your actual experience.

## Technology Stack

- **Frontend:** React, Vite, JavaScript, CSS, Tailwind CSS dependencies/configuration, Lucide icons, and Recharts
- **Backend:** Python, FastAPI, and Uvicorn
- **Resume parsing:** PyMuPDF for PDF files and python-docx for DOCX files
- **Persistence:** SQLite for resume analysis history and extracted analysis results
- **Optional AI:** OpenAI-compatible Chat Completions API, accessed from the backend with HTTPX
- **Configuration:** python-dotenv for backend environment variables

## Project Folder Structure

```text
CareerPilot-AI/
├── backend/
│   ├── __init__.py
│   ├── ai_service.py       # Optional AI provider
│   ├── analyzer.py         # Resume analysis and job matching rules
│   ├── main.py             # FastAPI application and API routes
│   └── parser.py           # PDF and DOCX text extraction
├── src/
│   ├── App.jsx             # React workspace and feature views
│   ├── main.jsx            # Frontend entry point
│   └── styles.css          # Application styles
├── tests/
│   └── test_career_features.py
├── .gitignore
├── AGENTS.md
├── .env.example            # Optional backend configuration template
├── README.md
├── index.html
├── package.json
├── package-lock.json
├── postcss.config.js
├── requirements.txt
├── tailwind.config.js
└── vite.config.js          # Development server and API proxy
```

Generated folders and local data such as `node_modules/`, `dist/`, `.venv/`, and `careerpilot.db` are created locally and are not source modules.

## Prerequisites and Installation

- Node.js `^20.19.0` or `>=22.12.0`, with npm (required by Vite 8)
- Node.js 21 and earlier Node.js 20 releases are not supported by this Vite version
- Python 3.10 or newer
- Windows PowerShell (commands below use PowerShell syntax)

Install the frontend and Python dependencies from the repository root:

```powershell
npm install
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks virtual environment activation due to its execution policy, activate the environment from Command Prompt with `.venv\Scripts\activate.bat`, then run the pip command there.

## Windows Setup Instructions

1. Open PowerShell in the repository folder.
2. Install dependencies using the commands above.
3. To configure optional AI features, create `.env` from the template:

   ```powershell
   Copy-Item .env.example .env
   ```

4. Edit `.env` and add your provider key only if you want AI-assisted interview prompts and writing suggestions. Keep `.env` private and out of version control.
5. Start the backend and frontend in separate PowerShell terminals, following the next sections.

No AI key is required for resume analysis, job matching, or curated/rule-based fallbacks.

## Backend Startup Instructions

From the repository root, activate the virtual environment if needed, then start the FastAPI server:

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn backend.main:app --reload --port 8000
```

The backend listens on `http://127.0.0.1:8000`. The default SQLite database is created as `careerpilot.db` in the current working directory. Set `DATABASE_PATH` to use a different path.

## Frontend Startup Instructions

Open a second PowerShell terminal in the repository root and run:

```powershell
npm run dev
```

Open the local URL printed by Vite, usually `http://localhost:5173`. The Vite development server proxies `/api` requests to `http://127.0.0.1:8000`, so start the backend as well to use the tools.

To create a production frontend bundle, run `npm run build`. Vite writes the output to `dist/`.

## API Documentation (FastAPI Swagger)

With the backend running, open Swagger UI at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). FastAPI also provides ReDoc at [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc).

Implemented endpoints:

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/api/health` | Backend health and whether an AI key is configured |
| `GET` | `/api/analyses` | Up to 20 most recent resume analyses |
| `POST` | `/api/analyze` | Analyze an uploaded PDF or DOCX resume |
| `POST` | `/api/match` | Compare resume text with a job description |
| `POST` | `/api/interview` | Return role-specific interview practice questions |
| `POST` | `/api/improve` | Improve a summary or experience bullet |

Request fields and response schemas are shown in Swagger UI.

## Environment Variable Configuration

The backend loads variables from `.env` in its working directory. `.env.example` contains the supported settings:

| Variable | Purpose | Default |
| --- | --- | --- |
| `AI_API_KEY` | Optional API key for an OpenAI-compatible provider. Leave blank to use local/curated fallbacks. | Empty |
| `AI_BASE_URL` | Provider API base URL. | `https://api.openai.com/v1` |
| `AI_MODEL` | Model identifier sent to the provider. | `gpt-4o-mini` |
| `DATABASE_PATH` | SQLite database file path. | `./careerpilot.db` |

The API key is used by the backend for interview generation and writing assistance. Resume analysis and job matching run with local rules. Do not place secrets in frontend files or commit `.env`.

## How to Run Tests

The backend tests use Python's built-in `unittest` framework. With the virtual environment active, run from the repository root:

```powershell
python -m unittest discover -s tests -v
```

The current suite covers resume analysis recommendations, keyword matching, interview question behavior, and writing fallback behavior. The frontend does not currently define a test script in `package.json`.

## Future Improvements

These are possible next steps and are not implemented features:

- Persist and review job match results alongside resume analyses.
- Add user-controlled export and deletion for saved analysis history.
- Add frontend component and end-to-end tests.
- Add deployment and production configuration guidance.

## Data and Privacy

Resume analysis text and results are stored in the local SQLite database. The analyzer itself does not send resume text to the AI provider. When AI features are enabled, interview prompts and writing requests are sent from the backend to the configured provider. Keep local resumes, database files, and `.env` out of version control, and review generated suggestions before using them.
