# JavaScriptilton Coqui TTS Setup Guide

## Overview
This script parses the JavaScriptilton musical markdown files and generates Coqui TTS scripts for audio production.

## Installation

### 1. Install Dependencies with uv
```bash
uv sync
```

This will install all dependencies including Coqui TTS.

## Usage

### 1. Parse All Songs
```bash
python coqui_parser.py
```

This will:
- Parse all `act*_song*.md` files in the `story/` directory
- Extract character dialogue and musical directions
- Generate individual Coqui TTS scripts for each song
- Create a master index of all characters and voice models needed

### 2. Prepare Voice Samples

Create voice samples (6-10 seconds each) for each character:

```
voice_samples/
├── young_male_energetic.wav          # Alexander Async
├── smooth_male_baritone.wav          # Aaron Equals  
├── deep_male_authoritative.wav       # George Strict
├── ethereal_female_mysterious.wav    # Undine
├── seductive_female_electronic.wav   # Technical Debt
└── ... (see voice_models_needed in master_index.json)
```

### 3. Generate Audio

Run the generated scripts:
```bash
python coqui_output/act1_song1_the_equality_review_coqui_script.py
python coqui_output/act1_song2_wait_for_nan_coqui_script.py
# ... etc
```

## Output Structure

```
coqui_output/
├── master_index.json                 # Complete project overview
├── act1_song1_*_coqui_script.py     # Generated TTS scripts
└── output/
    ├── act1_song1_the_equality_review/
    │   ├── 001_aaron_equals.wav
    │   ├── 002_george_strict.wav
    │   ├── segments.json
    │   └── ...
    └── act1_song2_wait_for_nan/
        └── ...
```

## Script Features

### Character Parsing
- Extracts `<CHARACTER_NAME>` tags from markdown
- Maps characters to voice profiles
- Handles overlapping vocals and ensemble pieces

### Musical Direction Handling
- Parses `[MUSICAL_DIRECTION: ...]` annotations
- Includes timing and style information in comments
- Preserves structure for post-production

### Text Cleaning
- Removes stage directions in parentheses
- Normalizes punctuation for TTS
- Maintains emotional emphasis

### Voice Model Management
- Pre-defined character-to-voice mappings
- Automatic detection of required voice models
- Easy voice sample organization

## Character Voice Profiles

| Character | Voice Profile | Description |
|-----------|---------------|-------------|
| Alexander Async | young_male_energetic | Fast-paced, enthusiastic |
| Aaron Equals | smooth_male_baritone | Persuasive, slightly menacing |
| George Strict | deep_male_authoritative | Presidential, reliable |
| Undine | ethereal_female_mysterious | Ghostly, increasingly unhinged |
| Technical Debt | seductive_female_electronic | Tempting, with electronic processing |

See `master_index.json` for complete character list.

## Customization

### Adding New Characters
1. Add character to `character_voice_map` in `CoquiTTSParser.__init__()`
2. Create corresponding voice sample
3. Re-run parser

### Modifying Voice Profiles
Edit the `character_voice_map` dictionary to change voice assignments.

### Text Processing
Modify `_clean_text_for_tts()` method to adjust text cleaning rules.

## Troubleshooting

### Common Issues
- **Missing voice samples**: Check `voice_samples/` directory
- **GPU memory errors**: Reduce batch size or use CPU
- **Character not found**: Verify character names match exactly

### Performance Tips
- Use GPU for faster generation: `device = 'cuda'`
- Process songs in batches to manage memory
- Use shorter voice samples (6-10 seconds) for faster training

## Next Steps
1. Generate all audio segments
2. Use audio editing software (Audacity, Reaper) to:
   - Add musical backing tracks
   - Mix character voices
   - Add effects and transitions
   - Master final musical tracks