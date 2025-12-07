"""AI provider adapters: Gemini (live), Ollama (local) and a deterministic mock.

All providers expose the same small interface so the RAG pipeline never depends on
a specific vendor SDK.
"""

import hashlib
import json
import logging
import math
import re
import time
from collections.abc import Callable
from typing import Literal, Protocol, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import ProviderName, get_settings

logger = logging.getLogger("documind.providers")

T = TypeVar("T", bound=BaseModel)
EmbedTask = Literal["document", "query"]


class ProviderError(Exception):
    """A client-safe provider failure (never contains raw provider responses)."""

    def __init__(
        self,
        message: str,
        *,
        transient: bool = False,
        quota: bool = False,
        retry_after: float | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.transient = transient
        self.quota = quota
        self.retry_after = retry_after


class AIProvider(Protocol):
    name: str
    llm_model: str
    embedding_model: str

    def embed(self, texts: list[str], task: EmbedTask) -> list[list[float]]: ...

    def generate_json(
        self, system: str, prompt: str, schema: type[T], patient: bool = False
    ) -> T: ...


def l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vector))
    return [v / norm for v in vector] if norm else vector


MAX_QUOTA_WAIT_SECONDS = 65.0


def with_retries(
    fn: Callable[[], T], attempts: int = 3, base_delay: float = 1.5, quota_attempts: int = 0
) -> T:
    """Retry transient failures with exponential backoff (bounded).

    Rate-limit (quota) errors get `quota_attempts` extra retries that wait for the
    provider's suggested delay. Use this only for background work such as ingestion,
    never while a user is waiting for a chat answer.
    """
    attempt = 0
    quota_retries = 0
    while True:
        attempt += 1
        try:
            return fn()
        except ProviderError as exc:
            if exc.quota and quota_retries < quota_attempts:
                quota_retries += 1
                delay = min(exc.retry_after or 30.0, MAX_QUOTA_WAIT_SECONDS) + 1.0
                logger.warning("Provider rate limit reached, waiting %.0fs", delay)
                time.sleep(delay)
                continue
            if not exc.transient or attempt >= attempts:
                raise
            delay = base_delay * 2 ** (attempt - 1)
            logger.warning("Transient provider error, retrying in %.1fs", delay)
            time.sleep(delay)


def _retry_after_seconds(text: str) -> float | None:
    match = re.search(r"retryDelay['\"]?\s*:\s*['\"]?(\d+(?:\.\d+)?)s", text)
    return float(match.group(1)) if match else None


def _check_dimensions(vectors: list[list[float]]) -> list[list[float]]:
    expected = get_settings().embedding_dimensions
    for vector in vectors:
        if len(vector) != expected:
            raise ProviderError(
                f"The embedding model returned {len(vector)} dimensions but "
                f"EMBEDDING_DIMENSIONS is {expected}. Update the configuration and re-index."
            )
    return vectors


# --------------------------------------------------------------------------- Gemini


class GeminiProvider:
    name = "gemini"
    # Small batches keep each request well under free-tier tokens-per-minute limits.
    BATCH = 20

    def __init__(self) -> None:
        from google import genai
        from google.genai import types

        settings = get_settings()
        if not settings.gemini_api_key:
            raise ProviderError("GEMINI_API_KEY is not configured on the server.")
        self._types = types
        self._client = genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(timeout=int(settings.ai_timeout_seconds * 1000)),
        )
        self.llm_model = settings.resolved_llm_model
        self.embedding_model = settings.resolved_embedding_model
        self._dimensions = settings.embedding_dimensions

    def _call(self, fn: Callable[[], T], quota_attempts: int = 0) -> T:
        from google.genai import errors

        def wrapped() -> T:
            try:
                return fn()
            except errors.APIError as exc:
                code = getattr(exc, "code", None) or 0
                if code == 429:
                    raise ProviderError(
                        "The AI provider quota or rate limit was reached. Try again later "
                        "or use the sample demo.",
                        transient=True,
                        quota=True,
                        retry_after=_retry_after_seconds(str(exc)),
                    ) from exc
                if code >= 500:
                    raise ProviderError(
                        "The AI provider is temporarily unavailable.", transient=True
                    ) from exc
                logger.error("Gemini request rejected (status %s)", code)
                raise ProviderError("The AI provider rejected the request.") from exc
            except httpx.TimeoutException as exc:
                raise ProviderError("The AI provider timed out.", transient=True) from exc

        return with_retries(wrapped, quota_attempts=quota_attempts)

    def embed(self, texts: list[str], task: EmbedTask) -> list[list[float]]:
        task_type = "RETRIEVAL_DOCUMENT" if task == "document" else "RETRIEVAL_QUERY"
        vectors: list[list[float]] = []
        for start in range(0, len(texts), self.BATCH):
            batch = texts[start : start + self.BATCH]
            result = self._call(
                lambda batch=batch: self._client.models.embed_content(
                    model=self.embedding_model,
                    contents=batch,
                    config=self._types.EmbedContentConfig(
                        task_type=task_type, output_dimensionality=self._dimensions
                    ),
                ),
                # Document ingestion runs in the background, so it can wait out
                # per-minute limits; query embedding (user waiting) fails fast.
                quota_attempts=8 if task == "document" else 0,
            )
            # Truncated Gemini embeddings must be re-normalized for cosine similarity.
            vectors.extend(l2_normalize(list(e.values or [])) for e in result.embeddings or [])
        return _check_dimensions(vectors)

    def generate_json(self, system: str, prompt: str, schema: type[T], patient: bool = False) -> T:
        response = self._call(
            lambda: self._client.models.generate_content(
                model=self.llm_model,
                contents=prompt,
                config=self._types.GenerateContentConfig(
                    system_instruction=system,
                    temperature=0.2,
                    max_output_tokens=2048,
                    response_mime_type="application/json",
                    response_schema=schema,
                ),
            ),
            quota_attempts=4 if patient else 0,
        )
        return _parse_json(response.text or "", schema)


# --------------------------------------------------------------------------- Ollama


class OllamaProvider:
    name = "ollama"

    def __init__(self) -> None:
        settings = get_settings()
        self.llm_model = settings.resolved_llm_model
        self.embedding_model = settings.resolved_embedding_model
        self._client = httpx.Client(
            base_url=settings.ollama_base_url.rstrip("/"), timeout=settings.ai_timeout_seconds
        )

    def _post(self, path: str, payload: dict) -> dict:
        def call() -> dict:
            try:
                response = self._client.post(path, json=payload)
            except httpx.TimeoutException as exc:
                raise ProviderError("The local model timed out.", transient=True) from exc
            except httpx.HTTPError as exc:
                raise ProviderError(
                    "Could not reach Ollama. Check that it is running and OLLAMA_BASE_URL "
                    "is correct."
                ) from exc
            if response.status_code == 404:
                raise ProviderError(
                    "The configured Ollama model is not installed. Run `ollama pull <model>`."
                )
            if response.status_code >= 500:
                raise ProviderError("Ollama returned a server error.", transient=True)
            if response.status_code >= 400:
                raise ProviderError("Ollama rejected the request.")
            return response.json()

        return with_retries(call)

    def embed(self, texts: list[str], task: EmbedTask) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), 32):
            data = self._post(
                "/api/embed", {"model": self.embedding_model, "input": texts[start : start + 32]}
            )
            vectors.extend(l2_normalize(v) for v in data.get("embeddings", []))
        return _check_dimensions(vectors)

    def generate_json(self, system: str, prompt: str, schema: type[T], patient: bool = False) -> T:
        data = self._post(
            "/api/chat",
            {
                "model": self.llm_model,
                "stream": False,
                "format": schema.model_json_schema(),
                "options": {"temperature": 0.2},
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
            },
        )
        return _parse_json(data.get("message", {}).get("content", ""), schema)


# --------------------------------------------------------------------------- Mock


class MockProvider:
    """Deterministic offline provider: hashed bag-of-words embeddings and
    extractive answers. Used by tests and keyless development; not real AI."""

    name = "mock"

    def __init__(self) -> None:
        settings = get_settings()
        self.llm_model = settings.resolved_llm_model
        self.embedding_model = settings.resolved_embedding_model
        self._dimensions = settings.embedding_dimensions

    def embed(self, texts: list[str], task: EmbedTask) -> list[list[float]]:
        vectors = []
        for text in texts:
            vector = [0.0] * self._dimensions
            for token in re.findall(r"[a-z0-9]+", text.lower()):
                if len(token) < 3:
                    continue
                bucket = int(hashlib.md5(token.encode()).hexdigest(), 16) % self._dimensions
                vector[bucket] += 1.0
            vectors.append(l2_normalize(vector))
        return vectors

    def generate_json(self, system: str, prompt: str, schema: type[T], patient: bool = False) -> T:
        sources = re.findall(r'<source id="(S\d+)"[^>]*>\n(.*?)\n</source>', prompt, re.S)
        fields = schema.model_fields
        if "cited_source_ids" in fields:
            if not sources:
                return schema(answer="", cited_source_ids=[], insufficient_evidence=True)
            source_id, text = sources[0]
            sentence = re.split(r"(?<=[.!?])\s", text.strip())[0]
            return schema(
                answer=f"According to the document: {sentence}",
                cited_source_ids=[source_id],
                insufficient_evidence=False,
            )
        # Summary-style schema: extractive first sentences.
        body = re.sub(r"<[^>]+>", " ", prompt.split("DOCUMENT", 1)[-1])
        sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s", body) if len(s.strip()) > 30]
        return schema(summary=" ".join(sentences[:4]) or "No content to summarize.")


def _parse_json(text: str, schema: type[T]) -> T:
    try:
        return schema.model_validate(json.loads(text))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ProviderError("The AI provider returned an invalid response.") from exc


_PROVIDERS: dict[ProviderName, type] = {
    ProviderName.GEMINI: GeminiProvider,
    ProviderName.OLLAMA: OllamaProvider,
    ProviderName.MOCK: MockProvider,
}


def get_provider() -> AIProvider:
    provider = get_settings().provider
    if provider is None:
        raise ProviderError("AI features are disabled in demo mode.")
    return _PROVIDERS[provider]()
