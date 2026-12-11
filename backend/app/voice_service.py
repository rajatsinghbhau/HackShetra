"""Free Kannada & English Voice Service (edge-tts + Groq Whisper + Web Speech fallback).

- Text-to-Speech: edge-tts ('kn-IN-SapnaNeural' for Kannada, 'en-IN-NeerjaNeural' for English)
  requiring zero API keys, falling back cleanly to browser Web Speech if offline.
- Speech-to-Text: Groq Whisper ('whisper-large-v3-turbo') using the configured AI_API_KEY
  when audio is uploaded from browsers without Web Speech Recognition.
"""

from __future__ import annotations

import base64

import httpx

from .config import get_settings


EDGE_VOICES = {
    "kn": "kn-IN-SapnaNeural",
    "en": "en-IN-NeerjaNeural",
}


async def synthesize_speech(text: str, language: str = "kn") -> dict:
    """Generate Kannada/English MP3 audio via edge-tts, or return browser fallback instruction."""
    s = get_settings()
    lang_code = "kn" if language == "kn" else "en"

    if s.voice_provider == "edge_tts":
        try:
            import edge_tts

            voice = EDGE_VOICES[lang_code]
            communicate = edge_tts.Communicate(text, voice)
            audio_chunks = bytearray()
            async for chunk in communicate.stream():
                if chunk.get("type") == "audio" and chunk.get("data"):
                    audio_chunks.extend(chunk["data"])

            if audio_chunks:
                return {
                    "provider": "edge_tts",
                    "voice": voice,
                    "language": lang_code,
                    "text": text,
                    "mode": "edge_tts_mp3",
                    "audio_base64": base64.b64encode(bytes(audio_chunks)).decode("ascii"),
                    "mime_type": "audio/mpeg",
                    "locale": "kn-IN" if lang_code == "kn" else "en-IN",
                }
        except Exception:
            pass

    return {
        "provider": s.voice_provider,
        "language": lang_code,
        "text": text,
        "mode": "browser_web_speech_fallback",
        "audio_base64": None,
        "mime_type": None,
        "locale": "kn-IN" if lang_code == "kn" else "en-IN",
    }


async def transcribe_speech(
    audio_bytes: bytes,
    filename: str = "voice.webm",
    content_type: str = "audio/webm",
    language: str = "kn",
) -> dict:
    """Transcribe farmer audio via Groq Whisper (whisper-large-v3-turbo)."""
    s = get_settings()
    lang_code = "kn" if language == "kn" else "en"

    if s.ai_api_key and "groq.com" in s.ai_base_url:
        try:
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    f"{s.ai_base_url.rstrip('/')}/audio/transcriptions",
                    headers={"Authorization": f"Bearer {s.ai_api_key}"},
                    files={"file": (filename, audio_bytes, content_type)},
                    data={"model": "whisper-large-v3-turbo", "language": lang_code},
                )
                resp.raise_for_status()
                transcript = resp.json().get("text", "").strip()
                return {
                    "provider": "groq-whisper-large-v3-turbo",
                    "transcript": transcript,
                    "language": lang_code,
                }
        except Exception:
            pass

    return {
        "provider": s.voice_provider,
        "transcript": "",
        "language": lang_code,
        "fallback_required": True,
    }

