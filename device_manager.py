# whatsapp_forensic_analyzer/core/device_manager.py
import subprocess
import platform
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import logging
from datetime import datetime
import re
import time
import os
from dataclasses import dataclass
from enum import Enum

class DeviceStatus(Enum):
    """وضعیت‌های مختلف دستگاه"""
    CONNECTED = "connected"
    OFFLINE = "offline"
    UNAUTHORIZED = "unauthorized"
    UNKNOWN = "unknown"

@dataclass
class DeviceInfo:
    """کلاس اطلاعات دستگاه - دقیقاً همان چیزی که برنامه نیاز دارد"""
    serial: str
    model: str
    manufacturer: str
    android_version: str
    status: DeviceStatus
    is_online: bool
    has_whatsapp: bool
    has_root: bool
    backup_available: bool
    storage_info: Dict[str, str]
    
    def __init__(self, serial: str, model: str = "Unknown", manufacturer: str = "Unknown", 
                 android_version: str = "Unknown", status: DeviceStatus = DeviceStatus.UNKNOWN,
                 has_whatsapp: bool = False, has_root: bool = False, backup_available: bool = False):
        self.serial = serial
        self.model = model
        self.manufacturer = manufacturer
        self.android_version = android_version
        self.status = status
        self.is_online = status == DeviceStatus.CONNECTED
        self.has_whatsapp = has_whatsapp
        self.has_root = has_root
        self.backup_available = backup_available
        self.storage_info = {}
    
    def to_dict(self) -> Dict:
        """تبدیل به دیکشنری"""
        return {
            'serial': self.serial,
            'model': self.model,
            'manufacturer': self.manufacturer,
            'android_version': self.android_version,
            'status': self.status.value,
            'is_online': self.is_online,
            'has_whatsapp': self.has_whatsapp,
            'has_root': self.has_root,
            'backup_available': self.backup_available,
            'storage_info': self.storage_info
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'DeviceInfo':
        """ایجاد از دیکشنری"""
        device = cls(
            serial=data.get('serial', 'Unknown'),
            model=data.get('model', 'Unknown'),
            manufacturer=data.get('manufacturer', 'Unknown'),
            android_version=data.get('android_version', 'Unknown'),
            status=DeviceStatus(data.get('status', 'unknown')),
            has_whatsapp=data.get('has_whatsapp', False),
            has_root=data.get('has_root', False),
            backup_available=data.get('backup_available', False)
        )
        device.storage_info = data.get('storage_info', {})
        return device

class AndroidDeviceManager:
    """مدیریت کامل دستگاه‌های اندرویدی برای تحلیل واتساپ"""
    
    def __init__(self, adb_path: str = None):
        self.adb_path = adb_path or self._find_adb()
        self.logger = self._setup_logger()
        self.connected_devices: List[DeviceInfo] = []
    
    def _setup_logger(self) -> logging.Logger:
        """تنظیم سیستم لاگ‌گیری پیشرفته"""
        logger = logging.getLogger('AndroidDeviceManager')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            # Handler برای فایل
            log_dir = Path("./logs")
            log_dir.mkdir(exist_ok=True)
            
            file_handler = logging.FileHandler(
                log_dir / f"device_manager_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log",
                encoding='utf-8'
            )
            file_handler.setLevel(logging.DEBUG)
            
            # Handler برای کنسول
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.INFO)
            
            # فرمت‌تر
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)
            
            logger.addHandler(file_handler)
            logger.addHandler(console_handler)
        
        return logger
    
    def _find_adb(self) -> str:
        """پیدا کردن هوشمند مسیر ADB"""
        try:
            self.logger.info("جستجوی ADB در سیستم...")
            
            # 1. بررسی PATH سیستم
            adb_in_path = shutil.which("adb")
            if adb_in_path:
                self.logger.info(f"✅ ADB در PATH یافت شد: {adb_in_path}")
                return adb_in_path
            
            # 2. جستجو در مسیرهای معمول بر اساس سیستم عامل
            search_paths = []
            system = platform.system()
            
            if system == "Windows":
                search_paths = [
                    Path("platform-tools/adb.exe"),
                    Path("./adb.exe"),
                    Path("C:/platform-tools/adb.exe"),
                    Path("C:/Android/platform-tools/adb.exe"),
                    Path(os.environ.get('LOCALAPPDATA', '')) / "Android/platform-tools/adb.exe",
                    Path(os.environ.get('PROGRAMFILES', '')) / "Android/platform-tools/adb.exe",
                ]
            elif system == "Darwin":  # macOS
                search_paths = [
                    Path("platform-tools/adb"),
                    Path("./adb"),
                    Path("/usr/local/bin/adb"),
                    Path("/usr/bin/adb"),
                    Path.home() / "Library/Android/sdk/platform-tools/adb",
                ]
            else:  # Linux
                search_paths = [
                    Path("platform-tools/adb"),
                    Path("./adb"),
                    Path("/usr/bin/adb"),
                    Path("/usr/local/bin/adb"),
                    Path.home() / "Android/Sdk/platform-tools/adb",
                ]
            
            # حذف مسیرهای ناموجود
            valid_paths = [p for p in search_paths if p.exists()]
            
            if valid_paths:
                selected_path = str(valid_paths[0].absolute())
                self.logger.info(f"✅ ADB در مسیر محلی یافت شد: {selected_path}")
                return selected_path
            
            self.logger.warning("❌ ADB در مسیرهای معمول یافت نشد")
            return "adb"
            
        except Exception as e:
            self.logger.error(f"خطا در یافتن ADB: {e}")
            return "adb"
    
    def _run_adb_command(self, command: List[str], timeout: int = 30) -> Tuple[bool, str, str]:
        """اجرای ایمن دستورات ADB"""
        try:
            self.logger.debug(f"اجرای دستور: {' '.join(command)}")
            
            # تنظیم flags بر اساس سیستم عامل
            kwargs = {
                'capture_output': True,
                'text': True,
                'timeout': timeout,
                'encoding': 'utf-8',
                'errors': 'ignore'
            }
            
            if platform.system() == "Windows":
                kwargs['creationflags'] = subprocess.CREATE_NO_WINDOW
            
            result = subprocess.run(command, **kwargs)
            
            success = result.returncode == 0
            stdout = result.stdout.strip() if result.stdout else ""
            stderr = result.stderr.strip() if result.stderr else ""
            
            if not success:
                self.logger.warning(f"دستور ناموفق: {stderr}")
            
            return success, stdout, stderr
            
        except subprocess.TimeoutExpired:
            self.logger.error(f"⏰ timeout دستور ADB: {' '.join(command)}")
            return False, "", "Timeout"
        except Exception as e:
            self.logger.error(f"خطا در اجرای دستور ADB: {e}")
            return False, "", str(e)
    
    def check_adb_availability(self) -> bool:
        """بررسی کامل در دسترس بودن ADB"""
        try:
            self.logger.info("بررسی وضعیت ADB...")
            
            success, stdout, stderr = self._run_adb_command([self.adb_path, 'version'])
            
            if success and 'Android Debug Bridge' in stdout:
                self.logger.info("✅ ADB در دسترس و فعال")
                return True
            else:
                self.logger.error(f"❌ ADB در دسترس نیست: {stderr}")
                return False
                
        except Exception as e:
            self.logger.error(f"خطا در بررسی ADB: {e}")
            return False
    
    def detect_devices(self) -> List[DeviceInfo]:
        """تشخیص و بازیابی دستگاه‌های متصل"""
        self.logger.info("🔍 اسکن دستگاه‌های متصل...")
        self.connected_devices = []
        
        try:
            # بررسی اولیه ADB
            if not self.check_adb_availability():
                self.logger.error("ADB در دسترس نیست")
                return []
            
            # دریافت لیست دستگاه‌ها
            success, stdout, stderr = self._run_adb_command([self.adb_path, 'devices', '-l'])
            
            if not success:
                self.logger.error(f"خطا در دریافت لیست دستگاه‌ها: {stderr}")
                return []
            
            # پردازش خروجی و ایجاد DeviceInfo objects
            devices = self._parse_devices_output(stdout)
            self.connected_devices = devices
            
            self.logger.info(f"✅ {len(devices)} دستگاه یافت شد")
            return devices
            
        except Exception as e:
            self.logger.error(f"خطا در تشخیص دستگاه‌ها: {e}")
            return []
    
    def _parse_devices_output(self, output: str) -> List[DeviceInfo]:
        """پردازش پیشرفته خروجی دستور adb devices و ایجاد DeviceInfo"""
        devices = []
        
        try:
            lines = output.strip().split('\n')
            self.logger.debug(f"تعداد خطوط خروجی: {len(lines)}")
            
            for line in lines[1:]:  # رد کردن خط header
                line = line.strip()
                if not line:
                    continue
                
                # تشخیص وضعیت دستگاه
                status = DeviceStatus.UNKNOWN
                if 'offline' in line.lower():
                    status = DeviceStatus.OFFLINE
                elif 'unauthorized' in line.lower():
                    status = DeviceStatus.UNAUTHORIZED
                elif 'device' in line and 'devices' not in line:
                    status = DeviceStatus.CONNECTED
                
                if status != DeviceStatus.UNKNOWN:
                    device_info = self._parse_single_device(line, status)
                    if device_info:
                        # دریافت اطلاعات تکمیلی برای دستگاه‌های متصل
                        if status == DeviceStatus.CONNECTED:
                            detailed_info = self._get_detailed_device_info(device_info.serial)
                            device_info.has_whatsapp = detailed_info.get('whatsapp_installed', False)
                            device_info.has_root = detailed_info.get('root_access', False)
                            device_info.backup_available = detailed_info.get('backup_available', False)
                            device_info.storage_info = detailed_info.get('storage_info', {})
                        
                        devices.append(device_info)
            
            return devices
            
        except Exception as e:
            self.logger.error(f"خطا در پردازش خروجی دستگاه‌ها: {e}")
            return []
    
    def _parse_single_device(self, line: str, status: DeviceStatus) -> Optional[DeviceInfo]:
        """پردازش اطلاعات یک دستگاه و ایجاد DeviceInfo"""
        try:
            # استخراج serial number
            parts = line.split()
            if not parts:
                return None
            
            serial = parts[0]
            
            # اطلاعات اولیه
            model = "Unknown"
            manufacturer = "Unknown"
            
            # استخراج اطلاعات اضافی از خط
            for part in parts[1:]:
                if 'model:' in part:
                    model = part.split('model:')[1]
                elif 'product:' in part:
                    manufacturer = part.split('product:')[1]
            
            # ایجاد شیء DeviceInfo
            device_info = DeviceInfo(
                serial=serial,
                model=model,
                manufacturer=manufacturer,
                android_version="Unknown",  # بعداً پر می‌شود
                status=status,
                has_whatsapp=False,
                has_root=False,
                backup_available=False
            )
            
            return device_info
            
        except Exception as e:
            self.logger.error(f"خطا در پردازش خط دستگاه: {e}")
            return None
    
    def _get_detailed_device_info(self, device_serial: str) -> Dict:
        """دریافت اطلاعات جزئی و پیشرفته از دستگاه"""
        detailed_info = {
            'android_version': 'Unknown',
            'manufacturer': 'Unknown',
            'brand': 'Unknown',
            'whatsapp_installed': False,
            'whatsapp_business_installed': False,
            'root_access': False,
            'backup_available': False,
            'storage_info': {}
        }
        
        try:
            self.logger.debug(f"دریافت اطلاعات جزئی برای دستگاه: {device_serial}")
            
            # اطلاعات پایه دستگاه
            props = {
                'ro.build.version.release': 'android_version',
                'ro.product.manufacturer': 'manufacturer',
                'ro.product.brand': 'brand',
            }
            
            for prop, key in props.items():
                success, stdout, _ = self._run_adb_command(
                    [self.adb_path, '-s', device_serial, 'shell', 'getprop', prop]
                )
                if success and stdout:
                    detailed_info[key] = stdout.strip()
            
            # بررسی نصب بودن واتساپ
            whatsapp_packages = ['com.whatsapp', 'com.whatsapp.w4b']
            for package in whatsapp_packages:
                success, stdout, _ = self._run_adb_command(
                    [self.adb_path, '-s', device_serial, 'shell', 'pm', 'list', 'packages', package]
                )
                if success and package in stdout:
                    if package == 'com.whatsapp':
                        detailed_info['whatsapp_installed'] = True
                    else:
                        detailed_info['whatsapp_business_installed'] = True
            
            # بررسی دسترسی root
            success, stdout, _ = self._run_adb_command(
                [self.adb_path, '-s', device_serial, 'shell', 'su', '-c', 'echo root_check']
            )
            detailed_info['root_access'] = success and 'root_check' in stdout
            
            # بررسی امکان backup
            success, stdout, _ = self._run_adb_command(
                [self.adb_path, '-s', device_serial, 'shell', 'bmgr', 'enabled']
            )
            detailed_info['backup_available'] = success and 'true' in stdout.lower()
            
            self.logger.debug(f"اطلاعات جزئی برای {device_serial} دریافت شد")
            
        except Exception as e:
            self.logger.warning(f"خطا در دریافت اطلاعات جزئی برای {device_serial}: {e}")
        
        return detailed_info
    
    def get_device_display_info(self, device_info: DeviceInfo) -> str:
        """فرمت‌بندی اطلاعات دستگاه برای نمایش"""
        try:
            display_parts = [f"📱 {device_info.model}"]
            
            if device_info.manufacturer != 'Unknown':
                display_parts.append(f"({device_info.manufacturer})")
            
            display_parts.extend([
                f"\n   🤖 Android {device_info.android_version}",
                f"\n   📟 {device_info.serial}",
                f"\n   🟢 {device_info.status.value}"
            ])
            
            # وضعیت واتساپ
            if device_info.has_whatsapp:
                display_parts.append("\n   ✅ واتساپ نصب شده")
            else:
                display_parts.append("\n   ❌ واتساپ نصب نیست")
            
            # وضعیت دسترسی
            if device_info.has_root:
                display_parts.append(" | 🔓 Root")
            else:
                display_parts.append(" | 🔒 No Root")
            
            if device_info.backup_available:
                display_parts.append(" | 💾 Backup")
            
            return ''.join(display_parts)
            
        except Exception as e:
            self.logger.error(f"خطا در فرمت‌بندی اطلاعات نمایش: {e}")
            return f"📱 دستگاه: {device_info.serial}"
    
    def get_device_summary(self) -> Dict:
        """خلاصه وضعیت کلی دستگاه‌ها"""
        summary = {
            'total_devices': len(self.connected_devices),
            'devices_with_whatsapp': 0,
            'devices_with_root': 0,
            'devices_list': []
        }
        
        for device in self.connected_devices:
            device_summary = {
                'serial': device.serial,
                'model': device.model,
                'android_version': device.android_version,
                'whatsapp_installed': device.has_whatsapp,
                'root_access': device.has_root
            }
            
            summary['devices_list'].append(device_summary)
            
            if device.has_whatsapp:
                summary['devices_with_whatsapp'] += 1
            
            if device.has_root:
                summary['devices_with_root'] += 1
        
        return summary
    
    def restart_adb_server(self) -> bool:
        """راه‌اندازی مجدد سرور ADB"""
        try:
            self.logger.info("راه‌اندازی مجدد سرور ADB...")
            
            success, stdout, stderr = self._run_adb_command([self.adb_path, 'kill-server'])
            time.sleep(2)
            
            success2, stdout2, stderr2 = self._run_adb_command([self.adb_path, 'start-server'])
            time.sleep(3)
            
            if success2:
                self.logger.info("✅ سرور ADB با موفقیت راه‌اندازی مجدد شد")
                return True
            else:
                self.logger.error(f"❌ خطا در راه‌اندازی مجدد سرور ADB: {stderr2}")
                return False
                
        except Exception as e:
            self.logger.error(f"خطا در راه‌اندازی مجدد سرور ADB: {e}")
            return False

    # متدهای اضافی برای سازگاری
    def get_connected_devices(self) -> List[DeviceInfo]:
        """متد جایگزین برای سازگاری با کد موجود"""
        return self.detect_devices()

# تست کلاس
if __name__ == "__main__":
    print("🧪 تست مدیر دستگاه اندروید...")
    print("=" * 50)
    
    manager = AndroidDeviceManager()
    
    # بررسی ADB
    if manager.check_adb_availability():
        print("✅ ADB در دسترس است")
        
        # تشخیص دستگاه‌ها
        devices = manager.detect_devices()
        print(f"📱 تعداد دستگاه‌های یافت شده: {len(devices)}")
        
        # نمایش اطلاعات دستگاه‌ها
        for i, device in enumerate(devices, 1):
            display_info = manager.get_device_display_info(device)
            print(f"{i}. {display_info}")
            print()
        
        # نمایش خلاصه
        summary = manager.get_device_summary()
        print(f"📊 خلاصه وضعیت:")
        print(f"   • کل دستگاه‌ها: {summary['total_devices']}")
        print(f"   • دستگاه‌های دارای واتساپ: {summary['devices_with_whatsapp']}")
        print(f"   • دستگاه‌های دارای root: {summary['devices_with_root']}")
        
    else:
        print("❌ ADB در دسترس نیست یا نیاز به تنظیم دارد")