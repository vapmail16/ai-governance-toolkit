"""Platform-neutral metadata object the Chapter 3 adapters produce.

Every platform adapter normalizes its vendor-specific record into this shape,
so the risk engine and its default checks never see a vendor format. A missing
risk tier stays None; adapters never substitute a default tier.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class ModelMetadata:
    model_id: str
    model_name: str = ""
    business_owner: str = ""
    technical_owner: str = ""
    risk_tier: Optional[str] = None
    intended_use: str = ""
    training_data_sources: List[str] = field(default_factory=list)
    human_oversight_required: bool = False
    approval_status: str = "pending"
    current_drift_score: Optional[float] = None

    def __post_init__(self) -> None:
        if isinstance(self.risk_tier, str):
            self.risk_tier = self.risk_tier.strip().lower() or None
        self.training_data_sources = [s.strip() for s in self.training_data_sources
                                      if s and s.strip()]
