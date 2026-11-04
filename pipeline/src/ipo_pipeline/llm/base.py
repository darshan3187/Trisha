"""Abstract base class and response models for provider-agnostic structured LLM interactions."""

from abc import ABC, abstractmethod
from typing import Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


class LLMResponse(BaseModel, Generic[T]):
    """Standardized structured response from an LLM provider."""

    content: T
    raw_text: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_seconds: float = 0.0
    model_name: str = ""
    was_fallback: bool = False
    fallback_reason: str | None = None
    retries_attempted: int = 0


class LLMProvider(ABC):
    """Abstract interface for LLM providers generating schema-constrained outputs."""

    @abstractmethod
    def generate_structured(
        self,
        prompt: str,
        input_text: str,
        response_model: type[T],
        temperature: float = 0.0,
    ) -> LLMResponse[T]:
        """Generate structured output adhering strictly to the provided Pydantic model.

        Parameters
        ----------
        prompt:
            System or task instructions.
        input_text:
            Untrusted document data context.
        response_model:
            Target Pydantic model class for constrained output.
        temperature:
            Sampling temperature (defaults to 0.0 for deterministic factual extraction).

        Returns
        -------
        LLMResponse containing validated Pydantic model instance and token metadata.
        """
