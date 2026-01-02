# whatsapp_forensic_analyzer/core/device_manager.py
import subprocess
import platform
import shutil
from pathlib import Path
from typing import Dict, List, Optional
import logging
from datetime import datetime

class RealDeviceManager:
    """مدیریت واقعی دستگاه‌های اندروید"""
    
    def __init__(self, adb_path: str = None):
        self.adb_path = adb_path or self._find_adb()
        self.logger = self._setup_logger()
    
    def _setup_logger(self):
        """تنظیم سیستم لاگ‌گیری"""
        logger = logging.getLogger('RealDeviceManager')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            log_dir = Path("./logs")
            log_dir.mkdir(exist_ok=True)
            
            file_handler = logging.FileHandler(
                log_dir / f"device_manager_{datetime.now().strftime('%Y%m%d')}.log",
                encoding='utf-8'
            )
            
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        
        return logger
    
    def _find_adb(self) -> str:
        """پیدا کردن مسیر ADB به صورت واقعی"""
        try:
            # اول از همه بررسی کن ADB در PATH هست یا نه
            adb_in_path = shutil.which("adb")
            if adb_in_path:
                self.logger.info(f"Found ADB in PATH: {adb_in_path}")
                return adb_in_path
            
            # جستجو در مسیرهای معمول
            search_paths = []
            if platform.system() == "Windows":
                search_paths = [
                    Path("platform-tools/adb.exe"),
                    Path("C:/platform-tools/adb.exe"),
                    Path("C:/Android/platform-tools/adb.exe"),
                    Path("./adb.exe")
                ]
            else:
                search_paths = [
                    Path("platform-tools/adb"),
                    Path("/usr/bin/adb"),
                    Path("/usr/local/bin/adb"),
                    Path("./adb")
                ]
            
            for path in search_paths:
                if path.exists():
                    abs_path = str(path.absolute())
                    self.logger.info(f"Found ADB at: {abs_path}")
                    return abs_path
            
            self.logger.warning("ADB not found in common paths, using 'adb' from PATH")
            return "adb"
            
        except Exception as e:
            self.logger.error(f"Error finding ADB: {e}")
            return "adb"
    
    def check_adb_availability(self) -> bool:
        """بررسی در دسترس بودن ADB"""
        try:
            result = subprocess.run(
                [self.adb_path, 'version'], 
                capture_output=True, text=True, timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0
            )
            available = result.returncode == 0
            if available:
                self.logger.info("ADB is available")
            else:
                self.logger.warning("ADB is not available")
            return available
        except:
            self.logger.error("ADB check failed")
            return False
    
    def get_connected_devices(self) -> List[Dict]:
        """دریافت لیست واقعی دستگاه‌های متصل"""
        devices = []
        
        try:
            self.logger.info("Scanning for connected devices...")
            
            # اجرای دستور adb devices -l
            result = subprocess.run(
                [self.adb_path, 'devices', '-l'],
                capture_output=True, text=True, timeout=15,
                creationflags=subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0
            )
            
            if result.returncode != 0:
                self.logger.error(f"ADB devices command failed: {result.stderr}")
                return devices
            
            # پردازش خروجی
            lines = result.stdout.strip().split('\n')
            self.logger.info(f"Raw ADB output: {len(lines)} lines")
            
            for line in lines[1:]:  # رد کردن header
                line = line.strip()
                if not line or 'offline' in line:
                    continue
                    
                if 'device' in line:
                    device_info = self._parse_device_line(line)
                    if device_info:
                        devices.append(device_info)
                        self.logger.info(f"Found device: {device_info}")
            
            self.logger.info(f"Total devices found: {len(devices)}")
            
        except subprocess.TimeoutExpired:
            self.logger.error("ADB devices command timeout")
        except Exception as e:
            self.logger.error(f"Error getting devices: {e}")
        
        return devices
    
    def _parse_device_line(self, line: str) -> Optional[Dict]:
        """پردازش خط خروجی ADB برای استخراج اطلاعات دستگاه"""
        try:
            parts = line.split()
            if not parts:
                return None
            
            serial = parts[0]
            device_info = {
                'serial': serial,
                'model': 'Unknown',
                'product': 'Unknown',
                'device': 'Unknown',
                'transport_id': 'Unknown',
                'status': 'device'
            }
            
            # استخراج اطلاعات از خط
            for part in parts[1:]:
                if 'model:' in part:
                    device_info['model'] = part.split('model:')[1]
                elif 'product:' in part:
                    device_info['product'] = part.split('product:')[1]
                elif 'device:' in part:
                    device_info['device'] = part.split('device:')[1]
                elif 'transport_id:' in part:
                    device_info['transport_id'] = part.split('transport_id:')[1]
            
            # دریافت اطلاعات اضافی از دستگاه
            detailed_info = self._get_device_detailed_info(serial)
            device_info.update(detailed_info)
            
            return device_info
            
        except Exception as e:
            self.logger.error(f"Error parsing device line: {e}")
            return None
    
    def _get_device_detailed_info(self, device_serial: str) -> Dict:
        """دریافت اطلاعات جزئی از دستگاه"""
        info = {}
        
        try:
            # دریافت مدل دستگاه
            model_result = subprocess.run(
                [self.adb_path, '-s', device_serial, 'shell', 'getprop', 'ro.product.model'],
                capture_output=True, text=True, timeout=10
            )
            if model_result.returncode == 0:
                info['model'] = model_result.stdout.strip()
            
            # دریافت نسخه اندروید
            android_result = subprocess.run(
                [self.adb_path, '-s', device_serial, 'shell', 'getprop', 'ro.build.version.release'],
                capture_output=True, text=True, timeout=10
            )
            if android_result.returncode == 0:
                info['android_version'] = android_result.stdout.strip()
            
            # دریافت سازنده
            manufacturer_result = subprocess.run(
                [self.adb_path, '-s', device_serial, 'shell', 'getprop', 'ro.product.manufacturer'],
                capture_output=True, text=True, timeout=10
            )
            if manufacturer_result.returncode == 0:
                info['manufacturer'] = manufacturer_result.stdout.strip()
            
            # بررسی وضعیت واتساپ
            whatsapp_result = subprocess.run(
                [self.adb_path, '-s', device_serial, 'shell', 'pm', 'list', 'packages', 'com.whatsapp'],
                capture_output=True, text=True, timeout=10
            )
            info['whatsapp_installed'] = 'com.whatsapp' in whatsapp_result.stdout
            
            # بررسی دسترسی root
            root_result = subprocess.run(
                [self.adb_path, '-s', device_serial, 'shell', 'su', '-c', 'echo root_test'],
                capture_output=True, text=True, timeout=5
            )
            info['root_access'] = root_result.returncode == 0
            
        except Exception as e:
            self.logger.warning(f"Error getting detailed info for {device_serial}: {e}")
        
        return info
    
    def get_device_display_info(self, device_info: Dict) -> str:
        """دریافت اطلاعات نمایشی دستگاه"""
        model = device_info.get('model', 'Unknown Device')
        android = device_info.get('android_version', 'Unknown')
        manufacturer = device_info.get('manufacturer', 'Unknown')
        serial = device_info.get('serial', 'Unknown')
        
        display_text = f"📱 {model}"
        if manufacturer != 'Unknown':
            display_text += f" ({manufacturer})"
        
        display_text += f"\n   🤖 Android {android}"
        display_text += f"\n   📟 {serial}"
        
        # وضعیت واتساپ
        if device_info.get('whatsapp_installed'):
            display_text += "\n   ✅ واتساپ نصب شده"
        else:
            display_text += "\n   ❌ واتساپ نصب نیست"
        
        # وضعیت root
        if device_info.get('root_access'):
            display_text += " | 🔓 Root"
        else:
            display_text += " | 🔒 No Root"
        
        return display_text

# تست کلاس
if __name__ == "__main__":
    print("🧪 Testing Real Device Manager...")
    
    manager = RealDeviceManager()
    
    if manager.check_adb_availability():
        print("✅ ADB is available")
        
        devices = manager.get_connected_devices()
        print(f"📱 Found {len(devices)} real devices:")
        
        for i, device in enumerate(devices, 1):
            display_info = manager.get_device_display_info(device)
            print(f"{i}. {display_info}")
    else:
        print("❌ ADB is not available")