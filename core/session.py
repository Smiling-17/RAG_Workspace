import os
import yaml
import json
from datetime import datetime
from langchain_core.chat_history import InMemoryChatMessageHistory

with open("configs/config.yaml", encoding='utf-8') as f:
    config = yaml.safe_load(f)

MEMORY_DIR = config['path']['memory']


def session_file(session_id: str):
    os.makedirs(MEMORY_DIR, exist_ok=True)
    return os.path.join(MEMORY_DIR, f"{session_id}.json")

def init_session_file(session_id: str):
    path = session_file(session_id)
    
    if not os.path.exists(path):
        data = {
            "session_id": session_id,
            "created_at": datetime.now().isoformat(),
            "turns": []
        }
        
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

def load_session_data(session_id: str):
    init_session_file(session_id)
    with open(session_file(session_id), "r", encoding="utf-8") as f:
        return json.load(f)

def save_session_data(session_id: str, data):
    with open(session_file(session_id), "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        
def append_turn_to_session(
    session_id: str,
    question: str,
    rewritten_query: str,
    answer: str,
    sources
):
    data = load_session_data(session_id)
    data["turns"].append({
        "timestamp": datetime.now().isoformat(),
        "question": question,
        "rewritten_query": rewritten_query,
        "answer": answer,
        "sources": sources
    })
    save_session_data(session_id, data)

def load_chat_history_from_file(session_id: str):
    data = load_session_data(session_id)
    history = InMemoryChatMessageHistory()

    for turn in data.get("turns", []):
        q = turn.get("question", "").strip()
        a = turn.get("answer", "").strip()
        if q:
            history.add_user_message(q)
        if a:
            history.add_ai_message(a)

    return history