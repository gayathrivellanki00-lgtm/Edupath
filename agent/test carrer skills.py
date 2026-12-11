
import json

print("1. Starting test...", flush=True)

from agent.document_analyzer import analyze_document
print("2. Document analyzer imported.", flush=True)

from agent.skill_gap_analyzer import analyze_skill_gaps
print("3. Skill gap analyzer imported.", flush=True)


resume_text = """
B.Tech Artificial Intelligence and Machine Learning.

Skills: Python, SQL, Excel, Power BI.

Project: Created a student performance dashboard
using Python, SQL and Power BI.
"""

print("4. Sending resume to Gemini...", flush=True)

document_analysis = analyze_document(
    resume_text,
    "Sample Resume"
)

print("5. Resume analysis completed.", flush=True)
print(json.dumps(document_analysis, indent=2))

profile = {
    "target_role": "Data Analyst"
}

print("6. Sending career analysis to Gemini...", flush=True)

result = analyze_skill_gaps(
    profile,
    document_analysis
)

print("7. Career analysis completed.", flush=True)

print(json.dumps(result, indent=2))
