import unittest
from unittest.mock import AsyncMock, patch

from backend.analyzer import analyze_resume, match_job
from backend.main import ImproveRequest, InterviewRequest, improve, interview


class AnalyzerFeatureTests(unittest.TestCase):
    def test_resume_detects_requested_skills_only_when_present(self):
        result = analyze_resume("Python FastAPI builds REST APIs on GitHub with SQL databases and Machine Learning.")
        self.assertEqual(
            set(result["skills"]),
            {"Python", "FastAPI", "REST APIs", "GitHub", "SQL", "Databases", "Machine Learning"},
        )
        absent = analyze_resume("A reliable developer with clear communication skills.")
        self.assertNotIn("Python", absent["skills"])
        self.assertNotIn("FastAPI", absent["skills"])

    def test_score_breakdown_explains_deductions_and_recommendations(self):
        result = analyze_resume("Python developer")
        self.assertEqual(sum(result["score_breakdown"].values()), result["score"])
        for detail in result["score_details"].values():
            self.assertEqual(detail["maximum"] - detail["score"], detail["deduction"])
            self.assertTrue(detail["recommendation"])

    def test_existing_experience_is_never_recommended_as_missing(self):
        result = analyze_resume(
            "Education\nBSc\nExperience\nDeveloper\nSkills\nPython\nProjects\nPortfolio"
        )
        self.assertTrue(result["sections"]["experience"])
        self.assertFalse(any("add an experience section" in item.lower() for item in result["recommendations"]))
        self.assertTrue(any("experience" in item.lower() and "bullet" in item.lower()
                            for item in result["recommendations"]))

    def test_fresher_resume_without_experience_is_not_penalized(self):
        result = analyze_resume(
            "Education\nBSc Computer Science\nTechnical Skills\nPython SQL Git\n"
            "Projects\nCampus Event Planner\nBuilt a planner for student events."
        )
        self.assertFalse(result["sections"]["experience"])
        self.assertTrue(result["sections"]["education"])
        self.assertTrue(result["sections"]["skills"])
        self.assertTrue(result["sections"]["projects"])
        self.assertEqual(result["score_details"]["Structure"]["score"], 35)
        recommendations = " ".join(result["recommendations"]).lower()
        self.assertNotIn("add an experience", recommendations)
        self.assertNotIn("fake", recommendations)
        self.assertIn("project descriptions", recommendations)

    def test_certifications_and_internships_are_detected_as_optional_strengths(self):
        result = analyze_resume(
            "Education\nBSc\nSkills\nPython\nProjects\nDemo app\n"
            "Certifications\nCloud fundamentals\nInternships\nSoftware intern"
        )
        self.assertTrue(result["sections"]["certifications"])
        self.assertTrue(result["sections"]["internships"])
        self.assertTrue(any("Certifications" in item for item in result["strengths"]))
        self.assertTrue(any("Internships" in item for item in result["strengths"]))

    def test_detected_email_is_never_recommended_as_missing(self):
        result = analyze_resume(
            "Education\nBSc\nExperience\nDeveloper\nSkills\nPython\nProjects\nPortfolio\nContact\n" 
            "dev.name+jobs@example.com"
        )
        self.assertTrue(any("email address" in item for item in result["strengths"]))
        self.assertFalse(any("add" in item.lower() and "email" in item.lower()
                             for item in result["recommendations"]))
        self.assertNotIn("Add a reliable contact email", result["score_details"]["Impact"]["recommendation"])

    def test_bullet_advice_uses_present_sections_and_detected_formatting(self):
        result = analyze_resume(
            "Education\nBSc\nExperience\nDeveloper\nProjects\nTask tracker\n- Built a task list"
        )
        recommendation = " ".join(result["recommendations"])
        self.assertIn("Experience and Projects sections", recommendation)
        self.assertIn("formatted bullet points", result["score_details"]["Readability"]["recommendation"])
        self.assertEqual(len(result["project_bullet_examples"]), 2)
        self.assertTrue(all("[" in example and "]" in example
                            for example in result["project_bullet_examples"]))

    def test_job_match_filters_boilerplate_and_matches_synonyms_once(self):
        result = match_job(
            "Built REST APIs with Python and PostgreSQL.",
            "Responsibilities include required knowledge of Python, RESTful APIs, PostgreSQL, FastAPI, and basic skills.",
        )
        self.assertEqual(result["matching_keywords"], ["Python", "PostgreSQL", "REST APIs"])
        self.assertEqual(result["missing_keywords"], ["FastAPI"])
        self.assertTrue(all(word not in " ".join(result["missing_keywords"]).lower() for word in ("required", "responsibilities", "basic", "knowledge")))
        self.assertEqual(len(result["missing_keywords"]), len(set(result["missing_keywords"])))
        self.assertIn("FastAPI", result["suggestions"][0])


class EndpointFeatureTests(unittest.IsolatedAsyncioTestCase):
    async def test_python_backend_interview_returns_five_role_specific_questions(self):
        with patch("backend.main.provider.generate", new=AsyncMock(return_value=None)):
            result = await interview(InterviewRequest(role="Python Backend Developer", difficulty="Beginner", category="Technical"))
        questions = result["questions"]
        self.assertEqual(len(questions), 5)
        self.assertEqual(result["role"], "Python Backend Developer")
        self.assertEqual(result["difficulty"], "Beginner")
        self.assertEqual(result["category"], "Technical")
        text = " ".join(item["question"] + " " + item["answer"] for item in questions).lower()
        self.assertTrue(all(item["question"].endswith("?") and item["answer"] for item in questions))
        for topic in ("python", "fastapi", "rest", "sql", "exception", "github"):
            self.assertIn(topic, text)
        self.assertTrue(all(len(item["answer"]) >= 25 for item in questions))
        self.assertEqual(len({item["question"].casefold() for item in questions}), 5)

    async def test_blank_role_defaults_to_software_engineer(self):
        with patch("backend.main.provider.generate", new=AsyncMock(return_value=None)):
            result = await interview(InterviewRequest(role="  ", difficulty="Beginner", category="Technical"))
        self.assertEqual(result["role"], "Software Engineer")
        self.assertTrue(all("Software Engineer" in item["question"] for item in result["questions"]))

    async def test_each_generated_set_keeps_its_own_selected_role(self):
        with patch("backend.main.provider.generate", new=AsyncMock(return_value=None)):
            python_set = await interview(InterviewRequest(role="Python Backend Developer"))
            analyst_set = await interview(InterviewRequest(role="Data Analyst"))
        self.assertEqual(python_set["role"], "Python Backend Developer")
        self.assertEqual(analyst_set["role"], "Data Analyst")
        self.assertTrue(all("Data Analyst" in item["question"] for item in analyst_set["questions"]))

    async def test_requested_python_set_ignores_unrelated_ai_questions(self):
        generate = AsyncMock(return_value='[{"question":"How do you improve team communication?","answer":"Discuss a practical way you share updates, listen, and confirm next steps."}]')
        with patch("backend.main.provider.generate", new=generate):
            result = await interview(InterviewRequest(role="Python Backend Developer", difficulty="Beginner", category="Technical"))
        self.assertEqual(generate.await_count, 0)
        combined = " ".join(item["question"] for item in result["questions"]).lower()
        self.assertIn("fastapi", combined)
        self.assertIn("github", combined)

    async def test_malformed_ai_interview_output_uses_curated_set(self):
        with patch("backend.main.provider.generate", new=AsyncMock(return_value='[{"question":"Bad?","answer":"Too short"}]')):
            result = await interview(InterviewRequest(role="Data Analyst", difficulty="Intermediate", category="Technical"))
        self.assertEqual(len(result["questions"]), 5)
        self.assertIn("Curated", result["source"])
        self.assertTrue(any("trade-offs" in item["question"] for item in result["questions"]))

    async def test_hr_style_and_difficulty_change_the_question_set(self):
        with patch("backend.main.provider.generate", new=AsyncMock(return_value=None)):
            beginner = await interview(InterviewRequest(role="Python Backend Developer", difficulty="Beginner", category="HR"))
            intermediate = await interview(InterviewRequest(role="Python Backend Developer", difficulty="Intermediate", category="HR"))
        self.assertEqual(len(beginner["questions"]), 5)
        self.assertEqual(len(intermediate["questions"]), 5)
        self.assertEqual(beginner["role"], intermediate["role"])
        self.assertEqual(beginner["category"], "HR")
        self.assertEqual(intermediate["difficulty"], "Intermediate")
        self.assertNotEqual(
            [item["question"] for item in beginner["questions"]],
            [item["question"] for item in intermediate["questions"]],
        )
        self.assertIn("feedback", " ".join(item["question"].lower() for item in intermediate["questions"]))

    async def test_summary_fallback_preserves_facts_without_generic_claims(self):
        source = "Python developer with FastAPI experience"
        with patch("backend.main.provider.generate", new=AsyncMock(return_value=None)):
            result = await improve(ImproveRequest(content=source, kind="summary"))
        self.assertEqual(result["improved"], "Python developer with FastAPI experience.")
        self.assertNotIn("measurable outcomes", result["improved"])
        self.assertNotIn("proven track record", result["improved"])


if __name__ == "__main__":
    unittest.main()
