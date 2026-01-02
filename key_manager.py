
import hashlib
import logging
from pathlib import Path
from typing import Optional, Dict
from dataclasses import dataclass

@dataclass
class KeyMetadata:
    key_id: str
    file_path: str
    key_length: int
    source: str

class KeyManager:
    def __init__(self, storage_dir: Optional[str] = None):
        self.logger = logging.getLogger("KeyManager")
        self.keys: Dict[str, bytes] = {}
        self.metadata: Dict[str, KeyMetadata] = {}
    
    def load_key(self, key_input: str) -> str:
        """بارگذاری کلید"""
        path = Path(key_input)
        if path.exists():
            return self._load_from_file(path)
        else:
            return self._load_from_hex(key_input)
    
    def _load_from_file(self, key_path: Path) -> str:
        try:
            key_bytes = key_path.read_bytes()
            return self._register_key(key_bytes, str(key_path), "file")
        except Exception as e:
            raise Exception(f"Failed to load key from file: {e}")
    
    def _load_from_hex(self, hex_string: str) -> str:
        try:
            clean_hex = hex_string.strip().replace(" ", "")
            key_bytes = bytes.fromhex(clean_hex)
            return self._register_key(key_bytes, "<manual_input>", "manual_hex")
        except Exception as e:
            raise Exception(f"Failed to load key from hex: {e}")
    
    def _register_key(self, key_bytes: bytes, source_path: str, source_type: str) -> str:
        key_hash = hashlib.sha256(key_bytes).hexdigest()
        key_id = key_hash[:16]
        
        meta = KeyMetadata(
            key_id=key_id,
            file_path=source_path,
            key_length=len(key_bytes),
            source=source_type
        )
        
        self.keys[key_id] = key_bytes
        self.metadata[key_id] = meta
        return key_id
    
    def get_key(self, key_id: Optional[str] = None) -> bytes:
        if not self.keys:
            raise Exception("No keys loaded")
        
        if key_id and key_id in self.keys:
            return self.keys[key_id]
        return list(self.keys.values())[0]
