
import os
import json
import time

from google import genai
from dotenv import load_dotenv


# --------------------------------------------------
# Configuration
# --------------------------------------------------

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError("GEMINI_API_KEY is missing in .env")

MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")

client = genai.Client(api_key=API_KEY)


# --------------------------------------------------
# Dynamic Career Skill Recommendation Engine
# --------------------------------------------------

def recommend_career_skills(profile, resume_analysis):
    """
    Dynamically identifies the skills required for any
    career goal, compares them with the learner's
    existing capabilities, and generates a roadmap.
    """

    if not profile:
        raise ValueError("Learner profile is required.")

    target_role = profile.get("target_role", "").strip()

    if not target_role:
        raise ValueError("Please provide a target career role.")

    # Extract existing learner information.
    resume_analysis = resume_analysis or {}

    prompt = f"""
You are the Career Skill Recommendation Engine
of EduPath, an adaptive learning platform.

Your responsibility is to analyze ANY career goal,
identify relevant professional skills, compare them
with the learner's existing capabilities, and create
a personalized learning roadmap.

LEARNER PROFILE:
{json.dumps(profile, indent=2)}

RESUME / DOCUMENT ANALYSIS:
{json.dumps(resume_analysis, indent=2)}

TARGET CAREER:
{target_role}

TASK 1: CAREER SKILL RECOMMENDATION

Identify the important skills required for the target
career based on current professional expectations.

Consider:
- Technical skills
- Domain knowledge
- Tools and technologies
- Analytical skills
- Communication and collaboration
- Practical workplace capabilities

Do not restrict your recommendations to a predefined
list of popular career roles.

Support specialized, emerging, interdisciplinary,
and less common career goals.

TASK 2: RESUME SKILL COMPARISON

Compare recommended skills with the learner's actual
profile and document evidence.

Classify each recommended skill as:

- Existing: Supported by the learner's evidence and
  meets the expected proficiency level.
- Needs Improvement: The learner has evidence of the
  skill but has not reached the required level.
- Missing: No supporting evidence was found.

Never assume that a learner knows a skill merely
because it is related to their degree or target role.

Use conservative proficiency assessments.

Use these proficiency levels:
Beginner, Intermediate, Advanced, Expert, Unknown.

TASK 3: SKILL GAP ANALYSIS

For each recommended skill, provide:
- Required proficiency
- Current proficiency
- Status
- Gap description
- Importance
- Reason the skill matters

TASK 4: PERSONALIZED LEARNING ROADMAP

Create a practical learning roadmap based on the
identified gaps.

Prioritize:
1. Important missing skills
2. Skills needing improvement
3. Skills required for practical projects

Each roadmap phase must include:
- Skills to learn
- Learning objectives
- Practical activities
- Expected outcome
- Estimated hours

Do not schedule unnecessary learning for skills
the learner has already mastered.

Return ONLY valid JSON using this structure:

{{
    "target_role": "",
    "role_summary": "",
    "recommended_skills": [
        {{
            "skill": "",
            "category": "",
            "required_level": "",
            "importance": "",
            "reason": ""
        }}
    ],
    "skill_comparison": [
        {{
            "skill": "",
            "current_level": "",
            "required_level": "",
            "status": "",
            "gap_description": "",
            "evidence": []
        }}
    ],
    "learning_roadmap": [
        {{
            "phase": "",
            "duration_hours": 0,
            "skills": [],
            "learning_objectives": [],
            "activities": [],
            "expected_outcome": ""
        }}
    ],
    "summary": {{
        "existing_skills": [],
        "skills_needing_improvement": [],
        "missing_skills": [],
        "total_recommended_skills": 0
    }}
}}

ADDITIONAL RULES:

1. Recommendations must be specific to the target role.
2. Do not hardcode or assume a particular career.
3. Do not invent resume evidence.
4. Do not mark an unsupported skill as existing.
5. Use Unknown when proficiency cannot be established.
6. Explain why recommended skills matter.
7. Make the roadmap achievable for the learner.
8. Avoid repeating the same skill unnecessarily.
9. Return valid JSON only.
"""

    max_retries = 4

    for attempt in range(max_retries):

        try:
            print(
                f"Analyzing career skills... "
                f"Attempt {attempt + 1}/{max_retries}"
            )

            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=prompt,
                config={
                    "response_mime_type": "application/json"
                }
            )

            if not response.text:
                raise ValueError("Gemini returned an empty response.")

            result = json.loads(response.text)

            # Basic output validation
            required_fields = [
                "target_role",
                "recommended_skills",
                "skill_comparison",
                "learning_roadmap",
                "summary"
            ]

            for field in required_fields:
                if field not in result:
                    raise ValueError(
                        f"Missing field in AI response: {field}"
                    )

            return result

        except Exception as error:

            error_message = str(error)

            if (
                "503" in error_message
                or "UNAVAILABLE" in error_message
            ):
                if attempt < max_retries - 1:
                    wait_time = 5 * (2 ** attempt)

                    print(
                        f"Gemini temporarily unavailable. "
                        f"Retrying in {wait_time} seconds..."
                    )

                    time.sleep(wait_time)
                else:
                    raise

            else:
                raise

