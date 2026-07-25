import datetime
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any

@dataclass
class Project:
    id: str
    name: str
    status: str  # pending | processing | paused | completed | failed
    stage: Optional[str] = None
    progress: float = 0.0
    created_at: Optional[datetime.datetime] = None
    started_at: Optional[datetime.datetime] = None
    completed_at: Optional[datetime.datetime] = None
    video_drive_paths: List[str] = field(default_factory=list)
    output_drive_path: Optional[str] = None
    preview_drive_path: Optional[str] = None
    checkpoint_stages: List[str] = field(default_factory=list)
    retry_counts: Dict[str, int] = field(default_factory=dict)
    error_message: Optional[str] = None
    error_stage: Optional[str] = None
    total_duration_seconds: Optional[float] = None
    edited_duration_seconds: Optional[float] = None
    shorts_count: Optional[int] = None
    processing_host: Optional[str] = None
    last_heartbeat: Optional[datetime.datetime] = None
    status_message: Optional[str] = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            'id': self.id,
            'name': self.name,
            'status': self.status,
            'stage': self.stage,
            'progress': self.progress,
            'created_at': self.created_at,
            'started_at': self.started_at,
            'completed_at': self.completed_at,
            'video_drive_paths': self.video_drive_paths,
            'output_drive_path': self.output_drive_path,
            'preview_drive_path': self.preview_drive_path,
            'checkpoint_stages': self.checkpoint_stages,
            'retry_counts': self.retry_counts,
            'error_message': self.error_message,
            'error_stage': self.error_stage,
            'total_duration_seconds': self.total_duration_seconds,
            'edited_duration_seconds': self.edited_duration_seconds,
            'shorts_count': self.shorts_count,
            'processing_host': self.processing_host,
            'last_heartbeat': self.last_heartbeat,
            'status_message': self.status_message,
        }

@dataclass
class Segment:
    start: float  # seconds
    end: float
    text: str
    confidence: float
    importance_score: float = 0.0
    action: str = 'neutral'  # must_keep | should_keep | neutral | can_compress | can_remove
    reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            'start': self.start,
            'end': self.end,
            'text': self.text,
            'confidence': self.confidence,
            'importance_score': self.importance_score,
            'action': self.action,
            'reason': self.reason
        }

@dataclass
class ActivityWindow:
    start: float
    end: float
    audio_active: bool
    visual_score: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            'start': self.start,
            'end': self.end,
            'audio_active': self.audio_active,
            'visual_score': self.visual_score
        }

@dataclass
class EditDecision:
    start: float
    end: float
    operation: str  # keep | remove | speed_up | zoom
    params: Dict[str, Any]  # e.g., {'multiplier': 4.0}
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            'start': self.start,
            'end': self.end,
            'operation': self.operation,
            'params': self.params,
            'reason': self.reason
        }

@dataclass
class ZoomEvent:
    start: float
    end: float
    region: List[int]  # [x, y, w, h]
    zoom_level: float
    reason: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            'start': self.start,
            'end': self.end,
            'region': self.region,
            'zoom_level': self.zoom_level,
            'reason': self.reason
        }

@dataclass
class ShortPlan:
    start: float
    end: float
    crop_region: Dict[str, Any]
    title: str
    segments: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            'start': self.start,
            'end': self.end,
            'crop_region': self.crop_region,
            'title': self.title,
            'segments': self.segments
        }

@dataclass
class StyleProfile:
    version: int = 1
    last_updated: Any = None
    feedback_weight: float = 0.0
    reference_weight: float = 1.0
    projects_processed: int = 0
    long_form: Dict[str, Any] = field(default_factory=lambda: {
        "min_silence_remove_seconds": 2.0,
        "min_idle_remove_seconds": 3.0,
        "importance_keep_threshold": 0.3,
        "preferred_avg_segment_duration_s": 8.5,
        "zoom_min_duration_s": 2.0,
        "zoom_max_duration_s": 8.0,
        "preserve_uncertain_content": True,
        "speed_multipliers": {
            "loading": 6.0,
            "repetitive": 3.0
        }
    })
    shorts: Dict[str, Any] = field(default_factory=lambda: {
        "min_duration_seconds": 30.0,
        "max_duration_seconds": 57.0,
        "quality_threshold": 0.65
    })
    titles: Dict[str, Any] = field(default_factory=dict)
    descriptions: Dict[str, Any] = field(default_factory=dict)
    hashtags: Dict[str, Any] = field(default_factory=dict)


    def to_dict(self) -> Dict[str, Any]:
        return {
            'version': self.version,
            'last_updated': self.last_updated,
            'feedback_weight': self.feedback_weight,
            'reference_weight': self.reference_weight,
            'projects_processed': self.projects_processed,
            'long_form': self.long_form,
            'shorts': self.shorts,
            'titles': self.titles,
            'descriptions': self.descriptions,
            'hashtags': self.hashtags
        }
