#!/usr/bin/env python3
"""
JavaScriptilton Coqui TTS Parser
Parses markdown song files and extracts data for Coqui TTS audio generation
"""

import re
import os
import json
from pathlib import Path
from dataclasses import dataclass, asdict
from typing import List, Dict, Optional, Tuple
import yaml

@dataclass
class CharacterLine:
    character: str
    text: str
    line_number: int
    is_musical_direction: bool = False
    is_overlapping: bool = False
    
@dataclass
class SongMetadata:
    title: str
    act: str
    song_number: int
    tempo: str
    style: str
    key: str
    characters: List[str]
    file_path: str
    
@dataclass
class ProcessedSong:
    metadata: SongMetadata
    character_lines: List[CharacterLine]
    musical_directions: List[str]
    
class CoquiTTSParser:
    def __init__(self, story_directory: str = "story"):
        self.story_dir = Path(story_directory)
        self.character_voice_map = {
            "ALEXANDER_ASYNC": "young_male_energetic",
            "AARON_EQUALS": "smooth_male_baritone",
            "GEORGE_STRICT": "deep_male_authoritative", 
            "THOMAS_CALLBACK": "mature_male_baritone",
            "UNDINE": "ethereal_female_mysterious",
            "FALSINA": "confident_female_soprano",
            "ZERA": "mathematical_female_alto",
            "EMPTINA": "young_female_soprano",
            "NULLA": "mysterious_female_mezzo",
            "NANA": "quirky_female_character",
            "TECHNICAL_DEBT": "seductive_female_electronic",
            "DEVELOPER": "tired_male_overworked",
            "JUNIOR_DEV": "young_anxious_mixed",
            "SENIOR_DEV": "wise_male_experienced",
            "LEAD_DEVELOPER": "intense_emotional_mixed",
            "PROJECT_MANAGER": "stressed_urgent_mixed",
            "FUTURE_SELF": "regretful_wise_mixed",
            "ASI_INSERTION": "young_energetic_mixed",
            "SEMICOLON_PURIST": "traditional_pompous_male",
            "DEVELOPER_CHORUS": "mixed_anxious_chorus",
            "DEVELOPER_CROWD": "mixed_crowd_voices",
            "ERROR_CHORUS": "robotic_mechanical_chorus",
            "CALCULATOR_CHORUS": "robotic_mathematical_chorus",
            "CODE_CHORUS": "ethereal_layered_chorus",
            "COMPANY": "full_ensemble_mixed",
            "ALL": "full_ensemble_mixed",
            "ALL_THREE": "trio_female_harmonies",
            "ALL_SIX": "sextet_mixed_harmonies",
            "ALL_CHARACTERS": "full_cast_ensemble"
        }
        
    def extract_song_metadata(self, content: str, file_path: str) -> SongMetadata:
        """Extract metadata from song markdown file"""
        lines = content.split('\n')
        
        # Extract title
        title_match = re.search(r'^# (.+)', content, re.MULTILINE)
        title = title_match.group(1) if title_match else "Unknown Title"
        
        # Extract act and song number from filename
        filename = Path(file_path).stem
        act_match = re.search(r'act(\d+)', filename)
        song_match = re.search(r'song(\d+)', filename)
        
        act = f"Act {act_match.group(1)}" if act_match else "Unknown Act"
        song_number = int(song_match.group(1)) if song_match else 0
        
        # Extract musical metadata
        tempo = self._extract_field(content, "Tempo")
        style = self._extract_field(content, "Style") 
        key = self._extract_field(content, "Key")
        
        # Extract characters
        characters = self._extract_characters(content)
        
        return SongMetadata(
            title=title,
            act=act,
            song_number=song_number,
            tempo=tempo,
            style=style,
            key=key,
            characters=characters,
            file_path=file_path
        )
    
    def _extract_field(self, content: str, field_name: str) -> str:
        """Extract a specific field from the metadata section"""
        pattern = rf'\*\*{field_name}:\*\* (.+)'
        match = re.search(pattern, content)
        return match.group(1) if match else "Unknown"
    
    def _extract_characters(self, content: str) -> List[str]:
        """Extract all character names from the file"""
        character_pattern = r'<([A-Z_]+)>'
        characters = set(re.findall(character_pattern, content))
        return sorted(list(characters))
    
    def parse_song_content(self, content: str) -> List[CharacterLine]:
        """Parse the main song content and extract character lines"""
        lines = content.split('\n')
        character_lines = []
        line_number = 0
        
        in_lyrics_section = False
        
        for line in lines:
            line_number += 1
            line = line.strip()
            
            # Skip until we find the lyrics section (marked by ```)
            if line == '```' and not in_lyrics_section:
                in_lyrics_section = True
                continue
            elif line == '```' and in_lyrics_section:
                break
            elif not in_lyrics_section:
                continue
                
            # Parse musical directions
            if line.startswith('[MUSICAL_DIRECTION:'):
                musical_dir = re.sub(r'\[MUSICAL_DIRECTION: (.+)\]', r'\1', line)
                character_lines.append(CharacterLine(
                    character="MUSICAL_DIRECTION",
                    text=musical_dir,
                    line_number=line_number,
                    is_musical_direction=True
                ))
                continue
            
            # Parse character lines
            character_match = re.match(r'<([A-Z_]+)>', line)
            if character_match:
                character = character_match.group(1)
                # Get the rest of the line after the character tag
                text_start = line.find('>') + 1
                text = line[text_start:].strip()
                
                # Check for overlapping vocals (indicated by parentheses)
                is_overlapping = '(overlapping' in text.lower()
                
                character_lines.append(CharacterLine(
                    character=character,
                    text=text,
                    line_number=line_number,
                    is_overlapping=is_overlapping
                ))
                continue
            
            # Handle continuation lines (no character tag)
            if line and character_lines and not character_lines[-1].is_musical_direction:
                character_lines[-1].text += " " + line
        
        return character_lines
    
    def parse_song_file(self, file_path: str) -> ProcessedSong:
        """Parse a complete song markdown file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        metadata = self.extract_song_metadata(content, file_path)
        character_lines = self.parse_song_content(content)
        
        # Extract just musical directions for reference
        musical_directions = [
            line.text for line in character_lines 
            if line.is_musical_direction
        ]
        
        return ProcessedSong(
            metadata=metadata,
            character_lines=character_lines,
            musical_directions=musical_directions
        )
    
    def generate_coqui_script(self, song: ProcessedSong, output_dir: str = "coqui_output"):
        """Generate Coqui TTS script for a song"""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        song_name = Path(song.metadata.file_path).stem
        script_lines = []
        
        script_lines.append("# Coqui TTS Generation Script")
        script_lines.append(f"# Song: {song.metadata.title}")
        script_lines.append(f"# {song.metadata.act}, Song {song.metadata.song_number}")
        script_lines.append("")
        
        # Add imports and setup
        script_lines.extend([
            "import torch",
            "from TTS.api import TTS",
            "import soundfile as sf",
            "import numpy as np",
            "from pathlib import Path",
            "",
            "# Initialize Coqui TTS",
            "device = 'cuda' if torch.cuda.is_available() else 'cpu'",
            "tts = TTS('tts_models/multilingual/multi-dataset/xtts_v2').to(device)",
            "",
            f"# Voice models for {song.metadata.title}",
            "voice_models = {"
        ])
        
        # Add voice model mappings
        for character in song.metadata.characters:
            if character in self.character_voice_map:
                voice_profile = self.character_voice_map[character]
                script_lines.append(f"    '{character}': 'voice_samples/{voice_profile}.wav',")
        
        script_lines.extend([
            "}",
            "",
            "# Generated audio segments",
            "audio_segments = []",
            "segment_info = []",
            ""
        ])
        
        # Generate TTS calls for each character line
        segment_id = 0
        for line in song.character_lines:
            if line.is_musical_direction:
                script_lines.append(f"# Musical Direction: {line.text}")
                continue
                
            if not line.text.strip():
                continue
                
            # Clean the text for TTS
            clean_text = self._clean_text_for_tts(line.text)
            
            script_lines.extend([
                f"# Segment {segment_id}: {line.character}",
                f"text_{segment_id} = '''{clean_text}'''",
                f"if '{line.character}' in voice_models:",
                f"    audio_{segment_id} = tts.tts(text=text_{segment_id}, speaker_wav=voice_models['{line.character}'], language='en')",
                f"    audio_segments.append(audio_{segment_id})",
                f"    segment_info.append({{'character': '{line.character}', 'text': text_{segment_id}, 'segment_id': {segment_id}}})",
                f"else:",
                f"    print(f'Warning: No voice model for {line.character}')",
                ""
            ])
            
            segment_id += 1
        
        # Add saving logic
        script_lines.extend([
            "# Save individual segments",
            f"output_dir = Path('output/{song_name}')",
            "output_dir.mkdir(parents=True, exist_ok=True)",
            "",
            "for i, (audio, info) in enumerate(zip(audio_segments, segment_info)):",
            "    filename = f\"{i:03d}_{info['character'].lower()}.wav\"",
            "    sf.write(output_dir / filename, audio, 22050)",
            "    print(f'Saved: {filename}')",
            "",
            "# Save segment information",
            "import json",
            "with open(output_dir / 'segments.json', 'w') as f:",
            "    json.dump(segment_info, f, indent=2)",
            "",
            "print(f'Generated {len(audio_segments)} audio segments for {song.metadata.title}')"
        ])
        
        # Save the script
        script_file = output_path / f"{song_name}_coqui_script.py"
        with open(script_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(script_lines))
        
        return script_file
    
    def _clean_text_for_tts(self, text: str) -> str:
        """Clean text for TTS processing"""
        # Remove stage directions in parentheses
        text = re.sub(r'\([^)]*\)', '', text)
        
        # Remove repeated punctuation
        text = re.sub(r'[!]{2,}', '!', text)
        text = re.sub(r'[?]{2,}', '?', text)
        text = re.sub(r'[.]{2,}', '...', text)
        
        # Clean up extra whitespace
        text = ' '.join(text.split())
        
        return text.strip()
    
    def process_all_songs(self, output_dir: str = "coqui_output") -> Dict[str, ProcessedSong]:
        """Process all song files in the story directory"""
        song_files = list(self.story_dir.glob("act*_song*.md"))
        processed_songs = {}
        
        for song_file in sorted(song_files):
            print(f"Processing: {song_file}")
            try:
                song = self.parse_song_file(str(song_file))
                script_file = self.generate_coqui_script(song, output_dir)
                processed_songs[song_file.stem] = song
                print(f"Generated script: {script_file}")
            except Exception as e:
                print(f"Error processing {song_file}: {e}")
        
        # Generate master index
        self._generate_master_index(processed_songs, output_dir)
        
        return processed_songs
    
    def _generate_master_index(self, songs: Dict[str, ProcessedSong], output_dir: str):
        """Generate a master index of all songs and characters"""
        index_data = {
            "songs": {},
            "characters": {},
            "voice_models_needed": set()
        }
        
        for song_key, song in songs.items():
            index_data["songs"][song_key] = {
                "title": song.metadata.title,
                "act": song.metadata.act,
                "song_number": song.metadata.song_number,
                "tempo": song.metadata.tempo,
                "style": song.metadata.style,
                "key": song.metadata.key,
                "character_count": len([line for line in song.character_lines if not line.is_musical_direction]),
                "duration_estimate_minutes": len([line for line in song.character_lines if not line.is_musical_direction]) * 0.1  # rough estimate
            }
            
            for character in song.metadata.characters:
                if character not in index_data["characters"]:
                    index_data["characters"][character] = {
                        "voice_profile": self.character_voice_map.get(character, "unknown"),
                        "appears_in_songs": []
                    }
                index_data["characters"][character]["appears_in_songs"].append(song_key)
                
                if character in self.character_voice_map:
                    index_data["voice_models_needed"].add(self.character_voice_map[character])
        
        # Convert set to list for JSON serialization
        index_data["voice_models_needed"] = sorted(list(index_data["voice_models_needed"]))
        
        # Save index
        index_file = Path(output_dir) / "master_index.json"
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index_data, f, indent=2)
        
        print(f"Generated master index: {index_file}")

def main():
    parser = CoquiTTSParser()
    
    print("JavaScriptilton Coqui TTS Parser")
    print("=" * 40)
    
    # Process all songs
    processed_songs = parser.process_all_songs()
    
    print(f"\nProcessed {len(processed_songs)} songs")
    print("\nVoice models needed:")
    
    all_voice_models = set()
    for song in processed_songs.values():
        for character in song.metadata.characters:
            if character in parser.character_voice_map:
                all_voice_models.add(parser.character_voice_map[character])
    
    for voice_model in sorted(all_voice_models):
        print(f"  - {voice_model}.wav")
    
    print(f"\nCoqui TTS scripts generated in 'coqui_output/' directory")
    print("Next steps:")
    print("1. Record voice samples for each character")
    print("2. Place voice samples in 'voice_samples/' directory")
    print("3. Run the generated Python scripts to create audio")

if __name__ == "__main__":
    main()