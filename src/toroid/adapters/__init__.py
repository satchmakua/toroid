"""Adapters: the impure boundary to external systems (Yosys, SymbiYosys, the LLM, files).

Each is defined as a `Protocol` so the pipeline can be tested with all of them mocked.
See DESIGN.md §5.

Toolchain detection lives here; each concrete implementation has its own module.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass


class ToolchainError(RuntimeError):
    """Raised when a required external tool is missing or misbehaves."""


@dataclass(frozen=True, slots=True)
class ToolchainStatus:
    """Which parts of the open formal toolchain are on PATH.

    Attributes:
        yosys: Whether `yosys` is.
        sby: Whether `sby` is.
    """
    yosys: bool
    sby: bool

    @property
    def ready(self) -> bool:
        """Whether both are, so the SymbiYosys backend can run."""
        return self.yosys and self.sby


def toolchain_status() -> ToolchainStatus:
    """Detect the open formal toolchain on PATH (the OSS CAD Suite ships both).

    Returns:
        What was found.
    """
    return ToolchainStatus(
        yosys=shutil.which("yosys") is not None,
        sby=shutil.which("sby") is not None,
    )
