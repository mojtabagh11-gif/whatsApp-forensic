"""ماژول‌های اصلی آنالایزر فارنزیک واتس‌اپ"""

try:
    from .key_manager import KeyManager
except ImportError as e:
    print(f"⚠️  خطا در بارگذاری KeyManager: {e}")
    KeyManager = None

try:
    from .input_manager import InputManager
except ImportError as e:
    print(f"⚠️  خطا در بارگذاری InputManager: {e}")
    InputManager = None

try:
    from .device_manager import DeviceManager
except ImportError as e:
    print(f"⚠️  خطا در بارگذاری DeviceManager: {e}")
    DeviceManager = None

try:
    from .utils import ForensicUtils
except ImportError as e:
    print(f"⚠️  خطا در بارگذاری ForensicUtils: {e}")
    ForensicUtils = None

try:
    from .acquisition import DataAcquisition
except ImportError as e:
    print(f"⚠️  خطا در بارگذاری DataAcquisition: {e}")
    DataAcquisition = None

try:
    from .decryptor import MessageDecryptor
except ImportError as e:
    print(f"⚠️  خطا در بارگذاری MessageDecryptor: {e}")
    MessageDecryptor = None

try:
    from .file_analyzer import FileAnalyzer
except ImportError as e:
    print(f"⚠️  خطا در بارگذاری FileAnalyzer: {e}")
    FileAnalyzer = None

try:
    from .media_analyzer import MediaAnalyzer
except ImportError as e:
    print(f"⚠️  خطا در بارگذاری MediaAnalyzer: {e}")
    MediaAnalyzer = None

try:
    from .evidences import EvidenceManager
except ImportError as e:
    print(f"⚠️  خطا در بارگذاری EvidenceManager: {e}")
    EvidenceManager = None

__all__ = [
    'KeyManager',
    'InputManager', 
    'DeviceManager',
    'ForensicUtils',
    'DataAcquisition',
    'MessageDecryptor',
    'FileAnalyzer',
    'MediaAnalyzer',
    'EvidenceManager'
]