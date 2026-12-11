"""Kannada & English Voice Service (edge-tts male voices + WordBoundary visemes + Groq Whisper).

- Text-to-Speech: edge-tts ('kn-IN-GaganNeural' for Kannada male assistant,
  'en-IN-PrabhatNeural' for Indian English male assistant) with WordBoundary
  timestamps mapped into phoneme/viseme cues for accurate lip-sync.
- Speech-to-Text: Groq Whisper ('whisper-large-v3-turbo') using the configured AI_API_KEY
  when audio is uploaded from browsers without Web Speech Recognition.
"""

from __future__ import annotations

import base64

import httpx

from .config import get_settings


EDGE_VOICES = {
    "kn": "kn-IN-GaganNeural",
    "en": "en-IN-PrabhatNeural",
}

_KN_BILABIALS = set("ಪಫಬಭಮ")
_KN_OPEN_AA = set("ಅಆಾ")
_KN_SPREAD_EE = set("ಇಈಎಏಐಿೀೆೇೈ")
_KN_ROUND_OO = set("ಉಊಒಓಔುೂೊೋೌ")


def word_to_visemes(word: str) -> list[str]:
    """Map a Kannada or English word into compact mouth viseme codes: MBP, AA, EE, OO, CON."""
    visemes: list[str] = []
    clean = (word or "").strip()
    if not clean:
        return ["REST"]

    for ch in clean:
        low = ch.lower()
        if ch in _KN_BILABIALS or low in {"m", "b", "p"}:
            code = "MBP"
        elif ch in _KN_OPEN_AA or low == "a":
            code = "AA"
        elif ch in _KN_SPREAD_EE or low in {"e", "i", "y"}:
            code = "EE"
        elif ch in _KN_ROUND_OO or low in {"o", "u", "w"}:
            code = "OO"
        elif ch.isalpha() or ("\u0c80" <= ch <= "\u0cff"):
            code = "CON"
        else:
            continue
        if not visemes or visemes[-1] != code:
            visemes.append(code)

    return visemes[:6] if visemes else ["CON"]


async def synthesize_speech(text: str, language: str = "kn") -> dict:
    """Generate Kannada/English MP3 audio via edge-tts + WordBoundary viseme timings."""
    s = get_settings()
    lang_code = "kn" if language == "kn" else "en"

    if s.voice_provider == "edge_tts":
        try:
            import edge_tts

            voice = EDGE_VOICES[lang_code]
            communicate = edge_tts.Communicate(text, voice, boundary="WordBoundary")
            audio_chunks = bytearray()
            word_timings: list[dict] = []

            async for chunk in communicate.stream():
                ctype = chunk.get("type")
                if ctype == "audio" and chunk.get("data"):
                    audio_chunks.extend(chunk["data"])
                elif ctype == "WordBoundary":
                    offset_ms = round(float(chunk.get("offset", 0)) / 10_000.0, 1)
                    duration_ms = round(float(chunk.get("duration", 0)) / 10_000.0, 1)
                    word_text = str(chunk.get("text") or "")
                    word_timings.append(
                        {
                            "text": word_text,
                            "offset_ms": offset_ms,
                            "duration_ms": duration_ms,
                            "visemes": word_to_visemes(word_text),
                        }
                    )

            if audio_chunks:
                return {
                    "provider": "edge_tts",
                    "voice": voice,
                    "language": lang_code,
                    "text": text,
                    "mode": "edge_tts_mp3",
                    "lip_sync_mode": "word_timestamp_viseme" if word_timings else "audio_amplitude_fallback",
                    "word_timings": word_timings,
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
        "lip_sync_mode": "estimated_speech_fallback",
        "word_timings": [],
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
                    data={
                        "model": "whisper-large-v3-turbo",
                        "prompt": "KrishiKavach farming query in Kannada or English: Coragen, Confidor, Mancozeb, Blitox, Saaf, Tomato, Chilli, Paddy, Potato.",
                    },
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

