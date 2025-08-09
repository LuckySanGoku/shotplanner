"""Tests for catalog management."""

import pytest
import tempfile
from pathlib import Path
import pandas as pd

from shotplanner.catalog import CatalogManager
from shotplanner.schemas import ScriptSidecar, Scene, Shot


class TestCatalog:
    """Test catalog CSV management."""
    
    def setup_method(self):
        """Setup temp catalog for each test."""
        self.temp_dir = tempfile.mkdtemp()
        self.catalog_path = Path(self.temp_dir) / "test_catalog.csv"
        self.catalog_manager = CatalogManager(self.catalog_path)
    
    def create_sample_sidecar(self) -> ScriptSidecar:
        """Create a sample sidecar for testing."""
        shots = [
            Shot(shot_no=1, description="Establishing", shot_size="WS", shot_type="Static"),
            Shot(shot_no=2, description="Character", shot_size="MS", shot_type="Pan")
        ]
        
        scenes = [
            Scene(scene_index=1, slugline="INT. OFFICE - DAY", text="Office scene", shot_list=shots),
            Scene(scene_index=2, slugline="EXT. STREET - NIGHT", text="Street scene", shot_list=[])
        ]
        
        return ScriptSidecar(
            title="Test Script",
            year=2024,
            type="Shooting Script",
            license_notes="Test data",
            raw_path="/path/to/test.txt",
            scenes=scenes
        )
    
    def test_load_empty_catalog(self):
        """Test loading non-existent catalog."""
        df = self.catalog_manager.load_catalog()
        
        assert len(df) == 0
        assert list(df.columns) == self.catalog_manager.CATALOG_HEADERS
    
    def test_sidecar_to_catalog_row(self):
        """Test converting sidecar to catalog row."""
        sidecar = self.create_sample_sidecar()
        row = self.catalog_manager.sidecar_to_catalog_row(sidecar, "/out/test.json")
        
        assert row['title'] == "Test Script"
        assert row['year'] == 2024
        assert row['type'] == "Shooting Script"
        assert row['license_notes'] == "Test data"
        assert row['raw_path'] == "/path/to/test.txt"
        assert row['text_json_path'] == "/out/test.json"
        assert row['include_in_corpus'] == True
        assert row['scene_count'] == 2
        assert row['total_shots'] == 2  # 2 shots in first scene, 0 in second
    
    def test_upsert_new_entry(self):
        """Test adding new catalog entry."""
        sidecar = self.create_sample_sidecar()
        
        success = self.catalog_manager.upsert_entry(sidecar, "/out/test.json")
        assert success
        
        # Verify entry was added
        df = self.catalog_manager.load_catalog()
        assert len(df) == 1
        assert df.iloc[0]['title'] == "Test Script"
        assert df.iloc[0]['scene_count'] == 2
        assert df.iloc[0]['total_shots'] == 2
    
    def test_upsert_update_existing(self):
        """Test updating existing catalog entry."""
        sidecar = self.create_sample_sidecar()
        
        # Add initial entry
        self.catalog_manager.upsert_entry(sidecar, "/out/test.json")
        
        # Modify sidecar
        sidecar.title = "Updated Script"
        sidecar.year = 2025
        
        # Update entry
        success = self.catalog_manager.upsert_entry(sidecar, "/out/test_updated.json")
        assert success
        
        # Verify only one entry exists with updated data
        df = self.catalog_manager.load_catalog()
        assert len(df) == 1
        assert df.iloc[0]['title'] == "Updated Script"
        assert df.iloc[0]['year'] == 2025
        assert df.iloc[0]['text_json_path'] == "/out/test_updated.json"
    
    def test_get_summary_empty(self):
        """Test summary with empty catalog."""
        summary = self.catalog_manager.get_summary()
        
        assert summary['total_entries'] == 0
        assert summary['total_scenes'] == 0
        assert summary['total_shots'] == 0
        assert summary['preview_rows'] == []
    
    def test_get_summary_with_data(self):
        """Test summary with catalog data."""
        sidecar1 = self.create_sample_sidecar()
        sidecar2 = self.create_sample_sidecar()
        sidecar2.raw_path = "/path/to/test2.txt"
        sidecar2.title = "Second Script"
        
        self.catalog_manager.upsert_entry(sidecar1, "/out/test1.json")
        self.catalog_manager.upsert_entry(sidecar2, "/out/test2.json")
        
        summary = self.catalog_manager.get_summary()
        
        assert summary['total_entries'] == 2
        assert summary['total_scenes'] == 4  # 2 scenes each
        assert summary['total_shots'] == 4  # 2 shots each
        assert len(summary['preview_rows']) == 2
    
    def test_catalog_headers_consistent(self):
        """Test that catalog headers are consistent."""
        sidecar = self.create_sample_sidecar()
        self.catalog_manager.upsert_entry(sidecar, "/out/test.json")
        
        df = self.catalog_manager.load_catalog()
        expected_headers = set(self.catalog_manager.CATALOG_HEADERS)
        actual_headers = set(df.columns)
        
        assert expected_headers == actual_headers