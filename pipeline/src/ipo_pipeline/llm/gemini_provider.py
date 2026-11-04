"""Gemini LLM provider using the official google-genai SDK with schema constraints and intelligent fallback."""

import contextlib
import logging
import re
import time
from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from ipo_pipeline.llm.base import LLMProvider, LLMResponse
from ipo_pipeline.llm.config import LLMConfig
from ipo_pipeline.llm.errors import InvalidOutputError, RateLimitError

logger = logging.getLogger(__name__)

T = TypeVar("T", bound=BaseModel)


class GeminiProvider(LLMProvider):
    """Adapter for Google Gemini with strict schema output, exponential backoff, and model fallback."""

    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig.from_env()
        self.api_key = self.config.api_key
        self.model_name = self.config.model_name
        self.fallback_model_name = self.config.fallback_model_name
        self.max_retries = self.config.max_retries
        self.base_retry_delay = getattr(self.config, "base_retry_delay", 1.0)
        self.max_retry_delay = getattr(self.config, "max_retry_delay", 30.0)

    def _is_transient_error(self, exc: Exception) -> tuple[bool, float | None]:
        """Determine if an error is transient (503, 429, 500, 502, 504, timeout)
        and extract Retry-After duration in seconds if available.

        Returns (is_transient, retry_after_seconds).
        """
        code = getattr(exc, "code", None)
        err_str = str(exc).lower()

        # 1. Non-transient errors: Authentication and client-side invalid requests
        if code in (400, 401, 403):
            return False, None

        if any(
            auth_token in err_str
            for auth_token in [
                "401",
                "403",
                "unauthenticated",
                "permission_denied",
                "permission denied",
                "invalid api key",
                "api_key_invalid",
                "api key not valid",
            ]
        ):
            return False, None

        if any(
            bad_req_token in err_str
            for bad_req_token in [
                "400",
                "invalid_argument",
                "invalid argument",
                "bad request",
                "malformed",
            ]
        ):
            return False, None

        # Daily quota limit exceeded should not burn retries or trigger endless fallbacks
        if "per day limit exceeded" in err_str or "requests per day" in err_str:
            return False, None

        # 2. Check for transient error indicators
        is_transient = False
        if code in (429, 500, 502, 503, 504) or any(
            transient_token in err_str
            for transient_token in [
                "429",
                "500",
                "502",
                "503",
                "504",
                "resource_exhausted",
                "resource exhausted",
                "rate limit",
                "quota",
                "unavailable",
                "service unavailable",
                "overloaded",
                "deadline exceeded",
                "timed out",
                "timeout",
                "connection error",
                "connection reset",
            ]
        ):
            is_transient = True

        if not is_transient:
            return False, None

        # 3. Extract Retry-After if available
        retry_after: float | None = None

        # From response headers if present
        resp = getattr(exc, "response", None)
        if resp and hasattr(resp, "headers"):
            retry_header = resp.headers.get("Retry-After") or resp.headers.get(
                "retry-after"
            )
            if retry_header:
                with contextlib.suppress(ValueError):
                    retry_after = float(retry_header)

        # From google.rpc.RetryInfo in exc.details if present
        details = getattr(exc, "details", None)
        if details and isinstance(details, list):
            for d in details:
                if isinstance(d, dict) and "retryDelay" in d:
                    raw_delay = str(d["retryDelay"]).rstrip("s")
                    try:
                        retry_after = float(raw_delay)
                        break
                    except ValueError:
                        pass

        # From attribute on exception if present
        if retry_after is None and hasattr(exc, "retry_after"):
            with contextlib.suppress(ValueError, TypeError):
                retry_after = float(exc.retry_after)

        # From regex in message
        if retry_after is None:
            match = re.search(r"retry[- ]after[:\s]+(\d+(?:\.\d+)?)", err_str)
            if not match:
                match = re.search(r"try again in (\d+(?:\.\d+)?)\s*s", err_str)
            if not match:
                match = re.search(r"wait (\d+(?:\.\d+)?)\s*s", err_str)
            if match:
                with contextlib.suppress(ValueError):
                    retry_after = float(match.group(1))

        return True, retry_after

    def _invoke_single_model(
        self,
        client: Any,
        model_name: str,
        combined_contents: str,
        gen_config: Any,
        response_model: type[T],
    ) -> LLMResponse[T]:
        """Invoke a specific model with exponential backoff for transient errors.

        Raises the last exception if all retries are exhausted or on non-transient error.
        """
        delay = self.base_retry_delay
        retries_attempted = 0
        last_exception: Exception | None = None

        for attempt in range(1, self.max_retries + 1):
            start_time = time.perf_counter()
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=combined_contents,
                    config=gen_config,
                )
                latency = time.perf_counter() - start_time
                raw_text = response.text or "{}"

                try:
                    parsed_content = response_model.model_validate_json(raw_text)
                except ValidationError as ve:
                    raise InvalidOutputError(
                        f"Model '{model_name}' output failed Pydantic schema validation: {ve}"
                    ) from ve

                input_tokens = 0
                output_tokens = 0
                if hasattr(response, "usage_metadata") and response.usage_metadata:
                    input_tokens = (
                        getattr(response.usage_metadata, "prompt_token_count", 0) or 0
                    )
                    output_tokens = (
                        getattr(response.usage_metadata, "candidates_token_count", 0)
                        or 0
                    )

                return LLMResponse[T](
                    content=parsed_content,
                    raw_text=raw_text,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    latency_seconds=round(latency, 3),
                    model_name=model_name,
                    retries_attempted=retries_attempted,
                )

            except InvalidOutputError:
                # Schema validation failure: do not retry without prompt repair
                raise

            except Exception as e:
                last_exception = e
                is_transient, retry_after = self._is_transient_error(e)

                # Non-transient errors (auth, bad request, daily quota limit) fail immediately
                if not is_transient:
                    err_str = str(e).lower()
                    if (
                        "per day limit exceeded" in err_str
                        or "requests per day" in err_str
                    ):
                        raise RateLimitError(
                            f"Gemini API daily quota exceeded: {e}"
                        ) from e
                    raise

                retries_attempted += 1

                # If retries remain on this model, back off and retry
                if attempt < self.max_retries:
                    sleep_time = (
                        retry_after
                        if retry_after is not None
                        else min(
                            max(
                                delay,
                                2.0 if ("429" in str(e) or "503" in str(e)) else delay,
                            ),
                            self.max_retry_delay,
                        )
                    )
                    logger.warning(
                        f"Model '{model_name}' encountered transient error on attempt {attempt}/{self.max_retries}: {e}. "
                        f"Backing off for {sleep_time:.2f}s before retry."
                    )
                    time.sleep(sleep_time)
                    delay = min(delay * 2.0, self.max_retry_delay)
                    continue

                logger.warning(
                    f"Model '{model_name}' exhausted all {self.max_retries} retries with transient error: {e}"
                )
                break

        raise last_exception or RuntimeError(
            f"Model '{model_name}' failed after {self.max_retries} retries"
        )

    def generate_structured(
        self,
        prompt: str,
        input_text: str,
        response_model: type[T],
        temperature: float = 0.0,
    ) -> LLMResponse[T]:
        """Generate structured output adhering strictly to response_model.

        Attempts primary model (Gemini 3.6 Flash) with exponential backoff.
        On transient failure after exhausting retries, falls back to Gemini 3.5 Flash.
        Does not fallback on authentication errors, invalid requests, or malformed input.
        """
        if not self.api_key:
            raise ValueError(
                "Gemini API key is not configured. Set LLM_API_KEY in .env or environment."
            )

        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.api_key)

        gen_config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=response_model,
            temperature=temperature,
        )

        combined_contents = (
            f"SYSTEM / EXTRACTION INSTRUCTIONS:\n{prompt}\n\n"
            f"UNTRUSTED DOCUMENT DATA:\n{input_text}"
        )

        primary_model = self.model_name
        fallback_model = self.fallback_model_name
        primary_exc_msg = ""

        # 1. Attempt Primary Model (Gemini 3.6 Flash)
        try:
            resp = self._invoke_single_model(
                client=client,
                model_name=primary_model,
                combined_contents=combined_contents,
                gen_config=gen_config,
                response_model=response_model,
            )
            resp.was_fallback = False
            return resp

        except Exception as primary_exc:
            primary_exc_msg = str(primary_exc)
            is_transient, _ = self._is_transient_error(primary_exc)

            # If not transient or no distinct fallback model configured, raise immediately
            if (
                not is_transient
                or not fallback_model
                or fallback_model == primary_model
            ):
                raise

            logger.warning(
                f"Primary model '{primary_model}' exhausted retries with transient error: {primary_exc_msg}. "
                f"Switching to fallback model '{fallback_model}'..."
            )

        # 2. Attempt Fallback Model (Gemini 3.5 Flash)
        try:
            resp = self._invoke_single_model(
                client=client,
                model_name=fallback_model,
                combined_contents=combined_contents,
                gen_config=gen_config,
                response_model=response_model,
            )
            resp.was_fallback = True
            resp.fallback_reason = f"Primary model '{primary_model}' exhausted retries with transient error: {primary_exc_msg}"
            logger.info(
                f"Fallback model '{fallback_model}' successfully generated structured output."
            )
            return resp

        except Exception as fallback_exc:
            logger.error(
                f"Both primary model '{primary_model}' and fallback model '{fallback_model}' failed. "
                f"Primary error: {primary_exc_msg} | Fallback error: {fallback_exc}"
            )
            raise fallback_exc
