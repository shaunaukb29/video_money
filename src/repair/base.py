"""Common interface for video diagnosis and repair engines."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class DiagnosisEngineResult:
    success: bool
    returncode: int
    raw_diagnosis: dict[str, Any] | None = None
    error_event: dict[str, Any] | None = None
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False


@dataclass(frozen=True)
class RepairRequest:
    input_path: Path
    output_path: Path
    reference_path: Path | None = None
    full_decode: bool = True


@dataclass(frozen=True)
class RepairEngineResult:
    engine_name: str
    success: bool
    returncode: int
    output_path: Path | None = None
    strategy_used: str | None = None
    fix_report: dict[str, Any] | None = None
    error_event: dict[str, Any] | None = None
    summary: list[str] = field(default_factory=list)
    lost_sections: list[dict[str, Any]] = field(default_factory=list)
    explain: list[str] = field(default_factory=list)
    stdout: str = ""
    stderr: str = ""
    timed_out: bool = False


class RepairEngine(ABC):
    """Abstract base class for repair engine adapters."""

    name: str

    @abstractmethod
    def is_available(self) -> bool:
        """Return True if the engine executable is present and usable."""

    @abstractmethod
    def repair(
        self,
        request: RepairRequest,
        log_path: Path | None = None,
        timeout_seconds: int = 300,
    ) -> RepairEngineResult:
        """Execute repair on `request.input_path` writing to `request.output_path`."""
