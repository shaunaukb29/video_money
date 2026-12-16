"""Optional Untrunc fallback adapter (disabled by default; GPL-2.0-or-later).

Untrunc is kept strictly behind an independent subprocess adapter and is disabled
unless explicitly enabled and configured after independent validation.
"""

from __future__ import annotations

import os
from pathlib import Path

from src.repair.base import RepairEngine, RepairEngineResult, RepairRequest


class UntruncEngine(RepairEngine):
    name = "untrunc"

    def __init__(self, binary_path: Path | None = None, enabled: bool = False) -> None:
        self.binary_path = binary_path
        self.enabled = enabled

    def is_available(self) -> bool:
        if not self.enabled:
            return False
        return (
            self.binary_path is not None
            and self.binary_path.is_file()
            and os.access(self.binary_path, os.X_OK)
        )

    def repair(
        self,
        request: RepairRequest,
        log_path: Path | None = None,
        timeout_seconds: int = 300,
    ) -> RepairEngineResult:
        return RepairEngineResult(
            engine_name=self.name,
            success=False,
            returncode=-1,
            stderr="Untrunc fallback is disabled in this configuration.",
        )
