
from agent.career_skill_recommender import recommend_career_skills

profile = {
    "career_goal": "Build a career in technology",
    "target_role": "Product Manager",
    "current_skills": [
        "Basic Python",
        "SQL",
        "Communication"
    ],
    "experience": "Beginner",
    "hours_per_week": 10
}

resume_analysis = {
    "skills": ["Python", "SQL", "Communication"],
    "tools": ["MySQL"],
    "projects": ["EduPath"],
    "experience": ["Beginner"],
    "certifications": [],
    "evidence": [
        "Practiced SQL queries",
        "Built an EduPath project"
    ],
    "summary": "Beginner learner with basic Python and SQL knowledge."
}

result = recommend_career_skills(
    profile,
    resume_analysis
)

print(json.dumps(result, indent=2))
