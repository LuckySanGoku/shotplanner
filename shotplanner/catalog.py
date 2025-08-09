"""Catalog management for processed scripts."""

import csv
from pathlib import Path
from typing import List, Dict, Any
import logging
import pandas as pd

from .schemas import ScriptSidecar


logger = logging.getLogger(__name__)


class CatalogManager:
    """Manages the catalog CSV file."""
    
    CATALOG_HEADERS = [
        'title', 'year', 'type', 'episode', 'source_url', 
        'license_notes', 'raw_path', 'text_json_path', 
        'include_in_corpus', 'scene_count', 'total_shots'
    ]
    
    def __init__(self, catalog_path: Path):
        """Initialize catalog manager with catalog file path."""
        self.catalog_path = catalog_path
        self.catalog_path.parent.mkdir(parents=True, exist_ok=True)
    
    def load_catalog(self) -> pd.DataFrame:
        """Load existing catalog or create empty DataFrame."""
        if self.catalog_path.exists():
            try:
                df = pd.read_csv(self.catalog_path)
                logger.info(f"Loaded catalog with {len(df)} entries")
                return df
            except Exception as e:
                logger.error(f"Failed to load catalog {self.catalog_path}: {e}")
                return pd.DataFrame(columns=self.CATALOG_HEADERS)
        else:
            logger.info("Creating new catalog")
            return pd.DataFrame(columns=self.CATALOG_HEADERS)
    
    def sidecar_to_catalog_row(self, sidecar: ScriptSidecar, 
                              text_json_path: str) -> Dict[str, Any]:
        """Convert sidecar to catalog row."""
        total_shots = sum(len(scene.shot_list) for scene in sidecar.scenes)
        
        return {
            'title': sidecar.title,
            'year': sidecar.year,
            'type': sidecar.type,
            'episode': sidecar.episode,
            'source_url': sidecar.source_url,
            'license_notes': sidecar.license_notes,
            'raw_path': sidecar.raw_path,
            'text_json_path': text_json_path,
            'include_in_corpus': sidecar.include_in_corpus,
            'scene_count': len(sidecar.scenes),
            'total_shots': total_shots
        }
    
    def upsert_entry(self, sidecar: ScriptSidecar, text_json_path: str) -> bool:
        """Insert or update catalog entry for sidecar."""
        try:
            # Load existing catalog
            df = self.load_catalog()
            
            # Convert sidecar to row
            new_row = self.sidecar_to_catalog_row(sidecar, text_json_path)
            
            # Check if entry already exists (by raw_path)
            existing_mask = df['raw_path'] == sidecar.raw_path
            
            if existing_mask.any():
                # Update existing entry
                for col, val in new_row.items():
                    df.loc[existing_mask, col] = val
                logger.info(f"Updated catalog entry for {sidecar.raw_path}")
                operation = "updated"
            else:
                # Add new entry
                df = pd.concat([df, pd.DataFrame([new_row])], ignore_index=True)
                logger.info(f"Added new catalog entry for {sidecar.raw_path}")
                operation = "added"
            
            # Save catalog
            df.to_csv(self.catalog_path, index=False)
            return True
            
        except Exception as e:
            logger.error(f"Failed to upsert catalog entry: {e}")
            return False
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics from catalog."""
        try:
            df = self.load_catalog()
            
            if df.empty:
                return {
                    'total_entries': 0,
                    'total_scenes': 0,
                    'total_shots': 0,
                    'preview_rows': []
                }
            
            # Convert numeric columns
            df['scene_count'] = pd.to_numeric(df['scene_count'], errors='coerce').fillna(0)
            df['total_shots'] = pd.to_numeric(df['total_shots'], errors='coerce').fillna(0)
            
            summary = {
                'total_entries': len(df),
                'total_scenes': int(df['scene_count'].sum()),
                'total_shots': int(df['total_shots'].sum()),
                'preview_rows': df.head(2).to_dict('records') if not df.empty else []
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Failed to generate catalog summary: {e}")
            return {
                'total_entries': 0,
                'total_scenes': 0, 
                'total_shots': 0,
                'preview_rows': []
            }