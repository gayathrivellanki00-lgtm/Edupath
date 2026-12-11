
import os
import json
import time
import streamlit as st

from google import genai
from dotenv import load_dotenv


# =========================================================
# ENVIRONMENT CONFIGURATION
# =========================================================

load_dotenv()


def get_gemini_client():
    """
    Supports both local development (.env)
    and Streamlit Cloud (st.secrets).
    """

    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        api_key = ""

    if not api_key:
        api_key = os.getenv("GEMINI_API_KEY", "")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    return genai.Client(api_key=api_key)


# =========================================================
# HELPER FUNCTION
# =========================================================

def clean_list(items):
    """Remove empty values and duplicates."""

    if not isinstance(items, list):
        return []

    cleaned = []
    seen = set()

    for item in items:

        if isinstance(item, dict):
            continue

        item = str(item).strip()

        if item and item.lower() not in seen:
            seen.add(item.lower())
            cleaned.append(item)

    return cleaned


# =========================================================
# DYNAMIC CAREER SKILL ANALYZER
# =========================================================

def analyze_skill_gaps(profile, document_analysis):

    profile = profile if isinstance(profile, dict) else {}

    document_analysis = (
        document_analysis
        if isinstance(document_analysis, dict)
        else {}
    )

    # -----------------------------------------------------
    # GET SELECTED CAREER ROLE
    # -----------------------------------------------------

    provided_role = (
        profile.get("target_role")
        or profile.get("career_goal")
        or ""
    )

    provided_role = (
        provided_role.strip()
        if isinstance(provided_role, str)
        else ""
    )

    # -----------------------------------------------------
    # DETERMINE TARGET ROLE
    # -----------------------------------------------------

    if provided_role:

        role_instruction = f"""
The learner selected this career goal:

{provided_role}

Use this exact career goal as the target role.
Do not replace it with an unrelated career.
"""

    else:

        role_instruction = """
No target role was explicitly selected.

Infer the most suitable career role using the
learner's actual resume evidence.

Do not automatically select Product Manager.

If the resume does not provide enough evidence,
return "Unknown" as the target role.
"""

    # -----------------------------------------------------
    # BUILD AI PROMPT
    # -----------------------------------------------------

    prompt = f"""
You are EduPath, an AI-powered career skill recommendation
and skill gap analysis system.

Your task is to dynamically identify the skills required
for the learner's target career and compare them with
the learner's resume.

=========================================================
TARGET ROLE
=========================================================

{role_instruction}

=========================================================
LEARNER PROFILE
=========================================================

{json.dumps(profile, indent=2)}

=========================================================
RESUME ANALYSIS
=========================================================

{json.dumps(document_analysis, indent=2)}

=========================================================
1. RECOMMENDED SKILLS
=========================================================

Generate approximately 8 to 15 important skills required
for the identified target role.

IMPORTANT:

- Generate skills dynamically based on the target role.
- Use relevant industry knowledge.
- Do not use a fixed career-to-skills mapping.
- Do not assume every learner wants Product Management.
- Include technical and non-technical skills where relevant.
- Include foundational and role-specific skills.
- Avoid unrelated or unnecessary skills.
- Do not generate skills simply to increase the list size.

The recommended skills must be relevant to the actual
target career, even if it is an uncommon career.

=========================================================
2. EXISTING SKILLS
=========================================================

Identify skills supported by the uploaded resume.

Use the resume analysis as the source of truth.

You may consider:

- Skills
- Tools
- Projects
- Experience
- Certifications
- Evidence

Do not claim that the learner knows a skill without
supporting resume evidence.

=========================================================
3. MISSING SKILLS
=========================================================

Compare recommended skills with existing resume skills.

Identify recommended skills that are not demonstrated
in the resume.

IMPORTANT:

- Consider equivalent skill names and common variations.
- Do not mark a skill missing if the resume clearly
  demonstrates an equivalent skill.
- Do not invent existing skills.
- A tool mentioned in the resume does not automatically
  prove proficiency in every feature of that tool.

=========================================================
4. PROFICIENCY GAPS
=========================================================

Identify important skills where the learner already has
some evidence but needs further development.

Use only these current levels:

Beginner
Intermediate
Advanced
Unknown

Use only these required levels:

Beginner
Intermediate
Advanced

For a missing skill, current_level should be "Unknown".

For an existing skill, estimate its level from the
actual resume evidence.

Return approximately 3 to 6 important development gaps.

=========================================================
5. PRIORITY
=========================================================

Use only:

High
Medium
Low

Prioritize skills based on their importance to the
target role.

=========================================================
6. EVIDENCE
=========================================================

Evidence must come from the actual resume analysis.

Never invent projects, experience, or achievements.

For missing skills, use an empty evidence array.

=========================================================
OUTPUT FORMAT
=========================================================

Return ONLY valid JSON.

Use exactly this structure:

{{
    "target_role": "",
    "recommended_skills": [],
    "existing_skills": [],
    "missing_skills": [],
    "skill_gaps": [
        {{
            "skill": "",
            "current_level": "",
            "required_level": "",
            "gap": "",
            "priority": "",
            "reason": "",
            "evidence": []
        }}
    ]
}}
"""

    # -----------------------------------------------------
    # GEMINI REQUEST WITH RETRIES
    # -----------------------------------------------------

    max_retries = 3

    for attempt in range(max_retries):

        try:

            client = get_gemini_client()

            response = client.models.generate_content(
                model="gemini-3.6-flash",
                contents=prompt,
                config={
                    "response_mime_type": "application/json"
                }
            )

            if not response.text:
                raise ValueError(
                    "Gemini returned an empty response."
                )

            response_text = response.text.strip()

            # ---------------------------------------------
            # REMOVE ACCIDENTAL MARKDOWN FENCES
            # ---------------------------------------------

            if response_text.startswith("```json"):
                response_text = response_text[7:]

            elif response_text.startswith("```"):
                response_text = response_text[3:]

            if response_text.endswith("```"):
                response_text = response_text[:-3]

            response_text = response_text.strip()

            # ---------------------------------------------
            # PARSE JSON
            # ---------------------------------------------

            result = json.loads(response_text)

            if not isinstance(result, dict):
                raise ValueError("Invalid AI response.")

            # ---------------------------------------------
            # ENSURE REQUIRED FIELDS
            # ---------------------------------------------

            required_fields = {
                "target_role": "Unknown",
                "recommended_skills": [],
                "existing_skills": [],
                "missing_skills": [],
                "skill_gaps": []
            }

            for field, default in required_fields.items():

                if field not in result:
                    result[field] = default

            # ---------------------------------------------
            # VALIDATE TARGET ROLE
            # ---------------------------------------------

            if not isinstance(result["target_role"], str):
                result["target_role"] = "Unknown"

            if provided_role:
                result["target_role"] = provided_role

            # ---------------------------------------------
            # CLEAN SKILL LISTS
            # ---------------------------------------------

            for field in [
                "recommended_skills",
                "existing_skills",
                "missing_skills"
            ]:

                result[field] = clean_list(result[field])

            # ---------------------------------------------
            # VALIDATE SKILL GAPS
            # ---------------------------------------------

            if not isinstance(result["skill_gaps"], list):
                result["skill_gaps"] = []

            valid_gaps = []

            allowed_current_levels = {
                "Beginner",
                "Intermediate",
                "Advanced",
                "Unknown"
            }

            allowed_required_levels = {
                "Beginner",
                "Intermediate",
                "Advanced"
            }

            allowed_priorities = {
                "High",
                "Medium",
                "Low"
            }

            for gap in result["skill_gaps"]:

                if not isinstance(gap, dict):
                    continue

                current_level = str(
                    gap.get("current_level", "Unknown")
                )

                required_level = str(
                    gap.get("required_level", "Beginner")
                )

                priority = str(
                    gap.get("priority", "Medium")
                )

                if current_level not in allowed_current_levels:
                    current_level = "Unknown"

                if required_level not in allowed_required_levels:
                    required_level = "Beginner"

                if priority not in allowed_priorities:
                    priority = "Medium"

                valid_gaps.append({
                    "skill": str(gap.get("skill", "")),
                    "current_level": current_level,
                    "required_level": required_level,
                    "gap": str(gap.get("gap", "")),
                    "priority": priority,
                    "reason": str(gap.get("reason", "")),
                    "evidence": clean_list(
                        gap.get("evidence", [])
                    )
                })

            result["skill_gaps"] = valid_gaps

            return result

        except Exception as e:

            print(
                f"Skill gap analyzer attempt "
                f"{attempt + 1} failed: {e}"
            )

            if attempt < max_retries - 1:

                wait_time = 2 ** attempt

                print(
                    f"Retrying in {wait_time} seconds..."
                )

                time.sleep(wait_time)

            else:

                print(
                    "Skill gap analysis failed "
                    "after all retries."
                )

                return {
                    "target_role": (
                        provided_role or "Unknown"
                    ),
                    "recommended_skills": [],
                    "existing_skills": [],
                    "missing_skills": [],
                    "skill_gaps": [],
                    "error": str(e)
                }
