# whatsapp_parser.py
import sqlite3
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

@dataclass
class Message:
    id: str
    chat_id: str
    timestamp: int
    text: str
    message_type: str
    media_path: Optional[str] = None
    sender: Optional[str] = None

@dataclass
class Chat:
    chat_id: str
    name: str
    message_count: int
    last_message: int
    chat_type: str

class WhatsAppParser:
    """پارسر پیشرفته دیتابیس‌های واتساپ"""
    
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.conn = None
        self.logger = logging.getLogger("WhatsAppParser")
        self._table_cache = {}
        
    def connect(self) -> bool:
        """اتصال به دیتابیس"""
        try:
            self.conn = sqlite3.connect(str(self.db_path))
            self.conn.row_factory = sqlite3.Row
            self.logger.info(f"Connected to database: {self.db_path}")
            return True
        except Exception as e:
            self.logger.error(f"Database connection failed: {e}")
            return False
    
    def get_database_info(self) -> Dict[str, Any]:
        """دریافت اطلاعات کلی دیتابیس"""
        try:
            cursor = self.conn.cursor()
            
            # اطلاعات جداول
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            # اطلاعات پیام‌ها
            message_count = 0
            chat_count = 0
            time_range = {}
            
            if 'message' in tables:
                cursor.execute("""
                    SELECT 
                        COUNT(*) as total_messages,
                        COUNT(DISTINCT key_remote_jid) as total_chats,
                        MIN(timestamp) as first_message,
                        MAX(timestamp) as last_message
                    FROM message
                """)
                result = cursor.fetchone()
                message_count = result[0] if result else 0
                chat_count = result[1] if result else 0
                
                if result and result[2]:
                    time_range = {
                        'first': self._timestamp_to_date(result[2]),
                        'last': self._timestamp_to_date(result[3]),
                        'days_span': (result[3] - result[2]) // (1000 * 60 * 60 * 24) if result[3] and result[2] else 0
                    }
            
            return {
                'tables': tables,
                'message_count': message_count,
                'chat_count': chat_count,
                'time_range': time_range,
                'database_size': self.db_path.stat().st_size if self.db_path.exists() else 0
            }
            
        except Exception as e:
            self.logger.error(f"Database info retrieval failed: {e}")
            return {}
    
    def analyze_messages(self) -> Dict[str, Any]:
        """آنالیز جامع پیام‌ها"""
        try:
            cursor = self.conn.cursor()
            
            # آمار کلی
            cursor.execute("""
                SELECT 
                    COUNT(*) as total,
                    COUNT(DISTINCT key_remote_jid) as chats,
                    SUM(CASE WHEN data IS NULL OR data = '' THEN 0 ELSE 1 END) as text_messages,
                    SUM(CASE WHEN media_wa_type IS NOT NULL THEN 1 ELSE 0 END) as media_messages
                FROM message
            """)
            stats = dict(cursor.fetchone())
            
            # انواع پیام‌ها
            message_types = self._get_message_types()
            
            # چت‌های پرترافیک
            top_chats = self._get_top_chats(10)
            
            # فعالیت زمانی
            time_patterns = self._analyze_time_patterns()
            
            return {
                'overview': stats,
                'message_types': message_types,
                'top_chats': top_chats,
                'time_patterns': time_patterns
            }
            
        except Exception as e:
            self.logger.error(f"Message analysis failed: {e}")
            return {}
    
    def _get_message_types(self) -> Dict[str, int]:
        """دریافت انواع پیام‌ها"""
        try:
            cursor = self.conn.cursor()
            
            # برای نسخه‌های مختلف واتساپ
            type_queries = [
                """SELECT media_wa_type, COUNT(*) FROM message 
                   WHERE media_wa_type IS NOT NULL GROUP BY media_wa_type""",
                """SELECT message_type, COUNT(*) FROM message 
                   WHERE message_type IS NOT NULL GROUP BY message_type"""
            ]
            
            type_counts = {}
            for query in type_queries:
                try:
                    cursor.execute(query)
                    for row in cursor.fetchall():
                        type_name = self._get_message_type_name(row[0])
                        type_counts[type_name] = type_counts.get(type_name, 0) + row[1]
                except:
                    continue
            
            return type_counts
            
        except Exception as e:
            self.logger.error(f"Message type analysis failed: {e}")
            return {}
    
    def _get_top_chats(self, limit: int = 10) -> List[Dict[str, Any]]:
        """دریافت چت‌های پرترافیک"""
        try:
            cursor = self.conn.cursor()
            
            cursor.execute("""
                SELECT 
                    key_remote_jid,
                    COUNT(*) as message_count,
                    MAX(timestamp) as last_message,
                    AVG(CASE WHEN data IS NULL OR data = '' THEN 0 ELSE 1 END) as text_ratio
                FROM message 
                GROUP BY key_remote_jid 
                ORDER BY message_count DESC 
                LIMIT ?
            """, (limit,))
            
            top_chats = []
            for row in cursor.fetchall():
                chat_info = {
                    'chat_id': row[0],
                    'message_count': row[1],
                    'last_message': self._timestamp_to_date(row[2]),
                    'text_ratio': round(row[3] * 100, 2),
                    'chat_type': 'group' if '@g.us' in row[0] else 'individual',
                    'display_name': self._get_chat_display_name(row[0])
                }
                top_chats.append(chat_info)
            
            return top_chats
            
        except Exception as e:
            self.logger.error(f"Top chats analysis failed: {e}")
            return []
    
    def _analyze_time_patterns(self) -> Dict[str, Any]:
        """آنالیز الگوهای زمانی"""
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
            
            hourly_activity = {f"{row[0]}:00": row[1] for row in cursor.fetchall()}
            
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
            
            weekdays = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday']
            daily_activity = {weekdays[int(row[0])]: row[1] for row in cursor.fetchall()}
            
            return {
                'hourly': hourly_activity,
                'daily': daily_activity
            }
            
        except Exception as e:
            self.logger.error(f"Time pattern analysis failed: {e}")
            return {}
    
    def search_messages(self, keyword: str, limit: int = 100) -> List[Dict[str, Any]]:
        """جستجوی پیشرفته در پیام‌ها"""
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
                    'chat_id': row[1],
                    'timestamp': self._timestamp_to_date(row[2]),
                    'text': row[3],
                    'type': self._get_message_type_name(row[4]),
                    'direction': 'sent' if row[5] == 1 else 'received',
                    'sender': row[6],
                    'chat_name': self._get_chat_display_name(row[1])
                }
                results.append(message_info)
            
            return results
            
        except Exception as e:
            self.logger.error(f"Message search failed: {e}")
            return []
    
    def get_contacts(self) -> List[Dict[str, Any]]:
        """دریافت لیست مخاطبین"""
        contacts = []
        
        try:
            cursor = self.conn.cursor()
            
            # از جدول wa_contacts
            contact_tables = ['wa_contacts', 'chat_list', 'jids']
            
            for table in contact_tables:
                try:
                    cursor.execute(f"SELECT * FROM {table} LIMIT 1")
                    # اگر جدول وجود دارد
                    cursor.execute(f"""
                        SELECT jid, display_name, number, wa_name 
                        FROM {table} 
                        WHERE jid IS NOT NULL
                    """)
                    
                    for row in cursor.fetchall():
                        contact = {
                            'jid': row[0],
                            'display_name': row[1],
                            'number': row[2],
                            'wa_name': row[3],
                            'source_table': table
                        }
                        contacts.append(contact)
                        
                except:
                    continue
            
            # حذف duplicates
            seen_jids = set()
            unique_contacts = []
            for contact in contacts:
                if contact['jid'] not in seen_jids:
                    seen_jids.add(contact['jid'])
                    unique_contacts.append(contact)
            
            return unique_contacts
            
        except Exception as e:
            self.logger.error(f"Contact retrieval failed: {e}")
            return []
    
    def _get_chat_display_name(self, chat_id: str) -> str:
        """دریافت نام نمایشی چت"""
        try:
            if '@g.us' in chat_id:
                return f"Group: {chat_id}"
            else:
                # استخراج شماره از JID
                number = chat_id.split('@')[0]
                return f"+{number}" if number else chat_id
        except:
            return chat_id
    
    def _get_message_type_name(self, media_wa_type: int) -> str:
        """نام نوع پیام"""
        type_mapping = {
            0: 'text',
            1: 'image', 
            2: 'audio',
            3: 'video',
            4: 'contact',
            5: 'location',
            7: 'system',
            8: 'document',
            9: 'link',
            10: 'sticker',
            15: 'live_location',
            16: 'payment'
        }
        return type_mapping.get(media_wa_type, f'unknown_{media_wa_type}')
    
    def _timestamp_to_date(self, timestamp: int) -> str:
        """تبدیل timestamp به تاریخ"""
        if timestamp:
            try:
                # واتساپ timestamp بر اساس میلی‌ثانیه است
                dt = datetime.fromtimestamp(timestamp / 1000)
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            except:
                return "Invalid timestamp"
        return "Unknown"
    
    def close(self):
        """بستن اتصال"""
        if self.conn:
            self.conn.close()
            self.logger.info("Database connection closed")