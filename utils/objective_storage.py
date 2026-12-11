
import json
import os
from datetime import datetime


DATA_FOLDER = "data"
STORAGE_FILE = os.path.join(
    DATA_FOLDER,
    "learning_objectives_history.json"
)


def load_objective_history():

    if not os.path.exists(STORAGE_FILE):
        return []

    try:
        with open(STORAGE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data.get("history", [])

    except (json.JSONDecodeError, OSError):
        return []


def save_learning_objectives(profile, objectives):

    os.makedirs(DATA_FOLDER, exist_ok=True)

    history = load_objective_history()

    new_record = {
        "id": datetime.now().strftime("%Y%m%d%H%M%S%f"),
        "generated_at": datetime.now().strftime(
            "%d %B %Y, %I:%M %p"
        ),
        "target_role": profile.get("target_role", ""),
        "profile": profile,
        "objectives": objectives
    }

    history.append(new_record)

    data = {
        "latest": new_record,
        "history": history
    }

    with open(STORAGE_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)

    return new_record


def load_latest_objectives():

    if not os.path.exists(STORAGE_FILE):
        return None

    try:
        with open(STORAGE_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)

        return data.get("latest")

    except (json.JSONDecodeError, OSError):
        return None
