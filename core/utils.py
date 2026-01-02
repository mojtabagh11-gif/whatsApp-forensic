

import hashlib
from pathlib import Path
from datetime import datetime
import secrets

def sha256_file(file_path: Path) -> str:
    """محاسبه هش SHA256 فایل"""
    h = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()

def generate_session_id(prefix: str = "wfa") -> str:
    """تولید شناسه session یکتا"""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    random_part = secrets.token_hex(4)
    return f"{prefix}_{timestamp}_{random_part}"

def ensure_dir(dir_path: Path) -> bool:
    """ایجاد دایرکتوری اگر وجود ندارد"""
    try:
        dir_path.mkdir(parents=True, exist_ok=True)
        return True
    except Exception:
        return False
