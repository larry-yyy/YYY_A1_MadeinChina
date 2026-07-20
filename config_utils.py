import json
import os

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(SCRIPT_DIR, "config.json")

DEFAULT_CONFIG = {
    "text": "Made in China",
    "font_size": 8,
    "x": 17.0,
    "y": 10.0,
    "suffix": "_1",
    "font": "Helvetica",
    "unit": "点",
    "color": "#000000",
    "opacity": 1.0,
    "bold": False,
    "italic": False,
    "strike": False,
    "align": "左对齐",
    "rotation": 0,
    "page_range": "1",
    "extra_positions": "",
    "update_url": "",
    "auto_check_update": False,
    "recent_dirs": [],
    "last_open_dir": None,
}


def load_config():
    try:
        if os.path.exists(CONFIG_FILE):
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def save_config(data):
    try:
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
