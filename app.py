import streamlit as st
from urllib.parse import urlparse, parse_qs
import base64
import traceback
import copy
from pathlib import Path
from google import genai
from html import escape as html_escape
from supabase_auth import SyncSupportedStorage
from supabase import ClientOptions
from edupath_storage import configure_storage
from utils.objective_storage import (
    save_learning_objectives,
    load_objective_history
)

from utils.document_parser import extract_text

from agent.document_analyzer import analyze_document
from agent.skill_gap_analyzer import analyze_skill_gaps
from agent.learning_objective_generator import generate_learning_objectives
from agent.resource_recommender import recommend_resources
from agent.weekly_planner import generate_weekly_plan
from agent.practice_project_generator import generate_practice_and_projects

from agent.activity_tracker import (
    load_activities,
    record_activity
)
from agent.progress_evaluator import evaluate_progress
from agent.struggle_detector import detect_struggles
from agent.adaptive_planner import create_adaptive_plan
from agent.progress_report_generator import generate_progress_report
from agent.learning_chat_assistant import ask_edupath

from edupath_storage import (
    configure_storage,
    save_results,
    load_results,
    results_exist
)
from supabase import create_client
import os
from dotenv import load_dotenv

load_dotenv()
from pathlib import Path
from dotenv import load_dotenv
import os

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)

print("ENV FILE EXISTS:", env_path.exists())
print("ENV FILE PATH:", env_path)
print("SUPABASE URL:", bool(os.getenv("SUPABASE_URL")))
print("SUPABASE KEY:", bool(os.getenv("SUPABASE_KEY")))
print("GEMINI KEY:", bool(os.getenv("GEMINI_API_KEY")))


# =========================================================
# PAGE CONFIGURATION
# =========================================================

st.set_page_config(
    page_title="EduPath",
    page_icon="🎓",
    layout="wide"
)

# =========================================================
# SUPABASE CONFIGURATION
# =========================================================

def get_setting(name):
    value = os.getenv(name)
    if value:
        return value
    try:
        return st.secrets.get(name)
    except Exception:
        return None



# =========================================================
# SUPABASE CONFIGURATION
# =========================================================

def get_setting(name):
    value = os.getenv(name)

    if value:
        return value

    try:
        return st.secrets.get(name)
    except Exception:
        return None


SUPABASE_URL = get_setting("SUPABASE_URL")
SUPABASE_KEY = get_setting("SUPABASE_KEY")



class StreamlitAuthStorage(SyncSupportedStorage):
    """Persist Supabase PKCE data in the Streamlit session."""

    def get_item(self, key: str):
        return st.session_state.get(
            f"_edupath_auth_{key}"
        )

    def set_item(self, key: str, value: str):
        st.session_state[f"_edupath_auth_{key}"] = value

    def remove_item(self, key: str):
        st.session_state.pop(
            f"_edupath_auth_{key}",
            None
        )


def get_supabase_client(url, key):
    if not url or not key:
        return None

    client_key = "_edupath_supabase_client"

    if client_key not in st.session_state:
        auth_storage = StreamlitAuthStorage()

        st.session_state[client_key] = create_client(
            url,
            key,
            options=ClientOptions(
                flow_type="pkce",
                storage=auth_storage
            )
        )

    return st.session_state[client_key]


supabase = get_supabase_client(SUPABASE_URL, SUPABASE_KEY)

def initialize_edupath_storage():
    """Configure storage for the authenticated user."""

    user_id = st.session_state.get("user_id")

    if not supabase or not user_id:
        return False

    configure_storage(supabase, user_id)

    return True


# =========================================================
# EDUPATH 2.0 — UI / UX DESIGN SYSTEM
# =========================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root {
  --ink:#30264a;
  --muted:#77718c;
  --purple:#6546c7;
  --purple-dark:#5035ad;
  --lavender:#eee8fb
  --surface:#fff;
  --bg:#f5f1fc;
  --border:#e7e0f1;
}
.stApp { background:var(--bg); color:var(--ink); }
html,body,[class*="css"] { font-family:Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif; }
#MainMenu, footer { visibility:hidden; }
section[data-testid="stSidebar"] {
    background:#f0eafb;
    border-right:1px solid #e3daf4;
}

section[data-testid="stSidebar"] > div {
    background:#f0eafb;
    padding:22px 14px;
}
section[data-testid="stSidebar"] > div { padding:22px 14px; }
section[data-testid="stSidebar"] div[data-testid="stRadio"] > label { display:none; }
section[data-testid="stSidebar"] div[data-testid="stRadio"] div[role="radiogroup"] {
 display:flex; flex-direction:column; gap:4px;
}
section[data-testid="stSidebar"] div[data-testid="stRadio"] label {
    padding:11px 12px;
    border-radius:12px;
    margin:3px 0;
    transition:all .2s ease;
}

section[data-testid="stSidebar"] div[data-testid="stRadio"] label:hover {
    background:#e7def8;
}

section[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked) {
    background:#ded2f8;
    box-shadow:inset 4px 0 0 #704bc5;
}

section[data-testid="stSidebar"] div[data-testid="stRadio"] label:has(input:checked) p {
    color:#513494 !important;
    font-weight:750;
}
section[data-testid="stSidebar"] div[data-testid="stRadio"] label p { font-size:.86rem; color:#625f73; }
section[data-testid="stSidebar"] div[data-testid="stRadio"] label > div:first-child { display:none; }
.edu-topbar { display:flex; align-items:center; padding:2px 0 12px; margin-bottom:8px; }
.edu-top-caption { color:var(--muted); font-size:.82rem; }
.edu-logo { display:flex; align-items:center; gap:10px; color:var(--ink); font-size:1.35rem; font-weight:800; letter-spacing:-.04em; }
.edu-logo-mark { width:36px;height:36px;display:flex;align-items:center;justify-content:center;border-radius:11px;color:white;background:var(--purple);font-weight:800; }
h1 { color:var(--ink)!important; font-size:1.9rem!important; font-weight:750!important; letter-spacing:-.045em; }
h2 { color:#29253e!important; font-weight:700!important; letter-spacing:-.03em; }
h3 { color:#302b48!important; font-weight:700!important; }
p,label,.stMarkdown { color:#686579; }
.edu-hero { background:#fff; border:1px solid var(--border); border-radius:16px; padding:22px 24px; margin:4px 0 18px; box-shadow:0 3px 12px rgba(38,29,73,.035); }
.edu-hero-title { color:var(--ink)!important; font-size:1.55rem; font-weight:750; letter-spacing:-.04em; }
.edu-hero-subtitle { color:var(--muted)!important; font-size:.91rem; line-height:1.55; margin-top:5px; }
.edu-card { background:#fff; border:1px solid var(--border); border-radius:14px; padding:17px; margin:6px 0 12px; box-shadow:0 3px 12px rgba(38,29,73,.035); }
.edu-card-title { color:#2b2745; font-size:1rem; font-weight:700; margin-bottom:6px; }
.edu-card-text { color:#716e81; line-height:1.55; }
.edu-small { color:#8b8899!important; font-size:.8rem; }
div[data-testid="stMetric"] { background:#fff; border:1px solid var(--border); border-radius:14px; padding:15px 16px; box-shadow:0 3px 12px rgba(38,29,73,.035); }
div[data-testid="stMetricLabel"] { color:#858195!important; font-size:.8rem; font-weight:600; }
div[data-testid="stMetricValue"] { color:#292441!important; font-size:1.65rem!important; font-weight:750!important; }
.stButton>button,.stFormSubmitButton>button { border:1px solid var(--purple)!important; border-radius:9px!important; min-height:40px; padding:.5rem 1rem!important; font-weight:650!important; background:var(--purple)!important; color:#fff!important; box-shadow:none; transition:.16s ease; }
.stButton>button p,.stButton>button span,.stFormSubmitButton>button p,.stFormSubmitButton>button span { color:#fff!important; font-weight:650!important; }
.stButton>button:hover,.stFormSubmitButton>button:hover { background:var(--purple-dark)!important; border-color:var(--purple-dark)!important; }
.stTextInput input,.stTextArea textarea,.stNumberInput input,.stSelectbox div[data-baseweb="select"]>div,.stMultiSelect div[data-baseweb="select"]>div { border-radius:9px!important; border:1px solid #e3dfeb!important; background:#fff!important; }
section[data-testid="stFileUploaderDropzone"] { background:#fcfbff; border:1px dashed #c9bee9; border-radius:13px; padding:8px; }
details { background:#fff!important; border:1px solid var(--border)!important; border-radius:12px!important; margin-bottom:8px; box-shadow:none; }
.stProgress>div>div>div>div { background:var(--purple); }
div[data-testid="stAlert"] { border-radius:11px; border:1px solid var(--border); }
.edu-step { background:#fff; border:1px solid var(--border); border-radius:12px; padding:13px; min-height:88px; box-shadow:0 2px 8px rgba(39,32,79,.025); }
.edu-step-done { border-color:#d8cff4; background:#faf8ff; }
.edu-step-current { border-color:#9a86df; box-shadow:0 0 0 2px #f0ebff; }
.edu-step-icon { font-size:1.15rem; }
.edu-step-title { font-weight:700; color:#302b4d; margin-top:6px; font-size:.88rem; }
.edu-step-status { font-size:.75rem; color:#888497; margin-top:3px; }
.edu-priority-high,.edu-priority-medium,.edu-priority-low { display:inline-block;padding:4px 9px;border-radius:999px;font-weight:700;font-size:.76rem; }
.edu-priority-high { color:#b42318!important;background:#fff0ee; }
.edu-priority-medium { color:#946200!important;background:#fff8df; }
.edu-priority-low { color:#147a4b!important;background:#eaf8f0; }
.edu-footer { text-align:center;color:#9895a7!important;font-size:.76rem;padding:22px 0 4px; }
@media(max-width:900px) {
 .block-container { padding:1rem 1.1rem 2rem; }
 .edu-hero { padding:18px; }
 .edu-hero-title { font-size:1.3rem; }
}
@media(max-width:640px) {
 .block-container { padding:.8rem .75rem 1.5rem; }
 h1 { font-size:1.55rem!important; }
 div[data-testid="stMetric"] { padding:12px; }
 div[data-testid="stMetricValue"] { font-size:1.35rem!important; }
 section[data-testid="stSidebar"] > div { padding:14px 10px; }
}

/* Dashboard-specific visual system */
.edu-dashboard-hero { position:relative; overflow:hidden; display:flex; justify-content:space-between; align-items:center; gap:24px; padding:28px 30px; margin:4px 0 22px; border-radius:22px; color:#fff; background:linear-gradient(118deg,#30205f 0%,#5940a9 56%,#8a79df 100%); box-shadow:0 14px 34px rgba(73,54,142,.18); }
.edu-dashboard-hero:after { content:""; position:absolute; width:250px;height:250px;right:8%;top:-145px;border:1px solid rgba(255,255,255,.17);border-radius:50%;box-shadow:0 0 0 28px rgba(255,255,255,.045),0 0 0 58px rgba(255,255,255,.035); }
.edu-dashboard-hero-copy { position:relative;z-index:1; }
.edu-dashboard-eyebrow { color:#d9d0ff;font-size:.72rem;font-weight:800;letter-spacing:.14em;text-transform:uppercase;margin-bottom:9px; }
.edu-dashboard-title { color:#fff;font-size:1.85rem;line-height:1.18;font-weight:800;letter-spacing:-.05em; }
.edu-dashboard-subtitle { color:#e5defd;font-size:.91rem;margin-top:8px;line-height:1.55;max-width:620px; }
.edu-dashboard-focus { position:relative;z-index:1;min-width:180px;padding:14px 16px;border:1px solid rgba(255,255,255,.2);border-radius:15px;background:rgba(255,255,255,.12);backdrop-filter:blur(8px); }
.edu-dashboard-focus-label { color:#ded7ff;font-size:.7rem;text-transform:uppercase;letter-spacing:.1em;font-weight:700; }
.edu-dashboard-focus-value { color:white;font-size:1rem;font-weight:750;margin-top:5px; }
.edu-section-head { display:flex;align-items:end;justify-content:space-between;gap:12px;margin:22px 0 11px; }
.edu-section-title { color:#292441;font-size:1.08rem;font-weight:800;letter-spacing:-.025em; }
.edu-section-note { color:#9691a6;font-size:.76rem; }
.edu-stat { background:#fff;border:1px solid #ebe7f3;border-radius:16px;padding:16px 17px;min-height:112px;box-shadow:0 5px 18px rgba(43,34,80,.035); }
.edu-stat-top { display:flex;align-items:center;justify-content:space-between; }
.edu-stat-icon { width:32px;height:32px;border-radius:10px;background:#f1edff;display:flex;align-items:center;justify-content:center;font-size:1rem; }
.edu-stat-label { color:#858096;font-size:.77rem;font-weight:650;margin-top:10px; }
.edu-stat-value { color:#2b2644;font-size:1.55rem;font-weight:800;letter-spacing:-.04em;margin-top:1px; }
.edu-journey { background:#fff;border:1px solid #ebe7f3;border-radius:16px;padding:16px 15px;min-height:112px;box-shadow:0 4px 14px rgba(43,34,80,.025); }
.edu-journey.done { background:linear-gradient(145deg,#fbfaff,#f4f0ff);border-color:#ded5fa; }
.edu-journey.current { border:1px solid #9d8ae3;box-shadow:0 0 0 3px #f0ebff; }
.edu-journey-icon { width:30px;height:30px;border-radius:9px;background:#f2eff8;display:flex;align-items:center;justify-content:center;font-size:.95rem; }
.edu-journey.done .edu-journey-icon { background:#e6defe;color:#5b43b5; }
.edu-journey.current .edu-journey-icon { background:#644bc4;color:white; }
.edu-journey-title { color:#342e4d;font-size:.79rem;font-weight:750;margin-top:10px;line-height:1.3; }
.edu-journey-status { color:#928da1;font-size:.68rem;margin-top:4px; }
.edu-panel { background:#fff;border:1px solid #ebe7f3;border-radius:17px;padding:18px 19px;height:100%;box-shadow:0 5px 18px rgba(43,34,80,.03); }
.edu-panel-heading { color:#302a49;font-weight:800;font-size:.94rem;margin-bottom:4px; }
.edu-panel-sub { color:#928da1;font-size:.75rem;margin-bottom:13px; }
.edu-skill-row { display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 0;border-bottom:1px solid #f1eef6;color:#49435f;font-size:.82rem;font-weight:650; }
.edu-skill-row:last-child { border-bottom:0; }
.edu-pill { border-radius:99px;padding:4px 8px;background:#fff4e7;color:#a36519;font-size:.66rem;font-weight:750;white-space:nowrap; }
.edu-activity-row { padding:9px 0;border-bottom:1px solid #f1eef6; }
.edu-activity-row:last-child { border-bottom:0; }
.edu-activity-title { color:#403a57;font-size:.8rem;font-weight:700; }
.edu-activity-meta { color:#9691a4;font-size:.7rem;margin-top:3px; }
.edu-next { background:linear-gradient(110deg,#f4f0ff,#fbfaff);border:1px solid #e5def8;border-radius:17px;padding:17px 19px;margin-top:16px; }
.edu-next-label { color:#7c69c3;font-size:.69rem;font-weight:800;letter-spacing:.1em;text-transform:uppercase; }
.edu-next-title { color:#30294c;font-size:1rem;font-weight:800;margin-top:4px; }
.edu-next-copy { color:#817b95;font-size:.78rem;margin-top:4px; }


/* Target Role Card */
.edu-target-role-card {
    background: linear-gradient(120deg, #eee7ff, #f8f5ff);
    border: 1px solid #dcd0fa;
    border-radius: 18px;
    padding: 22px 25px;
    margin: 18px 0 25px;
    box-shadow: 0 5px 18px rgba(85, 60, 150, 0.07);
}

.edu-target-role-label {
    color: #7658bd;
    font-size: 0.75rem;
    font-weight: 800;
    letter-spacing: 1.5px;
}

.edu-target-role-value {
    color: #392568;
    font-size: 1.65rem;
    font-weight: 800;
    margin-top: 7px;
}

.edu-target-role-caption {
    color: #81749f;
    font-size: 0.82rem;
    margin-top: 5px;
}
</style>
""", unsafe_allow_html=True)

# =========================================================
# SESSION STATE
# =========================================================

DEFAULT_STATE = {
    "profile_created": False,
    "profile": {},
    "documents": [],
    "document_analysis": None,
    "skill_gap_analysis": None,
    "learning_objectives": None,
    "recommended_resources": None,
    "weekly_plan": None,
    "practice_projects": None,
    "saved_results_loaded": False
}

for key, value in DEFAULT_STATE.items():
    if key not in st.session_state:
        st.session_state[key] = value


# =========================================================
# HELPER FUNCTIONS
# =========================================================

def is_quota_error(error):
    text = str(error).lower()
    return (
        "429" in text
        or "resource_exhausted" in text
        or "quota exceeded" in text
        or "quota_exceeded" in text
    )


def show_api_error(error):
    if is_quota_error(error):
        st.error(
            "Gemini API daily quota is currently exhausted. "
            "Previously generated EduPath results can still "
            "be viewed, but new AI generation may need to wait "
            "until the quota resets or use a billed API project."
        )
    else:
        st.error(f"Something went wrong: {error}")


def get_profile():
    return st.session_state.get("profile", {})


def get_learning_objectives():
    return st.session_state.get(
        "learning_objectives"
    ) or {}


def get_weekly_plan():
    return st.session_state.get(
        "weekly_plan"
    ) or {}


def save_current_results():
    profile = get_profile()

    if not profile:
        return

    results = {
        "status": "success",
        "profile": profile,
        "documents": st.session_state.get("documents", []),
        "document_analysis": (
            st.session_state.get("document_analysis")
            or {}
        ),
        "skill_gaps": (
            st.session_state.get("skill_gap_analysis")
            or {}
        ),
        "learning_objectives": (
            st.session_state.get("learning_objectives")
            or {}
        ),
        "recommended_resources": (
            st.session_state.get("recommended_resources")
            or {}
        ),
        "weekly_plan": (
            st.session_state.get("weekly_plan")
            or {}
        ),
        "practice_projects": (
            st.session_state.get("practice_projects")
            or {}
        ),
        "activities": load_activities()
    }

    save_results(results)


def load_saved_results_into_session():
    if not results_exist():
        return

    saved = load_results()

    # Ignore the small test data created by test_storage.py.
    if not isinstance(saved, dict):
        return

    if saved.get("status") != "success":
        return

    if "learning_objectives" not in saved:
        return

    if not saved.get("profile"):
        return

    st.session_state.profile = saved.get(
        "profile",
        {}
    )

    st.session_state.profile_created = True
    st.session_state.documents = saved.get("documents", []) or []

    st.session_state.document_analysis = saved.get(
        "document_analysis"
    )

    st.session_state.skill_gap_analysis = saved.get(
        "skill_gaps"
    )

    st.session_state.learning_objectives = saved.get(
        "learning_objectives"
    )

    st.session_state.recommended_resources = saved.get(
        "recommended_resources"
    )

    st.session_state.weekly_plan = saved.get(
        "weekly_plan"
    )

    st.session_state.practice_projects = saved.get(
        "practice_projects"
    )



if not st.session_state.saved_results_loaded:

    if initialize_edupath_storage():

        load_saved_results_into_session()

        st.session_state.saved_results_loaded = True

# =========================================================
# TOP NAVIGATION
# ========================================================

# =========================================================
# EDUPATH SIDEBAR NAVIGATION
# =========================================================

PAGES = [
    "Dashboard",
    "My Journey",
    "Learner Profile",
    "Documents",
    "Skill Gaps",
    "Learning Objectives",
    "Resources",
    "Weekly Plan",
    "Practice & Projects",
    "Progress",
    "Adaptive Learning",
    "Reports",
    "Ask EduPath"
]

if "navigation_page" not in st.session_state:
    st.session_state.navigation_page = "Dashboard"

# Sidebar brand — keep the HTML as one continuous block so Streamlit
# does not interpret fragments as literal Markdown/code.
st.sidebar.markdown(
    '<div style="display:flex;align-items:center;gap:12px;padding:10px 4px 24px;">'
    '<div style="width:43px;height:43px;flex:0 0 43px;background:linear-gradient(135deg,#7969ef,#4f3dc2);'
    'border-radius:13px;color:#fff;display:flex;align-items:center;justify-content:center;'
    'font-size:25px;font-weight:800;box-shadow:0 5px 15px #635bdb40;">E</div>'
    '<div><div style="font-size:23px;font-weight:800;line-height:1.15;color:#292441;">EduPath</div>'
    '<div style="font-size:11px;letter-spacing:.4px;color:#89869a;">LEARN • GROW • ACHIEVE</div></div>'
    '</div>',
    unsafe_allow_html=True,
)
# =========================================================
# EDUPATH AUTHENTICATION
# =========================================================


# =========================================================
# EDUPATH AUTHENTICATION
# =========================================================



def save_auth_session(auth_response):
    """Save authenticated user and session tokens."""

    session = getattr(auth_response, "session", None)
    user = getattr(auth_response, "user", None)

    if isinstance(auth_response, dict):
        session = auth_response.get("session", session)
        user = auth_response.get("user", user)

    if session and not user:
        if isinstance(session, dict):
            user = session.get("user")
        else:
            user = getattr(session, "user", None)

    if not session or not user:
        return False

    if isinstance(user, dict):
        user_id = user.get("id")
    else:
        user_id = getattr(user, "id", None)

    if isinstance(session, dict):
        access_token = session.get("access_token")
        refresh_token = session.get("refresh_token")
    else:
        access_token = getattr(session, "access_token", None)
        refresh_token = getattr(session, "refresh_token", None)

    if not user_id or not access_token or not refresh_token:
        return False

    st.session_state["auth_user"] = user
    st.session_state["user_id"] = user_id
    st.session_state["access_token"] = access_token
    st.session_state["refresh_token"] = refresh_token
    st.session_state["_edupath_session_restored"] = True

    return True

def get_app_redirect_url():
    """Return the deployed application's redirect URL."""

    configured_url = (
        get_setting("EDUPATH_REDIRECT_URL")
        or get_setting("APP_URL")
        or get_setting("STREAMLIT_URL")
    )
    if configured_url:
        return configured_url.rstrip("/")

    try:
        current_url = st.context.url
  
        if current_url:
            parsed = urlparse(current_url)
            return f"{parsed.scheme}://{parsed.netloc}"

    except Exception:
        pass

    return "https://my-edupath-app.streamlit.app"


# ---------------------------------------------------------
# GOOGLE OAUTH CALLBACK
# ---------------------------------------------------------

oauth_code = st.query_params.get("code")

if oauth_code and supabase is not None:

    try:
        oauth_response = supabase.auth.exchange_code_for_session(
            {"auth_code": oauth_code}
        )

        if save_auth_session(oauth_response):

            st.session_state.pop("google_oauth_url", None)
            st.query_params.clear()

            st.success("Google login successful!")

            st.rerun()

        else:
            st.error("Google sign-in did not return a valid session.")

    except Exception as auth_error:

        traceback.print_exc()

        st.session_state.pop("google_oauth_url", None)
        st.query_params.clear()

        st.error(
            f"Google authentication failed: {auth_error}"
        )

        st.session_state.pop("google_oauth_url", None)
        st.query_params.clear()


# ---------------------------------------------------------
# RESTORE EXISTING SESSION
# ---------------------------------------------------------

if (
    supabase is not None
    and st.session_state.get("access_token")
    and st.session_state.get("refresh_token")
    and not st.session_state.get("_edupath_session_restored")
):

    try:

        restored = supabase.auth.set_session(
            st.session_state["access_token"],
            st.session_state["refresh_token"]
        )

        if not save_auth_session(restored):

            user_response = supabase.auth.get_user()

            restored_user = getattr(
                user_response,
                "user",
                None
            )

            if restored_user:

                st.session_state["auth_user"] = restored_user
                st.session_state["_edupath_session_restored"] = True

            else:
                raise Exception("Could not restore authenticated user.")

    except Exception as restore_error:

        traceback.print_exc()

        for key in (
            "auth_user",
            "access_token",
            "refresh_token",
            "_edupath_session_restored"
        ):
            st.session_state.pop(key, None)


# ---------------------------------------------------------
# LOGIN SCREEN
# ---------------------------------------------------------

if not st.session_state.get("auth_user"):

    st.title("🎓 EduPath")

    st.subheader(
        "Welcome to your personalized learning journey!"
    )

    if supabase is None:

        st.error(
            "Supabase is not configured. "
            "Check SUPABASE_URL and SUPABASE_KEY."
        )

        st.stop()

    login_tab, signup_tab = st.tabs(
        ["Login", "Sign Up"]
    )

    # -----------------------------------------------------
    # LOGIN
    # -----------------------------------------------------

    with login_tab:

        st.markdown("#### Continue with your account")

        st.caption(
            "Sign in using Google or your email address."
        )

        # Generate OAuth URL only when the user clicks.
        if st.button(
            "Continue with Google",
            key="start_google_login",
            use_container_width=True
        ):

            try:

                oauth_response = supabase.auth.sign_in_with_oauth({
                    "provider": "google",
                    "options": {
                        "redirect_to": get_app_redirect_url()
                    }
                })

                oauth_url = getattr(
                    oauth_response,
                    "url",
                    None
                )

                if oauth_url:

                    st.session_state["google_oauth_url"] = oauth_url

                else:

                    st.error(
                        "Google sign-in URL was not returned."
                    )

            except Exception as oauth_error:

                st.error(
                    f"Could not start Google sign-in: {oauth_error}"
                )

        # Display the generated URL without generating another one.
        oauth_url = st.session_state.get("google_oauth_url")

        if oauth_url:

            st.link_button(
                "Continue to Google",
                oauth_url,
                use_container_width=True
            )

        st.divider()

        st.markdown("#### Or sign in with email")

        with st.form("login_form"):

            email = st.text_input(
                "Email address",
                key="login_email"
            )

            password = st.text_input(
                "Password",
                type="password",
                key="login_password"
            )

            login_button = st.form_submit_button(
                "Login",
                use_container_width=True
            )

        if login_button:

            if not email.strip() or not password:

                st.warning(
                    "Please enter both your email and password."
                )

            else:

                try:

                    login_response = supabase.auth.sign_in_with_password({
                        "email": email.strip(),
                        "password": password
                    })

                    if save_auth_session(login_response):

                        st.success("Login successful!")

                        st.rerun()

                    else:

                        st.error(
                            "Login did not return a valid session."
                        )

                except Exception as login_error:

                    st.error(
                        f"Login failed: {login_error}"
                    )

    # -----------------------------------------------------
    # SIGN UP
    # -----------------------------------------------------

    with signup_tab:

        st.markdown("#### Create your EduPath account")

        with st.form("signup_form"):

            name = st.text_input(
                "Full name",
                key="signup_name"
            )

            signup_email = st.text_input(
                "Email address",
                key="signup_email"
            )

            signup_password = st.text_input(
                "Create password",
                type="password",
                key="signup_password"
            )

            confirm_password = st.text_input(
                "Confirm password",
                type="password",
                key="confirm_signup_password"
            )

            signup_button = st.form_submit_button(
                "Create Account",
                use_container_width=True
            )

        if signup_button:

            if not name.strip() or not signup_email.strip():

                st.warning(
                    "Please fill in your name and email address."
                )

            elif len(signup_password) < 8:

                st.warning(
                    "Password must contain at least 8 characters."
                )

            elif signup_password != confirm_password:

                st.error("Passwords do not match.")

            else:

                try:

                    signup_response = supabase.auth.sign_up({
                        "email": signup_email.strip(),
                        "password": signup_password,
                        "options": {
                            "data": {
                                "full_name": name.strip()
                            },
                            "email_redirect_to": get_app_redirect_url()
                        }
                    })

                    if save_auth_session(signup_response):

                        st.success(
                            "Account created successfully!"
                        )

                        st.rerun()

                    else:

                        st.success(
                            "Account created. Please verify your email "
                            "and then log in."
                        )

                except Exception as signup_error:

                    st.error(
                        f"Sign up failed: {signup_error}"
                    )

    st.stop()


# =========================================================
# USER SESSION AND STORAGE CONFIGURATION
# =========================================================

auth_user = st.session_state.get("auth_user")

if isinstance(auth_user, dict):
    current_user_id = auth_user.get("id")
else:
    current_user_id = getattr(auth_user, "id", None)

if not current_user_id:
    st.error("Unable to identify the logged-in user.")
    st.stop()

previous_user_id = st.session_state.get(
    "_edupath_active_user_id"
)

if previous_user_id != str(current_user_id):

    for key, value in DEFAULT_STATE.items():
        st.session_state[key] = copy.deepcopy(value)

    st.session_state["_edupath_active_user_id"] = str(
        current_user_id
    )

configure_storage(supabase, current_user_id)

if not st.session_state.saved_results_loaded:
    load_saved_results_into_session()


# =========================================================
# LOGOUT
# =========================================================

if st.sidebar.button("Logout", use_container_width=True):
    try:
        if supabase is not None:
            supabase.auth.sign_out()
    except Exception:
        # Clear the local Streamlit session even if remote sign-out fails.
        pass

    for key in ("auth_user", "access_token", "refresh_token"):
        st.session_state.pop(key, None)

    st.rerun()

st.sidebar.markdown(
    "<p style='font-size:11px;font-weight:700;"
    "color:#9993ad;letter-spacing:1px;'>WORKSPACE</p>",
    unsafe_allow_html=True
)

# Navigation
NAV_ICONS = {
    "Dashboard": "dashboard",
    "My Journey": "route",
    "Learner Profile": "person",
    "Documents": "description",
    "Skill Gaps": "target",
    "Learning Objectives": "checklist",
    "Resources": "menu_book",
    "Weekly Plan": "calendar_month",
    "Practice & Projects": "rocket_launch",
    "Progress": "monitoring",
    "Adaptive Learning": "autorenew",
    "Reports": "bar_chart",
    "Ask EduPath": "forum",
}

selected_page = st.sidebar.radio(
    "Navigation",
    PAGES,
    key="navigation_page",
    format_func=lambda item: f":material/{NAV_ICONS.get(item, 'circle')}:" + f"  {item}",
    label_visibility="collapsed"
)

page = selected_page

# Journey page uses the existing Dashboard logic
journey_mode = page == "My Journey"

if journey_mode:
    page = "Dashboard"

# Main header
st.markdown("""
<div class="edu-topbar">
    <div class="edu-top-caption">
        Your personalized AI learning workspace
    </div>
</div>
""", unsafe_allow_html=True)



# =========================================================
# LEARNER PROFILE
# =========================================================

if page == "Learner Profile":

    st.title( "🎓 EduPath")

    st.subheader(
        "Close your skill gap. Master your next career chapter."
    )

    st.write(
        "EduPath is an adaptive learning agent that creates "
        "a personalized learning journey based on your current "
        "skills and career goal."
    )

    st.divider()

    st.header("👤 Learner Profile")

    profile = get_profile()

    with st.form("learner_profile_form"):

        career_goal = st.text_input(
            "Career goal",
            value=profile.get("career_goal", ""),
            placeholder=(
                "Example: Get a Product Management internship"
            ) 
        )
        target_role = st.text_input(
            "Target role",
            value=profile.get("target_role", ""),
            placeholder="Example: Product Manager"
        )

        current_skills = st.text_area(
            "Current skills",
            value=profile.get("current_skills", ""),
            placeholder="Example: Python, SQL, communication"
        )

        experience = st.text_area(
            "Experience",
            value=profile.get("experience", ""),
            placeholder="Example: Student with academic projects"
        )

        hours_per_week = st.number_input(
            "Hours available per week",
            min_value=1,
            max_value=60,
            value=int(profile.get("hours_per_week", 10))
        )

        preferences = [
            "Practical learning",
            "Videos",
            "Reading",
            "Projects",
            "Mixed learning"
        ]

        old_preference = profile.get(
            "learning_preference",
            "Practical learning"
        )

        if old_preference not in preferences:
            old_preference = "Practical learning"

        learning_preference = st.selectbox(
            "Learning preference",
            preferences,
            index=preferences.index(old_preference)
        )

        submitted = st.form_submit_button(
            "Save Learner Profile"
        )

    if submitted:

        if not target_role.strip():
            st.warning("Please enter your target role.")

        elif not career_goal.strip():
            st.warning("Please enter your career goal.")

        else:

            st.session_state.profile = {
                "career_goal": career_goal,
                "target_role": target_role,
                "current_skills": current_skills,
                "experience": experience,
                "hours_per_week": hours_per_week,
                "learning_preference": learning_preference
            }

            st.session_state.profile_created = True

            # A changed profile should trigger a fresh analysis.
            st.session_state.document_analysis = None
            st.session_state.skill_gap_analysis = None
            st.session_state.learning_objectives = None
            st.session_state.recommended_resources = None
            st.session_state.weekly_plan = None
            st.session_state.practice_projects = None
            st.session_state.saved_results_loaded = False

            st.success(
                "Learner profile saved successfully!"
            )

            save_current_results()

    if st.session_state.profile_created:

        st.divider()

        st.subheader("Current Profile")

        profile = get_profile()

        col1, col2 = st.columns(2)

        with col1:
            st.write(
                f"**Career Goal:** "
                f"{profile.get('career_goal', '')}"
            )

            st.write(
                f"**Target Role:** "
                f"{profile.get('target_role', '')}"
            )

            st.write(
                f"**Experience:** "
                f"{profile.get('experience', '')}"
            )

        with col2:
            st.write(
                f"**Current Skills:** "
                f"{profile.get('current_skills', '')}"
            )

            st.write(
                f"**Hours/Week:** "
                f"{profile.get('hours_per_week', '')}"
            )

            st.write(
                f"**Learning Preference:** "
                f"{profile.get('learning_preference', '')}"
            )


# =========================================================
# DOCUMENTS
# =========================================================

elif page == "Documents":

    st.header("📄 Documents")

    st.write(
        "Upload documents so EduPath can understand your "
        "existing capabilities and evidence."
    )

    document_type = st.selectbox(
        "Document type",
        [
            "Resume",
            "Portfolio",
            "Certificate",
            "Project Description"
        ]
    )

    uploaded_file = st.file_uploader(
        f"Upload your {document_type}",
        type=["pdf", "docx", "txt"]
    )

    if uploaded_file is not None:

        st.write(
            f"Selected file: **{uploaded_file.name}**"
        )

        if st.button("🤖 Analyze Document"):

            if not st.session_state.profile_created:

                st.warning(
                    "Please complete your Learner Profile first."
                )

            else:

                with st.spinner(
                    "EduPath is analyzing your document..."
                ):

                    try:
                        document_text = extract_text(
                            uploaded_file
                        )

                        if not document_text.strip():

                            st.error(
                                "Could not extract text from this document."
                            )

                        else:

                            analysis = analyze_document(
                                document_text,
                                document_type
                            )

                            if analysis.get("error"):
                                show_api_error(
                                    analysis["error"]
                                )

                            else:

                                st.session_state.document_analysis = (
                                    analysis
                                )

                                document_info = {
                                    "name": uploaded_file.name,
                                    "type": document_type
                                }

                                # Avoid duplicate entries after reruns.
                                if document_info not in (
                                    st.session_state.documents
                                ):
                                    st.session_state.documents.append(
                                        document_info
                                    )

                                skill_gap_result = (
                                    analyze_skill_gaps(
                                        st.session_state.profile,
                                        analysis
                                    )
                                )

                                st.session_state.skill_gap_analysis = (
                                    skill_gap_result
                                )

                                st.session_state.learning_objectives = None
                                st.session_state.recommended_resources = None
                                st.session_state.weekly_plan = None
                                st.session_state.practice_projects = None

                                save_current_results()

                                st.success(
                                    "Document analyzed successfully!"
                                )

                    except Exception as e:
                        show_api_error(e)

    if st.session_state.document_analysis:

        st.divider()

        st.subheader("🔍 Document Analysis")

        analysis = st.session_state.document_analysis

        summary = analysis.get("summary", "")

        if summary:
            st.write(f"**Summary:** {summary}")

        for title, key, emoji in [
            ("Skills", "skills", "🧠"),
            ("Tools", "tools", "🛠️"),
            ("Projects", "projects", "🚀"),
            ("Experience", "experience", "💼"),
            ("Certifications", "certifications", "📜"),
            ("Evidence", "evidence", "🔎")
        ]:

            values = analysis.get(key, [])

            if values:
                st.write(f"### {emoji} {title}")

                for item in values:
                    st.write(f"- {item}")

    st.divider()

    st.subheader("📚 Uploaded Documents")

    if not st.session_state.documents:

        st.write("No documents uploaded yet.")

    else:

        for document in st.session_state.documents:

            col1, col2 = st.columns([3, 1])

            with col1:
                st.write(
                    f"📄 **{document['name']}**"
                )

            with col2:
                st.write(document["type"])


# =========================================================
# DASHBOARD
# =========================================================

        # DASHBOARD
elif page == "Dashboard":
    profile = get_profile()
    activities = load_activities() or []

    if not st.session_state.profile_created:
        st.markdown(
            "<div class='edu-dashboard-hero'><div class='edu-dashboard-hero-copy'>"
            "<div class='edu-dashboard-eyebrow'>Your personal learning space</div>"
            "<div class='edu-dashboard-title'>Make your next move count.</div>"
            "<div class='edu-dashboard-subtitle'>Build a focused learning journey around the career you want. "
            "Create your learner profile to get a roadmap tailored to your goals.</div></div>"
            "<div class='edu-dashboard-focus'><div class='edu-dashboard-focus-label'>First milestone</div>"
            "<div class='edu-dashboard-focus-value'>Set your career goal</div></div></div>",
            unsafe_allow_html=True
        )
        st.markdown(
            "<div class='edu-next'><div class='edu-next-label'>Start here</div>"
            "<div class='edu-next-title'>Create your learner profile</div>"
            "<div class='edu-next-copy'>Tell EduPath where you are now and what role you are working towards.</div></div>",
            unsafe_allow_html=True
        )
        if st.button("Create my learning profile →", key="dashboard_create_profile"):
            st.session_state.navigation_page = "Learner Profile"
            st.rerun()
    else:
        learner_name = html_escape(str(profile.get("name") or profile.get("learner_name") or "Learner"))
        target_role = html_escape(str(profile.get("target_role") or "your target role"))

        try:
            objectives = get_learning_objectives()
            if objectives:
                progress = evaluate_progress(profile, objectives, activities)
                progress_percentage = float(progress.get("overall_progress_percentage", 0) or 0)
            else:
                progress_percentage = 0.0
        except Exception:
            progress_percentage = 0.0

        progress_percentage = max(0.0, min(100.0, progress_percentage))
        skill_data = st.session_state.get("skill_gap_analysis") or {}
        objective_data = st.session_state.get("learning_objectives") or {}
        gaps = skill_data.get("skill_gaps", []) if isinstance(skill_data, dict) else []
        objective_areas = objective_data.get("objectives", []) if isinstance(objective_data, dict) else []
        completed_activities = [
            item for item in activities
            if str(item.get("status", "")).lower() == "completed"
        ]
        total_minutes = sum(int(item.get("actual_minutes", 0) or 0) for item in activities)

        journey = [
            ("📄", "Document analysis", bool(st.session_state.document_analysis), "Documents"),
            ("🎯", "Skill gap analysis", bool(st.session_state.skill_gap_analysis), "Skill Gaps"),
            ("🧭", "Learning objectives", bool(st.session_state.learning_objectives), "Learning Objectives"),
            ("📚", "Recommended resources", bool(st.session_state.recommended_resources), "Resources"),
            ("📅", "Weekly learning plan", bool(st.session_state.weekly_plan), "Weekly Plan"),
            ("🚀", "Practice & projects", bool(st.session_state.practice_projects), "Practice & Projects"),
            ("📈", "Progress tracking", len(activities) > 0, "Progress"),
            ("🔄", "Adaptive learning", bool(st.session_state.weekly_plan), "Adaptive Learning"),
        ]
        first_pending = next((i for i, item in enumerate(journey) if not item[2]), None)
        next_step = journey[first_pending] if first_pending is not None else None

        student_image_path = Path(__file__).resolve().parent / "assets" / "student.png"
        student_image_html = ""
        if student_image_path.is_file():
            student_image = base64.b64encode(student_image_path.read_bytes()).decode("utf-8")
            student_image_html = (
                f"<img src='data:image/png;base64,{student_image}' "
                "style='width:150px;height:150px;object-fit:contain;border-radius:16px;'"
            )

        st.markdown(
            f"<div class='edu-dashboard-hero'>"
            f"<div style='display:flex;align-items:center;gap:18px;min-width:0;'>"
            f"{student_image_html}"
            f"<div class='edu-dashboard-hero-copy'>"
            f"<div class='edu-dashboard-eyebrow'>Your learning command centre</div>"
            f"<div class='edu-dashboard-title'>Welcome back, {learner_name} ✦</div>"
            f"<div class='edu-dashboard-subtitle'>A little progress every day adds up. "
            f"Keep moving towards your next career milestone.</div>"
            f"</div></div></div>",
            unsafe_allow_html=True
        )

        st.markdown(
            f"""<div class="edu-target-role-card">
                <div class="edu-target-role-label">YOUR TARGET ROLE</div>
                <div class="edu-target-role-value">{target_role}</div>
                <div class="edu-target-role-caption">Your personalized career destination</div>
            </div>""",
            unsafe_allow_html=True
        )

        st.markdown(
            "<div class='edu-section-head'><div class='edu-section-title'>Your learning at a glance</div>"
            "<div class='edu-section-note'>A snapshot of your current journey</div></div>",
            unsafe_allow_html=True
        )
        stats = [
            ("📄", "Documents", str(len(st.session_state.documents)), "Added to your workspace"),
            ("🎯", "Skill gaps", str(len(gaps)), "Areas to strengthen"),
            ("🧭", "Learning objectives", str(len(objective_areas)), "Personalized milestones"),
            ("✨", "Overall progress", f"{progress_percentage:.0f}%", "Across your learning plan"),
        ]
        stat_cols = st.columns(4)
        for col, (icon, label, value, note) in zip(stat_cols, stats):
            with col:
                st.markdown(
                    f"<div class='edu-stat'><div class='edu-stat-top'><div class='edu-stat-icon'>{icon}</div>"
                    f"<span style='color:#c3bdd2;font-size:.7rem'>●</span></div>"
                    f"<div class='edu-stat-label'>{label}</div><div class='edu-stat-value'>{value}</div>"
                    f"<div style='color:#a09bad;font-size:.68rem;margin-top:2px'>{note}</div></div>",
                    unsafe_allow_html=True
                )

        st.markdown(
            "<div class='edu-section-head'><div class='edu-section-title'>Your learning journey</div>"
            "<div class='edu-section-note'>Eight milestones from goal to growth</div></div>",
            unsafe_allow_html=True
        )
        journey_cols = st.columns(4)
        for index, (icon, title, done, destination) in enumerate(journey):
            status = "Completed" if done else ("Up next" if index == first_pending else "Coming up")
            state_class = "done" if done else ("current" if index == first_pending else "")
            with journey_cols[index % 4]:
                st.markdown(
                    f"<div class='edu-journey {state_class}'><div class='edu-journey-icon'>{'✓' if done else icon}</div>"
                    f"<div class='edu-journey-title'>{title}</div><div class='edu-journey-status'>{status}</div></div>",
                    unsafe_allow_html=True
                )

        st.markdown(
            "<div class='edu-section-head'><div class='edu-section-title'>Your progress & focus</div>"
            "<div class='edu-section-note'>Stay aware of what is moving forward</div></div>",
            unsafe_allow_html=True
        )
        left, right = st.columns([1, 1])
        with left:
            st.markdown(
                "<div class='edu-panel'><div class='edu-panel-heading'>Progress overview</div>"
                "<div class='edu-panel-sub'>Your overall learning progress so far</div>",
                unsafe_allow_html=True
            )
            st.markdown(
                f"<div style='display:flex;align-items:baseline;gap:7px;margin:4px 0 8px'>"
                f"<span style='font-size:2rem;font-weight:850;color:#34285f'>{progress_percentage:.0f}%</span>"
                f"<span style='font-size:.72rem;color:#9690a5'>overall completion</span></div>",
                unsafe_allow_html=True
            )
            st.progress(progress_percentage / 100)
            m1, m2, m3 = st.columns(3)
            m1.metric("Activities", len(activities))
            m2.metric("Completed", len(completed_activities))
            m3.metric("Time invested", f"{total_minutes // 60}h {total_minutes % 60}m")
            st.markdown("</div>", unsafe_allow_html=True)

        with right:
            st.markdown(
                "<div class='edu-panel'><div class='edu-panel-heading'>Skills to focus on</div>"
                "<div class='edu-panel-sub'>Your identified skill gaps, ordered by priority</div>",
                unsafe_allow_html=True
            )
            if gaps:
                for gap in gaps[:4]:
                    skill = html_escape(str(gap.get("skill", "Skill")))
                    priority = html_escape(str(gap.get("priority", "Medium")))
                    st.markdown(
                        f"<div class='edu-skill-row'><span>{skill}</span>"
                        f"<span class='edu-pill'>{priority} priority</span></div>",
                        unsafe_allow_html=True
                    )
            else:
                st.caption("Complete skill gap analysis to see the skills you should focus on next.")
            st.markdown("</div>", unsafe_allow_html=True)

        bottom_left, bottom_right = st.columns([1, 1])
        with bottom_left:
            st.markdown(
                "<div class='edu-panel' style='margin-top:15px'><div class='edu-panel-heading'>Recent activity</div>"
                "<div class='edu-panel-sub'>Your latest recorded learning actions</div>",
                unsafe_allow_html=True
            )
            if activities:
                for item in reversed(activities[-4:]):
                    title = html_escape(str(item.get("title", "Learning activity")))
                    skill = html_escape(str(item.get("skill", "General learning")))
                    status = html_escape(str(item.get("status", "Recorded")))
                    st.markdown(
                        f"<div class='edu-activity-row'><div class='edu-activity-title'>{title}</div>"
                        f"<div class='edu-activity-meta'>{skill} · {status}</div></div>",
                        unsafe_allow_html=True
                    )
            else:
                st.caption("Your learning activity will appear here as you complete tasks and projects.")
            st.markdown("</div>", unsafe_allow_html=True)

        with bottom_right:
            st.markdown(
                "<div class='edu-panel' style='margin-top:15px'><div class='edu-panel-heading'>This week's plan</div>"
                "<div class='edu-panel-sub'>A quick look at your scheduled learning tasks</div>",
                unsafe_allow_html=True
            )
            plan_data = st.session_state.get("weekly_plan") or {}
            plan_days = plan_data.get("weekly_plan", []) if isinstance(plan_data, dict) else []
            preview_tasks = []
            for day in plan_days:
                for task in day.get("tasks", []):
                    preview_tasks.append((day.get("day", ""), task.get("skill", "Learning task")))
                    if len(preview_tasks) >= 4:
                        break
                if len(preview_tasks) >= 4:
                    break
            if preview_tasks:
                for day_name, skill_name in preview_tasks:
                    st.markdown(
                        f"<div class='edu-activity-row'><div class='edu-activity-title'>{html_escape(str(skill_name))}</div>"
                        f"<div class='edu-activity-meta'>📅 {html_escape(str(day_name))}</div></div>",
                        unsafe_allow_html=True
                    )
            else:
                st.caption("Generate your weekly plan to see your next learning sessions here.")
            st.markdown("</div>", unsafe_allow_html=True)

        if next_step:
            st.markdown(
                f"<div class='edu-next'><div class='edu-next-label'>Your next milestone</div>"
                f"<div class='edu-next-title'>{next_step[0]} &nbsp; {next_step[1]}</div>"
                f"<div class='edu-next-copy'>Pick up where you left off and keep your learning momentum going.</div></div>",
                unsafe_allow_html=True
            )
            if st.button(f"Continue to {next_step[1]} →", key="dashboard_continue"):
                st.session_state.navigation_page = next_step[3]
                st.rerun()
        else:
            st.markdown(
                "<div class='edu-next'><div class='edu-next-label'>Milestones complete</div>"
                "<div class='edu-next-title'>Your learning pathway is set up. Keep practising and updating your progress.</div></div>",
                unsafe_allow_html=True
            )

elif page == "Skill Gaps":

    st.header("🎯 Dynamic Career Skill Analysis")

    if not st.session_state.skill_gap_analysis:

        st.info(
            "Complete your Learner Profile and analyze "
            "a document first."
        )

    else:

        result = st.session_state.skill_gap_analysis

        st.subheader(
            f"Target Role: {result.get('target_role', 'Unknown')}"
        )

        if result.get("error"):
            show_api_error(result["error"])

        # RECOMMENDED SKILLS
        st.divider()
        st.subheader("🌟 Recommended Skills")

        recommended = result.get("recommended_skills", [])

        if recommended:
            for skill in recommended:
                st.write(f"- {skill}")
        else:
            st.info("No recommended skills available.")

        # EXISTING SKILLS
        st.divider()
        st.subheader("✅ Skills Found in Your Resume")

        existing = result.get("existing_skills", [])

        if existing:
            for skill in existing:
                st.write(f"- {skill}")
        else:
            st.info("No existing skills identified.")

        # MISSING SKILLS
        st.divider()
        st.subheader("📌 Skills You Need to Learn")

        missing = result.get("missing_skills", [])

        if missing:
            for skill in missing:
                st.write(f"- {skill}")
        else:
            st.success("No missing skills identified.")

        # PROFICIENCY GAPS
        st.divider()
        st.subheader("📊 Proficiency Gap Analysis")

        gaps = result.get("skill_gaps", [])

        if gaps:

            for gap in gaps:

                with st.expander(
                    f"{gap.get('skill', 'Unknown Skill')} "
                    f"— {gap.get('priority', 'Medium')} Priority"
                ):

                    col1, col2 = st.columns(2)

                    with col1:
                        st.write(
                            f"**Current Level:** "
                            f"{gap.get('current_level', 'Unknown')}"
                        )

                    with col2:
                        st.write(
                            f"**Required Level:** "
                            f"{gap.get('required_level', 'Unknown')}"
                        )

                    st.write(
                        f"**Skill Gap:** {gap.get('gap', '')}"
                    )

                    st.write(
                        f"**Why Important:** {gap.get('reason', '')}"
                    )

                    evidence = gap.get("evidence", [])

                    if evidence:
                        st.write("**Resume Evidence:**")

                        for item in evidence:
                            st.write(f"- {item}")

        else:
            st.info("No proficiency gaps identified.")


# =========================================================
# LEARNING OBJECTIVES
# =========================================================

elif page == "Learning Objectives":

    st.header("📚 Learning Objectives")

    st.write(
        "EduPath converts your identified skill gaps "
        "into structured learning objectives."
    )

    if not st.session_state.skill_gap_analysis:

        st.info(
            "Complete your Learner Profile and "
            "Skill Gap Analysis first."
        )

    else:

        # GENERATE NEW OBJECTIVES
        if st.button("🎯 Generate Learning Objectives"):

            with st.spinner(
                "EduPath is creating personalized learning objectives..."
            ):

                try:

                    objectives = generate_learning_objectives(
                        st.session_state.skill_gap_analysis
                    )

                    if objectives.get("error"):

                        show_api_error(objectives["error"])

                    else:

                        st.session_state.learning_objectives = objectives

                        save_learning_objectives(
                            st.session_state.profile,
                            objectives
                        )

                        st.session_state.recommended_resources = None
                        st.session_state.weekly_plan = None
                        st.session_state.practice_projects = None

                        save_current_results()

                        st.success(
                            "Learning objectives generated and saved successfully!"
                        )

                except Exception as e:

                    show_api_error(e)

        # LATEST OBJECTIVES
        if st.session_state.learning_objectives:

            result = st.session_state.learning_objectives

            st.divider()
            st.subheader("🌟 Latest Learning Objectives")
            st.caption("Your most recently generated objectives")

            st.write(
                f"**Target Role:** {result.get('target_role', '')}"
            )

            objectives = result.get("objectives", [])

            if not objectives:
                st.info("No learning objectives were generated.")

            else:
                for item in objectives:
                    st.markdown("---")
                    st.subheader(f"📌 {item.get('skill', '')}")
                    st.write(f"**Priority:** {item.get('priority', '')}")
                    st.write(f"**Current Level:** {item.get('current_level', '')}")
                    st.write(f"**Required Level:** {item.get('required_level', '')}")

                    objective_list = item.get("learning_objectives", [])

                    for index, objective in enumerate(objective_list, start=1):
                        st.write(f"### Objective {index}")
                        st.write(f"**{objective.get('objective', '')}**")

                        description = objective.get("description", "")
                        if description:
                            st.write(description)

                        criteria = objective.get("success_criteria", [])
                        if criteria:
                            st.write("**Success Criteria:**")
                            for criterion in criteria:
                                st.write(f"- {criterion}")
        else:
            st.info(
                "Generate learning objectives to see your latest results here."
            )

        # HISTORY
        st.divider()
        st.subheader("📚 Learning History")

        history = list(reversed(load_objective_history()))

        if history:
            history_options = [
                f"{item.get('generated_at', 'Unknown date')} — {item.get('target_role', 'Unknown role')}"
                for item in history
            ]

            selected_index = st.selectbox(
                "Select a previous generation",
                range(len(history)),
                format_func=lambda i: history_options[i],
                key="objective_history_selector"
            )

            selected_record = history[selected_index]

            st.write(f"**Generated:** {selected_record.get('generated_at', '')}")
            st.write(f"**Target Role:** {selected_record.get('target_role', '')}")

            previous_objectives = selected_record.get("objectives", {})
            previous_list = previous_objectives.get("objectives", [])

            with st.expander("View Previous Learning Objectives", expanded=True):
                if not previous_list:
                    st.info("No objectives found in this saved generation.")
                else:
                    for item in previous_list:
                        st.markdown("---")
                        st.subheader(f"📌 {item.get('skill', '')}")
                        st.write(f"**Priority:** {item.get('priority', '')}")
                        st.write(f"**Current Level:** {item.get('current_level', '')}")
                        st.write(f"**Required Level:** {item.get('required_level', '')}")

                        objective_list = item.get("learning_objectives", [])
                        for index, objective in enumerate(objective_list, start=1):
                            st.write(f"### Objective {index}")
                            st.write(f"**{objective.get('objective', '')}**")

                            description = objective.get("description", "")
                            if description:
                                st.write(description)

                            criteria = objective.get("success_criteria", [])
                            if criteria:
                                st.write("**Success Criteria:**")
                                for criterion in criteria:
                                    st.write(f"- {criterion}")
        else:
            st.info("Your previous learning generations will appear here.")

# =========================================================
# RESOURCES
# =========================================================

elif page == "Resources":

    st.header("🔗 Recommended Resources")

    st.write(
        "EduPath recommends learning resources "
        "based on your learning objectives, skill level, "
        "and available learning time."
    )

    if not st.session_state.learning_objectives:

        st.info(
            "Generate Learning Objectives first."
        )

    else:

        if st.button("🔗 Recommend Learning Resources"):

            with st.spinner(
                "EduPath is finding relevant resources..."
            ):

                try:

                    resources = recommend_resources(
                        st.session_state.profile,
                        st.session_state.learning_objectives
                    )

                    if resources.get("error"):
                        show_api_error(
                            resources["error"]
                        )

                    else:

                        st.session_state.recommended_resources = (
                            resources
                        )

                        st.session_state.weekly_plan = None
                        st.session_state.practice_projects = None

                        save_current_results()

                        st.success(
                            "Learning resources generated!"
                        )

                except Exception as e:
                    show_api_error(e)

        if st.session_state.recommended_resources:

            result = st.session_state.recommended_resources

            st.divider()

            st.subheader(
                f"Target Role: "
                f"{result.get('target_role', '')}"
            )

            resource_groups = result.get(
                "resources",
                []
            )

            if not resource_groups:

                st.info(
                    "No resources were generated."
                )

            else:

                for group in resource_groups:

                    st.markdown("---")

                    st.subheader(
                        f"📌 {group.get('skill', '')}"
                    )

                    st.write(
                        f"**Objective:** "
                        f"{group.get('objective', '')}"
                    )

                    resources = group.get(
                        "resources",
                        []
                    )

                    for resource in resources:

                        st.write(
                            f"### 📚 {resource.get('title', '')}"
                        )

                        st.write(
                            f"**Type:** "
                            f"{resource.get('type', '')}"
                        )

                        st.write(
                            f"**Level:** "
                            f"{resource.get('level', '')}"
                        )

                        st.write(
                            f"**Estimated Time:** "
                            f"{resource.get('estimated_time', '')}"
                        )

                        description = resource.get(
                            "description",
                            ""
                        )

                        if description:
                            st.write(description)

                        why_relevant = resource.get(
                            "why_relevant",
                            ""
                        )

                        if why_relevant:
                            st.write(
                                f"**Why this is relevant:** "
                                f"{why_relevant}"
                            )

                        url = resource.get(
                            "url",
                            ""
                        )

                        if url:
                            st.link_button(
                                "Open Resource",
                                url
                            )


# =========================================================
# WEEKLY PLAN
# =========================================================

elif page == "Weekly Plan":

    st.header("📅 Personalized Weekly Learning Plan")

    st.write(
        "EduPath creates a 7-day learning plan "
        "based on your objectives, resources, "
        "available time, and learning preferences."
    )

    if not st.session_state.profile_created:

        st.info(
            "Complete your Learner Profile first."
        )

    elif not st.session_state.learning_objectives:

        st.info(
            "Generate Learning Objectives first."
        )

    elif not st.session_state.recommended_resources:

        st.info(
            "Generate Recommended Resources first."
        )

    else:

        if st.button("📅 Generate My Weekly Plan"):

            with st.spinner(
                "EduPath is creating your personalized weekly plan..."
            ):

                try:

                    plan = generate_weekly_plan(
                        st.session_state.profile,
                        st.session_state.learning_objectives,
                        st.session_state.recommended_resources
                    )

                    if plan.get("error"):
                        show_api_error(
                            plan["error"]
                        )

                    else:

                        st.session_state.weekly_plan = plan

                        save_current_results()

                        st.success(
                            "Your personalized weekly plan is ready!"
                        )

                except Exception as e:
                    show_api_error(e)

        if st.session_state.weekly_plan:

            result = st.session_state.weekly_plan

            st.divider()

            st.subheader(
                f"Target Role: "
                f"{result.get('target_role', '')}"
            )

            total_hours = result.get(
                "total_hours",
                0
            )

            st.metric(
                "Planned Weekly Hours",
                f"{total_hours} hours"
            )

            weekly_plan = result.get(
                "weekly_plan",
                []
            )

            if not weekly_plan:

                st.info(
                    "No weekly plan was generated."
                )

            else:

                for day in weekly_plan:

                    st.markdown("---")

                    st.subheader(
                        f"📅 {day.get('day', '')}"
                    )

                    tasks = day.get(
                        "tasks",
                        []
                    )

                    if not tasks:

                        st.write(
                            "No tasks scheduled."
                        )

                    else:

                        for index, task in enumerate(
                            tasks,
                            start=1
                        ):

                            st.write(
                                f"### Task {index}"
                            )

                            st.write(
                                f"**Skill:** "
                                f"{task.get('skill', '')}"
                            )

                            st.write(
                                f"**Objective:** "
                                f"{task.get('objective', '')}"
                            )

                            st.write(
                                f"**Activity:** "
                                f"{task.get('activity', '')}"
                            )

                            st.write(
                                f"**Task Type:** "
                                f"{task.get('task_type', '')}"
                            )

                            st.write(
                                f"**Estimated Time:** "
                                f"{task.get('estimated_minutes', 0)} minutes"
                            )

                            resource = task.get(
                                "resource",
                                ""
                            )

                            if resource:
                                st.write(
                                    f"**Resource:** {resource}"
                                )


# =========================================================
# PRACTICE & PROJECTS
# =========================================================

elif page == "Practice & Projects":

    st.header("📝 Practice & Projects")

    st.write(
        "EduPath generates practice tasks and project ideas "
        "based on your current level and learning objectives."
    )

    if not st.session_state.profile_created:

        st.info(
            "Complete your Learner Profile first."
        )

    elif not st.session_state.skill_gap_analysis:

        st.info(
            "Complete Skill Gap Analysis first."
        )

    elif not st.session_state.learning_objectives:

        st.info(
            "Generate Learning Objectives first."
        )

    else:

        if st.button(
            "🧠 Generate Practice Tasks & Projects"
        ):

            with st.spinner(
                "EduPath is creating practice tasks and project ideas..."
            ):

                try:

                    result = generate_practice_and_projects(
                        st.session_state.profile,
                        st.session_state.skill_gap_analysis,
                        st.session_state.learning_objectives
                    )

                    if result.get("error"):
                        show_api_error(
                            result["error"]
                        )

                    else:

                        st.session_state.practice_projects = (
                            result
                        )

                        save_current_results()

                        st.success(
                            "Practice tasks and projects generated!"
                        )

                except Exception as e:
                    show_api_error(e)

        result = st.session_state.practice_projects

        if result:

            st.divider()

            st.subheader("🎯 Practice Tasks")

            practice_tasks = result.get(
                "practice_tasks",
                []
            )

            if not practice_tasks:

                st.info(
                    "No practice tasks were generated."
                )

            else:

                for index, task in enumerate(
                    practice_tasks,
                    start=1
                ):

                    with st.expander(
                        f"Task {index}: "
                        f"{task.get('task', 'Practice Task')}"
                    ):

                        st.write(
                            f"**Skill:** "
                            f"{task.get('skill', '')}"
                        )

                        st.write(
                            f"**Objective:** "
                            f"{task.get('objective', '')}"
                        )

                        st.write(
                            f"**Difficulty:** "
                            f"{task.get('difficulty', '')}"
                        )

                        instructions = task.get(
                            "instructions",
                            []
                        )

                        if instructions:

                            st.write("**Instructions:**")

                            for instruction in instructions:
                                st.write(
                                    f"- {instruction}"
                                )

                        st.write(
                            f"**Estimated Time:** "
                            f"{task.get('estimated_minutes', 0)} minutes"
                        )

                        st.write(
                            f"**Expected Output:** "
                            f"{task.get('expected_output', '')}"
                        )

                        criteria = task.get(
                            "evaluation_criteria",
                            []
                        )

                        if criteria:

                            st.write(
                                "**Evaluation Criteria:**"
                            )

                            for criterion in criteria:
                                st.write(
                                    f"- {criterion}"
                                )

            st.divider()

            st.subheader("🚀 Project Ideas")

            project_ideas = result.get(
                "project_ideas",
                []
            )

            if not project_ideas:

                st.info(
                    "No project ideas were generated."
                )

            else:

                for project in project_ideas:

                    with st.expander(
                        f"🚀 {project.get('title', 'Project')}"
                    ):

                        st.write(
                            f"**Skill:** "
                            f"{project.get('skill', '')}"
                        )

                        st.write(
                            f"**Difficulty:** "
                            f"{project.get('difficulty', '')}"
                        )

                        st.write(
                            f"**Problem Statement:** "
                            f"{project.get('problem_statement', '')}"
                        )

                        requirements = project.get(
                            "requirements",
                            []
                        )

                        if requirements:

                            st.write("**Requirements:**")

                            for requirement in requirements:
                                st.write(
                                    f"- {requirement}"
                                )

                        deliverables = project.get(
                            "deliverables",
                            []
                        )

                        if deliverables:

                            st.write("**Deliverables:**")

                            for deliverable in deliverables:
                                st.write(
                                    f"- {deliverable}"
                                )

                        st.write(
                            f"**Estimated Hours:** "
                            f"{project.get('estimated_hours', 0)}"
                        )

                        st.write(
                            f"**Why Relevant:** "
                            f"{project.get('why_relevant', '')}"
                        )


# =========================================================
# PROGRESS
# =========================================================

elif page == "Progress":

    st.header("📈 Progress")

    st.write(
        "Record completed learning activities and "
        "see how your skills are developing."
    )

    if not st.session_state.profile_created:

        st.info(
            "Complete your Learner Profile first."
        )

    elif not st.session_state.learning_objectives:

        st.info(
            "Generate Learning Objectives first."
        )

    else:

        st.subheader("➕ Record Learning Activity")

        with st.form("activity_form"):

            activity_type = st.selectbox(
                "Activity Type",
                [
                    "Learning",
                    "Practice",
                    "Project",
                    "Interview Practice",
                    "Assessment"
                ]
            )

            objective_skills = []

            for item in (
                st.session_state.learning_objectives
                .get("objectives", [])
            ):
                skill = item.get("skill", "")
                if skill and skill not in objective_skills:
                    objective_skills.append(skill)

            if not objective_skills:
                objective_skills = ["General"]

            skill = st.selectbox(
                "Skill",
                objective_skills
            )

            title = st.text_input(
                "Activity Title",
                placeholder="Example: Completed user research lesson"
            )

            status = st.selectbox(
                "Status",
                [
                    "Completed",
                    "In Progress",
                    "Incomplete"
                ]
            )

            col1, col2 = st.columns(2)

            with col1:
                estimated_minutes = st.number_input(
                    "Estimated Minutes",
                    min_value=0,
                    max_value=1000,
                    value=60
                )

            with col2:
                actual_minutes = st.number_input(
                    "Actual Minutes",
                    min_value=0,
                    max_value=1000,
                    value=60
                )

            score = st.number_input(
                "Score (optional, 0-100)",
                min_value=0,
                max_value=100,
                value=0
            )

            submitted = st.form_submit_button(
                "Save Activity"
            )

        if submitted:

            if not title.strip():

                st.warning(
                    "Please enter an activity title."
                )

            else:

                score_value = (
                    None
                    if score == 0
                    else score
                )

                record_activity(
                    activity_type=activity_type,
                    skill=skill,
                    title=title,
                    status=status,
                    estimated_minutes=estimated_minutes,
                    actual_minutes=actual_minutes,
                    score=score_value
                )

                st.success(
                    "Activity recorded successfully!"
                )

                st.rerun()

        activities = load_activities()

        try:

            progress = evaluate_progress(
                st.session_state.profile,
                st.session_state.learning_objectives,
                activities
            )

        except Exception as e:

            st.error(
                f"Could not evaluate progress: {e}"
            )
            progress = {}

        st.divider()

        st.subheader("📊 Current Progress")

        overall = progress.get(
            "overall_progress_percentage",
            0
        )

        st.metric(
            "Overall Progress",
            f"{overall}%"
        )

        st.progress(
            min(max(overall / 100, 0), 1)
        )

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                "Skills Acquired",
                len(
                    progress.get(
                        "skills_acquired",
                        []
                    )
                )
            )

        with col2:
            st.metric(
                "Skills In Progress",
                len(
                    progress.get(
                        "skills_in_progress",
                        []
                    )
                )
            )

        with col3:
            st.metric(
                "Remaining Gaps",
                len(
                    progress.get(
                        "remaining_gaps",
                        []
                    )
                )
            )

        acquired = progress.get(
            "skills_acquired",
            []
        )

        if acquired:
            st.write("### ✅ Skills Acquired")
            for skill in acquired:
                st.write(f"- {skill}")

        in_progress = progress.get(
            "skills_in_progress",
            []
        )

        if in_progress:
            st.write("### 🔄 Skills In Progress")
            for skill in in_progress:
                st.write(f"- {skill}")

        remaining = progress.get(
            "remaining_gaps",
            []
        )

        if remaining:
            st.write("### 🎯 Remaining Gaps")
            for skill in remaining:
                st.write(f"- {skill}")

        st.divider()

        st.subheader("📚 Activity History")

        if not activities:

            st.info(
                "No learning activities recorded yet."
            )

        else:

            for index, activity in enumerate(
                reversed(activities),
                start=1
            ):

                with st.expander(
                    f"{index}. "
                    f"{activity.get('title', 'Activity')}"
                ):

                    st.write(
                        f"**Type:** "
                        f"{activity.get('activity_type', '')}"
                    )

                    st.write(
                        f"**Skill:** "
                        f"{activity.get('skill', '')}"
                    )

                    st.write(
                        f"**Status:** "
                        f"{activity.get('status', '')}"
                    )

                    st.write(
                        f"**Estimated:** "
                        f"{activity.get('estimated_minutes', 0)} minutes"
                    )

                    st.write(
                        f"**Actual:** "
                        f"{activity.get('actual_minutes', 0)} minutes"
                    )

                    activity_score = activity.get(
                        "score"
                    )

                    if activity_score is not None:
                        st.write(
                            f"**Score:** {activity_score}/100"
                        )


# =========================================================
# ADAPTIVE LEARNING
# =========================================================

elif page == "Adaptive Learning":

    st.header("🔄 Adaptive Learning")

    st.write(
        "EduPath automatically adjusts your learning plan "
        "based on your progress and areas where you are struggling."
    )

    profile = get_profile()
    learning_objectives = get_learning_objectives()
    weekly_plan = get_weekly_plan()

    if not profile:

        st.info(
            "Please create your Learner Profile first."
        )

    elif not learning_objectives:

        st.info(
            "Generate Learning Objectives first."
        )

    elif not weekly_plan:

        st.info(
            "Generate your Weekly Plan first."
        )

    else:

        activities = load_activities()

        try:

            progress = evaluate_progress(
                profile,
                learning_objectives,
                activities
            )

            struggles = detect_struggles(
                learning_objectives,
                activities
            )

            adaptive_plan = create_adaptive_plan(
                weekly_plan.get(
                    "weekly_plan",
                    []
                ),
                progress,
                struggles
            )

            st.success(
                "Your adaptive learning plan has been generated."
            )

            st.divider()

            st.subheader("📊 Current Learning Status")

            overall_progress = progress.get(
                "overall_progress_percentage",
                0
            )

            st.metric(
                "Overall Progress",
                f"{overall_progress}%"
            )

            col1, col2, col3 = st.columns(3)

            with col1:
                st.metric(
                    "Skills Acquired",
                    len(
                        progress.get(
                            "skills_acquired",
                            []
                        )
                    )
                )

            with col2:
                st.metric(
                    "Skills In Progress",
                    len(
                        progress.get(
                            "skills_in_progress",
                            []
                        )
                    )
                )

            with col3:
                st.metric(
                    "Remaining Gaps",
                    len(
                        progress.get(
                            "remaining_gaps",
                            []
                        )
                    )
                )

            st.divider()

            st.subheader(
                "⚠️ Skills That Need More Practice"
            )

            struggling_skills = struggles.get(
                "struggling_skills",
                []
            )

            if struggling_skills:

                for struggle in struggling_skills:

                    skill = struggle.get(
                        "skill",
                        "Unknown"
                    )

                    severity = struggle.get(
                        "severity",
                        "Unknown"
                    )

                    reason = struggle.get(
                        "reason",
                        ""
                    )

                    with st.expander(
                        f"⚠️ {skill}"
                    ):

                        st.write(
                            f"**Severity:** {severity}"
                        )

                        if reason:
                            st.write(
                                f"**Reason:** {reason}"
                            )

            else:

                st.success(
                    "No significant struggling skills detected."
                )

            st.divider()

            st.subheader(
                "🧠 Updated Learning Plan"
            )

            if not adaptive_plan:

                st.info(
                    "No adaptive changes are required yet."
                )

            else:

                for day in adaptive_plan:

                    st.markdown("---")

                    st.subheader(
                        f"📅 {day.get('day', '')}"
                    )

                    tasks = day.get(
                        "tasks",
                        []
                    )

                    if not tasks:

                        st.write(
                            "No tasks scheduled."
                        )

                    else:

                        for index, task in enumerate(
                            tasks,
                            start=1
                        ):

                            st.write(
                                f"### Task {index}"
                            )

                            st.write(
                                f"**Skill:** "
                                f"{task.get('skill', '')}"
                            )

                            st.write(
                                f"**Objective:** "
                                f"{task.get('objective', '')}"
                            )

                            st.write(
                                f"**Activity:** "
                                f"{task.get('activity', '')}"
                            )

                            st.write(
                                f"**Task Type:** "
                                f"{task.get('task_type', '')}"
                            )

                            st.write(
                                f"**Estimated Time:** "
                                f"{task.get('estimated_minutes', 0)} minutes"
                            )

        except Exception as e:

            st.error(
                f"Could not create adaptive plan: {e}"
            )


# =========================================================
# REPORTS
# =========================================================

elif page == "Reports":

    st.header("📊 Progress Reports")

    st.write(
        "EduPath generates a learning progress report "
        "from your completed activities and current skill state."
    )

    profile = get_profile()
    learning_objectives = get_learning_objectives()

    if not profile:

        st.info(
            "Complete your Learner Profile first."
        )

    elif not learning_objectives:

        st.info(
            "Generate Learning Objectives first."
        )

    else:

        activities = load_activities()

        try:

            progress = evaluate_progress(
                profile,
                learning_objectives,
                activities
            )

            struggles = detect_struggles(
                learning_objectives,
                activities
            )

            report = generate_progress_report(
                profile,
                progress,
                struggles
            )

            st.success(
                "Progress report generated."
            )

            st.divider()

            st.subheader("📈 Overall Progress")

            overall = report.get(
                "overall_progress_percentage",
                progress.get(
                    "overall_progress_percentage",
                    0
                )
            )

            st.metric(
                "Overall Progress",
                f"{overall}%"
            )

            st.progress(
                min(max(overall / 100, 0), 1)
            )

            summary = report.get(
                "summary",
                ""
            )

            if summary:
                st.write("### 📝 Summary")
                st.write(summary)

            acquired = report.get(
                "skills_acquired",
                []
            )

            st.write("### ✅ Skills Acquired")

            if acquired:
                for skill in acquired:
                    st.write(f"- {skill}")
            else:
                st.write("No skills marked as acquired yet.")

            in_progress = report.get(
                "skills_in_progress",
                []
            )

            st.write("### 🔄 Skills In Progress")

            if in_progress:
                for skill in in_progress:
                    st.write(f"- {skill}")
            else:
                st.write("No skills currently marked as in progress.")

            gaps = report.get(
                "remaining_gaps",
                []
            )

            st.write("### 🎯 Remaining Gaps")

            if gaps:
                for gap in gaps:
                    st.write(f"- {gap}")
            else:
                st.write("No remaining gaps reported.")

            st.write("### ⚠️ Struggling Skills")

            report_struggles = report.get(
                "struggling_skills",
                []
            )

            if report_struggles:
                for struggle in report_struggles:
                    if isinstance(struggle, dict):
                        st.write(
                            f"- **{struggle.get('skill', 'Unknown')}**: "
                            f"{struggle.get('reason', '')}"
                        )
                    else:
                        st.write(f"- {struggle}")
            else:
                st.write("No significant struggles detected.")

            completed = report.get(
                "completed_activities",
                []
            )

            st.write("### 📚 Completed Activities")

            if completed:
                for activity in completed:
                    if isinstance(activity, dict):
                        st.write(
                            f"- {activity.get('title', 'Activity')}"
                        )
                    else:
                        st.write(f"- {activity}")
            else:
                st.write("No completed activities yet.")

            next_steps = report.get(
                "recommended_next_steps",
                []
            )

            st.write("### ➡️ Recommended Next Steps")

            if next_steps:
                for step in next_steps:
                    st.write(f"- {step}")
            else:
                st.write(
                    "Continue completing your learning activities "
                    "and update your progress."
                )

        except Exception as e:

            st.error(
                f"Could not generate progress report: {e}"
            )


# =========================================================
# ASK EDUPATH
# =========================================================

elif page == "Ask EduPath":

    st.header("💬 Ask EduPath")

    st.write(
        "Ask questions about your personalized "
        "learning journey."
    )

    profile = get_profile()
    learning_objectives = get_learning_objectives()

    if not profile:

        st.info(
            "Complete your Learner Profile first."
        )

    elif not learning_objectives:

        st.info(
            "Generate Learning Objectives first."
        )

    else:

        activities = load_activities()

        try:

            progress = evaluate_progress(
                profile,
                learning_objectives,
                activities
            )

            struggles = detect_struggles(
                learning_objectives,
                activities
            )

            progress_report = generate_progress_report(
                profile,
                progress,
                struggles
            )

        except Exception as e:

            st.error(
                f"Could not prepare your learning context: {e}"
            )

            progress = {}
            struggles = {}
            progress_report = {}

        st.subheader("💡 Example Questions")

        example_questions = [
            "What should I focus on next?",
            "Which skills am I currently struggling with?",
            "Why is this skill important for my target role?",
            "How much progress have I made?",
            "What should I practice this week?"
        ]

        for example in example_questions:
            st.write(f"- {example}")

        question = st.text_area(
            "What would you like to ask?",
            placeholder=(
                "Example: What should I focus on next?"
            )
        )

        if st.button("💬 Ask EduPath"):

            if not question.strip():

                st.warning(
                    "Please enter a question."
                )

            else:

                with st.spinner(
                    "EduPath is thinking..."
                ):

                    try:

                        answer = ask_edupath(
                            question,
                            profile,
                            progress,
                            struggles,
                            progress_report
                        )

                        if isinstance(answer, dict):
                            if answer.get("error"):
                                show_api_error(
                                    answer["error"]
                                )
                            else:
                                st.write(
                                    answer.get(
                                        "answer",
                                        str(answer)
                                    )
                                )
                        else:
                            st.write(answer)

                    except Exception as e:
                        show_api_error(e)


# =========================================================
# FOOTER
# =========================================================


# =========================================================
# GLOBAL FOOTER
# =========================================================

st.markdown(
    "<div class=\"edu-footer\">EduPath • Personalized learning powered by AI</div>",
    unsafe_allow_html=True
)
