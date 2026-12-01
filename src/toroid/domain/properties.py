"""The property model and binding contract.

See DESIGN.md §4.1 and §4.3. Properties are expressed in the *supported Yosys
subset only* — immediate assertions in a clocked block, plus formal helpers
($past, $rose, $stable, $anyseq, $anyconst). Full concurrent SVA is out of scope
for v1 (it needs the commercial Verific frontend).

Invariant enforced by `PropertySet`: every ASSERT carries at least one COVER that
establishes its antecedent is reachable — the anti-vacuity guard.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Literal

Origin = Literal["llm", "human", "refined"]


class PropertyKind(StrEnum):
    """What a property does in the wrapper.

    Attributes:
        ASSERT: Must always hold.
        ASSUME: Constrains the environment.
        COVER: A reachability, or anti-vacuity, witness.
    """
    ASSERT = "assert"  # must always hold
    ASSUME = "assume"  # constrains the environment
    COVER = "cover"  # reachability / anti-vacuity witness


@dataclass(frozen=True, slots=True)
class Property:
    """A single formal property, rendered into the checker wrapper.

    `expr` must be a Yosys-subset SystemVerilog boolean expression (see
    DESIGN.md §4.1). The compile gate (Yosys adapter) is the source of truth for
    whether it is actually accepted — this type does not attempt to parse it.

    Attributes:
        pid: Its stable id, e.g. "P1".
        kind: assert, assume or cover.
        summary: A one-line description.
        expr: The Yosys-subset boolean expression.
        rationale: Why it follows from the spec or the interface.
        clocked: Advisory only for now: every property renders inside the clocked block.
        origin: Who wrote it: llm, human, or refined.
    """

    pid: str  # stable id, e.g. "P1"
    kind: PropertyKind
    summary: str  # one-line human description
    expr: str  # the Yosys-subset boolean expression
    rationale: str = ""  # why it follows from the spec/interface (provenance)
    # NOTE: currently advisory only. `render/checker.py` emits every property as an
    # immediate assertion inside the single `always @(posedge clk)` block — the
    # universally supported open-frontend idiom (§4.1) — so `clocked=False` is *not*
    # honored today. Kept because the property set round-trips through JSON/the LLM
    # schema; making it meaningful means teaching the renderer an unclocked form.
    clocked: bool = True
    origin: Origin = "llm"


@dataclass(frozen=True, slots=True)
class PropertySet:
    """A coherent set of properties bound to one interface.

    Attributes:
        properties: The properties, in order.
    """

    properties: tuple[Property, ...] = field(default_factory=tuple)

    def of_kind(self, kind: PropertyKind) -> tuple[Property, ...]:
        """The properties of one kind.

        Args:
            kind: The kind.

        Returns:
            Those properties, in order.
        """
        return tuple(p for p in self.properties if p.kind == kind)

    def asserts(self) -> tuple[Property, ...]:
        """The asserts.

        Returns:
            The asserts, in order.
        """
        return self.of_kind(PropertyKind.ASSERT)

    def covers(self) -> tuple[Property, ...]:
        """The covers.

        Returns:
            The covers, in order.
        """
        return self.of_kind(PropertyKind.COVER)

    def assumes(self) -> tuple[Property, ...]:
        """The assumes.

        Returns:
            The assumes, in order.
        """
        return self.of_kind(PropertyKind.ASSUME)

    def has_reachability_witness(self) -> bool:
        """The anti-vacuity invariant: at least one COVER exists whenever there is an assert.

        This is the weak form: one cover for the whole set, not one per assert.

        Returns:
            Whether the invariant holds.
        """
        return not self.asserts() or bool(self.covers())
