"""Gemini LLM provider using the official google-genai SDK with schema constraints."""

import time
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from ipo_pipeline.llm.base import LLMProvider, LLMResponse
from ipo_pipeline.llm.config import LLMConfig
from ipo_pipeline.llm.errors import InvalidOutputError, RateLimitError, TimeoutError

T = TypeVar("T", bound=BaseModel)


class GeminiProvider(LLMProvider):
    """Adapter for Google Gemini using the google-genai SDK with strict JSON schema output."""

    def __init__(self, config: LLMConfig | None = None) -> None:
        self.config = config or LLMConfig.from_env()
        self.api_key = self.config.api_key
        self.model_name = self.config.model_name
        self.max_retries = self.config.max_retries

    def generate_structured(
        self,
        prompt: str,
        input_text: str,
        response_model: type[T],
        temperature: float = 0.0,
    ) -> LLMResponse[T]:
        """Call Gemini model with schema-constrained JSON output and exponential backoff retry."""
        if not self.api_key:
            raise ValueError(
                "Gemini API key is not configured. Set LLM_API_KEY in .env or environment."
            )

        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.api_key)

        # Build GenerateContentConfig using Pydantic model directly as response_schema
        gen_config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=response_model,
            temperature=temperature,
        )

        combined_contents = (
            f"SYSTEM / EXTRACTION INSTRUCTIONS:\n{prompt}\n\n"
            f"UNTRUSTED DOCUMENT DATA:\n{input_text}"
        )

        last_exception: Exception | None = None
        delay = 1.0

        for attempt in range(1, self.max_retries + 1):
            start_time = time.perf_counter()
            try:
                response = client.models.generate_content(
                    model=self.model_name,
                    contents=combined_contents,
                    config=gen_config,
                )
                latency = time.perf_counter() - start_time

                raw_text = response.text or "{}"

                try:
                    parsed_content = response_model.model_validate_json(raw_text)
                except ValidationError as ve:
                    raise InvalidOutputError(
                        f"Model output failed Pydantic schema validation: {ve}"
                    ) from ve

                # Extract token counts if available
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
                    model_name=self.model_name,
                )

            except InvalidOutputError:
                # Do not retry schema validation failure without modified prompt/repair
                raise

            except Exception as e:
                last_exception = e
                err_str = str(e).lower()

                # Categorize errors
                if (
                    "429" in err_str
                    or "quota" in err_str
                    or "rate" in err_str
                    or "503" in err_str
                    or "timeout" in err_str
                    or "deadline" in err_str
                ):
                    is_transient = True
                else:
                    is_transient = False

                # If daily quota limit exceeded, fail immediately without burning retries
                if "per day limit exceeded" in err_str or "requests per day" in err_str:
                    raise RateLimitError(f"Gemini API daily quota exceeded: {e}") from e

                if is_transient and attempt < self.max_retries:
                    sleep_time = (
                        max(delay, 5.0)
                        if ("429" in err_str or "503" in err_str or "quota" in err_str)
                        else delay
                    )
                    time.sleep(sleep_time)
                    delay = max(delay * 2.0, 10.0)
                    continue

                if "429" in err_str or "quota" in err_str:
                    raise RateLimitError(
                        f"Gemini API rate limit or quota exceeded: {e}"
                    ) from e
                if "timeout" in err_str or "deadline" in err_str:
                    raise TimeoutError(f"Gemini API request timed out: {e}") from e

                raise

        raise last_exception or RuntimeError("Gemini generation failed after retries")
