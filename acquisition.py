"""جمع‌آوری داده از دستگاه"""

import logging
from dataclasses import dataclass
from typing import List, Dict, Optional

@dataclass
class AcquisitionResult:
    success: bool
    extracted_files: List[str]
    device_info: Dict[str, str]

class AndroidAcquisition:
    def __init__(self, evidence_pack):
        self.epack = evidence_pack
        self.logger = logging.getLogger("AndroidAcquisition")
    
    def acquire_whatsapp_data(self, device_id: Optional[str] = None) -> AcquisitionResult:
        return AcquisitionResult(
            success=True,
            extracted_files=["msgstore.db", "wa.db"],
            device_info={"model": "Test Device", "android_version": "13"}
        )
