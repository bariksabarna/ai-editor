"""
Trigger Phrase Detector for AI Editor V2.

Scans the transcript for creator-voiced edit commands and converts them into
precise, timestamp-anchored edit decisions BEFORE the LLM reasoning stage.

Supported trigger commands (case-insensitive, fuzzy matched):
  Fast-forward:
    - "fast forward start" / "fast forward begin" / "start fast forward"
    - "fast forward stop" / "fast forward end" / "stop fast forward" / "resume"
  Zoom:
    - "zoom in" / "zoom in here"
    - "zoom out" / "zoom out here"
  Cut / Skip:
    - "cut this" / "skip this" / "remove this"
  Keep:
    - "keep this" / "this is important"
"""

import re
import logging
from typing import List, Dict, Any, Optional, Tuple

logger = logging.getLogger(__name__)

# ── Trigger phrase tables ────────────────────────────────────────────────────

_FAST_FORWARD_START_PHRASES = [
    r"fast[\s-]?forward\s+start",
    r"fast[\s-]?forward\s+begin",
    r"start\s+fast[\s-]?forward",
    r"begin\s+fast[\s-]?forward",
    r"speed\s+up\s+start",
    r"start\s+speed[\s-]?up",
    r"begin\s+speed[\s-]?up",
]

_FAST_FORWARD_STOP_PHRASES = [
    r"fast[\s-]?forward\s+stop",
    r"fast[\s-]?forward\s+end",
    r"stop\s+fast[\s-]?forward",
    r"end\s+fast[\s-]?forward",
    r"resume\s+normal",
    r"normal\s+speed",
    r"back\s+to\s+normal",
    r"speed\s+up\s+stop",
    r"stop\s+speed[\s-]?up",
]

_ZOOM_IN_PHRASES = [
    r"zoom\s+in",
    r"zoom\s+in\s+here",
    r"zoom\s+here",
    r"focus\s+here",
    r"highlight\s+this",
]

_ZOOM_OUT_PHRASES = [
    r"zoom\s+out",
    r"zoom\s+out\s+here",
    r"zoom\s+back",
]

_CUT_PHRASES = [
    r"cut\s+this",
    r"skip\s+this",
    r"remove\s+this",
    r"delete\s+this",
    r"ignore\s+this",
]

_KEEP_PHRASES = [
    r"keep\s+this",
    r"this\s+is\s+important",
    r"don.?t\s+cut\s+this",
    r"important\s+part",
]

# Default multiplier when fast-forward is triggered
_DEFAULT_FF_MULTIPLIER = 5.0


def _compile_patterns(phrases: List[str]):
    return [re.compile(p, re.IGNORECASE) for p in phrases]


_FF_START_RE = _compile_patterns(_FAST_FORWARD_START_PHRASES)
_FF_STOP_RE  = _compile_patterns(_FAST_FORWARD_STOP_PHRASES)
_ZOOM_IN_RE  = _compile_patterns(_ZOOM_IN_PHRASES)
_ZOOM_OUT_RE = _compile_patterns(_ZOOM_OUT_PHRASES)
_CUT_RE      = _compile_patterns(_CUT_PHRASES)
_KEEP_RE     = _compile_patterns(_KEEP_PHRASES)


def _matches_any(text: str, patterns) -> bool:
    return any(p.search(text) for p in patterns)


def detect_trigger_phrases(
    transcript: List[Dict[str, Any]],
    ff_multiplier: float = _DEFAULT_FF_MULTIPLIER,
    video_duration: float = 0.0,
) -> Dict[str, Any]:
    """
    Scans the transcript for creator-voiced edit commands.

    Args:
        transcript: List of segment dicts with 'start', 'end', 'text' keys.
        ff_multiplier: Speed multiplier applied to fast-forward zones.
        video_duration: Total video duration (used to close open segments).

    Returns:
        Dict with:
          - 'trigger_decisions': List of edit decisions derived from triggers
          - 'trigger_count': Total number of triggers found
          - 'trigger_log': Human-readable log of detected events
    """
    trigger_decisions: List[Dict[str, Any]] = []
    trigger_log: List[str] = []

    # State machine for open fast-forward windows
    ff_open_start: Optional[float] = None
    ff_open_start_text: str = ""

    # State machine for open zoom windows
    zoom_in_start: Optional[float] = None

    end_of_content = video_duration

    for seg in transcript:
        seg_start = float(seg.get("start", 0.0))
        seg_end   = float(seg.get("end", seg_start))
        text      = (seg.get("text") or seg.get("word") or "").strip()

        if not text:
            continue

        # ── Fast-Forward Start ───────────────────────────────────────────────
        if _matches_any(text, _FF_START_RE):
            if ff_open_start is None:
                ff_open_start = seg_end  # speed-up starts AFTER the command
                ff_open_start_text = text
                msg = f"[{seg_start:.2f}s] 🎬 Fast-Forward START detected: '{text[:60]}'"
                logger.info(msg)
                trigger_log.append(msg)

        # ── Fast-Forward Stop ────────────────────────────────────────────────
        elif _matches_any(text, _FF_STOP_RE):
            if ff_open_start is not None:
                ff_end = seg_start  # speed-up ends AT the stop command
                if ff_end > ff_open_start + 0.5:
                    trigger_decisions.append({
                        "start_sec": round(ff_open_start, 2),
                        "end_sec":   round(ff_end, 2),
                        "action":    "speed_up",
                        "params":    {"multiplier": ff_multiplier},
                        "reason":    f"Creator-voiced command: fast-forward zone from '{ff_open_start_text[:40]}' to '{text[:40]}'",
                        "confidence": 0.98,
                        "source": "trigger_phrase"
                    })
                    msg = f"[{seg_end:.2f}s] 🎬 Fast-Forward STOP detected → decision added ({ff_open_start:.2f}s-{ff_end:.2f}s @ {ff_multiplier}x)"
                    logger.info(msg)
                    trigger_log.append(msg)
                ff_open_start = None
                ff_open_start_text = ""

        # ── Zoom In ──────────────────────────────────────────────────────────
        elif _matches_any(text, _ZOOM_IN_RE):
            if zoom_in_start is None:
                zoom_in_start = seg_start
                # Immediately add a 4-second zoom window starting at this phrase
                trigger_decisions.append({
                    "start_sec": round(seg_start, 2),
                    "end_sec":   round(seg_start + 4.0, 2),
                    "action":    "zoom",
                    "params":    {"zoom_factor": 1.12},
                    "reason":    f"Creator-voiced zoom-in command: '{text[:60]}'",
                    "confidence": 0.97,
                    "source": "trigger_phrase"
                })
                msg = f"[{seg_start:.2f}s] 🔍 Zoom-In trigger detected: '{text[:60]}'"
                logger.info(msg)
                trigger_log.append(msg)

        # ── Zoom Out ─────────────────────────────────────────────────────────
        elif _matches_any(text, _ZOOM_OUT_RE):
            zoom_in_start = None
            msg = f"[{seg_start:.2f}s] 🔍 Zoom-Out trigger detected: '{text[:60]}'"
            logger.info(msg)
            trigger_log.append(msg)

        # ── Cut / Remove ─────────────────────────────────────────────────────
        elif _matches_any(text, _CUT_RE):
            # Mark a window starting at end of this phrase (up to 10s) as removable
            trigger_decisions.append({
                "start_sec": round(seg_end, 2),
                "end_sec":   round(seg_end + 10.0, 2),
                "action":    "remove",
                "params":    {},
                "reason":    f"Creator-voiced cut command: '{text[:60]}'",
                "confidence": 0.95,
                "source": "trigger_phrase"
            })
            msg = f"[{seg_start:.2f}s] ✂️  Cut trigger detected: '{text[:60]}'"
            logger.info(msg)
            trigger_log.append(msg)

        # ── Keep / Protect ───────────────────────────────────────────────────
        elif _matches_any(text, _KEEP_RE):
            trigger_decisions.append({
                "start_sec": round(seg_start, 2),
                "end_sec":   round(seg_end, 2),
                "action":    "keep",
                "params":    {"priority": "forced"},
                "reason":    f"Creator-voiced keep command: '{text[:60]}'",
                "confidence": 0.99,
                "source": "trigger_phrase"
            })
            msg = f"[{seg_start:.2f}s] 🔒 Keep trigger detected: '{text[:60]}'"
            logger.info(msg)
            trigger_log.append(msg)

    # ── Close any unclosed fast-forward window at end of video ───────────────
    if ff_open_start is not None and end_of_content > ff_open_start + 0.5:
        trigger_decisions.append({
            "start_sec": round(ff_open_start, 2),
            "end_sec":   round(end_of_content, 2),
            "action":    "speed_up",
            "params":    {"multiplier": ff_multiplier},
            "reason":    f"Creator-voiced fast-forward to end of video (no stop command found)",
            "confidence": 0.90,
            "source": "trigger_phrase"
        })
        msg = f"[{ff_open_start:.2f}s] ⚠️  Unclosed Fast-Forward window closed at end of video ({end_of_content:.2f}s)"
        logger.warning(msg)
        trigger_log.append(msg)

    logger.info(
        f"Trigger phrase detection complete: {len(trigger_decisions)} decisions from "
        f"{len(trigger_log)} trigger events."
    )

    return {
        "trigger_decisions": trigger_decisions,
        "trigger_count": len(trigger_log),
        "trigger_log": trigger_log,
    }


def merge_trigger_decisions_with_llm(
    trigger_decisions: List[Dict[str, Any]],
    llm_decisions: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Merges trigger phrase decisions with LLM-generated decisions.
    Trigger phrase decisions take PRIORITY over LLM decisions in overlapping regions.

    Args:
        trigger_decisions: High-confidence decisions from voiced commands.
        llm_decisions:     AI-generated decisions from the reasoning stage.

    Returns:
        Merged list sorted by start_sec.
    """
    if not trigger_decisions:
        return llm_decisions

    # Build set of trigger-covered intervals (start, end)
    trigger_intervals: List[Tuple[float, float]] = [
        (d["start_sec"], d["end_sec"]) for d in trigger_decisions
    ]

    def _overlaps_any_trigger(dec: Dict[str, Any]) -> bool:
        ds = dec.get("start_sec", dec.get("start", 0.0))
        de = dec.get("end_sec", dec.get("end", 0.0))
        for ts, te in trigger_intervals:
            # Any overlap: decision window intersects trigger window
            if ds < te and de > ts:
                return True
        return False

    # Keep LLM decisions that do NOT overlap with any trigger window
    filtered_llm = [d for d in llm_decisions if not _overlaps_any_trigger(d)]

    # Normalise LLM decision keys (some use start/end instead of start_sec/end_sec)
    normalized_llm = []
    for d in filtered_llm:
        nd = dict(d)
        if "start" in nd and "start_sec" not in nd:
            nd["start_sec"] = nd.pop("start")
        if "end" in nd and "end_sec" not in nd:
            nd["end_sec"] = nd.pop("end")
        nd.setdefault("source", "llm")
        normalized_llm.append(nd)

    merged = trigger_decisions + normalized_llm
    merged.sort(key=lambda x: x.get("start_sec", 0.0))

    logger.info(
        f"Merged {len(trigger_decisions)} trigger decisions + "
        f"{len(normalized_llm)} LLM decisions = {len(merged)} total decisions."
    )
    return merged
