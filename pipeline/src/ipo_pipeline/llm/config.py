"""Configuration reader for LLM providers and cost limits."""

import os
from pathlib import Path

from pydantic import BaseModel, Field


def _load_env_safely() -> None:
    """Load key-value pairs from .env without external dependencies if present."""
    # Search working directory and parent paths up to root
    candidates = [
        Path(".env"),
        Path("../.env"),
        Path("../../.env"),
        Path(__file__).resolve().parents[4] / ".env",
        Path(__file__).resolve().parents[3] / ".env",
    ]
    for env_path in candidates:
        if env_path.exists():
            try:
                with open(env_path, encoding="utf-8") as f:
                    for line in f:
                        stripped = line.strip()
                        if not stripped or stripped.startswith("#"):
                            continue
                        if "=" in stripped:
                            key, _, val = stripped.partition("=")
                            key = key.strip()
                            val = val.strip().strip("'\"")
                            if key and key not in os.environ:
                                os.environ[key] = val
                break
            except Exception:
                pass


class LLMConfig(BaseModel):
    """Runtime configuration for LLM providers with safety defaults."""

    provider: str = Field(default="gemini")
    api_key: str = Field(default="")
    model_name: str = Field(default="gemini-3.6-flash")
    fallback_model_name: str = Field(default="gemini-3.5-flash")
    timeout_seconds: float = Field(default=60.0)
    monthly_spend_limit_usd: float = Field(default=100.0)
    alert_threshold_usd: float = Field(default=80.0)
    max_retries: int = Field(default=3)
    base_retry_delay: float = Field(default=1.0)
    max_retry_delay: float = Field(default=30.0)

    @classmethod
    def from_env(cls) -> "LLMConfig":
        """Construct config from environment variables and local .env."""
        _load_env_safely()
        api_key = os.getenv("LLM_API_KEY", "") or os.getenv("GEMINI_API_KEY", "")
        return cls(
            provider=os.getenv("LLM_PROVIDER", "gemini"),
            api_key=api_key,
            model_name=os.getenv("LLM_MODEL", "gemini-3.6-flash"),
            fallback_model_name=os.getenv("LLM_FALLBACK_MODEL", "gemini-3.5-flash"),
            timeout_seconds=float(os.getenv("LLM_TIMEOUT_SECONDS", "60.0")),
            monthly_spend_limit_usd=float(
                os.getenv("LLM_MONTHLY_SPEND_LIMIT_USD", "100.0")
            ),
            alert_threshold_usd=float(os.getenv("LLM_ALERT_THRESHOLD_USD", "80.0")),
            max_retries=int(os.getenv("LLM_MAX_RETRIES", "3")),
            base_retry_delay=float(os.getenv("LLM_BASE_RETRY_DELAY", "1.0")),
            max_retry_delay=float(os.getenv("LLM_MAX_RETRY_DELAY", "30.0")),
        )

    def __repr__(self) -> str:
        masked_key = "***" if self.api_key else "(not set)"
        return (
            f"LLMConfig(provider='{self.provider}', model_name='{self.model_name}', "
            f"fallback_model_name='{self.fallback_model_name}', "
            f"api_key={masked_key}, monthly_spend_limit_usd={self.monthly_spend_limit_usd})"
        )
