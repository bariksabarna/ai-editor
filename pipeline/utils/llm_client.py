import os
import json
import logging
from typing import Any, Dict, Optional
from pipeline.email_sender import get_secret
from pipeline.utils.retry import LLMUnavailable

logger = logging.getLogger("ai_editor")

def call_groq(system_prompt: str, user_prompt: str, config: Any) -> str:
    """Invokes the Groq API using primary model and returns raw JSON response."""
    key = get_secret('GROQ_API_KEY')
    if not key:
        raise ValueError("GROQ_API_KEY is empty/unset.")
    
    from groq import Groq
    client = Groq(api_key=key)
    
    model_name = getattr(config, 'llm_primary_model', 'llama-3.1-70b-versatile')
    temp = getattr(config, 'llm_temperature', 0.1)
    max_t = getattr(config, 'llm_max_tokens', 4096)
    
    logger.info(f"Calling Groq API using model '{model_name}'...")
    response = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        temperature=temp,
        max_tokens=max_t,
        response_format={"type": "json_object"}
    )
    return response.choices[0].message.content

def call_gemini(system_prompt: str, user_prompt: str, config: Any) -> str:
    """Invokes the Google Gemini API using fallback model and returns raw JSON response."""
    key = get_secret('GEMINI_API_KEY')
    if not key:
        raise ValueError("GEMINI_API_KEY is empty/unset.")
    
    import google.generativeai as genai
    genai.configure(api_key=key)
    
    model_name = getattr(config, 'llm_fallback_model', 'gemini-1.5-flash')
    temp = getattr(config, 'llm_temperature', 0.1)
    max_t = getattr(config, 'llm_max_tokens', 4096)
    
    logger.info(f"Calling Gemini API fallback using model '{model_name}'...")
    
    model = genai.GenerativeModel(
        model_name=model_name,
        system_instruction=system_prompt,
        generation_config={
            "response_mime_type": "application/json",
            "temperature": temp,
            "max_output_tokens": max_t,
        }
    )
    response = model.generate_content(user_prompt)
    return response.text

def call_llm(system_prompt: str, user_prompt: str, config: Any) -> Dict[str, Any]:
    """Tries Groq API first, falls back to Gemini API, parses JSON response."""
    # Attempt Groq
    try:
        raw_resp = call_groq(system_prompt, user_prompt, config)
        return json.loads(raw_resp)
    except Exception as groq_err:
        logger.warning(f"Groq API call failed: {groq_err}. Trying Gemini fallback...")
        
        # Attempt Gemini fallback
        try:
            raw_resp = call_gemini(system_prompt, user_prompt, config)
            return json.loads(raw_resp)
        except Exception as gemini_err:
            logger.error(f"Gemini API fallback failed: {gemini_err}.")
            # Both failed
            raise LLMUnavailable(f"Both Groq and Gemini API calls failed. Groq: {groq_err}, Gemini: {gemini_err}")
