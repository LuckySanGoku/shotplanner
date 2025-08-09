"""Tests for Pydantic schema validation."""

import pytest
from pydantic import ValidationError
from shotplanner.schemas import Shot, Scene, ScriptSidecar


class TestSchemaValidation:
    """Test Pydantic model validation."""
    
    def test_valid_shot(self):
        """Test valid shot creation."""
        shot = Shot(
            shot_no=1,
            description="Wide establishing shot",
            shot_size="WS",
            shot_type="Static",
            notes="Beautiful morning light"
        )
        
        assert shot.shot_no == 1
        assert shot.description == "Wide establishing shot"
        assert shot.shot_size == "WS"
        assert shot.shot_type == "Static"
        assert shot.notes == "Beautiful morning light"
    
    def test_shot_required_fields(self):
        """Test shot with missing required fields."""
        # Missing description
        with pytest.raises(ValidationError):
            Shot(
                shot_no=1,
                shot_size="WS",
                shot_type="Static"
            )
        
        # Missing shot_size
        with pytest.raises(ValidationError):
            Shot(
                shot_no=1,
                description="Test shot",
                shot_type="Static"
            )
    
    def test_shot_invalid_values(self):
        """Test shot with invalid enum values."""
        # Invalid shot size
        with pytest.raises(ValidationError):
            Shot(
                shot_no=1,
                description="Test shot",
                shot_size="INVALID_SIZE",
                shot_type="Static"
            )
        
        # Invalid shot type
        with pytest.raises(ValidationError):
            Shot(
                shot_no=1,
                description="Test shot",
                shot_size="WS",
                shot_type="INVALID_TYPE"
            )
    
    def test_shot_empty_description(self):
        """Test shot with empty description."""
        with pytest.raises(ValidationError):
            Shot(
                shot_no=1,
                description="",
                shot_size="WS",
                shot_type="Static"
            )
    
    def test_valid_scene(self):
        """Test valid scene creation."""
        shots = [
            Shot(shot_no=1, description="Establishing", shot_size="WS", shot_type="Static"),
            Shot(shot_no=2, description="Character", shot_size="MS", shot_type="Pan")
        ]
        
        scene = Scene(
            scene_index=1,
            slugline="INT. OFFICE - DAY",
            text="The office is busy with activity.",
            shot_list=shots
        )
        
        assert scene.scene_index == 1
        assert scene.slugline == "INT. OFFICE - DAY"
        assert scene.text == "The office is busy with activity."
        assert len(scene.shot_list) == 2
    
    def test_scene_empty_shot_list(self):
        """Test scene with empty shot list (should be allowed)."""
        scene = Scene(
            scene_index=1,
            slugline="INT. OFFICE - DAY",
            text="The office is busy with activity."
        )
        
        assert len(scene.shot_list) == 0
    
    def test_valid_script_sidecar(self):
        """Test valid script sidecar creation."""
        scenes = [
            Scene(
                scene_index=1,
                slugline="INT. OFFICE - DAY",
                text="Office scene",
                shot_list=[]
            )
        ]
        
        sidecar = ScriptSidecar(
            title="Test Script",
            year=2024,
            type="Shooting Script",
            raw_path="/path/to/script.txt",
            scenes=scenes
        )
        
        assert sidecar.title == "Test Script"
        assert sidecar.year == 2024
        assert sidecar.include_in_corpus == True  # Default value
        assert len(sidecar.scenes) == 1
    
    def test_sidecar_minimal_required(self):
        """Test sidecar with only required fields."""
        sidecar = ScriptSidecar(
            title="Minimal Script",
            raw_path="/path/to/script.txt",
            scenes=[]
        )
        
        assert sidecar.title == "Minimal Script"
        assert sidecar.raw_path == "/path/to/script.txt"
        assert sidecar.type == "Shooting Script"  # Default value
        assert sidecar.include_in_corpus == True  # Default value
        assert sidecar.year is None  # Optional field
    
    def test_sidecar_missing_required(self):
        """Test sidecar with missing required fields."""
        # Missing title
        with pytest.raises(ValidationError):
            ScriptSidecar(
                raw_path="/path/to/script.txt",
                scenes=[]
            )
        
        # Missing raw_path
        with pytest.raises(ValidationError):
            ScriptSidecar(
                title="Test Script",
                scenes=[]
            )