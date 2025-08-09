"""Tests for scene splitting functionality."""

import pytest
from shotplanner.processor import ScreenplayProcessor


class TestSceneSplit:
    """Test scene splitting with various edge cases."""
    
    def setup_method(self):
        """Setup processor for each test."""
        self.processor = ScreenplayProcessor()
    
    def test_basic_scene_split(self):
        """Test basic scene splitting."""
        script = """FADE IN:

EXT. HOTEL LOBBY - DAY

The grand marble lobby bustles with guests.

INT. GUSTAVE'S OFFICE - CONTINUOUS  

Gustave reviews the daily reports.

FADE OUT."""
        
        scenes = self.processor.split_scenes(script)
        
        assert len(scenes) == 2
        assert scenes[0].scene_index == 1
        assert scenes[0].slugline == "EXT. HOTEL LOBBY - DAY"
        assert "grand marble lobby" in scenes[0].text
        
        assert scenes[1].scene_index == 2
        assert scenes[1].slugline == "INT. GUSTAVE'S OFFICE - CONTINUOUS"
        assert "daily reports" in scenes[1].text
    
    def test_case_insensitive_headers(self):
        """Test case insensitive scene headers."""
        script = """ext. beach - day
Waves crash on shore.

int. cabin - night
Fire crackles in fireplace."""
        
        scenes = self.processor.split_scenes(script)
        
        assert len(scenes) == 2
        assert scenes[0].slugline == "ext. beach - day"
        assert scenes[1].slugline == "int. cabin - night"
    
    def test_various_header_formats(self):
        """Test different scene header formats."""
        script = """INT./EXT. CAR - DAY
Driving sequence.

EXT/INT. BUILDING - NIGHT
Transition scene.

I/E. RESTAURANT - EVENING
Dinner scene."""
        
        scenes = self.processor.split_scenes(script)
        
        assert len(scenes) == 3
        assert "INT./EXT. CAR - DAY" in scenes[0].slugline
        assert "EXT/INT. BUILDING - NIGHT" in scenes[1].slugline
        assert "I/E. RESTAURANT - EVENING" in scenes[2].slugline
    
    def test_no_scene_headers(self):
        """Test script with no scene headers."""
        script = """This is just dialogue.
No scene headers here.
Just regular text."""
        
        scenes = self.processor.split_scenes(script)
        assert len(scenes) == 0
    
    def test_empty_scenes(self):
        """Test scenes with minimal content."""
        script = """INT. ROOM - DAY

EXT. STREET - NIGHT

INT. OFFICE - MORNING
Brief scene."""
        
        scenes = self.processor.split_scenes(script)
        
        assert len(scenes) == 3
        assert scenes[0].text == ""
        assert scenes[1].text == ""
        assert scenes[2].text == "Brief scene."
    
    def test_scene_with_multiple_paragraphs(self):
        """Test scene with multiple paragraphs."""
        script = """INT. BEDROOM - MORNING

John wakes up slowly. The sun streams through the window.

He checks his phone. 7:30 AM.

JOHN
Another day at the office.

He gets out of bed reluctantly."""
        
        scenes = self.processor.split_scenes(script)
        
        assert len(scenes) == 1
        assert "John wakes up slowly" in scenes[0].text
        assert "JOHN" in scenes[0].text
        assert "Another day at the office" in scenes[0].text
        assert "reluctantly" in scenes[0].text