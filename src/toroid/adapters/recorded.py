"""Recorded LLM outputs — the standing pattern for the LLM paths.

Run the real model once with a key, commit the structured result as a fixture, and
replay it in CI with no key. `RecordedLLM` implements the same `synthesize` /
`classify_cex` surface as `ClaudeAdapter`, so the whole synth/refine pipeline runs
offline against real captured Claude output.
"""

from __future__ import annotations

import json
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from toroid.adapters.llm import CexCause, CexDiagnosis
from toroid.domain.interface import ModuleInterface
from toroid.domain.properties import Property, PropertySet
from toroid.domain.trace import Trace
from toroid.loaders import load_property_set, property_from_dict, property_to_dict


def diagnosis_to_dict(d: CexDiagnosis) -> dict[str, Any]:
    """Serialize a diagnosis to the fixture's JSON shape.

    Args:
        d: The diagnosis.

    Returns:
        The cause, the narration and the patch, if any.
    """
    return {
        "cause": d.cause.value,
        "narration": d.narration,
        "patch": property_to_dict(d.proposed_patch) if d.proposed_patch else None,
    }


def diagnosis_from_dict(data: dict[str, Any]) -> CexDiagnosis:
    """Read a diagnosis back from the fixture's JSON shape.

    Args:
        data: The serialized diagnosis.

    Returns:
        The diagnosis.
    """
    patch = property_from_dict(data["patch"]) if data.get("patch") else None
    return CexDiagnosis(
        cause=CexCause(data["cause"]), narration=data["narration"], proposed_patch=patch
    )


@dataclass(slots=True)
class RecordedLLM:
    """Replays a recorded synthesis and a sequence of recorded diagnoses.

    Attributes:
        synth: The recorded property set.
        diagnoses: The recorded diagnoses, in order.
    """

    synth: PropertySet
    diagnoses: list[CexDiagnosis]
    _idx: int = 0

    @classmethod
    def from_files(cls, synth_path: Path, classify_path: Path | None = None) -> RecordedLLM:
        """Load the recorded synthesis and, if given, the recorded diagnoses.

        Args:
            synth_path: The synthesis fixture.
            classify_path: The diagnoses fixture; None for none.

        Returns:
            The replayer.
        """
        synth = load_property_set(synth_path)
        diagnoses: list[CexDiagnosis] = []
        if classify_path is not None:
            # Fail loud on a provided-but-missing fixture: a typo'd path must not
            # silently degrade to an empty, no-op replay (which would surface far
            # away, if at all). read_text raises FileNotFoundError — matching
            # load_property_set's fail-loud contract on the synth side.
            raw = json.loads(classify_path.read_text(encoding="utf-8"))
            diagnoses = [diagnosis_from_dict(d) for d in raw.get("diagnoses", [])]
        return cls(synth=synth, diagnoses=diagnoses)

    def synthesize(
        self, interface: ModuleInterface, spec: str, *, feedback: str | None = None
    ) -> PropertySet:
        # The recorded set already passed the compile gate live, so no repair is
        # needed on replay (feedback is ignored).
        """Return the recorded property set, whatever is asked.

        Args:
            interface: Ignored.
            spec: Ignored.
            feedback: Ignored.

        Returns:
            The recorded property set.
        """
        return self.synth

    def classify_cex(
        self, prop: Property, trace: Trace, interface: ModuleInterface
    ) -> CexDiagnosis:
        """Return the next recorded diagnosis, repeating the last once they run out.

        Args:
            prop: Ignored.
            trace: Ignored.
            interface: Ignored.

        Returns:
            The diagnosis.

        Raises:
            RuntimeError: If no diagnoses were recorded.
        """
        if not self.diagnoses:
            raise RuntimeError("no recorded diagnoses to replay")
        d = self.diagnoses[min(self._idx, len(self.diagnoses) - 1)]
        self._idx += 1
        return d


def write_classify_fixture(path: Path, diagnoses: Sequence[CexDiagnosis]) -> None:
    """Write diagnoses to a fixture file.

    Args:
        path: The file.
        diagnoses: The diagnoses, in order.
    """
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"diagnoses": [diagnosis_to_dict(d) for d in diagnoses]}
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
