"""آنالیز فایل‌های رسانه‌ای"""

import logging
from pathlib import Path
from typing import Optional, List, Dict

class MediaAnalyzer:
    def __init__(self):
        self.logger = logging.getLogger("MediaAnalyzer")
    
    def analyze_media_files(self, media_path: Path) -> List[Dict]:
        """آنالیز فایل‌های رسانه‌ای"""
        try:
            media_files = []
            
            if media_path.exists():
                for file_path in media_path.rglob("*"):
                    if file_path.is_file():
                        media_files.append({
                            "file_name": file_path.name,
                            "file_path": str(file_path),
                            "file_size": file_path.stat().st_size,
                            "file_type": file_path.suffix.lower(),
                            "modified_date": file_path.stat().st_mtime
                        })
            
            return media_files
        except Exception as e:
            self.logger.error(f"خطا در آنالیز فایل‌های رسانه‌ای: {e}")
            return []
    
    def extract_metadata(self, file_path: Path) -> Optional[Dict]:
        """استخراج متادیتای فایل"""
        try:
            return {
                "file_name": file_path.name,
                "file_size": file_path.stat().st_size,
                "creation_time": file_path.stat().st_ctime,
                "modification_time": file_path.stat().st_mtime
            }
        except Exception as e:
            self.logger.error(f"خطا در استخراج متادیتا: {e}")
            return None