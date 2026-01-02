
from pathlib import Path
import hashlib
import json
import datetime
import logging
from typing import Dict, Any, List, Optional  # این خط رو اصلاح کن
from dataclasses import dataclass, asdict
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
import json
import hashlib

@dataclass
class Evidence:
    """کلاس Evidence برای مدیریت شواهد و مدارک"""
    
    id: str
    type: str
    source: str
    timestamp: datetime
    data: Dict[str, Any]
    hash: str
    description: str
    confidence: float
    
    def __init__(self, evidence_type: str, source: str, data: Dict[str, Any], 
                 description: str = "", confidence: float = 1.0):
        self.id = self._generate_id()
        self.type = evidence_type
        self.source = source
        self.timestamp = datetime.now()
        self.data = data
        self.hash = self._calculate_hash()
        self.description = description
        self.confidence = confidence
    
    def _generate_id(self) -> str:
        """تولید شناسه منحصر به فرد"""
        import uuid
        return str(uuid.uuid4())[:8]
    
    def _calculate_hash(self) -> str:
        """محاسبه هش برای یکتایی داده‌ها"""
        content = f"{self.type}{self.source}{json.dumps(self.data, sort_keys=True)}"
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def to_dict(self) -> Dict[str, Any]:
        """تبدیل به دیکشنری"""
        return {
            'id': self.id,
            'type': self.type,
            'source': self.source,
            'timestamp': self.timestamp.isoformat(),
            'data': self.data,
            'hash': self.hash,
            'description': self.description,
            'confidence': self.confidence
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Evidence':
        """ایجاد از دیکشنری"""
        evidence = cls(
            evidence_type=data['type'],
            source=data['source'],
            data=data['data'],
            description=data.get('description', ''),
            confidence=data.get('confidence', 1.0)
        )
        evidence.id = data['id']
        evidence.timestamp = datetime.fromisoformat(data['timestamp'])
        evidence.hash = data['hash']
        return evidence
    
    def save_to_file(self, file_path: Path) -> bool:
        """ذخیره در فایل"""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"Error saving evidence: {e}")
            return False
    
    @classmethod
    def load_from_file(cls, file_path: Path) -> Optional['Evidence']:
        """بارگذاری از فایل"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            return cls.from_dict(data)
        except Exception as e:
            print(f"Error loading evidence: {e}")
            return None

class EvidenceManager:
    """مدیریت مجموعه‌ای از شواهد"""
    
    def __init__(self):
        self.evidences: List[Evidence] = []
    
    def add_evidence(self, evidence: Evidence) -> None:
        """افزودن شواهد جدید"""
        self.evidences.append(evidence)
    
    def get_evidence_by_type(self, evidence_type: str) -> List[Evidence]:
        """دریافت شواهد بر اساس نوع"""
        return [e for e in self.evidences if e.type == evidence_type]
    
    def get_evidence_by_source(self, source: str) -> List[Evidence]:
        """دریافت شواهد بر اساس منبع"""
        return [e for e in self.evidences if e.source == source]
    
    def save_all(self, directory: Path) -> bool:
        """ذخیره تمام شواهد"""
        try:
            directory.mkdir(parents=True, exist_ok=True)
            for evidence in self.evidences:
                file_path = directory / f"evidence_{evidence.id}.json"
                evidence.save_to_file(file_path)
            return True
        except Exception as e:
            print(f"Error saving all evidences: {e}")
            return False
    
    def load_all(self, directory: Path) -> bool:
        """بارگذاری تمام شواهد"""
        try:
            self.evidences.clear()
            for file_path in directory.glob("evidence_*.json"):
                evidence = Evidence.load_from_file(file_path)
                if evidence:
                    self.evidences.append(evidence)
            return True
        except Exception as e:
            print(f"Error loading all evidences: {e}")
            return False
@dataclass
class EvidenceRecord:
    """رکورد مدارک"""
    id: str
    path: str
    role: str
    hash: str
    added: str
    metadata: Dict[str, Any] = None

    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}

class EvidencePack:
    """سیستم مدیریت مدارک پرونده فارنزیکی"""

    def __init__(self, case_dir: str = "./forensic_case"):
        self.case_dir = Path(case_dir)
        self.evidence_dir = self.case_dir / "evidences"
        self.meta_dir = self.case_dir / "metadata"
        self.logger = logging.getLogger("EvidencePack")

        for d in [self.evidence_dir, self.meta_dir]:
            d.mkdir(parents=True, exist_ok=True)

        self.metadata_file = self.meta_dir / "evidence_pack.json"
        self._records: Dict[str, EvidenceRecord] = {}
        self._load_existing_metadata()

    def _load_existing_metadata(self):
        """بارگذاری متادیتای موجود"""
        if self.metadata_file.exists():
            try:
                data = json.loads(self.metadata_file.read_text(encoding="utf-8"))
                for record_id, record_data in data.items():
                    self._records[record_id] = EvidenceRecord(**record_data)
            except Exception as e:
                self.logger.warning(f"Failed to load existing metadata: {e}")

    def add_file(self, file_path: Path, role: str = "unknown", metadata: Dict[str, Any] = None) -> str:
        """افزودن فایل جدید به مدارک"""
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")

        file_hash = self._hash_file(file_path)
        record_id = hashlib.md5(file_hash.encode()).hexdigest()[:12]

        record = EvidenceRecord(
            id=record_id,
            path=str(file_path),
            role=role,
            hash=file_hash,
            added=datetime.datetime.utcnow().isoformat(),
            metadata=metadata or {}
        )
        
        self._records[record_id] = record
        self._save_metadata()
        self.logger.info(f"Added evidence: {file_path.name} ({role})")
        return record_id

    def add_evidence(self, evidence_data: Dict[str, Any]) -> str:
        """افزودن داده فارنزیکی"""
        record_id = hashlib.md5(str(evidence_data).encode()).hexdigest()[:12]
        
        record = EvidenceRecord(
            id=record_id,
            path=evidence_data.get("path", "virtual"),
            role=evidence_data.get("role", "analysis_result"),
            hash=evidence_data.get("hash", ""),
            added=datetime.datetime.utcnow().isoformat(),
            metadata=evidence_data
        )
        
        self._records[record_id] = record
        self._save_metadata()
        return record_id

    def _hash_file(self, path: Path) -> str:
        """محاسبه هش فایل"""
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()

    def _save_metadata(self):
        """ذخیره متادیتا"""
        data = {rid: asdict(record) for rid, record in self._records.items()}
        self.metadata_file.write_text(
            json.dumps(data, indent=2, ensure_ascii=False), 
            encoding="utf-8"
        )

    def list_evidences(self) -> List[Dict[str, Any]]:
        """لیست مدارک"""
        return [asdict(record) for record in self._records.values()]

    def get_evidence(self, record_id: str) -> Optional[EvidenceRecord]:
        """دریافت مدرک بر اساس شناسه"""
        return self._records.get(record_id)

    def export_summary(self, output_path: Path = None) -> Path:
        """خروجی خلاصه مدارک"""
        path = output_path or self.meta_dir / "evidence_summary.json"
        summary = {
            "total_records": len(self._records),
            "generated": datetime.datetime.utcnow().isoformat(),
            "case_directory": str(self.case_dir),
            "records": self.list_evidences()
        }
        path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
        return path