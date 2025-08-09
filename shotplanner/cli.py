"""CLI interface for shotplanner."""

import json
import logging
from pathlib import Path
from typing import Optional
import click
from rich.console import Console
from rich.progress import track
from rich.logging import RichHandler
from rich.table import Table

from .processor import ScreenplayProcessor
from .catalog import CatalogManager


console = Console()


def setup_logging(log_dir: Path, verbose: bool = False):
    """Setup logging configuration."""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "shotplanner.log"
    
    level = logging.DEBUG if verbose else logging.INFO
    
    # Configure root logger
    logging.basicConfig(
        level=level,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            RichHandler(console=console, rich_tracebacks=True)
        ]
    )


@click.group()
@click.version_option()
def main():
    """Screenplay processing pipeline for TXT scripts and shotlists."""
    pass


@main.command()
@click.option('--raw-dir', required=True, type=click.Path(exists=True, path_type=Path),
              help='Directory containing raw scripts and shotlists')
@click.option('--out-dir', required=True, type=click.Path(path_type=Path),
              help='Output directory for processed files')
@click.option('--manifest', required=True, type=click.Path(path_type=Path),
              help='Path to catalog CSV file')
@click.option('--dry-run', is_flag=True, help='Show what would be processed without writing files')
@click.option('--strict', is_flag=True, help='Fail fast on any validation errors')
@click.option('--report', type=click.Path(path_type=Path), help='Generate JSON report file')
@click.option('--verbose', '-v', is_flag=True, help='Enable verbose logging')
def ingest(raw_dir: Path, out_dir: Path, manifest: Path, dry_run: bool, 
          strict: bool, report: Optional[Path], verbose: bool):
    """Ingest and process screenplay files and shotlists."""
    
    # Setup logging
    logs_dir = Path("logs")
    setup_logging(logs_dir, verbose)
    logger = logging.getLogger(__name__)
    
    console.print(f"[bold blue]Shotplanner Pipeline[/bold blue]")
    console.print(f"Raw directory: {raw_dir}")
    console.print(f"Output directory: {out_dir}")
    console.print(f"Manifest: {manifest}")
    if dry_run:
        console.print("[yellow]DRY RUN MODE - No files will be written[/yellow]")
    
    # Initialize components
    processor = ScreenplayProcessor(strict_mode=strict)
    catalog_manager = CatalogManager(manifest)
    
    # Discover scripts
    scripts_dir = raw_dir / "shooting_scripts"
    shotlists_dir = raw_dir / "shotlists"
    metadata_path = raw_dir / "metadata.yaml"
    
    if not scripts_dir.exists():
        console.print(f"[red]Scripts directory not found: {scripts_dir}[/red]")
        return
    
    script_files = list(scripts_dir.glob("*.txt"))
    console.print(f"Found {len(script_files)} script files")
    
    if not script_files:
        console.print("[yellow]No script files found to process[/yellow]")
        return
    
    # Process files
    processed_count = 0
    error_count = 0
    sidecar_paths = []
    report_data = {
        'processed': [],
        'errors': [],
        'summary': {}
    }
    
    # Ensure output directory exists
    if not dry_run:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "text").mkdir(parents=True, exist_ok=True)
    
    for script_path in track(script_files, description="Processing scripts..."):
        try:
            script_stem = script_path.stem
            
            # Look for corresponding shotlist
            shotlist_path = shotlists_dir / f"{script_stem}.json"
            if not shotlist_path.exists():
                shotlist_path = None
                logger.warning(f"No shotlist found for {script_stem}")
            
            # Process script
            sidecar = processor.process_script(script_path, shotlist_path, metadata_path)
            
            # Generate output path
            output_path = out_dir / "text" / f"{script_stem}.json"
            sidecar_paths.append(str(output_path.absolute()))
            
            if not dry_run:
                # Write sidecar JSON
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(sidecar.model_dump(), f, indent=2, default=str)
                
                # Update catalog
                catalog_manager.upsert_entry(sidecar, str(output_path))
            
            processed_count += 1
            
            # Add to report
            report_data['processed'].append({
                'script': str(script_path),
                'shotlist': str(shotlist_path) if shotlist_path else None,
                'output': str(output_path),
                'scenes': len(sidecar.scenes),
                'total_shots': sum(len(scene.shot_list) for scene in sidecar.scenes)
            })
            
            console.print(f"✅ {script_stem}: {len(sidecar.scenes)} scenes, "
                         f"{sum(len(s.shot_list) for s in sidecar.scenes)} shots")
            
        except Exception as e:
            error_count += 1
            error_msg = f"Failed to process {script_path}: {e}"
            logger.error(error_msg)
            console.print(f"[red]❌ {script_path.stem}: {e}[/red]")
            
            report_data['errors'].append({
                'script': str(script_path),
                'error': str(e)
            })
            
            if strict:
                raise
    
    # Generate summary
    if not dry_run:
        catalog_summary = catalog_manager.get_summary()
    else:
        catalog_summary = {'total_entries': 0, 'total_scenes': 0, 'total_shots': 0, 'preview_rows': []}
    
    report_data['summary'] = {
        'scripts_discovered': len(script_files),
        'scripts_processed': processed_count,
        'errors': error_count,
        'catalog_entries': catalog_summary['total_entries'],
        'total_scenes': catalog_summary['total_scenes'],
        'total_shots': catalog_summary['total_shots']
    }
    
    # Write report
    if report:
        report.parent.mkdir(parents=True, exist_ok=True)
        with open(report, 'w') as f:
            json.dump(report_data, f, indent=2)
        console.print(f"Report written to: {report}")
    
    # Print success summary
    console.print("\n[bold green]Processing Complete![/bold green]")
    console.print(f"✅ Scripts discovered: {len(script_files)}")
    console.print(f"✅ Scripts processed: {processed_count}")
    if error_count:
        console.print(f"❌ Errors: {error_count}")
    
    if not dry_run:
        console.print(f"✅ Catalog entries: {catalog_summary['total_entries']}")
        console.print(f"✅ Total scenes: {catalog_summary['total_scenes']}")
        console.print(f"✅ Total shots: {catalog_summary['total_shots']}")
        
        console.print(f"\n✅ Generated sidecars:")
        for path in sidecar_paths:
            console.print(f"  {path}")
        
        # Show catalog preview
        if catalog_summary['preview_rows']:
            console.print(f"\n✅ Sample catalog preview:")
            table = Table()
            headers = ['title', 'year', 'scene_count', 'total_shots']
            for header in headers:
                table.add_column(header)
            
            for row in catalog_summary['preview_rows']:
                table.add_row(
                    str(row.get('title', '')),
                    str(row.get('year', '')),
                    str(row.get('scene_count', '0')),
                    str(row.get('total_shots', '0'))
                )
            console.print(table)


if __name__ == '__main__':
    main()