"""Resolved past failures: a signature (what failed) and a resolution (why, as triaged).

In the lab the resolution comes from the run's label. In real use it would come from whoever
fixed the failure. History is read from a folder of cases kept apart from the eval cases, so a
case can never find itself, or its twin, by accident.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from tfa.case import load
from tfa.signature import Signature, extract


@dataclass(frozen=True)
class Record:
    record_id: str
    signature: Signature
    category: str
    root_cause: str
    scenario: str  # used to keep the eval honest; never shown to the model

    def resolution(self) -> str:
        return f"{self.category}: {self.root_cause}"


def build(history_dir: Path) -> list[Record]:
    records = []
    for case_dir in sorted(Path(history_dir).iterdir()):
        label_file = case_dir / "label.json"
        if not label_file.exists():
            continue
        label = json.loads(label_file.read_text())
        records.append(Record(
            record_id=case_dir.name,
            signature=extract(load(case_dir)),
            category=label["category"],
            root_cause=label["root_cause"],
            scenario=label["scenario"],
        ))
    return records
