"""Pydantic schemas and vocabulary mappings for screenplay processing."""

from typing import List, Optional, Literal
from pydantic import BaseModel, Field


# Vocabulary mappings for standardization
SHOT_SIZE_MAP = {
    # Standard sizes
    "ECU": "ECU", "CU": "CU", "MCU": "MCU", "MS": "MS", 
    "MLS": "MLS", "WS": "WS", "EWS": "EWS", "Insert": "Insert",
    # Common synonyms
    "EXTREME CLOSE UP": "ECU", "EXTREME CLOSE-UP": "ECU",
    "CLOSE UP": "CU", "CLOSE-UP": "CU",
    "MEDIUM CLOSE UP": "MCU", "MEDIUM CLOSE-UP": "MCU",
    "MEDIUM SHOT": "MS", "MEDIUM": "MS",
    "MEDIUM LONG SHOT": "MLS", "MLS": "MLS",
    "WIDE": "WS", "WIDE SHOT": "WS",
    "ESTABLISHING": "EWS", "EXTREME WIDE": "EWS", "EXTREME WIDE SHOT": "EWS"
}

SHOT_TYPE_MAP = {
    # Standard types  
    "Static": "Static", "Pan": "Pan", "Tilt": "Tilt",
    "Dolly": "Dolly", "Truck": "Truck", "Crane": "Crane",
    "Steadicam": "Steadicam", "Handheld": "Handheld",
    "Aerial": "Aerial", "Over-Shoulder": "Over-Shoulder",
    "POV": "POV", "Two-Shot": "Two-Shot", 
    "High Angle": "High Angle", "Low Angle": "Low Angle",
    # Common synonyms
    "OTS": "Over-Shoulder", "OVER THE SHOULDER": "Over-Shoulder",
    "TRACKING": "Dolly", "TRACK": "Dolly",
    "GIMBAL": "Steadicam", "DRONE": "Aerial",
    "HAND HELD": "Handheld", "HAND-HELD": "Handheld",
    "TWO SHOT": "Two-Shot", "2-SHOT": "Two-Shot",
    "HIGH ANGLE": "High Angle", "LOW ANGLE": "Low Angle"
}


def normalize_shot_size(raw_size: str) -> Optional[str]:
    """Normalize shot size using mapping table."""
    normalized = raw_size.strip().upper()
    return SHOT_SIZE_MAP.get(normalized)


def normalize_shot_type(raw_type: str) -> Optional[str]:
    """Normalize shot type using mapping table."""
    normalized = raw_type.strip()
    # Try exact match first
    if normalized in SHOT_TYPE_MAP:
        return SHOT_TYPE_MAP[normalized]
    # Try title case
    title_case = normalized.title()
    if title_case in SHOT_TYPE_MAP:
        return SHOT_TYPE_MAP[title_case]
    # Try upper case
    upper_case = normalized.upper()
    if upper_case in SHOT_TYPE_MAP:
        return SHOT_TYPE_MAP[upper_case]
    return None


class Shot(BaseModel):
    """Individual shot within a scene."""
    shot_no: int
    description: str = Field(min_length=1)
    shot_size: Literal["ECU","CU","MCU","MS","MLS","WS","EWS","Insert"]
    shot_type: Literal["Static","Pan","Tilt","Dolly","Truck","Crane","Steadicam","Handheld","Aerial","Over-Shoulder","POV","Two-Shot","High Angle","Low Angle"]
    notes: str = ""


class Scene(BaseModel):
    """Scene with text and associated shots."""
    scene_index: int
    slugline: str
    text: str
    shot_list: List[Shot] = []


class ScriptSidecar(BaseModel):
    """Complete script sidecar with metadata and scenes."""
    title: str
    year: Optional[int] = None
    type: str = "Shooting Script"
    episode: Optional[str] = None
    source_url: Optional[str] = None
    license_notes: Optional[str] = None
    include_in_corpus: bool = True
    raw_path: str
    scenes: List[Scene]