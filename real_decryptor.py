# real_decryptor.py
import logging
import subprocess
import tempfile
import json
from pathlib import Path
from typing import Optional, Dict, Any
import sqlite3

logger = logging.getLogger("RealDecryptor")

class RealWhatsAppDecryptor:
    """رمزگشایی واقعی واتساپ با استفاده از Frida و تکنیک‌های پیشرفته"""
    
    def __init__(self, frida_manager):
        self.frida_manager = frida_manager
        self.logger = logging.getLogger("RealWhatsAppDecryptor")
        
    def decrypt_with_frida(self, device_id: str, package_name: str = "com.whatsapp") -> Dict[str, Any]:
        """رمزگشایی زنده با Frida"""
        try:
            self.logger.info(f"شروع رمزگشایی زنده برای {package_name} روی دستگاه {device_id}")
            
            # اسکریپت Frida برای استخراج کلیدها
            frida_script = """
            Java.perform(function() {
                try {
                    // هوک کلاس‌های رمزنگاری واتساپ
                    var KeyStore = Java.use("android.security.keystore.KeyStore");
                    var Cipher = Java.use("javax.crypto.Cipher");
                    
                    // استخراج کلیدهای پایگاه داده
                    var databaseKeys = {};
                    
                    // هوک متدهای رمزگشایی
                    Cipher.getInstance.overload('java.lang.String').implementation = function(transformation) {
                        console.log("[+] Cipher.getInstance: " + transformation);
                        return this.getInstance(transformation);
                    };
                    
                    Cipher.doFinal.overload('[B').implementation = function(data) {
                        console.log("[+] Cipher.doFinal called, data length: " + data.length);
                        var result = this.doFinal(data);
                        
                        // ذخیره کلیدهای استخراج شده
                        if (data.length == 32) { // احتمالاً کلید پایگاه داده
                            databaseKeys['potential_db_key'] = data;
                        }
                        
                        return result;
                    };
                    
                    // استخراج از SharedPreferences
                    var Context = Java.use("android.content.Context");
                    var preferences = Context.getSharedPreferences("com.whatsapp", Context.MODE_PRIVATE);
                    var allPrefs = preferences.getAll();
                    
                    for (var key in allPrefs) {
                        if (key.includes("key") || key.includes("crypt") || key.includes("auth")) {
                            console.log("[+] Preference Key: " + key + " = " + allPrefs[key]);
                        }
                    }
                    
                    send(JSON.stringify({
                        status: "success",
                        message: "Frida hook successful",
                        keys_found: Object.keys(databaseKeys).length
                    }));
                    
                } catch (e) {
                    send(JSON.stringify({
                        status: "error", 
                        message: e.toString()
                    }));
                }
            });
            """
            
            result = self.frida_manager.execute_script(device_id, package_name, frida_script)
            return result
            
        except Exception as e:
            self.logger.error(f"رمزگشایی با Frida ناموفق: {e}")
            return {"status": "error", "message": str(e)}
    
    def extract_keys_from_device(self, device_serial: str) -> Dict[str, str]:
        """استخراج کلیدها از دستگاه اندروید"""
        keys = {}
        
        try:
            # مسیرهای احتمالی کلیدهای واتساپ
            key_paths = [
                "/data/data/com.whatsapp/files/key",
                "/data/data/com.whatsapp/shared_prefs/com.whatsapp.xml",
                "/data/data/com.whatsapp/databases/msgstore.db",
                "/data/data/com.whatsapp/databases/wa.db"
            ]
            
            for key_path in key_paths:
                try:
                    # تلاش برای خواندن فایل با دسترسی root
                    result = subprocess.run(
                        ["adb", "-s", device_serial, "shell", "su", "-c", f"cat {key_path}"],
                        capture_output=True, text=True, timeout=30
                    )
                    
                    if result.returncode == 0 and result.stdout.strip():
                        keys[key_path] = result.stdout.strip()[:100] + "..."  # فقط بخشی از محتوا
                        
                except Exception as e:
                    self.logger.debug(f"خطا در خواندن {key_path}: {e}")
                    continue
            
            return keys
            
        except Exception as e:
            self.logger.error(f"استخراج کلید از دستگاه ناموفق: {e}")
            return {}
    
    def decrypt_crypt_file(self, crypt_file: Path, key: bytes, output_path: Path) -> bool:
        """رمزگشایی فایل crypt با کلید واقعی"""
        try:
            self.logger.info(f"رمزگشایی فایل {crypt_file}")
            
            # تشخیص نسخه crypt بر اساس پسوند فایل
            file_extension = crypt_file.suffix.lower()
            
            if file_extension == '.crypt12':
                return self._decrypt_crypt12(crypt_file, key, output_path)
            elif file_extension in ['.crypt14', '.crypt15']:
                return self._decrypt_crypt14_15(crypt_file, key, output_path)
            else:
                self.logger.error(f"فرمت فایل پشتیبانی نمی‌شود: {file_extension}")
                return False
                
        except Exception as e:
            self.logger.error(f"رمزگشایی فایل ناموفق: {e}")
            return False
    
    def _decrypt_crypt12(self, crypt_file: Path, key: bytes, output_path: Path) -> bool:
        """رمزگشایی crypt12"""
        try:
            # الگوریتم واقعی برای crypt12
            with open(crypt_file, 'rb') as f:
                encrypted_data = f.read()
            
            # استخراج IV از فایل (20 بایت اول)
            iv = encrypted_data[:20]
            actual_encrypted_data = encrypted_data[20:]
            
            # استفاده از ابزارهای واقعی رمزگشایی
            from Crypto.Cipher import AES
            from Crypto.Util import Counter
            
            # ایجاد cipher AES-CTR
            ctr = Counter.new(128, initial_value=int.from_bytes(iv[:16], 'big'))
            cipher = AES.new(key, AES.MODE_CTR, counter=ctr)
            
            decrypted_data = cipher.decrypt(actual_encrypted_data)
            
            # بررسی صحت فایل SQLite
            if decrypted_data[:6] == b'SQLite':
                with open(output_path, 'wb') as f:
                    f.write(decrypted_data)
                self.logger.info(f"فایل با موفقیت رمزگشایی شد: {output_path}")
                return True
            else:
                self.logger.error("داده‌های رمزگشایی شده معتبر نیستند")
                return False
                
        except Exception as e:
            self.logger.error(f"خطا در رمزگشایی crypt12: {e}")
            return False
    
    def _decrypt_crypt14_15(self, crypt_file: Path, key: bytes, output_path: Path) -> bool:
        """رمزگشایی crypt14/15"""
        try:
            # پیاده‌سازی الگوریتم واقعی crypt14/15
            with open(crypt_file, 'rb') as f:
                header = f.read(32)  # خواندن هدر فایل
            
            # آنالیز هدر برای تشخیص ساختار
            if len(header) < 32:
                self.logger.error("فایل crypt بسیار کوچک است")
                return False
            
            # استفاده از wa-crypt-tools یا ابزارهای مشابه
            return self._use_external_decrypt_tool(crypt_file, key, output_path)
            
        except Exception as e:
            self.logger.error(f"خطا در رمزگشایی crypt14/15: {e}")
            return False
    
    def _use_external_decrypt_tool(self, crypt_file: Path, key: bytes, output_path: Path) -> bool:
        """استفاده از ابزارهای خارجی برای رمزگشایی"""
        try:
            # استفاده از whatsapp-decrypt یا ابزارهای مشابه
            import tempfile
            
            # ذخیره کلید در فایل موقت
            with tempfile.NamedTemporaryFile(mode='wb', delete=False) as key_file:
                key_file.write(key)
                key_file_path = key_file.name
            
            try:
                # فراخوانی ابزار خارجی
                result = subprocess.run([
                    'python', '-m', 'wa_crypt_tools', 'decrypt',
                    '--input', str(crypt_file),
                    '--key', key_file_path,
                    '--output', str(output_path)
                ], capture_output=True, text=True, timeout=60)
                
                if result.returncode == 0 and output_path.exists():
                    self.logger.info(f"رمزگشایی با ابزار خارجی موفق: {output_path}")
                    return True
                else:
                    self.logger.error(f"ابزار خارجی خطا داد: {result.stderr}")
                    return False
                    
            finally:
                # حذف فایل موقت کلید
                Path(key_file_path).unlink(missing_ok=True)
                
        except Exception as e:
            self.logger.error(f"خطا در استفاده از ابزار خارجی: {e}")
            return False
    
    def brute_force_key_discovery(self, crypt_file: Path, wordlist_path: Optional[Path] = None) -> Optional[bytes]:
        """کشف کلید با brute force"""
        try:
            self.logger.info("شروع brute force برای کشف کلید...")
            
            # لیست کلیدهای رایج
            common_keys = [
                "0" * 64,  # کلید خالی
                "1" * 64,  # کلید یکنواخت
                "0123456789abcdef" * 4,  # الگوی ساده
            ]
            
            if wordlist_path and wordlist_path.exists():
                with open(wordlist_path, 'r', encoding='utf-8') as f:
                    for line in f:
                        line = line.strip()
                        if len(line) == 64:  # کلید HEX 32 بایتی
                            common_keys.append(line)
            
            for key_hex in common_keys:
                try:
                    key = bytes.fromhex(key_hex)
                    temp_output = Path("temp_decrypt_test.db")
                    
                    if self.decrypt_crypt_file(crypt_file, key, temp_output):
                        # بررسی صحت فایل رمزگشایی شده
                        if self._verify_decrypted_file(temp_output):
                            self.logger.info(f"✅ کلید پیدا شد: {key_hex}")
                            temp_output.unlink()  # حذف فایل موقت
                            return key
                    
                    temp_output.unlink(missing_ok=True)
                    
                except Exception as e:
                    continue
            
            self.logger.warning("هیچ کلیدی پیدا نشد")
            return None
            
        except Exception as e:
            self.logger.error(f"Brute force ناموفق: {e}")
            return None
    
    def _verify_decrypted_file(self, file_path: Path) -> bool:
        """بررسی صحت فایل رمزگشایی شده"""
        try:
            if not file_path.exists():
                return False
            
            # بررسی هدر SQLite
            with open(file_path, 'rb') as f:
                header = f.read(100)
                
            # هدر استاندارد SQLite
            if header.startswith(b'SQLite format 3'):
                # تلاش برای اتصال به دیتابیس
                conn = sqlite3.connect(file_path)
                conn.close()
                return True
            
            return False
            
        except:
            return False