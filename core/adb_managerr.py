# src/whatsapp_forensic_analyzer/core/adb_manager.py
"""مدیریت ADB و تشخیص دستگاه"""

import subprocess
import platform
from pathlib import Path
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)

class ADBManager:
    """مدیریت کامل ADB و دستگاه‌های اندروید"""
    
    def __init__(self):
        self.adb_path = self._find_adb()
        self.current_platform = platform.system().lower()
    
    def _find_adb(self) -> str:
        """پیدا کردن مسیر ADB به صورت خودکار"""
        # مسیرهای احتمالی ADB
        search_paths = []
        
        if self.current_platform == "windows":
            search_paths = [
                # مسیر platform-tools در پروژه
                Path(__file__).parent.parent.parent / "platform-tools" / "adb.exe",
                Path(__file__).parent.parent.parent / "platform-tools" / "platform-tools" / "adb.exe",
                # مسیرهای سیستمی
                Path("C:/platform-tools/adb.exe"),
                Path("C:/Android/platform-tools/adb.exe"),
            ]
        else:  # Linux/Mac
            search_paths = [
                Path(__file__).parent.parent.parent / "platform-tools" / "adb",
                Path(__file__).parent.parent.parent / "platform-tools" / "platform-tools" / "adb",
                Path("/usr/bin/adb"),
                Path("/usr/local/bin/adb"),
            ]
        
        for path in search_paths:
            if path.exists():
                logger.info(f"✅ ADB پیدا شد: {path}")
                return str(path)
        
        # اگر در مسیرهای مشخص پیدا نشد، از PATH سیستم استفاده کن
        adb_in_path = self._which('adb')
        if adb_in_path:
            logger.info(f"✅ ADB در PATH پیدا شد: {adb_in_path}")
            return adb_in_path
        
        logger.error("❌ ADB در هیچ یک از مسیرها پیدا نشد")
        return None
    
    def _which(self, program: str) -> str:
        """شبیه ساز دستور which در پایتون"""
        import shutil
        return shutil.which(program)
    
    def check_adb_availability(self) -> bool:
        """بررسی در دسترس بودن ADB"""
        if not self.adb_path:
            return False
        
        try:
            result = subprocess.run([self.adb_path, 'version'], 
                                  capture_output=True, text=True, timeout=10)
            return result.returncode == 0
        except:
            return False
    
    def get_connected_devices(self) -> List[Dict[str, str]]:
        """دریافت لیست دستگاه‌های متصل"""
        if not self.adb_path:
            return []
        
        try:
            result = subprocess.run([self.adb_path, 'devices', '-l'], 
                                  capture_output=True, text=True, timeout=15)
            
            if result.returncode != 0:
                return []
            
            devices = []
            lines = result.stdout.strip().split('\n')
            
            for line in lines[1:]:  # خط اول را نادیده بگیر
                if line.strip() and 'device' in line and 'offline' not in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        device_info = {
                            'serial': parts[0],
                            'status': parts[1],
                            'model': 'Unknown',
                            'product': 'Unknown'
                        }
                        
                        # استخراج اطلاعات اضافی
                        for part in parts[2:]:
                            if 'model:' in part:
                                device_info['model'] = part.replace('model:', '')
                            elif 'product:' in part:
                                device_info['product'] = part.replace('product:', '')
                        
                        devices.append(device_info)
            
            return devices
            
        except Exception as e:
            logger.error(f"خطا در دریافت لیست دستگاه‌ها: {e}")
            return []
    
    def get_device_info(self, device_serial: str) -> Dict[str, Any]:
        """دریافت اطلاعات کامل یک دستگاه"""
        if not self.adb_path:
            return {"error": "ADB در دسترس نیست"}
        
        try:
            info = {
                'serial': device_serial,
                'model': self._get_device_property(device_serial, 'ro.product.model'),
                'manufacturer': self._get_device_property(device_serial, 'ro.product.manufacturer'),
                'android_version': self._get_device_property(device_serial, 'ro.build.version.release'),
                'sdk_version': self._get_device_property(device_serial, 'ro.build.version.sdk'),
                'product': self._get_device_property(device_serial, 'ro.product.name'),
            }
            
            # بررسی وضعیت واتساپ
            info['whatsapp_installed'] = self._check_whatsapp_installation(device_serial)
            info['root_access'] = self._check_root_access(device_serial)
            
            return info
            
        except Exception as e:
            return {"error": f"خطا در دریافت اطلاعات دستگاه: {e}"}
    
    def _get_device_property(self, device_serial: str, prop: str) -> str:
        """دریافت property از دستگاه"""
        try:
            result = subprocess.run([self.adb_path, '-s', device_serial, 'shell', 'getprop', prop],
                                  capture_output=True, text=True, timeout=10)
            return result.stdout.strip() if result.returncode == 0 else "Unknown"
        except:
            return "Unknown"
    
    def _check_whatsapp_installation(self, device_serial: str) -> bool:
        """بررسی نصب بودن واتساپ"""
        try:
            result = subprocess.run([self.adb_path, '-s', device_serial, 'shell', 'pm', 'list', 'packages', 'com.whatsapp'],
                                  capture_output=True, text=True, timeout=10)
            return 'com.whatsapp' in result.stdout
        except:
            return False
    
    def _check_root_access(self, device_serial: str) -> bool:
        """بررسی دسترسی root"""
        try:
            result = subprocess.run([self.adb_path, '-s', device_serial, 'shell', 'su', '-c', 'echo root_test'],
                                  capture_output=True, text=True, timeout=10)
            return result.returncode == 0
        except:
            return False
    
    def setup_adb_connection(self) -> Dict[str, Any]:
        """تنظیم اتصال ADB"""
        result = {
            'adb_available': False,
            'devices_connected': 0,
            'details': []
        }
        
        if not self.adb_path:
            result['details'].append("❌ ADB پیدا نشد")
            return result
        
        # راه‌اندازی سرور ADB
        try:
            subprocess.run([self.adb_path, 'start-server'], 
                          capture_output=True, timeout=10)
            result['details'].append("✅ سرور ADB راه‌اندازی شد")
        except:
            result['details'].append("⚠️ خطا در راه‌اندازی سرور ADB")
        
        # بررسی دستگاه‌های متصل
        devices = self.get_connected_devices()
        result['devices_connected'] = len(devices)
        result['adb_available'] = True
        
        if devices:
            result['details'].append(f"✅ {len(devices)} دستگاه متصل شناسایی شد")
            for device in devices:
                result['details'].append(f"   📱 {device['model']} - {device['serial']}")
        else:
            result['details'].append("⚠️ هیچ دستگاه متصلی شناسایی نشد")
        
        return result