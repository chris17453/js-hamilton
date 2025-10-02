#!/usr/bin/env python3
"""
JavaScriptilton Dynamic Coqui TTS Generator
Directly generates audio from markdown files without creating intermediate scripts
"""

import torch
from TTS.api import TTS
import soundfile as sf
import numpy as np
from pathlib import Path
import json
import time
from coqui_parser import CoquiTTSParser

class DynamicCoquiGenerator:
    def __init__(self, use_builtin_voices: bool = True, voice_samples_dir: str = "voice_samples", output_dir: str = "generated_audio"):
        self.voice_samples_dir = Path(voice_samples_dir)
        self.output_dir = Path(output_dir)
        self.use_builtin_voices = use_builtin_voices
        self.parser = CoquiTTSParser()
        
        # Built-in voice mappings for different character types
        self.builtin_voice_map = {
            "young_male_energetic": "p225",       # Alexander Async
            "smooth_male_baritone": "p226",       # Aaron Equals
            "deep_male_authoritative": "p227",    # George Strict  
            "mature_male_baritone": "p232",       # Thomas Callback
            "ethereal_female_mysterious": "p230", # Undine
            "confident_female_soprano": "p229",   # Falsina
            "mathematical_female_alto": "p231",   # Zera
            "young_female_soprano": "p228",       # Emptina
            "mysterious_female_mezzo": "p233",    # Nulla
            "quirky_female_character": "p234",    # Nana
            "seductive_female_electronic": "p235", # Technical Debt
            "tired_male_overworked": "p236",      # Developer
            "young_anxious_mixed": "p237",        # Junior Dev
            "wise_male_experienced": "p238",      # Senior Dev
            "intense_emotional_mixed": "p239",    # Lead Developer
            "stressed_urgent_mixed": "p240",      # Project Manager
            "regretful_wise_mixed": "p241",       # Future Self
            "young_energetic_mixed": "p242",      # ASI Insertion
            "traditional_pompous_male": "p243",   # Semicolon Purist
            "mixed_anxious_chorus": "p244",       # Developer Chorus
            "mixed_crowd_voices": "p245",         # Developer Crowd
            "robotic_mechanical_chorus": "p246",  # Error Chorus
            "robotic_mathematical_chorus": "p247", # Calculator Chorus
            "ethereal_layered_chorus": "p248",    # Code Chorus
            "full_ensemble_mixed": "p249",        # Company
            "full_cast_ensemble": "p250",         # All Characters
            "trio_female_harmonies": "p251",      # All Three
            "sextet_mixed_harmonies": "p252",     # All Six
        }
        
        # Initialize TTS
        print("Initializing Coqui TTS...")
        self.device = 'cuda' if torch.cuda.is_available() else 'cpu'
        print(f"Using device: {self.device}")
        
        try:
            if self.use_builtin_voices:
                # Use a model that supports speaker selection
                self.tts = TTS('tts_models/en/vctk/vits').to(self.device)
                print("✅ Coqui TTS initialized with built-in voices")
                print(f"📢 Available speakers: {len(self.tts.speakers)} voices")
            else:
                self.tts = TTS('tts_models/multilingual/multi-dataset/xtts_v2').to(self.device)
                print("✅ Coqui TTS initialized for voice cloning")
        except Exception as e:
            print(f"❌ Failed to initialize TTS: {e}")
            raise
        
        # Create output directory
        self.output_dir.mkdir(exist_ok=True)
        
    def get_voice_for_character(self, character: str) -> str:
        """Get the voice identifier for a character"""
        if character in self.parser.character_voice_map:
            voice_profile = self.parser.character_voice_map[character]
            
            if self.use_builtin_voices:
                # Return built-in speaker ID
                if voice_profile in self.builtin_voice_map:
                    return self.builtin_voice_map[voice_profile]
                else:
                    # Fallback to a default voice
                    print(f"⚠️  No built-in voice mapping for {voice_profile}, using default")
                    return "p225"  # Default voice
            else:
                # Return path to custom voice sample
                voice_path = self.voice_samples_dir / f"{voice_profile}.wav"
                if voice_path.exists():
                    return str(voice_path)
                else:
                    print(f"⚠️  Voice sample not found: {voice_path}")
                    return None
        else:
            print(f"⚠️  No voice mapping for character: {character}")
            return None
    
    def generate_character_audio(self, text: str, character: str) -> np.ndarray:
        """Generate audio for a specific character"""
        voice_id = self.get_voice_for_character(character)
        
        if not voice_id:
            print(f"⚠️  Skipping {character}: No voice available")
            return None
        
        try:
            # Clean text for TTS
            clean_text = self.parser._clean_text_for_tts(text)
            
            if not clean_text.strip():
                return None
            
            print(f"🎤 Generating audio for {character} ({voice_id}): '{clean_text[:50]}...'")
            
            # Generate audio based on voice type
            if self.use_builtin_voices:
                # Use built-in speaker
                audio = self.tts.tts(
                    text=clean_text,
                    speaker=voice_id
                )
            else:
                # Use custom voice sample
                audio = self.tts.tts(
                    text=clean_text,
                    speaker_wav=voice_id,
                    language='en'
                )
            
            return np.array(audio)
            
        except Exception as e:
            print(f"❌ Error generating audio for {character}: {e}")
            return None
    
    def generate_song_audio(self, song_file: str) -> dict:
        """Generate all audio segments for a song"""
        print(f"\n🎵 Processing song: {song_file}")
        
        # Parse the song
        song = self.parser.parse_song_file(song_file)
        song_name = Path(song_file).stem
        
        # Create song output directory
        song_output_dir = self.output_dir / song_name
        song_output_dir.mkdir(exist_ok=True)
        
        audio_segments = []
        segment_info = []
        
        segment_id = 0
        for line in song.character_lines:
            if line.is_musical_direction:
                print(f"🎼 Musical Direction: {line.text}")
                continue
            
            if not line.text.strip():
                continue
            
            # Generate audio for this character line
            audio = self.generate_character_audio(line.text, line.character)
            
            if audio is not None:
                # Save individual segment
                filename = f"{segment_id:03d}_{line.character.lower()}.wav"
                segment_path = song_output_dir / filename
                
                sf.write(segment_path, audio, 22050)
                print(f"💾 Saved: {filename}")
                
                audio_segments.append(audio)
                segment_info.append({
                    'segment_id': segment_id,
                    'character': line.character,
                    'text': line.text,
                    'filename': filename,
                    'line_number': line.line_number,
                    'duration': len(audio) / 22050
                })
            
            segment_id += 1
        
        # Save segment information
        with open(song_output_dir / 'segments.json', 'w') as f:
            json.dump(segment_info, f, indent=2)
        
        # Create a simple combined audio file (concatenated)
        if audio_segments:
            # Add small silences between segments
            silence = np.zeros(int(0.5 * 22050))  # 0.5 second silence
            combined_audio = []
            
            for i, segment in enumerate(audio_segments):
                combined_audio.append(segment)
                if i < len(audio_segments) - 1:  # Don't add silence after last segment
                    combined_audio.append(silence)
            
            combined = np.concatenate(combined_audio)
            combined_path = song_output_dir / f"{song_name}_combined.wav"
            sf.write(combined_path, combined, 22050)
            print(f"🎵 Saved combined audio: {combined_path}")
        
        print(f"✅ Generated {len(audio_segments)} audio segments for {song.metadata.title}")
        
        return {
            'song': song,
            'segments': segment_info,
            'output_dir': song_output_dir,
            'total_segments': len(audio_segments)
        }
    
    def generate_all_songs(self, story_dir: str = "story") -> dict:
        """Generate audio for all songs"""
        story_path = Path(story_dir)
        song_files = list(story_path.glob("act*_song*.md"))
        
        if not song_files:
            print(f"❌ No song files found in {story_dir}")
            return {}
        
        print(f"🎭 Found {len(song_files)} songs to process")
        
        results = {}
        total_segments = 0
        
        # Check voice samples first
        self.check_voice_samples()
        
        for song_file in sorted(song_files):
            try:
                result = self.generate_song_audio(str(song_file))
                results[song_file.stem] = result
                total_segments += result['total_segments']
                
                # Add a small delay to prevent overwhelming the GPU
                time.sleep(1)
                
            except Exception as e:
                print(f"❌ Error processing {song_file}: {e}")
                continue
        
        # Generate summary
        summary_path = self.output_dir / 'generation_summary.json'
        summary = {
            'total_songs': len(results),
            'total_segments': total_segments,
            'songs': {k: {'segments': v['total_segments'], 'title': v['song'].metadata.title} 
                     for k, v in results.items()},
            'device_used': self.device,
            'generation_time': time.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        with open(summary_path, 'w') as f:
            json.dump(summary, f, indent=2)
        
        print(f"\n🎉 Complete! Generated {total_segments} audio segments across {len(results)} songs")
        print(f"📊 Summary saved to: {summary_path}")
        
        return results
    
    def check_voice_samples(self):
        """Check which voice samples are available"""
        if self.use_builtin_voices:
            print("\n🔍 Using built-in voices...")
            print(f"✅ All {len(self.builtin_voice_map)} voices available from VCTK dataset")
            print("📢 Character voice mappings:")
            for character, voice_profile in sorted(self.parser.character_voice_map.items()):
                builtin_id = self.builtin_voice_map.get(voice_profile, "p225 (default)")
                print(f"   {character} → {voice_profile} → {builtin_id}")
        else:
            print("\n🔍 Checking custom voice samples...")
            
            required_voices = set(self.parser.character_voice_map.values())
            available_voices = []
            missing_voices = []
            
            for voice_profile in required_voices:
                voice_path = self.voice_samples_dir / f"{voice_profile}.wav"
                if voice_path.exists():
                    available_voices.append(voice_profile)
                else:
                    missing_voices.append(voice_profile)
            
            print(f"✅ Available voices: {len(available_voices)}/{len(required_voices)}")
            
            if missing_voices:
                print(f"⚠️  Missing voice samples:")
                for voice in sorted(missing_voices):
                    print(f"   - {voice}.wav")
                print(f"\nPlace voice samples in: {self.voice_samples_dir}/")
            else:
                print("🎉 All voice samples available!")
    
    def list_required_voices(self):
        """List all required voice samples"""
        if self.use_builtin_voices:
            print("📋 Using built-in VCTK voices - no samples needed!")
            print("\n🎭 Character to voice mappings:")
            for character, voice_profile in sorted(self.parser.character_voice_map.items()):
                builtin_id = self.builtin_voice_map.get(voice_profile, "p225")
                print(f"{character:25} → {voice_profile:25} → {builtin_id}")
        else:
            print("📋 Required voice samples:")
            print(f"Place these files in: {self.voice_samples_dir}/\n")
            
            for character, voice_profile in sorted(self.parser.character_voice_map.items()):
                print(f"{voice_profile}.wav  # {character}")

def main():
    import argparse
    
    parser = argparse.ArgumentParser(description='Generate JavaScriptilton audio with Coqui TTS')
    parser.add_argument('--voice-dir', default='voice_samples', help='Voice samples directory')
    parser.add_argument('--output-dir', default='generated_audio', help='Output directory')
    parser.add_argument('--list-voices', action='store_true', help='List voice mappings')
    parser.add_argument('--check-only', action='store_true', help='Only check voice availability')
    parser.add_argument('--song', help='Generate audio for specific song file')
    parser.add_argument('--custom-voices', action='store_true', help='Use custom voice samples instead of built-in voices')
    
    args = parser.parse_args()
    
    use_builtin = not args.custom_voices
    generator = DynamicCoquiGenerator(use_builtin, args.voice_dir, args.output_dir)
    
    if args.list_voices:
        generator.list_required_voices()
        return
    
    if args.check_only:
        generator.check_voice_samples()
        return
    
    if args.song:
        generator.generate_song_audio(args.song)
    else:
        generator.generate_all_songs()

if __name__ == "__main__":
    main()