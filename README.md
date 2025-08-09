# Shotplanner

A screenplay processing pipeline that ingests TXT scripts and their paired shotlists, validates/normalizes them, splits scripts into scenes, aligns scenes to shotlists, and outputs structured JSON + catalog.

## Quick Start (5 minutes)

1. **Install the package**:
```bash
pip install -e .
```

2. **Run the pipeline** with sample data:
```bash
python -m shotplanner.cli ingest \
  --raw-dir shotplanner_data/raw \
  --out-dir shotplanner_data/processed \
  --manifest shotplanner_data/manifests/catalog.csv
```

3. **Check the results**:
- JSON sidecars: `shotplanner_data/processed/text/`
- Master catalog: `shotplanner_data/manifests/catalog.csv`

## Features

- **Scene Splitting**: Automatically splits screenplay text using regex patterns
- **Shotlist Alignment**: Matches shots to scenes by index or slugline
- **Vocabulary Normalization**: Standardizes shot sizes and types using mapping tables
- **Schema Validation**: Strict Pydantic validation with optional error handling
- **Catalog Management**: Maintains CSV catalog with metadata and statistics
- **Idempotent Processing**: Safe to re-run without duplicating entries

## Directory Structure

```
shotplanner_data/
  raw/
    shooting_scripts/        # *.txt script files (UTF-8)
    shotlists/              # *.json shotlist files
    metadata.yaml           # script metadata (optional)
  processed/
    text/                   # output: {script}.json sidecars
  manifests/
    catalog.csv             # master catalog index
logs/
  shotplanner.log           # processing logs
```

## Input Formats

### Script Files (`*.txt`)
Standard screenplay format with scene headers:
```
EXT. HOTEL LOBBY - DAY

The grand marble lobby bustles with guests.

INT. GUSTAVE'S OFFICE - CONTINUOUS

Gustave reviews the daily reports.
```

### Shotlist Files (`*.json`)
```json
{
  "scenes": [
    {
      "scene_index": 1,
      "slugline": "EXT. HOTEL LOBBY - DAY",
      "shots": [
        {
          "shot_no": 1,
          "description": "Wide establishing shot of lobby",
          "shot_size": "WIDE",
          "shot_type": "Static"
        }
      ]
    }
  ]
}
```

### Metadata File (`metadata.yaml`)
```yaml
sample:
  title: "Sample Script"
  year: 2024
  type: "Shooting Script"
  license_notes: "Test data"
  include_in_corpus: true
```

## Schema Documentation

### Shot Sizes (Normalized)
- `ECU` - Extreme Close Up
- `CU` - Close Up
- `MCU` - Medium Close Up
- `MS` - Medium Shot
- `MLS` - Medium Long Shot
- `WS` - Wide Shot
- `EWS` - Extreme Wide Shot
- `Insert` - Insert Shot

**Accepted Synonyms**: "WIDE" → "WS", "CLOSE UP" → "CU", "ESTABLISHING" → "EWS", etc.

### Shot Types (Normalized)
- `Static`, `Pan`, `Tilt`, `Dolly`, `Truck`, `Crane`
- `Steadicam`, `Handheld`, `Aerial`, `Over-Shoulder`
- `POV`, `Two-Shot`, `High Angle`, `Low Angle`

**Accepted Synonyms**: "OTS" → "Over-Shoulder", "TRACKING" → "Dolly", "GIMBAL" → "Steadicam", etc.

## CLI Usage

```bash
python -m shotplanner.cli ingest [OPTIONS]

Options:
  --raw-dir PATH          Directory containing raw scripts and shotlists [required]
  --out-dir PATH          Output directory for processed files [required]  
  --manifest PATH         Path to catalog CSV file [required]
  --dry-run               Show what would be processed without writing files
  --strict                Fail fast on any validation errors
  --report PATH           Generate JSON report file
  --verbose, -v           Enable verbose logging
  --help                  Show this message and exit
```

### Examples

**Basic processing**:
```bash
python -m shotplanner.cli ingest \
  --raw-dir shotplanner_data/raw \
  --out-dir shotplanner_data/processed \
  --manifest shotplanner_data/manifests/catalog.csv
```

**Dry run with verbose logging**:
```bash
python -m shotplanner.cli ingest \
  --raw-dir shotplanner_data/raw \
  --out-dir shotplanner_data/processed \
  --manifest shotplanner_data/manifests/catalog.csv \
  --dry-run --verbose
```

**Strict validation with report**:
```bash
python -m shotplanner.cli ingest \
  --raw-dir shotplanner_data/raw \
  --out-dir shotplanner_data/processed \
  --manifest shotplanner_data/manifests/catalog.csv \
  --strict --report logs/report.json
```

## Output Formats

### JSON Sidecar (`{script}.json`)
Complete processed script with aligned shots:
```json
{
  "title": "Sample Script",
  "year": 2024,
  "type": "Shooting Script", 
  "raw_path": "raw/shooting_scripts/sample.txt",
  "scenes": [
    {
      "scene_index": 1,
      "slugline": "EXT. HOTEL LOBBY - DAY",
      "text": "The grand marble lobby bustles...",
      "shot_list": [
        {
          "shot_no": 1,
          "description": "Wide establishing shot of lobby",
          "shot_size": "WS",
          "shot_type": "Static",
          "notes": ""
        }
      ]
    }
  ]
}
```

### Catalog CSV (`catalog.csv`)
Master index of all processed scripts:
```csv
title,year,type,episode,source_url,license_notes,raw_path,text_json_path,include_in_corpus,scene_count,total_shots
Sample Script,2024,Shooting Script,,,Test data,raw/shooting_scripts/sample.txt,processed/text/sample.json,true,2,2
```

## Assumptions Made

1. **Scene Headers**: Scripts use standard format starting with `INT.`, `EXT.`, `INT/EXT.`, `EXT/INT.`, or `I/E.`
2. **File Encoding**: All text files are UTF-8 encoded
3. **Shotlist Format**: Initial support for JSON format only (CSV support planned for Phase 2)
4. **Scene Alignment**: Exact matching by scene_index or slugline (fuzzy matching planned for Phase 2)
5. **Vocabulary**: Comprehensive synonym mapping covers most common variations
6. **Error Handling**: Non-strict mode logs warnings and continues; strict mode fails fast

## Running Tests

```bash
# Install test dependencies
pip install pytest

# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_scene_split.py

# Run with verbose output
pytest -v tests/
```

## Troubleshooting

### Common Issues

**No scenes found in script**
- Check that scene headers match expected patterns (`INT.`, `EXT.`, etc.)
- Ensure proper capitalization and punctuation
- Use `--verbose` flag to see detailed parsing logs

**Shotlist alignment failures**
- Verify scene_index numbers match between script and shotlist
- Check slugline text matches exactly (case-insensitive)
- Review alignment logs in `logs/shotplanner.log`

**Vocabulary validation errors**
- Check shot_size and shot_type values against supported vocabulary
- Use `--strict` mode to fail fast on invalid values
- Review synonym mappings in `shotplanner/schemas.py`

**File encoding issues**
- Ensure all text files are UTF-8 encoded
- Check for BOM characters or special encoding

**Permission errors**
- Verify write permissions for output directories
- Check that catalog parent directory exists

### Debug Tips

1. **Use dry run mode** to validate inputs without writing files:
   ```bash
   --dry-run --verbose
   ```

2. **Check logs** for detailed processing information:
   ```bash
   tail -f logs/shotplanner.log
   ```

3. **Generate processing report** for analysis:
   ```bash
   --report logs/report.json
   ```

4. **Test with minimal data** to isolate issues:
   - Start with a single script file
   - Use provided sample data first

## Development

### Project Structure
```
shotplanner/
  __init__.py
  schemas.py          # Pydantic models and vocabulary
  processor.py        # Core processing logic
  catalog.py          # Catalog CSV management  
  cli.py             # Click CLI interface
tests/               # Unit tests
  test_scene_split.py
  test_vocab_normalize.py
  test_schema_validation.py
  test_catalog.py
```

### Adding New Vocabulary

Update mapping tables in `shotplanner/schemas.py`:
```python
SHOT_SIZE_MAP["NEW_SYNONYM"] = "STANDARD_VALUE"
SHOT_TYPE_MAP["NEW_SYNONYM"] = "STANDARD_VALUE"
```

### Contributing

1. Add comprehensive unit tests for new features
2. Follow existing code patterns and naming conventions  
3. Update vocabulary mappings as needed
4. Ensure all tests pass: `pytest tests/`
5. Update documentation for user-facing changes