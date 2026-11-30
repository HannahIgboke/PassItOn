"""AI provider wrapper: Google Gemini first, with backup models, then Groq as a last resort.

Order for every call:
  GEMINI_MODEL -> each of GEMINI_BACKUP_MODELS -> Groq (if GROQ_API_KEY is set)
A model is skipped when it errors (retired model 404, quota 429, overload 503) or times out.
"""
from __future__ import annotations

import base64
import json
import logging
import re
from functools import lru_cache

import httpx
from pydantic import BaseModel

from ..config import settings

log = logging.getLogger(__name__)

GROQ_URL = "https://api.groq.com/openai/v1"


class AIUnavailable(RuntimeError):
    pass


_BROKEN: set[str] = set()          # models that answered "not found / retired" this run: skipped from then on


def _version_key(name: str) -> tuple:
    nums = [int(x) for x in re.findall(r"\d+", name.split("/")[-1])[:3]]
    return tuple(nums) + (0,) * (3 - len(nums))


@lru_cache(maxsize=1)
def available_models() -> tuple[str, ...]:
    """Text models this API key can actually call (asks Google once). Empty if the list can't be fetched."""
    if not settings.gemini_api_key:
        return ()
    try:
        names = []
        for m in _client(15).models.list():
            actions = getattr(m, "supported_actions", None) or []
            name = (m.name or "").removeprefix("models/")
            if "generateContent" in actions and "gemini" in name and not re.search(
                    r"tts|image|live|audio|embedding|vision|thinking-exp|learnlm|robotics|computer", name):
                names.append(name)
        return tuple(names)
    except Exception as exc:
        log.warning("Couldn't list Gemini models: %s", str(exc)[:200])
        return ()


def gemini_models() -> list[str]:
    """Models to try, in order: the configured ones this key can use, then the best others it can use
    (newest flash-lite, then newest flash, stable before preview). Retired models are skipped automatically."""
    configured = [m for m in [settings.gemini_model, *settings.gemini_backup_models] if m]
    avail = available_models()
    if avail:
        chain = [m for m in configured if m in avail or m.endswith("-latest")]
        def rank(n: str):
            return ("preview" in n or "exp" in n, 0 if "flash-lite" in n else 1 if "flash" in n else 2,
                    tuple(-x for x in _version_key(n)))
        chain += sorted((m for m in avail if "flash" in m), key=rank)
    else:
        chain = configured
    seen, out = set(), []
    for m in chain:
        if m not in seen and m not in _BROKEN:
            seen.add(m)
            out.append(m)
    return out[:6]


def _note_failure(model: str, exc: Exception) -> None:
    text = str(exc)
    if "404" in text or "NOT_FOUND" in text or "no longer available" in text:
        _BROKEN.add(model)


@lru_cache(maxsize=4)
def _client(timeout_s: int):
    if not settings.gemini_api_key:
        raise AIUnavailable("GEMINI_API_KEY is not set. Add it to your .env file.")
    from google import genai
    from google.genai import types

    return genai.Client(api_key=settings.gemini_api_key, http_options=types.HttpOptions(timeout=timeout_s * 1000, api_version="v1beta"))


def _ensure_any_provider() -> None:
    if not settings.ai_enabled:
        raise AIUnavailable("No AI key set. Add GEMINI_API_KEY (or GROQ_API_KEY) to your .env file.")


# ---------------------------------------------------------------------------
# Structured output (list reading)
# ---------------------------------------------------------------------------
def generate_structured(prompt: str, schema: type[BaseModel], *, file_bytes: bytes | None = None,
                        mime_type: str | None = None, timeout_s: int | None = None) -> BaseModel:
    """JSON that matches `schema`, optionally reading an attached image/PDF. Tries every model in turn."""
    _ensure_any_provider()
    errors: list[str] = []
    timeout_s = timeout_s or settings.gemini_list_timeout_s
    if settings.gemini_api_key:
        from google.genai import types

        contents: list = []
        if file_bytes is not None:
            contents.append(types.Part.from_bytes(data=file_bytes, mime_type=mime_type or "image/jpeg"))
        contents.append(prompt)
        for model in gemini_models():
            try:
                resp = _client(timeout_s).models.generate_content(
                    model=model, contents=contents,
                    config=types.GenerateContentConfig(response_mime_type="application/json",
                                                       response_schema=schema, temperature=0))
                out = resp.parsed if resp.parsed is not None else schema.model_validate_json(resp.text or "{}")
                log.info("AI structured output from %s", model)
                return out  # type: ignore[return-value]
            except Exception as exc:  # retired model, quota, timeout, bad JSON: try the next one
                log.warning("Gemini model %s failed: %s", model, str(exc)[:200])
                _note_failure(model, exc)
                errors.append(f"{model}: {str(exc)[:120]}")
    if settings.groq_api_key and (file_bytes is None or (mime_type or "").startswith("image/")):
        try:
            return _groq_structured(prompt, schema, file_bytes, mime_type, timeout_s)
        except Exception as exc:
            log.warning("Groq failed: %s", str(exc)[:200])
            errors.append(f"groq: {str(exc)[:120]}")
    raise RuntimeError(_summary(errors))


def _summary(errors: list[str]) -> str:
    """One readable line: which models were tried and why each failed (key problems first)."""
    if not errors:
        return "No AI model is configured."
    def why(e: str) -> str:
        m, _, rest = e.partition(": ")
        r = ("not available to this key" if re.search(r"404|NOT_FOUND|no longer available", rest) else
             "key rejected" if re.search(r"401|403|API key|PERMISSION", rest, re.I) else
             "over quota" if re.search(r"429|RESOURCE_EXHAUSTED|quota", rest, re.I) else
             "timed out" if re.search(r"timed? ?out|deadline", rest, re.I) else rest[:80])
        return f"{m} ({r})"
    return "All AI models failed: " + "; ".join(why(e) for e in errors[:6]) + ". Run: python scripts/check_ai.py"


def _groq_structured(prompt: str, schema: type[BaseModel], file_bytes, mime_type, timeout_s) -> BaseModel:
    schema_text = json.dumps(schema.model_json_schema())
    content: list | str = prompt + f"\n\nReturn ONLY JSON matching this JSON schema:\n{schema_text}"
    model = settings.groq_model
    if file_bytes is not None:
        model = settings.groq_vision_model
        url = f"data:{mime_type or 'image/jpeg'};base64,{base64.b64encode(file_bytes).decode()}"
        content = [{"type": "text", "text": content}, {"type": "image_url", "image_url": {"url": url}}]
    r = httpx.post(f"{GROQ_URL}/chat/completions", timeout=timeout_s,
                   headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                   json={"model": model, "temperature": 0, "response_format": {"type": "json_object"},
                         "messages": [{"role": "user", "content": content}]})
    r.raise_for_status()
    log.info("AI structured output from groq:%s", model)
    return schema.model_validate_json(r.json()["choices"][0]["message"]["content"])


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------
def chat(system: str, history: list[dict], *, audio: bytes | None = None, audio_mime: str = "audio/webm",
         timeout_s: int | None = None) -> dict:
    """Answer the last user turn. `history` is [{"role": "user"|"assistant", "text": ...}].
    With `audio`, the last user turn is a voice note: Gemini hears it directly; Groq transcribes it first.
    Returns {"reply", "heard", "model"}."""
    _ensure_any_provider()
    timeout_s = timeout_s or settings.gemini_timeout_s
    errors: list[str] = []
    if settings.gemini_api_key:
        from google.genai import types

        contents = []
        for turn in history:
            contents.append(types.Content(role="user" if turn["role"] == "user" else "model",
                                          parts=[types.Part.from_text(text=turn["text"])]))
        if audio is not None:
            contents.append(types.Content(role="user", parts=[
                types.Part.from_bytes(data=audio, mime_type=audio_mime),
                types.Part.from_text(text="(Voice note. First line of your answer: 'HEARD: <exact words you heard>'. "
                                          "Then answer.)")]))
        for model in gemini_models():
            try:
                resp = _client(timeout_s).models.generate_content(
                    model=model, contents=contents,
                    config=types.GenerateContentConfig(system_instruction=system, temperature=0.4,
                                                       max_output_tokens=700))
                text = (resp.text or "").strip()
                heard = ""
                if audio is not None and text.upper().startswith("HEARD:"):
                    first, _, rest = text.partition("\n")
                    heard, text = first[6:].strip(), rest.strip()
                return {"reply": text, "heard": heard, "model": model}
            except Exception as exc:
                log.warning("Gemini chat %s failed: %s", model, str(exc)[:200])
                _note_failure(model, exc)
                errors.append(f"{model}: {str(exc)[:120]}")
    if settings.groq_api_key:
        try:
            heard = transcribe_groq(audio, audio_mime, timeout_s) if audio is not None else ""
            msgs = [{"role": "system", "content": system}]
            msgs += [{"role": t["role"], "content": t["text"]} for t in history]
            if heard:
                msgs.append({"role": "user", "content": heard})
            r = httpx.post(f"{GROQ_URL}/chat/completions", timeout=timeout_s,
                           headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                           json={"model": settings.groq_model, "temperature": 0.4, "max_tokens": 700,
                                 "messages": msgs})
            r.raise_for_status()
            return {"reply": r.json()["choices"][0]["message"]["content"].strip(), "heard": heard,
                    "model": f"groq:{settings.groq_model}"}
        except Exception as exc:
            errors.append(f"groq: {str(exc)[:120]}")
    raise RuntimeError(_summary(errors))


def transcribe_groq(audio: bytes, mime: str, timeout_s: int) -> str:
    ext = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/mpeg": "mp3", "audio/wav": "wav"}
    r = httpx.post(f"{GROQ_URL}/audio/transcriptions", timeout=timeout_s,
                   headers={"Authorization": f"Bearer {settings.groq_api_key}"},
                   data={"model": settings.groq_stt_model},
                   files={"file": (f"voice.{ext.get(mime.split(';')[0], 'webm')}", audio, mime)})
    r.raise_for_status()
    return r.json().get("text", "").strip()


# ---------------------------------------------------------------------------
# Embeddings (optional re-ranking in the matcher)
# ---------------------------------------------------------------------------
def embed(texts: list[str]) -> list[list[float]]:
    from google.genai import types

    resp = _client(settings.gemini_timeout_s).models.embed_content(
        model=settings.gemini_embed_model, contents=texts,
        config=types.EmbedContentConfig(task_type="SEMANTIC_SIMILARITY"))
    return [e.values for e in resp.embeddings]
