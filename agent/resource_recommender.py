
import json
import os
import streamlit as st

from google import genai
from dotenv import load_dotenv


# =========================================================
# ENVIRONMENT CONFIGURATION
# =========================================================

load_dotenv()


# =========================================================
# GEMINI CLIENT
# Supports local .env and Streamlit Cloud Secrets
# =========================================================

def get_gemini_client():

    api_key = os.getenv("GEMINI_API_KEY", "").strip()

    # Check Streamlit Cloud Secrets only if .env has no key
    if not api_key:
        try:
            api_key = st.secrets.get("GEMINI_API_KEY", "")
            api_key = str(api_key).strip() if api_key else ""
        except (FileNotFoundError, KeyError):
            api_key = ""

    if not api_key:
        raise ValueError(
            "GEMINI_API_KEY is not configured. "
            "Please add it to your local .env file "
            "or Streamlit Cloud Secrets."
        )

    return genai.Client(
        api_key=api_key,
        http_options={
            "timeout": 30000
        }
    )


# =========================================================
# RESOURCE RECOMMENDER
# =========================================================

def recommend_resources(profile, learning_objectives):

    target_role = profile.get("target_role", "")

    prompt = f"""
You are EduPath, an adaptive learning
and career development agent.

Recommend learning resources for this learner.

LEARNER PROFILE:
{json.dumps(profile, indent=2)}

LEARNING OBJECTIVES:
{json.dumps(learning_objectives, indent=2)}

REQUIREMENTS:

1. Recommend resources based directly on
   the learner's learning objectives.

2. Match resources to the learner's current level.

3. Prefer practical and trustworthy resources.

4. Include different resource types when useful:
   Course, Tutorial, Documentation, Video,
   Article and Practice.

5. Do not recommend unrelated resources.

6. Do not invent resource URLs.

7. Use an empty URL if uncertain.

8. Include:
   title, type, level, description,
   why_relevant, estimated_time and url.

9. Return only valid JSON.

Return exactly:

{{
    "target_role": "{target_role}",
    "resources": [
        {{
            "skill": "",
            "objective": "",
            "resources": [
                {{
                    "title": "",
                    "type": "",
                    "level": "",
                    "description": "",
                    "why_relevant": "",
                    "estimated_time": "",
                    "url": ""
                }}
            ]
        }}
    ]
}}
"""

    try:

        client = get_gemini_client()

        print("Resource Recommender: Gemini request started...")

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

        result = json.loads(response.text)

        # Preserve the selected target role
        result["target_role"] = target_role

        # Ensure resources always exists
        if "resources" not in result:
            result["resources"] = []

        print(
            "Resource recommendations generated successfully."
        )

        return result

    except Exception as e:

        print(f"Resource recommendation failed: {e}")

        return {
            "target_role": target_role,
            "resources": [],
            "error": str(e)
        }
