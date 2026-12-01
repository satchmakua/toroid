"""Toroid — an agent that synthesizes formal properties for RTL and checks them.

It runs a model checker and iterates on counterexamples. The LLM proposes; the solver
disposes.

See DESIGN.md for the full architecture and ROADMAP.md for the milestones. The
public surface is intentionally small.
"""

from __future__ import annotations

__version__ = "0.0.2"

from toroid.domain.interface import ModuleInterface, Port
from toroid.domain.policy import decide_verdict
from toroid.domain.properties import Property, PropertyKind, PropertySet
from toroid.domain.verdicts import PropertyResult, RawOutcome, Verdict

__all__ = [
    "__version__",
    "ModuleInterface",
    "Port",
    "Property",
    "PropertyKind",
    "PropertySet",
    "PropertyResult",
    "RawOutcome",
    "Verdict",
    "decide_verdict",
]
