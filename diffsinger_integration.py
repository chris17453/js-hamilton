#!/usr/bin/env python3
"""
DiffSinger Integration for JavaScriptilton
Direct CLI singing synthesis without GUI
"""

import json
import subprocess
import tempfile
from pathlib import Path
from coqui_parser import CoquiTTSParser

class DiffSingerGenerator:
    def __init__(self, diffsinger_path: str = "DiffSinger", output_dir: str = "singing_audio"):
        self.diffsinger_path = Path(diffsinger_path)
        self.output_dir = Path(output_dir)
        self.parser = CoquiTTSParser()
        
        # Character to voice mappings for DiffSinger voicebanks
        self.character_voices = {
            "ALEXANDER_ASYNC": "opencpop",      # Energetic male voice
            "AARON_EQUALS": "m4singer_alto",    # Smooth male voice
            "GEORGE_STRICT": "m4singer_bass",   # Deep authoritative voice
            "UNDINE": "opencpop_female",        # Ethereal female voice
            "TECHNICAL_DEBT": "m4singer_soprano", # Seductive female voice
            "FALSINA": "m4singer_soprano",
            "ZERA": "m4singer_alto", 
            "EMPTINA": "m4singer_soprano",
            # Add more mappings as needed
        }
        
        self.output_dir.mkdir(exist_ok=True)
    
    def create_note_sequence(self, text: str, character: str) -> dict:
        """Create a note sequence for DiffSinger from text"""
        # Simple mapping: each syllable gets a note
        # In reality, you'd want proper musical notation
        words = text.split()
        
        notes = []
        current_time = 0.0
        
        for word in words:
            # Simple heuristic: longer words get longer notes
            duration = max(0.5, len(word) * 0.1)
            
            # Map character to pitch range
            if character in ["AARON_EQUALS", "GEORGE_STRICT", "THOMAS_CALLBACK"]:
                pitch = 60  # Middle C (male range)
            elif character in ["UNDINE", "FALSINA", "TECHNICAL_DEBT"]:
                pitch = 72  # High C (female range)
            else:
                pitch = 66  # Default mid-range
            
            notes.append({
                "start": current_time,
                "duration": duration,
                "pitch": pitch,
                "lyric": word
            })
            
            current_time += duration
        
        return {
            "notes": notes,
            "total_duration": current_time
        }
    
    def generate_diffsinger_input(self, song_file: str) -> dict:
        """Generate DiffSinger input files from song markdown"""
        song = self.parser.parse_song_file(song_file)
        song_name = Path(song_file).stem
        
        diffsinger_inputs = []
        
        for line in song.character_lines:
            if line.is_musical_direction or not line.text.strip():
                continue
            
            # Get voice for character
            voice = self.character_voices.get(line.character, "opencpop")
            
            # Create note sequence
            notes = self.create_note_sequence(line.text, line.character)
            
            # DiffSinger input format
            ds_input = {
                "voice": voice,
                "notes": notes["notes"],
                "character": line.character,
                "line_number": line.line_number
            }
            
            diffsinger_inputs.append(ds_input)
        
        return {
            "song_name": song_name,
            "inputs": diffsinger_inputs
        }
    
    def export_to_midi_lyrics(self, ds_data: dict) -> str:
        """Export to MIDI + lyrics format for DiffSinger"""
        # Create temporary files
        temp_dir = Path(tempfile.mkdtemp())
        
        for i, input_data in enumerate(ds_data["inputs"]):
            # Create lyrics file
            lyrics_file = temp_dir / f"segment_{i:03d}_lyrics.txt"
            with open(lyrics_file, 'w') as f:
                for note in input_data["notes"]:
                    f.write(f"{note['lyric']} ")
            
            # Create note timing file (simplified format)
            timing_file = temp_dir / f"segment_{i:03d}_timing.json"
            with open(timing_file, 'w') as f:
                json.dump(input_data["notes"], f, indent=2)
        
        return str(temp_dir)
    
    def run_diffsinger_synthesis(self, input_dir: str, voice: str, output_file: str):
        """Run DiffSinger synthesis via CLI"""
        cmd = [
            "python", str(self.diffsinger_path / "synthesize.py"),
            "--input_dir", input_dir,
            "--voice", voice,
            "--output", output_file,
            "--mode", "single"
        ]
        
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            print(f"✅ Generated: {output_file}")
            return True
        except subprocess.CalledProcessError as e:
            print(f"❌ DiffSinger error: {e.stderr}")
            return False
    
    def generate_song_singing(self, song_file: str):
        """Generate singing audio for a complete song"""
        print(f"🎵 Processing song for singing: {song_file}")
        
        # Generate DiffSinger inputs
        ds_data = self.generate_diffsinger_input(song_file)
        
        song_output_dir = self.output_dir / ds_data["song_name"]
        song_output_dir.mkdir(exist_ok=True)
        
        # Process each character line
        for i, input_data in enumerate(ds_data["inputs"]):
            character = input_data["character"]
            voice = input_data["voice"]
            
            print(f"🎤 Generating singing for {character} with voice {voice}")
            
            # Export input files
            temp_dir = self.export_to_midi_lyrics({"inputs": [input_data]})
            
            # Generate output filename
            output_file = song_output_dir / f"{i:03d}_{character.lower()}_singing.wav"
            
            # Run DiffSinger
            success = self.run_diffsinger_synthesis(temp_dir, voice, str(output_file))
            
            if not success:
                print(f"⚠️  Failed to generate singing for {character}")
        
        print(f"✅ Completed singing generation for {ds_data['song_name']}")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate singing audio with DiffSinger')
    parser.add_argument('--diffsinger-path', default='DiffSinger', help='Path to DiffSinger installation')
    parser.add_argument('--output-dir', default='singing_audio', help='Output directory')
    parser.add_argument('--song', help='Generate singing for specific song file')
    parser.add_argument('--list-voices', action='store_true', help='List available DiffSinger voices')
    
    args = parser.parse_args()
    
    generator = DiffSingerGenerator(args.diffsinger_path, args.output_dir)
    
    if args.list_voices:
        print("📋 Available DiffSinger voices:")
        for character, voice in generator.character_voices.items():
            print(f"  {character:25} → {voice}")
        return
    
    if args.song:
        generator.generate_song_singing(args.song)
    else:
        print("Specify --song to generate singing audio")

if __name__ == "__main__":
    main()