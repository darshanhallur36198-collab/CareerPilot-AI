import re


# Canonical skill names map to the spellings commonly found in resumes.
SKILL_ALIASES = {
    "Python": ("python",), "JavaScript": ("javascript", "js"),
    "TypeScript": ("typescript", "ts"), "React": ("react",),
    "Node.js": ("node.js", "nodejs"), "SQL": ("sql",),
    "PostgreSQL": ("postgresql", "postgres"), "MySQL": ("mysql",),
    "MongoDB": ("mongodb", "mongo db"), "Databases": ("database", "databases", "dbms"),
    "REST APIs": ("rest api", "rest apis", "restful api", "restful apis"),
    "FastAPI": ("fastapi", "fast api"), "Django": ("django",),
    "Flask": ("flask",), "Git": ("git",), "GitHub": ("github",),
    "Docker": ("docker",), "Kubernetes": ("kubernetes", "k8s"),
    "Redis": ("redis",), "Linux": ("linux",), "CI/CD": ("ci/cd", "continuous integration", "continuous delivery"),
    "GraphQL": ("graphql",), "Pytest": ("pytest",), "Pandas": ("pandas",),
    "NumPy": ("numpy",), "Scikit-learn": ("scikit-learn", "sklearn"),
    "Microservices": ("microservices", "microservice architecture"),
    "AWS": ("aws", "amazon web services"), "Azure": ("azure",),
    "Google Cloud": ("gcp", "google cloud"),
    "Machine Learning": ("machine learning", "machine-learning", "ml"),
    "Data Analysis": ("data analysis", "data analytics"),
    "Java": ("java",), "C++": ("c++",), "HTML": ("html",), "CSS": ("css",),
    "Testing": ("testing", "unit tests", "test automation"),
    "Agile": ("agile", "scrum"), "Excel": ("excel",), "Figma": ("figma",),
    "Communication": ("communication",), "Leadership": ("leadership",),
    "Project Management": ("project management",),
}

SECTION_ALIASES = {
    "education": ("education", "academic", "university", "degree"),
    "experience": ("experience", "employment", "work history", "professional history"),
    "skills": ("skills", "technologies", "expertise", "competencies"),
    "projects": ("projects", "portfolio", "selected work"),
    "certifications": ("certifications", "certificates", "licenses"),
    "internships": ("internships", "internship"),
}

def _contains(text: str, phrase: str) -> bool:
    phrase = re.escape(phrase.lower()).replace(r"\ ", r"\s+")
    return bool(re.search(r"(?<!\w)" + phrase + r"(?!\w)", text.lower()))


def detect_skills(text: str) -> list[str]:
    return sorted(
        (name for name, aliases in SKILL_ALIASES.items() if any(_contains(text, alias) for alias in aliases)),
        key=str.casefold,
    )


def analyze_resume(text: str) -> dict:
    normalized = text.lower()
    sections = {key: any(_contains(normalized, term) for term in terms) for key, terms in SECTION_ALIASES.items()}
    skills = detect_skills(text)
    bullet_count = len(re.findall(r"(?m)^\s*(?:[-•*]|\d+[.)])\s+", text))
    quantified = len(re.findall(r"\b\d+(?:\.\d+)?\s*(?:%|x|k|m|million|thousand|users|customers|projects|years)\b", normalized))
    word_count = len(re.findall(r"\b\w+\b", text))
    contact = bool(re.search(r"(?<![\w.+-])[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b", text))

    bullet_sections = [name.title() for name in ("experience", "internships", "projects") if sections[name]]
    if bullet_count < 3 and bullet_sections:
        section_list = " and ".join(bullet_sections)
        verb = "Add concise" if bullet_count == 0 else "Add a few more concise"
        bullet_recommendation = (
            f"{verb}, consistently formatted bullet points to your {section_list} section"
            f"{'s' if len(bullet_sections) > 1 else ''} so your work is easy to scan."
        )
    elif bullet_count < 3:
        bullet_recommendation = "Use concise, consistently formatted bullets for project, coursework, internship, or other relevant details when present."
    else:
        bullet_recommendation = "Keep bullets concise and consistently formatted in detected Experience, Internship, and Projects sections."

    # Each category has a fixed maximum. The missing points are exposed so the
    # estimate can be understood and paired with a concrete next step.
    core_sections = ("education", "skills", "projects")
    optional_sections = ("experience", "certifications", "internships")
    missing_sections = [name.title() for name in core_sections if not sections[name]]
    structure_recommendation = (
        f"Add a clearly labeled {', '.join(missing_sections)} section{'s' if len(missing_sections) > 1 else ''} where relevant. Education, Skills, and Projects help show your preparation."
        if missing_sections else "Education, Skills, and Projects are present. Experience, Internships, and Certifications add useful evidence when you have them."
    )
    readability_issues = []
    if word_count < 180:
        readability_issues.append(f"the resume is short at {word_count} words (the estimate uses 180–1,000 words as a guide)")
    elif word_count > 1000:
        readability_issues.append(f"the resume is long at {word_count} words (the estimate uses 180–1,000 words as a guide)")
    if bullet_count < 5:
        readability_issues.append(f"only {bullet_count} formatted bullet point{'s' if bullet_count != 1 else ''} were detected")
    readability_recommendation = (
        "Readability deductions reflect " + " and ".join(readability_issues) + ". " + bullet_recommendation
        if readability_issues else "No word-count or bullet-format deductions were detected; keep the layout consistent."
    )
    category_specs = {
        # Optional sections count when present and are not deducted when absent.
        "Structure": (
            35,
            round(sum(sections[name] for name in core_sections + optional_sections)
                  / (len(core_sections) + sum(sections[name] for name in optional_sections)) * 35),
            structure_recommendation,
        ),
        "Keywords": (25, min(25, len(skills) * 2),
                     "Include role-specific tools and skills only when they accurately describe your skills, coursework, projects, or experience."),
        "Readability": (20, min(20, (10 if 180 <= word_count <= 1000 else 5) + min(10, bullet_count * 2)),
                        readability_recommendation),
        "Impact": (20, min(20, (10 if contact else 0) + min(10, quantified * 2)),
                   ("Your contact email is detectable; in " if contact else "Add a reliable contact email; in ")
                   + (" or ".join(bullet_sections) if bullet_sections else "relevant project, internship, or other resume")
                   + " bullets, include outcomes, scale, or time saved only when you can support the figures."),
    }
    details = {
        name: {"score": earned, "maximum": maximum, "deduction": maximum - earned,
               "recommendation": recommendation}
        for name, (maximum, earned, recommendation) in category_specs.items()
    }
    score = sum(item["score"] for item in details.values())
    strengths = []
    if sections["experience"]:
        strengths.append("Experience section is present and easy to identify.")
    if len(skills) >= 5:
        strengths.append(f"A useful range of skills is visible ({len(skills)} detected).")
    if quantified:
        strengths.append(f"Includes {quantified} measurable result or scale indicator(s).")
    if sections["projects"]:
        strengths.append("Projects give reviewers evidence of applied work.")
    if sections["education"]:
        strengths.append("Education is visible as evidence of your academic background.")
    if sections["certifications"]:
        strengths.append("Certifications are visible as additional role-related preparation.")
    if sections["internships"]:
        strengths.append("Internships provide evidence of applied experience.")
    if contact:
        strengths.append("Contact information includes a detectable email address.")
    if not strengths:
        strengths.append("Resume text was extracted successfully and is ready for targeted improvements.")
    recommendations = []
    if not sections["skills"]:
        recommendations.append("Add a clearly labeled Skills section with role-relevant tools and capabilities.")
    elif len(skills) < 5:
        recommendations.append("Add the specific tools and technical skills you have used to your Skills section.")
    if bullet_count < 3:
        recommendations.append(bullet_recommendation)
    if quantified < 2:
        recommendations.append("Add supported outcomes such as time saved, records processed, or users supported.")
    if not sections["education"]:
        recommendations.append("Add your education or relevant coursework if it supports your target role.")
    if not sections["projects"]:
        recommendations.append("Include one or two relevant projects to show how you apply your skills.")
    else:
        recommendations.append("Strengthen project descriptions with the action you took, what you built, and its purpose. Use only true details; results or numbers are optional.")
    if not contact:
        recommendations.append("Add a professional email address in the contact section.")
    return {
        "score": min(100, score),
        "score_breakdown": {name: value["score"] for name, value in details.items()},
        "score_details": details,
        "sections": sections,
        "skills": skills,
        "word_count": word_count,
        "strengths": strengths,
        "recommendations": recommendations[:5],
        "project_bullet_examples": [
            "Built [specific feature] with [tool] to [user need or task].",
            "Designed [project component] to help [user] complete [task].",
        ] if sections["projects"] else [],
        "text_preview": text[:900],
    }


def _skill_groups() -> list[tuple[str, tuple[str, ...]]]:
    return [(name, aliases) for name, aliases in SKILL_ALIASES.items()]


def match_job(resume_text: str, job_description: str) -> dict:
    resume = resume_text.lower()
    job = job_description.lower()
    matched, missing = [], []
    for canonical, aliases in _skill_groups():
        if any(_contains(job, alias) for alias in aliases):
            (matched if any(_contains(resume, alias) for alias in aliases) else missing).append(canonical)

    # Extract meaningful qualification phrases as well as skills, while filtering
    # boilerplate and deduplicating terms already represented by a skill group.
    qualifications = (
        "bachelor's degree", "bachelor degree", "master's degree", "master degree",
        "computer science", "relevant degree", "years of experience", "api design",
        "microservices", "data structures", "system design", "cloud architecture",
        "problem solving", "technical documentation",
    )
    for phrase in qualifications:
        if _contains(job, phrase) and not any(_contains(resume, phrase) for phrase in (phrase,)):
            if not any(phrase in aliases for _, aliases in _skill_groups()):
                missing.append(phrase.title())

    # Keep technical terms and qualifications ahead of generic inferred tokens.
    missing = list(dict.fromkeys(missing))
    matched = list(dict.fromkeys(matched))
    total = len(matched) + len(missing)
    percentage = round(len(matched) / total * 100) if total else 0
    suggestions = [
        f"If you have used {term}, add a concise example to your skills or project section; otherwise leave it out."
        for term in missing[:4]
    ] or ["Your resume covers the key skills and qualifications detected. Tailor the summary to the role's priorities."]
    return {
        "match_percentage": percentage,
        "matching_keywords": matched[:12],
        "missing_keywords": missing[:12],
        "suggestions": suggestions,
    }
