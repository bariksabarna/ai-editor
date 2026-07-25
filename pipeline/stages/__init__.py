# Lazy imports — individual stages have heavy dependencies (cv2, firebase_admin, torch)
# that are only available in Colab. Guard imports so that lightweight utilities
# (e.g. trigger_phrase_detector) can be imported in local unit tests without failure.

try:
    from pipeline.stages.validation import run_validation
except ImportError:
    run_validation = None  # type: ignore

try:
    from pipeline.stages.video_analysis import run_video_analysis
except ImportError:
    run_video_analysis = None  # type: ignore

try:
    from pipeline.stages.audio_analysis import run_audio_analysis
except ImportError:
    run_audio_analysis = None  # type: ignore

try:
    from pipeline.stages.transcription import run_transcription
except ImportError:
    run_transcription = None  # type: ignore

try:
    from pipeline.stages.ai_reasoning import run_multimodal_ai_reasoning
except ImportError:
    run_multimodal_ai_reasoning = None  # type: ignore

try:
    from pipeline.stages.cut_planning import run_cut_planning
except ImportError:
    run_cut_planning = None  # type: ignore

try:
    from pipeline.stages.zoom_planning import run_zoom_planning
except ImportError:
    run_zoom_planning = None  # type: ignore

try:
    from pipeline.stages.shorts_detection import run_shorts_detection
except ImportError:
    run_shorts_detection = None  # type: ignore

try:
    from pipeline.stages.metadata_generation import run_metadata_generation
except ImportError:
    run_metadata_generation = None  # type: ignore

try:
    from pipeline.stages.rendering import run_rendering
except ImportError:
    run_rendering = None  # type: ignore

try:
    from pipeline.stages.packaging import run_packaging
except ImportError:
    run_packaging = None  # type: ignore

from pipeline.stages.trigger_phrase_detector import (  # always importable — no heavy deps
    detect_trigger_phrases,
    merge_trigger_decisions_with_llm
)

__all__ = [
    'run_validation',
    'run_video_analysis',
    'run_audio_analysis',
    'run_transcription',
    'run_multimodal_ai_reasoning',
    'run_cut_planning',
    'run_zoom_planning',
    'run_shorts_detection',
    'run_metadata_generation',
    'run_rendering',
    'run_packaging',
    'detect_trigger_phrases',
    'merge_trigger_decisions_with_llm',
]
