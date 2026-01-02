# real_whatsapp_parser.py
import sqlite3
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime

class RealWhatsAppParser:
    """پارسر واقعی دیتابیس‌های واتساپ"""
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.conn = None
        self.logger = logging.getLogger("RealWhatsAppParser")
        
    def connect(self) -> bool:
        """اتصال به دیتابیس"""
        try:
            self.conn = sqlite3.connect(f"file:{self.db_path}?mode=ro", uri=True)
            self.conn.row_factory = sqlite3.Row
            self.logger.info(f"✅ اتصال به دیتابیس: {self.db_path}")
            return True
        except Exception as e:
            self.logger.error(f"❌ اتصال به دیتابیس ناموفق: {e}")
            return False
    
    def get_actual_tables(self) -> List[str]:
        """دریافت جداول واقعی واتساپ"""
        try:
            cursor = self.conn.cursor()
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            # فیلتر کردن جداول مربوط به واتساپ
            whatsapp_tables = [
                table for table in tables 
                if any(keyword in table.lower() for keyword in [
                    'message', 'chat', 'contact', 'wa', 'whatsapp', 'calls'
                ])
            ]
            
            return whatsapp_tables
            
        except Exception as e:
            self.logger.error(f"خطا در دریافت جداول: {e}")
            return []
    
    def analyze_actual_messages(self) -> Dict[str, Any]:
        """آنالیز پیام‌های واقعی"""
        try:
            cursor = self.conn.cursor()
            
            # بررسی وجود جدول message
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='message'")
            if not cursor.fetchone():
                return {"error": "جدول message یافت نشد"}
            
            # آمار کلی پیام‌ها
            cursor.execute("""
                SELECT 
                    COUNT(*) as total_messages,
                    COUNT(DISTINCT key_remote_jid) as total_chats,
                    MIN(timestamp) as first_message,
                    MAX(timestamp) as last_message,
                    SUM(CASE WHEN key_from_me = 1 THEN 1 ELSE 0 END) as sent_messages,
                    SUM(CASE WHEN key_from_me = 0 THEN 1 ELSE 0 END) as received_messages
                FROM message
            """)
            
            stats = dict(cursor.fetchone())
            
            # تبدیل timestamp به تاریخ
            if stats['first_message']:
                stats['first_message_date'] = self._timestamp_to_date(stats['first_message'])
                stats['last_message_date'] = self._timestamp_to_date(stats['last_message'])
                stats['timespan_days'] = (stats['last_message'] - stats['first_message']) // (1000 * 60 * 60 * 24)
            
            # انواع پیام‌ها
            cursor.execute("""
                SELECT 
                    CASE 
                        WHEN media_wa_type = 0 THEN 'text'
                        WHEN media_wa_type = 1 THEN 'image'
                        WHEN media_wa_type = 2 THEN 'audio'
                        WHEN media_wa_type = 3 THEN 'video'
                        WHEN media_wa_type = 5 THEN 'location'
                        WHEN media_wa_type = 7 THEN 'system'
                        WHEN media_wa_type = 8 THEN 'document'
                        WHEN media_wa_type = 9 THEN 'link'
                        ELSE 'other'
                    END as message_type,
                    COUNT(*) as count
                FROM message 
                WHERE media_wa_type IS NOT NULL
                GROUP BY message_type
                ORDER BY count DESC
            """)
            
            message_types = {row[0]: row[1] for row in cursor.fetchall()}
            
            return {
                'overview': stats,
                'message_types': message_types,
                'top_chats': self._get_actual_top_chats(),
                'time_patterns': self._analyze_actual_time_patterns()
            }
            
        except Exception as e:
            self.logger.error(f"آنالیز پیام‌ها ناموفق: {e}")
            return {}
    
    def _get_actual_top_chats(self, limit: int = 15) -> List[Dict[str, Any]]:
        """دریافت چت‌های پرترافیک واقعی"""
        try:
            cursor = self.conn.cursor()
            
            cursor.execute("""
                SELECT 
                    key_remote_jid,
                    COUNT(*) as message_count,
                    MAX(timestamp) as last_message,
                    AVG(CASE WHEN key_from_me = 1 THEN 1 ELSE 0 END) as sent_ratio
                FROM message 
                GROUP BY key_remote_jid 
                ORDER BY message_count DESC 
                LIMIT ?
            """, (limit,))
            
            top_chats = []
            for row in cursor.fetchall():
                chat_info = {
                    'jid': row[0],
                    'message_count': row[1],
                    'last_message': self._timestamp_to_date(row[2]),
                    'sent_ratio': round(row[3] * 100, 2),
                    'chat_type': self._get_chat_type(row[0]),
                    'display_name': self._get_chat_display_name(row[0])
                }
                top_chats.append(chat_info)
            
            return top_chats
            
        except Exception as e:
            self.logger.error(f"دریافت چت‌های پرترافیک ناموفق: {e}")
            return []
    
    def _analyze_actual_time_patterns(self) -> Dict[str, Any]:
        """آنالیز الگوهای زمانی واقعی"""
        try:
            cursor = self.conn.cursor()
            
            # فعالیت ساعتی
            cursor.execute("""
                SELECT 
                    strftime('%H', datetime(timestamp/1000, 'unixepoch')) as hour,
                    COUNT(*) as count
                FROM message 
                WHERE timestamp IS NOT NULL
                GROUP BY hour
                ORDER BY hour
            """)
            
            hourly_activity = {f"{int(row[0]):02d}:00": row[1] for row in cursor.fetchall()}
            
            # فعالیت روزانه
            cursor.execute("""
                SELECT 
                    strftime('%w', datetime(timestamp/1000, 'unixepoch')) as weekday,
                    COUNT(*) as count
                FROM message 
                WHERE timestamp IS NOT NULL
                GROUP BY weekday
                ORDER BY weekday
            """)
            
            weekdays = ['یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه', 'شنبه']
            daily_activity = {weekdays[int(row[0])]: row[1] for row in cursor.fetchall()}
            
            return {
                'hourly': hourly_activity,
                'daily': daily_activity
            }
            
        except Exception as e:
            self.logger.error(f"آنالیز الگوهای زمانی ناموفق: {e}")
            return {}
    
    def search_actual_messages(self, keyword: str, limit: int = 50) -> List[Dict[str, Any]]:
        """جستجوی واقعی در پیام‌ها"""
        try:
            cursor = self.conn.cursor()
            
            cursor.execute("""
                SELECT 
                    _id, key_remote_jid, timestamp, data, media_wa_type,
                    key_from_me, sender_jid
                FROM message 
                WHERE data LIKE ? 
                ORDER BY timestamp DESC 
                LIMIT ?
            """, (f'%{keyword}%', limit))
            
            results = []
            for row in cursor.fetchall():
                message_info = {
                    'id': row[0],
                    'chat_jid': row[1],
                    'timestamp': self._timestamp_to_date(row[2]),
                    'text': row[3],
                    'type': self._get_message_type_name(row[4]),
                    'direction': 'ارسال شده' if row[5] == 1 else 'دریافت شده',
                    'sender': row[6],
                    'chat_name': self._get_chat_display_name(row[1])
                }
                results.append(message_info)
            
            return results
            
        except Exception as e:
            self.logger.error(f"جستجوی پیام‌ها ناموفق: {e}")
            return []
    
    def _get_chat_type(self, jid: str) -> str:
        """تشخیص نوع چت"""
        if '@g.us' in jid:
            return 'group'
        elif '@broadcast' in jid:
            return 'broadcast'
        else:
            return 'individual'
    
    def _get_chat_display_name(self, jid: str) -> str:
        """دریافت نام نمایشی چت"""
        try:
            if '@g.us' in jid:
                return f"گروه: {jid}"
            elif '@broadcast' in jid:
                return f"پخش گروهی: {jid}"
            else:
                # استخراج شماره
                number = jid.split('@')[0]
                return f"+{number}" if number else jid
        except:
            return jid
    
    def _get_message_type_name(self, media_wa_type: int) -> str:
        """نام نوع پیام"""
        type_mapping = {
            0: 'متن',
            1: 'عکس', 
            2: 'صدا',
            3: 'ویدیو',
            4: 'مخاطب',
            5: 'موقعیت',
            7: 'سیستمی',
            8: 'سند',
            9: 'لینک',
            10: 'استیکر',
            15: 'موقعیت زنده',
            16: 'پرداخت'
        }
        return type_mapping.get(media_wa_type, f'ناشناخته ({media_wa_type})')
    
    def _timestamp_to_date(self, timestamp: int) -> str:
        """تبدیل timestamp به تاریخ"""
        if timestamp:
            try:
                dt = datetime.fromtimestamp(timestamp / 1000)
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                return "تاریخ نامعتبر"
        return "نامشخص"
    
    def close(self):
        """بستن اتصال"""
        if self.conn:
            self.conn.close()
            self.logger.info("اتصال دیتابیس بسته شد")