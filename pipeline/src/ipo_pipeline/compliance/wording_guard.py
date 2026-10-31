"""Automated compliance guard preventing advice, recommendation, and return claim language."""

import logging
import re
from dataclasses import dataclass
from pathlib import Path

import yaml

logger = logging.getLogger(__name__)

DEFAULT_PLACEHOLDER = (
    "[Text removed: advisory wording blocked by regulatory compliance guard]"
)


@dataclass
class WordingViolation:
    """Details of an advice-like term or forbidden pattern detected in text."""

    term: str
    category: str
    start_pos: int
    end_pos: int
    context: str


class WordingGuard:
    """Scans and sanitizes generated text against regulatory forbidden wordings.

    Enforces SEBI-compliance guardrails preventing investment advice, recommendation verdicts,
    and promised listing returns.
    """

    def __init__(self, config_path: Path | str | None = None) -> None:
        self.config_path = self._resolve_config_path(config_path)
        self.placeholder = DEFAULT_PLACEHOLDER
        self.forbidden_words: list[str] = []
        self.forbidden_phrases: list[str] = []
        self.whitelist_patterns: list[re.Pattern[str]] = []
        self._load_config()

    def _resolve_config_path(self, user_path: Path | str | None) -> Path:
        """Resolve config path across root, package, and parent directories."""
        if user_path:
            p = Path(user_path)
            if p.exists():
                return p

        # Candidate locations
        candidates = [
            Path("config/forbidden_terms.yaml"),
            Path("../config/forbidden_terms.yaml"),
            Path(__file__).resolve().parents[4] / "config" / "forbidden_terms.yaml",
            Path(__file__).resolve().parents[3] / "config" / "forbidden_terms.yaml",
        ]
        for c in candidates:
            if c.exists():
                return c

        return Path("config/forbidden_terms.yaml")

    def _load_config(self) -> None:
        """Load YAML configuration or fall back to safe built-in defaults."""
        if self.config_path.exists():
            try:
                with open(self.config_path, encoding="utf-8") as f:
                    data = yaml.safe_load(f) or {}
                    self.placeholder = data.get(
                        "replacement_placeholder", DEFAULT_PLACEHOLDER
                    )
                    self.forbidden_words = [
                        str(w).strip().lower()
                        for w in data.get("forbidden_words", [])
                        if w
                    ]
                    self.forbidden_phrases = [
                        str(p).strip().lower()
                        for p in data.get("forbidden_phrases", [])
                        if p
                    ]
                    raw_whitelist = data.get("allowed_whitelist_patterns", [])
                    self.whitelist_patterns = [re.compile(p) for p in raw_whitelist]
                    return
            except (yaml.YAMLError, OSError) as e:
                logger.warning(
                    f"Could not read forbidden terms config at {self.config_path}: {e}"
                )

        # Fallback safe defaults if config file is unreachable
        self.placeholder = DEFAULT_PLACEHOLDER
        self.forbidden_words = [
            "buy",
            "sell",
            "apply",
            "subscribe",
            "avoid",
            "multibagger",
            "guaranteed",
        ]
        self.forbidden_phrases = [
            "best ipo",
            "top pick",
            "target price",
            "must invest",
            "should invest",
        ]
        self.whitelist_patterns = [
            re.compile(r"(?i)\bapplicable\b"),
            re.compile(r"(?i)\bnot applicable\b"),
            re.compile(r"(?i)\bselling shareholder[s]?\b"),
            re.compile(r"(?i)\bpromoter holding[s]?\b"),
            re.compile(r"(?i)\bshareholding\b"),
        ]

    def _mask_whitelisted(self, text: str) -> str:
        """Replace whitelisted exception spans with neutral mask characters to prevent false positives."""
        masked = list(text)
        for pattern in self.whitelist_patterns:
            for match in pattern.finditer(text):
                start, end = match.span()
                for i in range(start, end):
                    masked[i] = "_"
        return "".join(masked)

    def check_text(self, text: str) -> list[WordingViolation]:
        """Scan text and return all violations with their positions and context."""
        if not text:
            return []

        violations: list[WordingViolation] = []
        masked_text = self._mask_whitelisted(text)

        # 1. Check multi-word phrases first
        for phrase in self.forbidden_phrases:
            pattern = re.compile(rf"\b{re.escape(phrase)}\b", re.IGNORECASE)
            for m in pattern.finditer(masked_text):
                start, end = m.span()
                snippet_start = max(0, start - 30)
                snippet_end = min(len(text), end + 30)
                violations.append(
                    WordingViolation(
                        term=text[start:end],
                        category="forbidden_phrase",
                        start_pos=start,
                        end_pos=end,
                        context=text[snippet_start:snippet_end].replace("\n", " "),
                    )
                )

        # 2. Check single forbidden words
        for word in self.forbidden_words:
            pattern = re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE)
            for m in pattern.finditer(masked_text):
                start, end = m.span()
                # Ensure this span wasn't already covered by a phrase violation
                if any(v.start_pos <= start and end <= v.end_pos for v in violations):
                    continue
                snippet_start = max(0, start - 30)
                snippet_end = min(len(text), end + 30)
                violations.append(
                    WordingViolation(
                        term=text[start:end],
                        category="forbidden_word",
                        start_pos=start,
                        end_pos=end,
                        context=text[snippet_start:snippet_end].replace("\n", " "),
                    )
                )

        violations.sort(key=lambda v: v.start_pos)
        return violations

    def sanitize_text(self, text: str) -> tuple[str, list[WordingViolation]]:
        """Sanitize text by replacing offending content with the safe placeholder.

        Returns (sanitized_text, violations_found).
        """
        violations = self.check_text(text)
        if not violations:
            return text, []

        logger.warning(
            f"Blocked advisory wording in generated text: {len(violations)} violation(s) found. "
            f"Terms: {[v.term for v in violations]}"
        )

        # Replace text with safe placeholder
        return self.placeholder, violations

    def scan_file(self, file_path: Path) -> list[tuple[int, WordingViolation]]:
        """Scan a file line-by-line and return list of (line_number, violation)."""
        results: list[tuple[int, WordingViolation]] = []
        try:
            with open(file_path, encoding="utf-8") as f:
                for line_no, line in enumerate(f, start=1):
                    line_violations = self.check_text(line)
                    for v in line_violations:
                        results.append((line_no, v))
        except (UnicodeDecodeError, OSError) as e:
            logger.debug(f"Skipping file {file_path} during wording scan: {e}")
        return results

    def scan_directory(
        self,
        dir_path: Path,
        exclude_patterns: list[str] | None = None,
    ) -> dict[Path, list[tuple[int, WordingViolation]]]:
        """Scan all text/code files in a directory, skipping excluded subdirectories."""
        excludes = exclude_patterns or [
            ".git",
            ".venv",
            "venv",
            "__pycache__",
            ".pytest_cache",
            ".mypy_cache",
            ".ruff_cache",
            "docs",
            "prompts",
            "config",
            "data",
        ]
        results: dict[Path, list[tuple[int, WordingViolation]]] = {}

        for item in dir_path.rglob("*"):
            if not item.is_file():
                continue
            # Check exclusions
            parts = item.parts
            if any(ex in parts for ex in excludes):
                continue
            if item.suffix not in [".py", ".json", ".yaml", ".yml", ".md", ".txt"]:
                continue

            file_violations = self.scan_file(item)
            if file_violations:
                results[item] = file_violations

        return results
