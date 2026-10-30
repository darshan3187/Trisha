"""Mock LLM provider for deterministic offline unit tests."""

from collections.abc import Callable
from typing import Any, TypeVar

from pydantic import BaseModel

from ipo_pipeline.llm.base import LLMProvider, LLMResponse
from ipo_pipeline.llm.errors import InvalidOutputError

T = TypeVar("T", bound=BaseModel)


class MockLLMProvider(LLMProvider):
    """Deterministic mock provider that produces canned Pydantic model outputs or simulates failures."""

    def __init__(
        self,
        canned_responses: dict[Any, Any] | None = None,
        generator_fn: Callable[[str, str, type[Any]], BaseModel] | None = None,
        failure_sequence: list[Exception] | None = None,
        latency_seconds: float = 0.01,
        input_tokens: int = 150,
        output_tokens: int = 50,
        model_name: str = "mock-model-v1",
    ) -> None:
        self.canned_responses = canned_responses or {}
        self.generator_fn = generator_fn
        self.failure_sequence = list(failure_sequence) if failure_sequence else []
        self.latency_seconds = latency_seconds
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
        self.model_name = model_name
        self.call_count = 0
        self.last_prompt: str | None = None
        self.last_input_text: str | None = None

    def generate_structured(
        self,
        prompt: str,
        input_text: str,
        response_model: type[T],
        temperature: float = 0.0,
    ) -> LLMResponse[T]:
        """Produce a canned or generated response model, simulating any queued failures."""
        self.call_count += 1
        self.last_prompt = prompt
        self.last_input_text = input_text
        self.last_temperature = temperature

        # If a failure is queued, pop and raise it
        if self.failure_sequence:
            err = self.failure_sequence.pop(0)
            raise err

        if self.generator_fn:
            obj = self.generator_fn(prompt, input_text, response_model)
            if not isinstance(obj, response_model):
                raise InvalidOutputError(
                    f"Generator returned {type(obj)} instead of expected {response_model}"
                )
            content = obj
        elif response_model in self.canned_responses:
            content = self.canned_responses[response_model]
        else:
            # Construct empty or default instance
            try:
                content = response_model()
            except Exception as e:
                raise InvalidOutputError(
                    f"Could not instantiate default mock for {response_model}: {e}"
                ) from e

        return LLMResponse[T](
            content=content,
            raw_text=content.model_dump_json(),
            input_tokens=self.input_tokens,
            output_tokens=self.output_tokens,
            latency_seconds=self.latency_seconds,
            model_name=self.model_name,
        )
