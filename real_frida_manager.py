# real_frida_manager.py
import subprocess
import json
import tempfile
import logging
from pathlib import Path
from typing import Dict, Any, Optional

class RealFridaManager:
    """مدیریت واقعی Frida برای آنالیز زنده"""
    
    def __init__(self):
        self.logger = logging.getLogger("RealFridaManager")
        self._check_frida_installation()
    
    def _check_frida_installation(self):
        """بررسی نصب بودن Frida"""
        try:
            result = subprocess.run(['frida', '--version'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode == 0:
                self.logger.info(f"✅ Frida فعال - نسخه: {result.stdout.strip()}")
                return True
            else:
                self.logger.error("❌ Frida نصب نیست")
                return False
        except Exception as e:
            self.logger.error(f"❌ خطا در بررسی Frida: {e}")
            return False
    
    def execute_script(self, device_id: str, package_name: str, script_code: str) -> Dict[str, Any]:
        """اجرای اسکریپت Frida روی دستگاه"""
        try:
            # ذخیره اسکریپت در فایل موقت
            with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as script_file:
                script_file.write(script_code)
                script_path = script_file.name
            
            try:
                # اجرای Frida
                cmd = [
                    'frida', '-U', '-f', package_name, 
                    '-l', script_path, '--no-pause'
                ]
                
                if device_id:
                    cmd.extend(['-D', device_id])
                
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                
                if result.returncode == 0:
                    # پردازش خروجی Frida
                    output_lines = result.stdout.split('\n')
                    for line in output_lines:
                        if line.strip().startswith('{"status":'):
                            return json.loads(line.strip())
                    
                    return {"status": "success", "output": result.stdout}
                else:
                    return {"status": "error", "message": result.stderr}
                    
            finally:
                # حذف فایل موقت
                Path(script_path).unlink(missing_ok=True)
                
        except subprocess.TimeoutExpired:
            return {"status": "error", "message": "Timeout - Frida execution took too long"}
        except Exception as e:
            return {"status": "error", "message": str(e)}
    
    def get_connected_devices(self) -> list:
        """دریافت لیست دستگاه‌های متصل"""
        try:
            result = subprocess.run(['frida-ls-devices'], 
                                  capture_output=True, text=True, timeout=10)
            
            devices = []
            for line in result.stdout.split('\n'):
                if 'device' in line.lower() or 'usb' in line.lower():
                    devices.append(line.strip())
            
            return devices
            
        except Exception as e:
            self.logger.error(f"خطا در دریافت دستگاه‌های Frida: {e}")
            return []
    
    def bypass_ssl_pinning(self, device_id: str, package_name: str) -> Dict[str, Any]:
        """دور زدن SSL Pinning"""
        ssl_bypass_script = """
        Java.perform(function() {
            try {
                // دور زدن Certificate Pinning
                var X509TrustManager = Java.use('javax.net.ssl.X509TrustManager');
                var SSLContext = Java.use('javax.net.ssl.SSLContext');
                
                var TrustManager = Java.registerClass({
                    name: 'com.bypass.TrustManager',
                    implements: [X509TrustManager],
                    methods: {
                        checkClientTrusted: function(chain, authType) {
                            console.log("[+] Bypassing client trust check");
                        },
                        checkServerTrusted: function(chain, authType) {
                            console.log("[+] Bypassing server trust check");
                        },
                        getAcceptedIssuers: function() {
                            return [];
                        }
                    }
                });
                
                // جایگزینی TrustManager
                SSLContext.init.overload('[Ljavax.net.ssl.KeyManager;', '[Ljavax.net.ssl.TrustManager;', 'java.security.SecureRandom').implementation = function(k, t, s) {
                    console.log("[+] SSLContext.init hooked");
                    var trustManagers = [TrustManager.$new()];
                    this.init(k, trustManagers, s);
                };
                
                send(JSON.stringify({status: "success", message: "SSL pinning bypassed"}));
                
            } catch(e) {
                send(JSON.stringify({status: "error", message: e.toString()}));
            }
        });
        """
        
        return self.execute_script(device_id, package_name, ssl_bypass_script)