# statistical_analyzer.py
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any
import json
from pathlib import Path

class StatisticalAnalyzer:
    """آنالیزور آماری برای داده‌های فارنزیک"""
    
    def __init__(self, analysis_results: Dict[str, Any]):
        self.results = analysis_results
        self.metrics = {}
    
    def calculate_comprehensive_metrics(self) -> Dict[str, Any]:
        """محاسبه معیارهای جامع آماری"""
        
        metrics = {
            "descriptive_statistics": self._calculate_descriptive_stats(),
            "temporal_analysis": self._analyze_temporal_patterns(),
            "network_metrics": self._calculate_network_metrics(),
            "behavioral_patterns": self._identify_behavioral_patterns(),
            "forensic_indicators": self._extract_forensic_indicators()
        }
        
        return metrics
    
    def _calculate_descriptive_stats(self) -> Dict[str, Any]:
        """آمار توصیفی"""
        message_data = self.results.get('message_analysis', {})
        
        stats = {
            "total_messages": message_data.get('overview', {}).get('total', 0),
            "total_chats": message_data.get('overview', {}).get('chats', 0),
            "message_types_distribution": message_data.get('message_types', {}),
            "avg_messages_per_chat": self._calculate_avg_messages_per_chat(),
            "media_to_text_ratio": self._calculate_media_ratio(),
            "sent_received_ratio": self._calculate_sent_received_ratio()
        }
        
        return stats
    
    def _analyze_temporal_patterns(self) -> Dict[str, Any]:
        """الگوهای زمانی"""
        time_data = self.results.get('message_analysis', {}).get('time_patterns', {})
        
        temporal_analysis = {
            "peak_activity_hours": self._find_peak_hours(time_data.get('hourly', {})),
            "weekly_pattern": self._analyze_weekly_pattern(time_data.get('daily', {})),
            "activity_trend": self._calculate_activity_trend(),
            "response_time_analysis": self._analyze_response_times()
        }
        
        return temporal_analysis
    
    def _calculate_network_metrics(self) -> Dict[str, Any]:
        """معیارهای شبکه اجتماعی"""
        network_data = self.results.get('network_analysis', {})
        
        metrics = {
            "network_density": network_data.get('network_stats', {}).get('density', 0),
            "centrality_measures": self._calculate_centrality(),
            "community_structure": self._detect_communities(),
            "influence_metrics": self._calculate_influence_metrics()
        }
        
        return metrics
    
    def generate_research_report(self) -> Dict[str, Any]:
        """تولید گزارش پژوهشی"""
        
        research_report = {
            "research_metadata": {
                "analysis_date": datetime.now().isoformat(),
                "tool_version": "3.0",
                "analysis_duration": self._calculate_analysis_duration(),
                "data_source": "WhatsApp Forensic Analysis"
            },
            "hypothesis_testing": self._perform_hypothesis_testing(),
            "statistical_significance": self._calculate_statistical_significance(),
            "forensic_findings": self._compile_forensic_findings(),
            "research_implications": self._derive_research_implications()
        }
        
        return research_report