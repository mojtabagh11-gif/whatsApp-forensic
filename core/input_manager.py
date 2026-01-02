"""مدیریت ورودی و تعامل با کاربر"""

import os
import sys
from pathlib import Path
from typing import Optional, Dict, Any
import logging

class InputManager:
    def __init__(self):
        self.logger = logging.getLogger("InputManager")
        self.supported_formats = ['.txt', '.zip', '.db', '.csv', '.json']
    
    def get_user_input(self, prompt: str, input_type: str = "text") -> Any:
        """دریافت ورودی از کاربر"""
        try:
            if input_type == "path":
                return self._get_path_input(prompt)
            elif input_type == "choice":
                return self._get_choice_input(prompt)
            else:
                return input(prompt)
        except KeyboardInterrupt:
            self.logger.info("کاربر عملیات را لغو کرد")
            sys.exit(0)
        except Exception as e:
            self.logger.error(f"خطا در دریافت ورودی: {e}")
            return None
    
    def _get_path_input(self, prompt: str) -> Optional[Path]:
        """دریافت مسیر فایل یا پوشه"""
        while True:
            path_str = input(prompt).strip()
            if not path_str:
                return None
            
            path = Path(path_str)
            if path.exists():
                return path
            else:
                print("❌ مسیر وجود ندارد. لطفاً مجدداً وارد کنید.")
    
    def _get_choice_input(self, prompt: str) -> str:
        """دریافت انتخاب از کاربر"""
        while True:
            choice = input(prompt).strip().lower()
            if choice in ['y', 'n', 'yes', 'no', '1', '0']:
                return choice
            else:
                print("❌ انتخاب نامعتبر. لطفاً 'y' یا 'n' وارد کنید.")
    
    def validate_file_path(self, file_path: Path) -> bool:
        """اعتبارسنجی مسیر فایل"""
        if not file_path.exists():
            self.logger.error(f"فایل وجود ندارد: {file_path}")
            return False
        
        if file_path.suffix.lower() not in self.supported_formats:
            self.logger.error(f"فرمت فایل پشتیبانی نمی‌شود: {file_path.suffix}")
            return False
        
        return True
    
    def get_backup_path(self) -> Optional[Path]:
        """دریافت مسیر پشتیبان‌گیری"""
        print("\n📁 انتخاب مسیر پشتیبان‌گیری:")
        print("1. استفاده از مسیر پیش‌فرض")
        print("2. انتخاب مسیر دستی")
        
        choice = self._get_choice_input("انتخاب شما (1/2): ")
        
        if choice in ['1', 'y', 'yes']:
            default_path = Path("backups/whatsapp_backup")
            default_path.mkdir(parents=True, exist_ok=True)
            return default_path
        else:
            return self._get_path_input("مسیر مورد نظر را وارد کنید: ")