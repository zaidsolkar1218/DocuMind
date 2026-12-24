from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExtractedUnit:
    unit_type: str
    unit_number: int
    text: str
    title: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ExtractedDocument:
    units: list[ExtractedUnit] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

