# whatsapp_forensic_analyzer/core/advanced_backup_manager.py
import os
import sys
import platform
import subprocess
import shutil
import time
import json
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional
import logging

class AdvancedBackupManager:
    """مدیریت پیشرفته بک‌آپ با قابلیت‌های بهبود یافته"""
    
    def __init__(self, adb_path: str = None):
        self.adb_path = adb_path or self._find_adb()
        self.logger = self._setup_logger()
        self.is_backup_running = False
        self.current_progress = 0
        
        # مسیرهای پیش‌فرض برای ذخیره بک‌آپ
        self.default_backup_paths = {
            'windows': Path.home() / "Documents" / "WhatsAppForensicBackups",
            'linux': Path.home() / "WhatsAppForensicBackups", 
            'darwin': Path.home() / "Documents" / "WhatsAppForensicBackups"
        }
        
        # ایجاد پوشه بک‌آپ
        self.backup_base_dir = self._get_backup_base_dir()
        self.backup_base_dir.mkdir(parents=True, exist_ok=True)
    
    def _setup_logger(self):
        """تنظیم سیستم لاگ‌گیری"""
        logger = logging.getLogger('AdvancedBackupManager')
        logger.setLevel(logging.INFO)
        
        if not logger.handlers:
            log_dir = Path("./logs")
            log_dir.mkdir(exist_ok=True)
            
            file_handler = logging.FileHandler(
                log_dir / f"backup_manager_{datetime.now().strftime('%Y%m%d')}.log",
                encoding='utf-8'
            )
            
            formatter = logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)
        
        return logger
    
    def _find_adb(self) -> str:
        """پیدا کردن مسیر ADB به صورت هوشمند"""
        try:
            # جستجو در PATH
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
                ]
            else:
                search_paths = [
                    Path("platform-tools/adb"),
                    Path("/usr/bin/adb"),
                    Path("/usr/local/bin/adb"),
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
    
    def _get_backup_base_dir(self) -> Path:
        """دریافت مسیر پایه برای ذخیره بک‌آپ"""
        system = platform.system().lower()
        return self.default_backup_paths.get(system, Path.cwd() / "WhatsAppBackups")
    
    def check_device_connection(self, device_serial: str) -> bool:
        """بررسی اتصال دستگاه"""
        try:
            result = subprocess.run(
                [self.adb_path, '-s', device_serial, 'shell', 'echo', 'connected'],
                capture_output=True, text=True, timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0
            )
            connected = result.returncode == 0
            if connected:
                self.logger.info(f"Device {device_serial} is connected")
            else:
                self.logger.warning(f"Device {device_serial} is not connected")
            return connected
        except Exception as e:
            self.logger.error(f"Error checking device connection: {e}")
            return False
    
    def create_backup(self, device_serial: str, backup_type: str = "online", 
                     progress_callback=None, status_callback=None) -> Dict:
        """
        ایجاد بک‌آپ با مدیریت پیشرفت و خطا
        
        Args:
            device_serial: سریال دستگاه
            backup_type: نوع بک‌آپ (online, offline, quick)
            progress_callback: تابع callback برای آپدیت پیشرفت
            status_callback: تابع callback برای آپدیت وضعیت
        """
        if self.is_backup_running:
            return {'success': False, 'error': 'Backup is already running'}
        
        self.is_backup_running = True
        self.current_progress = 0
        
        try:
            # ایجاد پوشه بک‌آپ
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_name = f"{backup_type}_backup_{device_serial}_{timestamp}"
            backup_path = self.backup_base_dir / backup_name
            backup_path.mkdir(parents=True, exist_ok=True)
            
            self._update_status(status_callback, f"🚀 شروع بک‌آپ {backup_type}...")
            self._update_progress(progress_callback, 5)
            
            # بررسی اتصال دستگاه
            if not self.check_device_connection(device_serial):
                return {'success': False, 'error': 'دستگاه متصل نیست'}
            
            self._update_status(status_callback, "🔍 بررسی وضعیت دستگاه...")
            self._update_progress(progress_callback, 10)
            
            if backup_type == "offline":
                result = self._create_offline_backup(device_serial, backup_path, progress_callback, status_callback)
            elif backup_type == "quick":
                result = self._create_quick_backup(device_serial, backup_path, progress_callback, status_callback)
            else:
                result = self._create_online_backup(device_serial, backup_path, progress_callback, status_callback)
            
            if result['success']:
                self._update_progress(progress_callback, 100)
                self._update_status(status_callback, f"✅ بک‌آپ با موفقیت完成 شد!")
                
                # نمایش اطلاعات بک‌آپ
                backup_info = self._get_backup_info(backup_path)
                result['backup_info'] = backup_info
                result['backup_path'] = str(backup_path)
                
                self.logger.info(f"Backup completed successfully: {backup_path}")
            else:
                self._update_status(status_callback, f"❌ خطا در بک‌آپ: {result.get('error', 'Unknown error')}")
            
            return result
            
        except Exception as e:
            error_msg = f"خطای غیرمنتظره در بک‌آپ: {str(e)}"
            self.logger.error(error_msg)
            self._update_status(status_callback, f"❌ {error_msg}")
            return {'success': False, 'error': error_msg}
        
        finally:
            self.is_backup_running = False
            self.current_progress = 0
    
    def _create_online_backup(self, device_serial: str, backup_path: Path, 
                            progress_callback, status_callback) -> Dict:
        """ایجاد بک‌آپ آنلاین (پول مستقیم)"""
        try:
            self._update_status(status_callback, "📁 استخراج فایل‌های واتساپ...")
            self._update_progress(progress_callback, 20)
            
            # پوشه‌های اصلی واتساپ
            whatsapp_paths = [
                "/sdcard/WhatsApp/",
                "/storage/emulated/0/WhatsApp/",
            ]
            
            extracted_files = []
            total_paths = len(whatsapp_paths)
            
            for i, whatsapp_path in enumerate(whatsapp_paths):
                progress = 20 + (i * 60 // total_paths)
                self._update_progress(progress_callback, progress)
                self._update_status(status_callback, f"📥 در حال استخراج از: {whatsapp_path}")
                
                try:
                    local_dir = backup_path / Path(whatsapp_path).name
                    local_dir.mkdir(exist_ok=True)
                    
                    # اجرای دستور pull با تایم‌اوت
                    result = subprocess.run([
                        self.adb_path, '-s', device_serial, 'pull', 
                        whatsapp_path, str(local_dir)
                    ], capture_output=True, text=True, timeout=180,  # 3 دقیقه تایم‌اوت
                    creationflags=subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0)
                    
                    if result.returncode == 0:
                        # شمارش فایل‌های استخراج شده
                        files_in_dir = list(local_dir.rglob('*'))
                        file_count = len([f for f in files_in_dir if f.is_file()])
                        extracted_files.extend([str(f.relative_to(backup_path)) for f in files_in_dir if f.is_file()])
                        
                        self._update_status(status_callback, f"✅ {file_count} فایل از {whatsapp_path} استخراج شد")
                        self.logger.info(f"Extracted {file_count} files from {whatsapp_path}")
                    else:
                        self._update_status(status_callback, f"⚠️ خطا در استخراج از {whatsapp_path}")
                        self.logger.warning(f"Failed to extract {whatsapp_path}: {result.stderr}")
                    
                    # تاخیر کوتاه برای جلوگیری از overload
                    time.sleep(1)
                    
                except subprocess.TimeoutExpired:
                    self._update_status(status_callback, f"⏰ تایم‌اوت در استخراج از {whatsapp_path}")
                    self.logger.warning(f"Timeout extracting {whatsapp_path}")
                    continue
                except Exception as e:
                    self._update_status(status_callback, f"❌ خطا در {whatsapp_path}: {str(e)}")
                    self.logger.error(f"Error extracting {whatsapp_path}: {e}")
                    continue
            
            # ذخیره اطلاعات بک‌آپ
            self._update_status(status_callback, "💾 ذخیره اطلاعات بک‌آپ...")
            self._update_progress(progress_callback, 85)
            
            backup_info = {
                'device_serial': device_serial,
                'backup_type': 'online',
                'backup_time': datetime.now().isoformat(),
                'total_files': len(extracted_files),
                'extracted_paths': extracted_files[:100],  # فقط 100 مورد اول
                'backup_location': str(backup_path)
            }
            
            info_file = backup_path / "backup_info.json"
            with open(info_file, 'w', encoding='utf-8') as f:
                json.dump(backup_info, f, indent=2, ensure_ascii=False)
            
            self._update_progress(progress_callback, 95)
            
            return {
                'success': True,
                'total_files': len(extracted_files),
                'backup_path': str(backup_path)
            }
            
        except Exception as e:
            self.logger.error(f"Online backup error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _create_offline_backup(self, device_serial: str, backup_path: Path,
                             progress_callback, status_callback) -> Dict:
        """ایجاد بک‌آپ آفلاین (ADB Backup)"""
        try:
            self._update_status(status_callback, "💾 ایجاد بک‌آپ آفلاین ADB...")
            self._update_progress(progress_callback, 20)
            
            backup_file = backup_path / "whatsapp_backup.ab"
            
            # دستور بک‌آپ آفلاین
            command = [
                self.adb_path, '-s', device_serial, 
                'backup', 
                '-f', str(backup_file),
                'com.whatsapp'
            ]
            
            self._update_status(status_callback, "📦 در حال ایجاد فایل بک‌آپ...")
            self._update_progress(progress_callback, 40)
            
            # اجرای دستور با تایم‌اوت بیشتر
            result = subprocess.run(
                command,
                capture_output=True, text=True, timeout=300,  # 5 دقیقه تایم‌اوت
                creationflags=subprocess.CREATE_NO_WINDOW if platform.system() == "Windows" else 0
            )
            
            if result.returncode == 0 and backup_file.exists():
                file_size = backup_file.stat().st_size
                
                self._update_status(status_callback, f"✅ بک‌آپ آفلاین ایجاد شد ({file_size} بایت)")
                self._update_progress(progress_callback, 80)
                
                # ذخیره اطلاعات
                backup_info = {
                    'device_serial': device_serial,
                    'backup_type': 'offline',
                    'backup_time': datetime.now().isoformat(),
                    'file_size': file_size,
                    'backup_location': str(backup_path)
                }
                
                info_file = backup_path / "backup_info.json"
                with open(info_file, 'w', encoding='utf-8') as f:
                    json.dump(backup_info, f, indent=2, ensure_ascii=False)
                
                self._update_progress(progress_callback, 95)
                
                return {
                    'success': True,
                    'file_size': file_size,
                    'backup_path': str(backup_path)
                }
            else:
                error_msg = result.stderr if result.stderr else "Unknown error"
                self.logger.error(f"Offline backup failed: {error_msg}")
                return {'success': False, 'error': f"Backup failed: {error_msg}"}
                
        except subprocess.TimeoutExpired:
            error_msg = "تایم‌اوت در ایجاد بک‌آپ آفلاین"
            self.logger.error(error_msg)
            return {'success': False, 'error': error_msg}
        except Exception as e:
            self.logger.error(f"Offline backup error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _create_quick_backup(self, device_serial: str, backup_path: Path,
                           progress_callback, status_callback) -> Dict:
        """ایجاد بک‌آپ سریع (داده‌های ضروری)"""
        try:
            self._update_status(status_callback, "⚡ ایجاد بک‌آپ سریع...")
            self._update_progress(progress_callback, 20)
            
            # فایل‌های ضروری واتساپ
            essential_files = [
                "/sdcard/WhatsApp/Databases/msgstore.db.crypt14",
                "/sdcard/WhatsApp/Databases/msgstore.db.crypt15",
                "/sdcard/WhatsApp/Databases/wa.db",
                "/sdcard/WhatsApp/.Shared/",
            ]
            
            extracted_files = []
            databases_dir = backup_path / "databases"
            databases_dir.mkdir(exist_ok=True)
            
            total_files = len(essential_files)
            
            for i, file_path in enumerate(essential_files):
                progress = 20 + (i * 60 // total_files)
                self._update_progress(progress_callback, progress)
                self._update_status(status_callback, f"📥 در حال دریافت: {Path(file_path).name}")
                
                try:
                    if file_path.endswith('/'):
                        # پوشه
                        local_dir = backup_path / "shared_data"
                        result = subprocess.run([
                            self.adb_path, '-s', device_serial, 'pull', 
                            file_path, str(local_dir)
                        ], capture_output=True, text=True, timeout=60)
                    else:
                        # فایل
                        result = subprocess.run([
                            self.adb_path, '-s', device_serial, 'pull', 
                            file_path, str(databases_dir)
                        ], capture_output=True, text=True, timeout=60)
                    
                    if result.returncode == 0:
                        self._update_status(status_callback, f"✅ {Path(file_path).name} دریافت شد")
                    else:
                        self._update_status(status_callback, f"⚠️ خطا در دریافت {Path(file_path).name}")
                    
                    time.sleep(0.5)  # تاخیر کوتاه
                    
                except Exception as e:
                    self.logger.warning(f"Failed to extract {file_path}: {e}")
                    continue
            
            # ذخیره اطلاعات
            self._update_status(status_callback, "💾 ذخیره اطلاعات...")
            self._update_progress(progress_callback, 85)
            
            backup_info = {
                'device_serial': device_serial,
                'backup_type': 'quick',
                'backup_time': datetime.now().isoformat(),
                'backup_location': str(backup_path)
            }
            
            info_file = backup_path / "backup_info.json"
            with open(info_file, 'w', encoding='utf-8') as f:
                json.dump(backup_info, f, indent=2, ensure_ascii=False)
            
            self._update_progress(progress_callback, 95)
            
            return {
                'success': True,
                'backup_path': str(backup_path)
            }
            
        except Exception as e:
            self.logger.error(f"Quick backup error: {e}")
            return {'success': False, 'error': str(e)}
    
    def _get_backup_info(self, backup_path: Path) -> Dict:
        """دریافت اطلاعات بک‌آپ"""
        try:
            total_size = 0
            file_count = 0
            
            for file_path in backup_path.rglob('*'):
                if file_path.is_file():
                    file_count += 1
                    total_size += file_path.stat().st_size
            
            return {
                'total_files': file_count,
                'total_size': total_size,
                'total_size_mb': round(total_size / (1024 * 1024), 2),
                'backup_path': str(backup_path)
            }
        except Exception as e:
            self.logger.error(f"Error getting backup info: {e}")
            return {}
    
    def _update_progress(self, callback, progress: int):
        """آپدیت پیشرفت"""
        if callback:
            try:
                callback(progress)
            except Exception as e:
                self.logger.error(f"Error updating progress: {e}")
    
    def _update_status(self, callback, message: str):
        """آپدیت وضعیت"""
        if callback:
            try:
                callback(message)
            except Exception as e:
                self.logger.error(f"Error updating status: {e}")
    
    def get_backup_location_info(self) -> Dict:
        """دریافت اطلاعات محل ذخیره بک‌آپ"""
        try:
            total_size = 0
            backup_count = 0
            backup_list = []
            
            for backup_dir in self.backup_base_dir.glob('*_backup_*'):
                if backup_dir.is_dir():
                    backup_count += 1
                    dir_size = sum(f.stat().st_size for f in backup_dir.rglob('*') if f.is_file())
                    total_size += dir_size
                    
                    backup_list.append({
                        'name': backup_dir.name,
                        'path': str(backup_dir),
                        'size': dir_size,
                        'size_mb': round(dir_size / (1024 * 1024), 2),
                        'created': datetime.fromtimestamp(backup_dir.stat().st_ctime)
                    })
            
            return {
                'backup_base_dir': str(self.backup_base_dir),
                'total_backups': backup_count,
                'total_disk_usage_mb': round(total_size / (1024 * 1024), 2),
                'backups': backup_list[-10:]  # 10 مورد آخر
            }
        except Exception as e:
            self.logger.error(f"Backup location info error: {e}")
            return {}