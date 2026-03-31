"""
Data models for the Feature Flight Gateway Service.
"""

import time
from dataclasses import dataclass, asdict
from datetime import datetime, timezone


@dataclass
class Feature:
    """Represents a feature flag with metadata."""
    
    name: str
    enabled: bool
    created_at: str
    updated_at: str
    
    @classmethod
    def create(cls, name: str, enabled: bool) -> "Feature":
        """Create a new Feature with current timestamp."""
        now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        return cls(
            name=name,
            enabled=enabled,
            created_at=now,
            updated_at=now
        )
    
    def to_dict(self) -> dict:
        """Convert Feature to dictionary representation."""
        return asdict(self)
    
    def update_enabled(self, enabled: bool) -> None:
        """Update the enabled status and update_at timestamp."""
        self.enabled = enabled
        # Add microseconds to ensure different timestamps
        now = datetime.now(timezone.utc)
        self.updated_at = now.strftime("%Y-%m-%dT%H:%M:%S") + f".{now.microsecond:06d}"[:-3] + "Z"
