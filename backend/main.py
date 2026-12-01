import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .ai_service import provider
from .analyzer import analyze_resume, match_job
from .parser import extract_text

load_dotenv()
DB_PATH = Path(os.getenv("DATABASE_PATH", "./careerpilot.db"))
app = FastAPI(title="CareerPilot AI API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


def connect():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    with connect() as db:
        db.execute("CREATE TABLE IF NOT EXISTS analyses (id INTEGER PRIMARY KEY AUTOINCREMENT, filename TEXT NOT NULL, score INTEGER NOT NULL, result TEXT NOT NULL, created_at TEXT NOT NULL)")


initialize_db()


class MatchRequest(BaseModel):
    resume_text: str = Field(min_length=10)
    job_description: str = Field(min_length=20)


class InterviewRequest(BaseModel):
    role: str = "Software Engineer"
    difficulty: str = "Beginner"
    category: str = "Technical"


class ImproveRequest(BaseModel):
    content: str = Field(min_length=8)
    kind: str = "summary"


def _interview_set(role: str, difficulty: str, category: str) -> list[dict]:
    role_lower = role.casefold()
    is_python_backend = any(term in role_lower for term in ("python", "backend", "back-end", "api developer"))
    if category == "HR":
        prompts = [
            (f"What interests you about the {role} role and this kind of work?", "Connect one real experience or interest to the role, then explain the contribution you hope to make."),
            ("Tell me about a time you received difficult feedback.", "Use STAR: give the context, describe the feedback, explain what you changed, and share the outcome."),
            (f"Describe a time you worked with others to deliver a result relevant to {role}.", "Explain the shared goal, your specific contribution, how you handled coordination, and the result."),
            ("How do you prioritize when several important tasks compete for your time?", "Describe how you clarify deadlines and impact, agree priorities with others, and communicate changes."),
            ("What skill are you currently developing for your next role?", "Name a real skill, explain why it matters for this role, and give a concrete step you are taking to improve it."),
        ]
        if difficulty == "Intermediate":
            prompts = [
                (f"What makes this {role} opportunity a strong next step for you?", "Connect your longer-term direction to evidence from your experience and the specific needs of the role."),
                ("Tell me about feedback that required you to change how you work.", "Explain the context, how you responded, the behavior you changed, and what evidence showed the change helped."),
                (f"Describe a disagreement on work connected to {role} and how you reached a decision.", "Summarize the competing needs, how you listened and used evidence, the decision, and the working relationship afterward."),
                ("How do you reset expectations when a delivery commitment is at risk?", "Raise the issue early, explain impact and options, agree a revised plan, and follow through with updates."),
                ("What professional development goal are you pursuing, and how will you measure progress?", "Name a role-relevant goal, the steps and feedback you will use, and a practical sign of improvement."),
            ]
    elif is_python_backend and difficulty == "Beginner":
        prompts = [
            ("How would you design a Python function that validates an incoming API request?", "Outline input checks, clear error handling, a small test for valid and invalid input, and readable naming."),
            ("How would you build a simple REST endpoint with FastAPI?", "Cover the route and HTTP method, Pydantic request and response models, status codes, and one endpoint test."),
            ("How would you store and retrieve data for a backend feature using SQL?", "Identify the data and relationships, describe a parameterized query or ORM operation, and mention validation."),
            ("How do you handle an exception in a Python API without hiding useful information?", "Catch expected errors, return an appropriate HTTP response, log safe diagnostic context, and test the failure path."),
            ("How would you use GitHub to collaborate on a backend change?", "Describe a focused branch and commit, a pull request with context, review, and checks before merging."),
        ]
    elif is_python_backend:
        prompts = [
            ("How would you evaluate trade-offs when designing a FastAPI endpoint for a high-traffic resource?", "Discuss request validation, pagination or caching, latency and consistency constraints, observability, and tests."),
            ("How would you investigate slow SQL queries in a Python service?", "Reproduce and measure the query, inspect its plan and indexes, check data volume, then benchmark a safe change."),
            ("How would you design REST API error responses that remain useful as a service evolves?", "Cover consistent status codes and error schema, safe client detail, traceable logs, compatibility, and contract tests."),
            ("How would you make a Python backend reliable when a database or downstream service is unavailable?", "Explain timeouts, bounded retries where safe, transaction boundaries, idempotency, monitoring, and failure tests."),
            ("How would you review a GitHub pull request that changes a backend data model?", "Check migration safety, compatibility, query behavior, tests, rollback plan, and whether the change solves the stated need."),
        ]
    elif difficulty == "Beginner":
        prompts = [
            (f"What does a typical {role} task look like, and how would you approach one?", "Describe the goal, your steps, how you would check the result, and when you would ask for feedback."),
            (f"Which tools or methods would you use for a common {role} responsibility?", "Name only tools you know, explain what each helps with, and connect them to a relevant example."),
            (f"Tell me about a project where you solved a problem relevant to {role}.", "Use STAR and make your individual actions and the result clear."),
            (f"How would you respond if a {role} task changed after you had started it?", "Clarify the new goal, identify what changes, communicate impact, and agree on next steps."),
            (f"How do you check the quality of your {role} work before sharing it?", "Explain a role-appropriate review or validation step and how you address issues you find."),
        ]
    else:
        prompts = [
            (f"How would you evaluate the trade-offs in a complex {role} decision?", "State constraints, compare viable options, support a recommendation with evidence, and explain how you would validate it."),
            (f"How would you improve a {role} process that repeatedly misses its goals?", "Define a baseline, find the bottleneck from evidence, test a focused change, and measure the result."),
            (f"Walk me through a difficult {role} problem and how you resolved it.", "Explain the context, alternatives considered, your decision, validation, and what you learned."),
            (f"How would you manage conflicting requirements on a {role} project?", "Clarify underlying needs, surface constraints, compare impact, and document an agreed decision."),
            (f"How do you assess whether your {role} work is producing the intended result?", "Define a relevant measure, gather feedback or data, and explain how you would adjust based on findings."),
        ]
    if category == "HR" and difficulty == "Intermediate":
        prompts[3] = ("How do you prioritize competing tasks when deadlines and stakeholder needs conflict?", "Explain how you compare impact and urgency, align expectations, communicate trade-offs, and revisit the plan.")
    return [{"question": question, "answer": answer} for question, answer in prompts]


def _valid_question_set(value, role: str) -> bool:
    if not isinstance(value, list) or len(value) != 5:
        return False
    seen = set()
    for item in value:
        if not isinstance(item, dict) or not isinstance(item.get("question"), str) or not isinstance(item.get("answer"), str):
            return False
        question, answer = item["question"].strip(), item["answer"].strip()
        normalized = " ".join(question.casefold().split())
        if len(question) < 20 or len(answer) < 25 or normalized in seen or not question.endswith("?"):
            return False
        seen.add(normalized)
    role_terms = {term.casefold() for term in re.findall(r"[a-z0-9+#]+", role) if term.casefold() not in {"developer", "engineer", "senior", "junior"}}
    return not role_terms or all(
        any(term in item["question"].casefold() for term in role_terms)
        for item in value
    )


@app.get("/api/health")
def health():
    return {"status": "ok", "ai_configured": bool(os.getenv("AI_API_KEY", "").strip())}


@app.get("/api/analyses")
def history():
    with connect() as db:
        rows = db.execute("SELECT id, filename, score, created_at, result FROM analyses ORDER BY id DESC LIMIT 20").fetchall()
    return [{"id": row["id"], "filename": row["filename"], "score": row["score"], "created_at": row["created_at"], "result": json.loads(row["result"])} for row in rows]


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)):
    filename = file.filename or "resume"
    if not filename.lower().endswith((".pdf", ".docx")):
        raise HTTPException(status_code=400, detail="Only PDF and DOCX files are supported.")
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File must be smaller than 10 MB.")
    try:
        text = extract_text(filename, content)
    except Exception as error:
        raise HTTPException(status_code=400, detail=f"Could not read this document: {error}") from error
    if len(text.strip()) < 40:
        raise HTTPException(status_code=400, detail="Very little text could be extracted. Check that the file is not an image-only scan.")
    result = analyze_resume(text)
    result["filename"] = filename
    result["resume_text"] = text
    result["ai_enhanced"] = False
    result["analysis_note"] = "Local, rule-based analysis. ATS results are estimates, not scores from an actual ATS."
    created_at = datetime.now(timezone.utc).isoformat()
    with connect() as db:
        cursor = db.execute("INSERT INTO analyses (filename, score, result, created_at) VALUES (?, ?, ?, ?)", (filename, result["score"], json.dumps(result), created_at))
        result["id"] = cursor.lastrowid
        db.commit()
    return result


@app.post("/api/match")
def job_match(payload: MatchRequest):
    return match_job(payload.resume_text, payload.job_description)


@app.post("/api/interview")
async def interview(payload: InterviewRequest):
    role, difficulty, category = payload.role.strip() or "Software Engineer", payload.difficulty, payload.category
    if difficulty not in {"Beginner", "Intermediate"} or category not in {"Technical", "HR"}:
        raise HTTPException(status_code=400, detail="Choose Beginner or Intermediate and Technical or HR.")
    prompt = (f"Create exactly five distinct, grammatical {difficulty.lower()} {category} interview questions specifically for the target role: {role}. "
              "Reflect the selected style and difficulty in both the questions and answer frameworks. Avoid generic or repeated questions. "
              "For every question provide a concise suggested answer framework, not fabricated candidate claims. Return only a JSON array of objects with string keys question and answer; each question must end with a question mark.")
    # Keep this requested beginner technical set deterministic and complete: each
    # question covers one of the specified Python backend fundamentals.
    if role.casefold() == "python backend developer" and difficulty == "Beginner" and category == "Technical":
        questions = _interview_set(role, difficulty, category)
        return {"role": role, "difficulty": difficulty, "category": category, "questions": questions,
                "source": "Curated role-specific practice prompts. Suggested answers are frameworks to personalize, not claims about your experience."}
    try:
        generated = await provider.generate(prompt)
        if generated:
            start, end = generated.find("["), generated.rfind("]")
            if start >= 0 and end > start:
                questions = json.loads(generated[start:end + 1])
                if _valid_question_set(questions, role):
                    return {"role": role, "difficulty": difficulty, "category": category, "questions": questions,
                            "source": "AI-generated; personalize the suggested answer frameworks."}
    except Exception:
        pass
    return {"role": role, "difficulty": difficulty, "category": category, "questions": _interview_set(role, difficulty, category),
            "source": "Curated role-specific practice prompts. Suggested answers are frameworks to personalize, not claims about your experience."}


@app.post("/api/improve")
async def improve(payload: ImproveRequest):
    kind = payload.kind if payload.kind in {"summary", "bullet"} else "summary"
    instruction = "Rewrite this as a concise, specific professional resume summary" if kind == "summary" else "Rewrite this as a clear, direct resume accomplishment bullet"
    prompt = f"{instruction}. Preserve the source's actual experience, skills, and meaning. Do not invent or imply metrics, tools, titles, credentials, responsibilities, or outcomes not stated. Avoid generic filler such as 'results-driven' or 'proven track record'. Return only one practical rewrite. Source: {payload.content}"
    try:
        generated = await provider.generate(prompt)
        if generated:
            return {"improved": generated, "source": "AI-assisted; review for accuracy before use."}
    except Exception:
        pass
    content = " ".join(payload.content.split()).strip()
    if kind == "summary":
        # Without an AI provider, a faithful editorial cleanup is safer than inferring experience.
        improved = re.sub(r"\s+([,.;:!?])", r"\1", content)
        improved = re.sub(r"\s+", " ", improved).strip()
        if improved:
            improved = improved[0].upper() + improved[1:]
        if improved and improved[-1] not in ".!?":
            improved += "."
    else:
        verbs = ["Led", "Built", "Improved", "Delivered", "Streamlined", "Created", "Developed", "Managed", "Designed", "Implemented"]
        improved = content[0].upper() + content[1:] if content else content
        if not any(improved.lower().startswith(verb.lower()) for verb in verbs):
            improved = f"Delivered {improved[0].lower() + improved[1:]}" if improved else improved
        if not improved.endswith("."):
            improved += "."
    return {"improved": improved, "source": "Rule-based formatting suggestion. Review and add only accurate details."}
