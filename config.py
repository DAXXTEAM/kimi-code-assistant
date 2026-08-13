import json
import os

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'config.json')


def load():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            return json.load(f)
    return {}


def save(data):
    cfg = load()
    cfg.update(data)
    with open(CONFIG_FILE, 'w') as f:
        json.dump(cfg, f, indent=2)


def get(key, default=''):
    return load().get(key, default)


def get_user_config(user_id, key, default=''):
    cfg = load()
    user_cfg = cfg.get(f"user_{user_id}", {})
    return user_cfg.get(key, default)


def set_user_config(user_id, key, value):
    cfg = load()
    user_key = f"user_{user_id}"
    if user_key not in cfg:
        cfg[user_key] = {}
    cfg[user_key][key] = value
    with open(CONFIG_FILE, 'w') as f:
        json.dump(cfg, f, indent=2)
