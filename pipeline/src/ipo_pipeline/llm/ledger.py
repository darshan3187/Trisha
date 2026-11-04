"""Usage ledger and hard spend limit guard for LLM calls."""

from datetime import UTC, datetime
from pathlib import Path

from pydantic import BaseModel, Field

from ipo_pipeline.llm.errors import SpendLimitExceededError

# PROVISIONAL / NEEDS HUMAN DECISION: Pricing estimates per 1,000,000 tokens (USD)
# Models and API pricing change frequently. Re-verify with provider site before budgeting.
DEFAULT_PRICING_PER_MILLION: dict[str, dict[str, float]] = {
    "gemini-3.6-flash": {"input": 0.075, "output": 0.30},
    "gemini-3.5-flash": {"input": 0.075, "output": 0.30},
    "gemini-2.5-pro": {"input": 1.25, "output": 5.00},
    "gemini-2.5-flash": {"input": 0.075, "output": 0.30},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
    "default": {"input": 1.00, "output": 4.00},
}


class LedgerEntry(BaseModel):
    """Metadata recorded for each LLM invocation. Never contains prompt or output text."""

    timestamp: str = Field(default_factory=lambda: datetime.now(UTC).isoformat())
    document_hash: str
    schema_group: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_seconds: float
    estimated_cost_usd: float


class UsageLedger:
    """Manages append-only JSONL usage ledger and cumulative spend guard."""

    def __init__(
        self,
        ledger_path: Path = Path("data/extracted/llm_usage_ledger.jsonl"),
        spend_limit_usd: float = 100.0,
        pricing: dict[str, dict[str, float]] | None = None,
    ) -> None:
        self.ledger_path = Path(ledger_path)
        self.spend_limit_usd = spend_limit_usd
        self.pricing = pricing or DEFAULT_PRICING_PER_MILLION
        self.cumulative_session_cost: float = 0.0

    def calculate_cost(
        self, model: str, input_tokens: int, output_tokens: int
    ) -> float:
        """Estimate call cost in USD based on model pricing per million tokens."""
        rates = self.pricing.get(model.lower())
        if rates is None:
            # Check prefix match, e.g. "gemini-1.5-pro-002"
            for k, v in self.pricing.items():
                if k in model.lower():
                    rates = v
                    break
            if rates is None:
                rates = self.pricing.get("default", {"input": 1.0, "output": 4.0})

        in_cost = (input_tokens / 1_000_000.0) * rates["input"]
        out_cost = (output_tokens / 1_000_000.0) * rates["output"]
        return round(in_cost + out_cost, 6)

    def record_call(
        self,
        document_hash: str,
        schema_group: str,
        model: str,
        input_tokens: int,
        output_tokens: int,
        latency_seconds: float,
    ) -> LedgerEntry:
        """Calculate cost, evaluate spend guard, and append record to ledger file."""
        cost = self.calculate_cost(model, input_tokens, output_tokens)
        self.cumulative_session_cost += cost

        if self.cumulative_session_cost > self.spend_limit_usd:
            raise SpendLimitExceededError(
                f"Cumulative run cost ${self.cumulative_session_cost:.4f} USD exceeds "
                f"configured limit of ${self.spend_limit_usd:.2f} USD"
            )

        entry = LedgerEntry(
            document_hash=document_hash,
            schema_group=schema_group,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_seconds=latency_seconds,
            estimated_cost_usd=cost,
        )

        try:
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.ledger_path, "a", encoding="utf-8") as f:
                f.write(entry.model_dump_json() + "\n")
        except Exception:
            pass  # Ensure filesystem issues don't crash main pipeline, spend guard is already verified

        return entry
