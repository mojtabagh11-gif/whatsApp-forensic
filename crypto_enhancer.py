# src/whatsapp_forensic_analyzer/core/crypto_enhancer.py
from Crypto.Cipher import AES
from Crypto.Util import Counter
import struct

class CryptoEnhancer:
    @staticmethod
    def detect_crypt_version(file_path: Path) -> str:
        """تشخیص نسخه crypt فایل"""
        try:
            with open(file_path, 'rb') as f:
                header = f.read(100)
                
            if b'SQLite' in header:
                return "decrypted_db"
            elif len(header) >= 20:
                # تشخیص crypt12/14/15 بر اساس ساختار
                return "crypt14"  # فرض نسخه پیشرفته
            else:
                return "unknown"
        except:
            return "unknown"
    
    @staticmethod
    def validate_key(key: bytes, crypt_type: str) -> bool:
        """اعتبارسنجی کلید برای نوع crypt"""
        if crypt_type == "crypt14" and len(key) == 32:
            return True
        elif crypt_type == "crypt12" and len(key) == 158:
            return True
        return False