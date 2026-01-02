
import logging
from pathlib import Path
from typing import Optional, Dict, Any
from Crypto.Cipher import AES
from Crypto.Util import Counter
import struct

logger = logging.getLogger("Decryptor")

class WhatsAppDecryptor:
    """رمزگشایی پیشرفته فایل‌های واتساپ"""
    
    def __init__(self, evidence_pack, key_manager):
        self.epack = evidence_pack
        self.key_manager = key_manager
        self.logger = logging.getLogger("WhatsAppDecryptor")

    def decrypt_file(self, crypt_file: Path, key_id: str, output_dir: Path) -> Path:
        """رمزگشایی فایل crypt با متدولوژی پیشرفته"""
        self.logger.info(f"Decrypting {crypt_file} with key {key_id}")
        
        try:
            # دریافت کلید
            key = self.key_manager.get_key(key_id)
            
            # خواندن فایل crypt
            with open(crypt_file, 'rb') as f:
                crypt_data = f.read()
            
            # تشخیص نوع crypt و رمزگشایی
            if len(key) == 32:
                decrypted_data = self._decrypt_crypt14(crypt_data, key)
            elif len(key) == 158:
                decrypted_data = self._decrypt_crypt12(crypt_data, key)
            else:
                raise ValueError(f"Unsupported key length: {len(key)}")
            
            # ذخیره فایل رمزگشایی شده
            output_file = output_dir / f"{crypt_file.stem}_decrypted.db"
            with open(output_file, 'wb') as f:
                f.write(decrypted_data)
            
            self.logger.info(f"Successfully decrypted: {output_file}")
            return output_file
            
        except Exception as e:
            self.logger.error(f"Decryption failed: {e}")
            raise

    def _decrypt_crypt14(self, crypt_data: bytes, key: bytes) -> bytes:
        """رمزگشایی crypt14/crypt15"""
        try:
            # استخراج IV از ابتدای فایل
            iv = crypt_data[:20]
            encrypted_data = crypt_data[20:]
            
            # ایجاد cipher AES در حالت CTR
            ctr = Counter.new(128, initial_value=int.from_bytes(iv[:16], 'big'))
            cipher = AES.new(key, AES.MODE_CTR, counter=ctr)
            
            # رمزگشایی
            decrypted_data = cipher.decrypt(encrypted_data)
            
            # بررسی صحت رمزگشایی
            if decrypted_data[:15] == b'SQLite format 3':
                return decrypted_data
            else:
                raise ValueError("Decryption failed - invalid SQLite header")
                
        except Exception as e:
            raise ValueError(f"crypt14/15 decryption failed: {e}")

    def _decrypt_crypt12(self, crypt_data: bytes, key: bytes) -> bytes:
        """رمزگشایی crypt12"""
        try:
            # در crypt12، 158 بایت کلید داریم
            aes_key = key[:32]  # 32 بایت برای AES-256
            iv = key[32:48]     # 16 بایت برای IV
            
            # ایجاد cipher AES در حالت CBC
            cipher = AES.new(aes_key, AES.MODE_CBC, iv=iv)
            
            # رمزگشایی
            decrypted_data = cipher.decrypt(crypt_data)
            
            # حذف padding
            pad_len = decrypted_data[-1]
            if pad_len < 1 or pad_len > 16:
                raise ValueError("Invalid padding")
            
            decrypted_data = decrypted_data[:-pad_len]
            
            # بررسی هدر SQLite
            if decrypted_data[:15] == b'SQLite format 3':
                return decrypted_data
            else:
                raise ValueError("Decryption failed - invalid SQLite header")
                
        except Exception as e:
            raise ValueError(f"crypt12 decryption failed: {e}")
            
            # ابزارهای خارجی
        self.external_tools = {
            'wa_crypt_tools': self._decrypt_with_wa_crypt_tools,
            'whatsapp_crypt14_15_decrypter': self._decrypt_with_nelis_tool,
            'wadecrypt': self._decrypt_with_wadecrypt
        }

    def decrypt_with_fallback(self, crypt_file: Path, key_id: str, output_dir: Path) -> Path:
        """رمزگشایی با fallback به ابزارهای مختلف"""
        decryption_methods = [
            self._decrypt_internal,  # روش داخلی
            *self.external_tools.values()  # ابزارهای خارجی
        ]
        
        for i, decrypt_method in enumerate(decryption_methods):
            try:
                self.logger.info(f"Trying decryption method {i+1}")
                result_path = decrypt_method(crypt_file, key_id, output_dir)
                
                if result_path and result_path.exists():
                    self.logger.info(f"Decryption successful with method {i+1}")
                    return result_path
                    
            except Exception as e:
                self.logger.warning(f"Decryption method {i+1} failed: {e}")
                continue
        
        raise DecryptionError("All decryption methods failed")

    def _decrypt_with_wa_crypt_tools(self, crypt_file: Path, key_id: str, output_dir: Path) -> Path:
        """Wrapper برای wa-crypt-tools"""
        try:
            key = self.key_manager.get_key(key_id)
            output_file = output_dir / f"{crypt_file.stem}_decrypted.db"
            
            # فراخوانی wa-crypt-tools (شبیه‌سازی)
            cmd = [
                "python", "-m", "wa_crypt_tools",
                "decrypt", str(crypt_file),
                "--key", key.hex(),
                "--output", str(output_file)
            ]
            
            process = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if process.returncode == 0 and output_file.exists():
                return output_file
            else:
                raise Exception(f"wa-crypt-tools failed: {process.stderr}")
                
        except Exception as e:
            self.logger.error(f"wa-crypt-tools wrapper failed: {e}")
            raise

    def _decrypt_with_nelis_tool(self, crypt_file: Path, key_id: str, output_dir: Path) -> Path:
        """Wrapper برای NelisMk7/WhatsApp-Crypt14-Crypt15-Decrypter"""
        try:
            key = self.key_manager.get_key(key_id)
            output_file = output_dir / f"{crypt_file.stem}_decrypted.db"
            
            # فراخوانی ابزار Nelis (شبیه‌سازی)
            cmd = [
                "java", "-jar", "WhatsApp-Crypt14-Crypt15-Decrypter.jar",
                "-i", str(crypt_file),
                "-k", key.hex(),
                "-o", str(output_file)
            ]
            
            process = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            if process.returncode == 0 and output_file.exists():
                return output_file
            else:
                raise Exception(f"Nelis tool failed: {process.stderr}")
                
        except Exception as e:
            self.logger.error(f"Nelis tool wrapper failed: {e}")
            raise

    def load_key_multiple_sources(self, key_input: str) -> str:
        """لود کلید از منابع مختلف: hex, file, etc."""
        try:
            # اگر فایل است
            if Path(key_input).exists():
                return self.key_manager.load_key(key_input)
            
            # اگر hex string است
            elif all(c in '0123456789abcdefABCDEF' for c in key_input.replace(" ", "")):
                clean_hex = key_input.strip().replace(" ", "")
                key_bytes = bytes.fromhex(clean_hex)
                
                # ثبت در key manager
                return self._register_key(key_bytes, "<hex_input>", "manual_hex")
            
            else:
                raise ValueError("Invalid key format - must be file path or hex string")
                
        except Exception as e:
            self.logger.error(f"Key loading failed: {e}")
            raise        