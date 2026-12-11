
import os
import json
import time
import streamlit as st

from google import genai
from dotenv import load_dotenv

load_dotenv()


def get_gemini_client():
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        api_key = ""

    if not api_key:
        api_key = os.getenv("GEMINI_API_KEY", "")

    if not api_key:
        raise ValueError("GEMINI_API_KEY is missing.")

    return genai.Client(api_key=api_key)


def generate_learning_objectives(skill_gap_analysis):

    prompt = f"""
You are the Learning Objective Generator component
of EduPath, an adaptive learning agent.

Your job is to convert identified skill gaps into
clear, structured and actionable learning objectives.

SKILL GAP ANALYSIS:

{json.dumps(skill_gap_analysis, indent=2)}

For every important skill gap, create learning objectives
that help the learner move from their current level toward
the required level.

Return ONLY valid JSON using this structure:

{{
    "target_role": "",
    "objectives": [
        {{
            "skill": "",
            "priority": "",
            "current_level": "",
            "required_level": "",
            "learning_objectives": [
                {{
                    "objective": "",
                    "description": "",
                    "success_criteria": []
                }}
            ]
        }}
    ]
}}

Rules:

1. Create objectives only for the identified skill gaps.
2. Objectives must be specific and actionable.
3. Do not create vague objectives.
4. Objectives should match the learner's current level.
5. Objectives should help close the identified gap.
6. Each objective should have measurable success criteria.
7. Preserve the priority from the skill gap analysis.
8. Do not invent evidence about the learner.
9. Keep the number of objectives reasonable.
10. Return ONLY valid JSON.
"""

    max_attempts = 3

    for attempt in range(max_attempts):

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

            return json.loads(response.text)

        except Exception as error:

            status_code = (
                getattr(error, "code", None)
                or getattr(error, "status_code", None)
            )

            retryable_errors = [429, 500, 502, 503, 504]

            if status_code is None:
                error_message = str(error)

                status_code = next(
                    (
                        code for code in retryable_errors
                        if str(code) in error_message
                    ),
                    None
                )

            if status_code not in retryable_errors:
                raise

            if attempt == max_attempts - 1:
                raise RuntimeError(
                    "Gemini is temporarily unavailable. "
                    "Please try again later."
                ) from error

            wait_time = 2 ** (attempt + 1)

            print(
                f"Gemini temporary error: {status_code}. "
                f"Retrying in {wait_time} seconds..."
            )

            time.sleep(wait_time)
