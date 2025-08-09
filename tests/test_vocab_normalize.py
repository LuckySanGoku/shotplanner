"""Tests for vocabulary normalization."""

import pytest
from shotplanner.schemas import normalize_shot_size, normalize_shot_type


class TestVocabNormalize:
    """Test vocabulary normalization functions."""
    
    def test_shot_size_normalization(self):
        """Test shot size normalization with various inputs."""
        # Standard sizes
        assert normalize_shot_size("ECU") == "ECU"
        assert normalize_shot_size("CU") == "CU"
        assert normalize_shot_size("WS") == "WS"
        
        # Common synonyms
        assert normalize_shot_size("WIDE") == "WS"
        assert normalize_shot_size("WIDE SHOT") == "WS"
        assert normalize_shot_size("CLOSE UP") == "CU"
        assert normalize_shot_size("CLOSE-UP") == "CU"
        assert normalize_shot_size("MEDIUM") == "MS"
        assert normalize_shot_size("MEDIUM SHOT") == "MS"
        assert normalize_shot_size("ESTABLISHING") == "EWS"
        
        # Case insensitive
        assert normalize_shot_size("wide") == "WS"
        assert normalize_shot_size("Wide") == "WS"
        assert normalize_shot_size("WIDE") == "WS"
        
        # With whitespace
        assert normalize_shot_size("  WIDE  ") == "WS"
        assert normalize_shot_size("\tCLOSE UP\n") == "CU"
        
        # Invalid sizes
        assert normalize_shot_size("INVALID") is None
        assert normalize_shot_size("") is None
        assert normalize_shot_size("   ") is None
    
    def test_shot_type_normalization(self):
        """Test shot type normalization with various inputs."""
        # Standard types
        assert normalize_shot_type("Static") == "Static"
        assert normalize_shot_type("Pan") == "Pan"
        assert normalize_shot_type("Dolly") == "Dolly"
        
        # Common synonyms
        assert normalize_shot_type("OTS") == "Over-Shoulder"
        assert normalize_shot_type("OVER THE SHOULDER") == "Over-Shoulder"
        assert normalize_shot_type("TRACKING") == "Dolly"
        assert normalize_shot_type("TRACK") == "Dolly"
        assert normalize_shot_type("GIMBAL") == "Steadicam"
        assert normalize_shot_type("DRONE") == "Aerial"
        assert normalize_shot_type("HAND HELD") == "Handheld"
        assert normalize_shot_type("HAND-HELD") == "Handheld"
        assert normalize_shot_type("TWO SHOT") == "Two-Shot"
        assert normalize_shot_type("2-SHOT") == "Two-Shot"
        
        # Case handling
        assert normalize_shot_type("static") == "Static"
        assert normalize_shot_type("STATIC") == "Static"
        assert normalize_shot_type("Static") == "Static"
        
        # With whitespace
        assert normalize_shot_type("  Static  ") == "Static"
        assert normalize_shot_type("\tPan\n") == "Pan"
        
        # Invalid types
        assert normalize_shot_type("INVALID") is None
        assert normalize_shot_type("") is None
        assert normalize_shot_type("   ") is None
    
    def test_edge_cases(self):
        """Test edge cases for normalization."""
        # Empty and whitespace
        assert normalize_shot_size("") is None
        assert normalize_shot_size("   ") is None
        assert normalize_shot_size("\t\n") is None
        
        assert normalize_shot_type("") is None
        assert normalize_shot_type("   ") is None
        assert normalize_shot_type("\t\n") is None
        
        # Special characters
        assert normalize_shot_size("WIDE!") is None
        assert normalize_shot_type("Static@") is None