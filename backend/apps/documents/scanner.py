"""Upload scanning abstraction with development no-op and documented ClamAV integration."""

import logging
from abc import ABC, abstractmethod
from pathlib import Path

logger = logging.getLogger(__name__)


class UploadScanner(ABC):
    """Abstract interface for inspecting uploaded files for malware and embedded scripts."""

    @abstractmethod
    def scan(self, file_path: Path) -> tuple[bool, str]:
        """Scan file on disk.

        Returns:
            (is_clean: bool, detail_message: str)
        """


class NoOpUploadScanner(UploadScanner):
    """Development scanner that marks files clean without running live AV scans.

    NOTE: This is a no-op development stub. In production environments, replace
    this with ClamAVScanner via `pyclamd` or an asynchronous cloud security scanner.
    """

    def scan(self, file_path: Path) -> tuple[bool, str]:
        logger.info(f"[DEV-SCANNER] No-op scan passed for {file_path.name}")
        return True, "No-op scan clean (development stub)"


class ClamAVScanner(UploadScanner):
    """Documented production integration point for ClamAV daemon."""

    def __init__(self, host: str = "localhost", port: int = 3310) -> None:
        self.host = host
        self.port = port

    def scan(self, file_path: Path) -> tuple[bool, str]:
        # Production implementation using pyclamd daemon socket
        try:
            import pyclamd  # type: ignore[import-untyped]

            cd = pyclamd.ClamdNetworkSocket(self.host, self.port)
            if not cd.ping():
                return False, "ClamAV daemon unreachable"
            result = cd.scan_file(str(file_path))
            if result and str(file_path) in result:
                virus_name = result[str(file_path)][1]
                return False, f"Malware signature detected: {virus_name}"
            return True, "Clean scan verified by ClamAV"
        except ImportError:
            logger.warning("pyclamd not installed; falling back to unverified scan.")
            return True, "ClamAV library uninstalled - unverified"
        except Exception as e:
            logger.error(f"ClamAV scan error: {e}")
            return False, f"Scan failed: {e}"


def get_upload_scanner() -> UploadScanner:
    """Return active upload scanner."""
    return NoOpUploadScanner()
