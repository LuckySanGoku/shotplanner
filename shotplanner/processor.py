"""Core screenplay processing functionality."""

import re
import json
import logging
from pathlib import Path
from typing import List, Optional, Dict, Any, Tuple
import yaml

from .schemas import Scene, Shot, ScriptSidecar, normalize_shot_size, normalize_shot_type


logger = logging.getLogger(__name__)


class ScreenplayProcessor:
    """Processes screenplay files and shotlists."""
    
    SCENE_REGEX = re.compile(
        r'^(INT\.|EXT\.|INT\./EXT\.|EXT\./INT\.|INT/EXT\.|EXT/INT\.|I/E\.)\s+',
        re.MULTILINE | re.IGNORECASE
    )
    
    def __init__(self, strict_mode: bool = False):
        """Initialize processor with optional strict mode."""
        self.strict_mode = strict_mode
    
    def split_scenes(self, script_text: str) -> List[Scene]:
        """Split screenplay text into scenes using regex."""
        scenes = []
        
        # Find all scene headers and their positions
        matches = list(self.SCENE_REGEX.finditer(script_text))
        
        if not matches:
            logger.warning("No scene headers found in script")
            return scenes
        
        for i, match in enumerate(matches):
            scene_start = match.start()
            
            # Find the end of this scene (start of next scene or end of text)
            if i + 1 < len(matches):
                scene_end = matches[i + 1].start()
            else:
                scene_end = len(script_text)
            
            # Extract scene text
            scene_text = script_text[scene_start:scene_end].strip()
            
            # Extract slugline (first line)
            lines = scene_text.split('\n')
            slugline = lines[0].strip()
            
            # Join remaining lines as scene text
            scene_body = '\n'.join(lines[1:]).strip() if len(lines) > 1 else ""
            
            scene = Scene(
                scene_index=i + 1,
                slugline=slugline,
                text=scene_body,
                shot_list=[]
            )
            scenes.append(scene)
        
        logger.info(f"Split script into {len(scenes)} scenes")
        return scenes
    
    def load_shotlist(self, shotlist_path: Path) -> Optional[Dict[str, Any]]:
        """Load shotlist from JSON file."""
        try:
            with open(shotlist_path, 'r', encoding='utf-8') as f:
                shotlist_data = json.load(f)
            logger.info(f"Loaded shotlist from {shotlist_path}")
            return shotlist_data
        except Exception as e:
            logger.error(f"Failed to load shotlist {shotlist_path}: {e}")
            if self.strict_mode:
                raise
            return None
    
    def load_metadata(self, metadata_path: Path, script_stem: str) -> Dict[str, Any]:
        """Load metadata for a specific script."""
        metadata = {}
        
        if metadata_path.exists():
            try:
                with open(metadata_path, 'r', encoding='utf-8') as f:
                    all_metadata = yaml.safe_load(f) or {}
                
                if script_stem in all_metadata:
                    metadata = all_metadata[script_stem]
                    logger.info(f"Loaded metadata for {script_stem}")
                else:
                    logger.warning(f"No metadata found for {script_stem}")
            except Exception as e:
                logger.error(f"Failed to load metadata from {metadata_path}: {e}")
                if self.strict_mode:
                    raise
        
        return metadata
    
    def normalize_shot(self, shot_data: Dict[str, Any]) -> Optional[Shot]:
        """Normalize a single shot, handling vocabulary mapping."""
        try:
            # Normalize shot size
            raw_size = shot_data.get('shot_size', '')
            normalized_size = normalize_shot_size(raw_size)
            if not normalized_size:
                logger.warning(f"Invalid shot size '{raw_size}', skipping shot {shot_data.get('shot_no')}")
                if self.strict_mode:
                    raise ValueError(f"Invalid shot size: {raw_size}")
                return None
            
            # Normalize shot type
            raw_type = shot_data.get('shot_type', '')
            normalized_type = normalize_shot_type(raw_type)
            if not normalized_type:
                logger.warning(f"Invalid shot type '{raw_type}', skipping shot {shot_data.get('shot_no')}")
                if self.strict_mode:
                    raise ValueError(f"Invalid shot type: {raw_type}")
                return None
            
            # Create shot with normalized values
            shot = Shot(
                shot_no=shot_data['shot_no'],
                description=shot_data['description'],
                shot_size=normalized_size,
                shot_type=normalized_type,
                notes=shot_data.get('notes', '')
            )
            return shot
            
        except Exception as e:
            logger.error(f"Failed to normalize shot {shot_data.get('shot_no', 'unknown')}: {e}")
            if self.strict_mode:
                raise
            return None
    
    def align_shotlist(self, scenes: List[Scene], shotlist_data: Optional[Dict[str, Any]]) -> List[Scene]:
        """Align shotlist data with scenes."""
        if not shotlist_data or 'scenes' not in shotlist_data:
            logger.warning("No shotlist data available for alignment")
            return scenes
        
        shotlist_scenes = shotlist_data['scenes']
        
        # Create lookup maps for alignment
        scene_by_index = {s['scene_index']: s for s in shotlist_scenes if 'scene_index' in s}
        scene_by_slugline = {s['slugline'].strip().upper(): s for s in shotlist_scenes if 'slugline' in s}
        
        aligned_count = 0
        
        for scene in scenes:
            # Try exact scene_index match first
            shotlist_scene = scene_by_index.get(scene.scene_index)
            
            # Fallback to slugline match
            if not shotlist_scene:
                shotlist_scene = scene_by_slugline.get(scene.slugline.strip().upper())
            
            if shotlist_scene and 'shots' in shotlist_scene:
                # Process shots
                shots = []
                for shot_data in shotlist_scene['shots']:
                    normalized_shot = self.normalize_shot(shot_data)
                    if normalized_shot:
                        shots.append(normalized_shot)
                
                scene.shot_list = shots
                aligned_count += 1
                logger.debug(f"Aligned {len(shots)} shots to scene {scene.scene_index}: {scene.slugline}")
            else:
                logger.debug(f"No shotlist found for scene {scene.scene_index}: {scene.slugline}")
        
        logger.info(f"Aligned shotlists for {aligned_count}/{len(scenes)} scenes")
        return scenes
    
    def process_script(self, script_path: Path, shotlist_path: Optional[Path], 
                      metadata_path: Path) -> ScriptSidecar:
        """Process a single script file with optional shotlist."""
        script_stem = script_path.stem
        
        # Load script text
        with open(script_path, 'r', encoding='utf-8') as f:
            script_text = f.read()
        
        # Split into scenes
        scenes = self.split_scenes(script_text)
        
        # Load shotlist if available
        shotlist_data = None
        if shotlist_path and shotlist_path.exists():
            shotlist_data = self.load_shotlist(shotlist_path)
        
        # Align shotlist with scenes
        scenes = self.align_shotlist(scenes, shotlist_data)
        
        # Load metadata
        metadata = self.load_metadata(metadata_path, script_stem)
        
        # Create sidecar
        sidecar = ScriptSidecar(
            title=metadata.get('title', script_stem),
            year=metadata.get('year'),
            type=metadata.get('type', 'Shooting Script'),
            episode=metadata.get('episode'),
            source_url=metadata.get('source_url'),
            license_notes=metadata.get('license_notes'),
            include_in_corpus=metadata.get('include_in_corpus', True),
            raw_path=str(script_path),
            scenes=scenes
        )
        
        logger.info(f"Processed script {script_path} -> {len(scenes)} scenes")
        return sidecar