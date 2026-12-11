
import json

print("Starting EduPath career skill test...", flush=True)

from agent.document_analyzer import analyze_document
from agent.skill_gap_analyzer import analyze_skill_gaps

print("AI agents imported successfully!", flush=True)


# =====================================================
# STEP 1: SAMPLE RESUME
# =====================================================

resume_text = """
EDUCATION:
B.Tech Artificial Intelligence and Machine Learning.

SKILLS:
Python, SQL, Excel, Power BI.

PROJECTS:
Created a student performance dashboard using Python,
SQL and Power BI.

Used Excel to organize and analyze student data.

CERTIFICATION:
Microsoft SQL course.
"""


# =====================================================
# STEP 2: ANALYZE RESUME
# =====================================================

print("\nAnalyzing resume with Gemini...", flush=True)

document_analysis = analyze_document(
    resume_text,
    "Sample Resume"
)

print("\nRESUME ANALYSIS:")
print(json.dumps(document_analysis, indent=4))


# =====================================================
# STEP 3: SELECT CAREER
# =====================================================

profile = {
    "target_role": "Data Analyst",
    "hours_per_week": 10,
    "learning_preference": "Practical learning"
}


# =====================================================
# STEP 4: GENERATE CAREER SKILLS
# =====================================================

print("\nGenerating dynamic career recommendations...", flush=True)

result = analyze_skill_gaps(
    profile,
    document_analysis
)


# =====================================================
# STEP 5: DISPLAY RESULTS
# =====================================================

print("\n====================================")
print("       EDUPATH CAREER ANALYSIS")
print("====================================")

print("\nTARGET ROLE:")
print(result.get("target_role"))

print("\nRECOMMENDED SKILLS:")
for skill in result.get("recommended_skills", []):
    print("-", skill)

print("\nEXISTING SKILLS:")
for skill in result.get("existing_skills", []):
    print("-", skill)

print("\nMISSING SKILLS:")
for skill in result.get("missing_skills", []):
    print("-", skill)

print("\nPROFICIENCY GAPS:")
for gap in result.get("skill_gaps", []):
    print(json.dumps(gap, indent=4))

if result.get("error"):
    print("\nERROR:", result["error"])

print("\nTEST COMPLETED!", flush=True)
