import json
import logging
from typing import Dict, Any, List
from pipeline.models import Project
from pipeline.firestore_client import update_progress, get_style_profile
from pipeline.utils.llm_client import call_llm

logger = logging.getLogger("ai_editor")

METADATA_SYSTEM_PROMPT = """You are an expert content marketer and YouTube SEO specialist for an educational coding channel.
Analyze the provided transcript timeline and style profile to generate YouTube video metadata.

You must output a JSON object with exactly these four keys:
1. "titles": An array of exactly 3 different title options matching the style profile preferences (avoid clickbait words, keep under 70 chars).
2. "description": A conversational description explaining what viewers will learn in the video.
3. "hashtags": An array of 15 to 20 relevant hashtags.
4. "chapters": An array of chapter markers, each with "timestamp" (format MM:SS or HH:MM:SS) and "title" keys.
   - The first chapter MUST start at 00:00.
   - Space chapters out so there are at least 3 minutes (180 seconds) between consecutive markers.
   - Align chapter names with the major topic shifts in the transcript.

Format the output strictly as a JSON object, and do not wrap it in markdown code blocks.
"""

def metadata_generation(
    project: Project,
    config: Any,
    transcription_output: Dict[str, Any],
    db: Any
) -> Dict[str, Any]:
    """Metadata generation stage: condenses the transcript into 1-minute blocks and generates SEO metadata."""
    update_progress(db, project.id, 'metadata_generation', 0.0, "Starting metadata generation...")
    
    segments = transcription_output.get('segments', [])
    if not segments:
        logger.warning("No segments available for metadata generation. Using defaults.")
        return get_default_metadata()
        
    # 1. Compress transcript into 1-minute blocks for token efficiency and clean timeline scanning
    compressed_lines = []
    current_minute = -1
    current_text = []
    
    for seg in segments:
        start_time = float(seg['start'])
        minute = int(start_time / 60)
        
        if minute != current_minute:
            if current_text:
                h = current_minute // 60
                m = current_minute % 60
                time_str = f"{h:02d}:{m:02d}:00" if h > 0 else f"{m:02d}:00"
                compressed_lines.append(f"[{time_str}] {' '.join(current_text)}")
            current_minute = minute
            current_text = [seg.get('text', '')]
        else:
            current_text.append(seg.get('text', ''))
            
    if current_text:
        h = current_minute // 60
        m = current_minute % 60
        time_str = f"{h:02d}:{m:02d}:00" if h > 0 else f"{m:02d}:00"
        compressed_lines.append(f"[{time_str}] {' '.join(current_text)}")
        
    timeline_summary = "\n".join(compressed_lines)
    
    # Load style profile settings
    style_profile = get_style_profile(db)
    profile_data = {
        'titles': style_profile.titles,
        'descriptions': style_profile.descriptions,
        'hashtags': style_profile.hashtags
    }
    
    # 2. Invoke LLM to generate metadata
    user_prompt = f"Style Profile Preferences:\n{json.dumps(profile_data, indent=2)}\n\nTranscript Timeline Summary:\n{timeline_summary}"
    
    try:
        result = call_llm(METADATA_SYSTEM_PROMPT, user_prompt, config)
        
        # Verify the structure has what we need
        titles = result.get('titles', [])
        description = result.get('description', '')
        hashtags = result.get('hashtags', [])
        chapters = result.get('chapters', [])
        
        # Enforce basic validation and defaults on returned values
        if not titles:
            titles = [f"Building {project.name}", f"How to Code {project.name}", f"Introduction to {project.name}"]
        if not description:
            description = "An educational coding walkthrough video."
        if not hashtags:
            hashtags = ["#programming", "#coding", f"#{project.name.replace(' ', '')}"]
        if not chapters:
            chapters = [{"timestamp": "00:00", "title": "Introduction"}]
            
        output = {
            'titles': titles[:3],
            'description': description,
            'hashtags': hashtags,
            'chapters': chapters
        }
    except Exception as e:
        logger.error(f"Failed to generate metadata via LLM: {e}. Using defaults.")
        output = get_default_metadata(project.name)
        
    update_progress(db, project.id, 'metadata_generation', 100.0, "Metadata generation complete.")
    return output

def get_default_metadata(project_name: str = "Project") -> Dict[str, Any]:
    """Returns default fallback metadata structures."""
    return {
        'titles': [
            f"Building {project_name} - Step by Step",
            f"Let's Code {project_name}",
            f"Why I Built {project_name}"
        ],
        'description': f"A comprehensive coding walkthrough showing how to build {project_name}. In this tutorial, we set up the environment, code the core logic, and review the project.",
        'hashtags': ["#programming", "#coding", "#softwaredevelopment", "#tutorial"],
        'chapters': [
            {"timestamp": "00:00", "title": "Introduction"},
            {"timestamp": "03:00", "title": "Core Implementation"},
            {"timestamp": "08:00", "title": "Testing and Review"}
        ]
    }
