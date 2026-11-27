import json
import os
from datetime import datetime

from .debate_user import DATA_ROOT, belief_path, state_path, user_id

# Back-compat aliases for callers that import the constants. I/O below uses
# the per-user helpers so PIE_DEBATE_USER is honoured (DBT-07).
STATE_PATH = str(state_path("local_user"))
BELIEF_PATH = str(belief_path("local_user"))


def live_paths():
    """Resolve the live debate paths (DBT-02) for docs/tests to assert."""
    return {
        "belief_state": str(belief_path()),
        "interaction_log": str(state_path()),
        "topics_dir": os.path.join(str(DATA_ROOT), "topics"),
        "kernel_db": os.path.join(str(DATA_ROOT), "kernel.db"),
        "user": user_id(),
    }


def load_state():
    path = state_path()
    if not os.path.exists(path):
        return {"current_topic": "", "seen_arguments": [], "responses": []}
    with open(path, "r") as f:
        return json.load(f)


def save_state(state):
    path = state_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(state, f, indent=2)


def load_beliefs():
    path = belief_path()
    if not os.path.exists(path):
        return {"arguments": {}}
    with open(path, "r") as f:
        return json.load(f)


def save_beliefs(data):
    path = belief_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)

def add_response(state, argument_name, choice, custom_text):
    state["responses"].append({
        "argument": argument_name,
        "choice": choice,
        "custom_text": custom_text,
        "timestamp": datetime.now().isoformat()
    })