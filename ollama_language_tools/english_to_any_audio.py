"""
English to Any Language Translation with Audio Output
Translates English text to any language and generates audio
"""

import sys
import os
import argparse
from gtts import gTTS
# --- REFACTORED IMPORTS ---
# from playsound import playsound  # Removed
from pydub import AudioSegment     # Added
from pydub.playback import play    # Added
# --- END REFACTORED IMPORTS ---

from utils import (
    setup_logger, print_success, print_error, print_info, print_warning,
    check_ollama_server, check_model_availability, call_ollama_api,
    validate_input, format_output_box, create_directory_if_not_exists,
    get_timestamp, sanitize_filename
)
from config import OLLAMA_MODEL, LANGUAGE_CODES, AUDIO_OUTPUT_DIR

logger = setup_logger(__name__)

class EnglishToAnyTranslator:
    """Translator class for converting English to any language with audio"""
    
    def __init__(self, model=OLLAMA_MODEL, audio_dir=AUDIO_OUTPUT_DIR):
        """
        Initialize translator
        
        Args:
            model (str): Ollama model to use
            audio_dir (str): Directory to save audio files
        """
        self.model = model
        self.audio_dir = audio_dir
        create_directory_if_not_exists(audio_dir)
        logger.info(f"Initialized EnglishToAnyTranslator with model: {model}")
    
    def get_language_code(self, language_name):
        """
        Get language code for gTTS
        
        Args:
            language_name (str): Language name
        
        Returns:
            str: Language code or 'en' if not found
        """
        lang_lower = language_name.lower().strip()
        code = LANGUAGE_CODES.get(lang_lower, None)
        
        if not code:
            logger.warning(f"Language code not found for: {language_name}, using 'en'")
            print_warning(f"Language '{language_name}' not found in supported languages")
            print_info("Using English as fallback")
        
        return code or 'en'
    
    def translate(self, text, target_language):
        """
        Translate English text to target language
        
        Args:
            text (str): English text to translate
            target_language (str): Target language name
        
        Returns:
            dict: Translation result with metadata
        """
        logger.info(f"Starting translation to {target_language}")
        
        # Validate input
        is_valid, error_msg = validate_input(text)
        if not is_valid:
            logger.error(f"Input validation failed: {error_msg}")
            return {'success': False, 'error': error_msg}
        
        # Create prompt
        prompt = f"""Translate the following English text to {target_language}.
Only output the translation in {target_language}, nothing else.
Do not include explanations or the original text.

English text: {text}

{target_language} translation:"""
        
        # Call API
        result = call_ollama_api(prompt, model=self.model)
        
        if result:
            logger.info("Translation successful")
            return {
                'success': True,
                'original': text,
                'translated': result,
                'source_language': 'en',
                'target_language': target_language
            }
        else:
            logger.error("Translation failed")
            return {'success': False, 'error': 'Translation failed'}
    
    def generate_audio(self, text, language_name, filename=None, auto_play=True):
        """
        Generate audio from text
        
        Args:
            text (str): Text to convert to audio
            language_name (str): Language name
            filename (str): Output filename (optional)
            auto_play (bool): Whether to play audio automatically
        
        Returns:
            dict: Audio generation result
        """
        logger.info(f"Generating audio for {language_name}")
        
        try:
            # Get language code
            lang_code = self.get_language_code(language_name)
            
            # Generate filename if not provided
            if not filename:
                timestamp = get_timestamp()
                safe_lang = sanitize_filename(language_name)
                filename = f"translation_{safe_lang}_{timestamp}.mp3"
            
            filepath = os.path.join(self.audio_dir, filename)
            # Convert to absolute path
            filepath = os.path.abspath(filepath)
            
            # Generate audio
            print_info("Generating audio...")
            tts = gTTS(text=text, lang=lang_code, slow=False)
            tts.save(filepath)
            logger.info(f"Audio saved to: {filepath}")
            print_success(f"Audio saved: {filepath}")
            
            # --- REFACTORED PLAYBACK BLOCK ---
            if auto_play:
                print_info("Playing audio...")
                try:
                    # Load the audio file with pydub (format="mp3" as gTTS saves in this format)
                    sound = AudioSegment.from_file(filepath, format="mp3")
                    # Play the sound
                    play(sound)
                except Exception as e:
                    logger.warning(f"Could not play audio: {str(e)}")
                    print_warning(f"Could not auto-play audio: {str(e)}")
                    
                    # Add a specific warning for the 'ffmpeg' dependency
                    if "ffmpeg" in str(e).lower() or "ffplay" in str(e).lower():
                        print_warning("  -> This error often means 'ffmpeg' is not installed or not in your system's PATH.")
                        print_info("  -> pydub requires ffmpeg to play MP3 files.")
            # --- END REFACTORED BLOCK ---
            
            return {
                'success': True,
                'filepath': filepath,
                'language_code': lang_code
            }
        
        except Exception as e:
            logger.error(f"Audio generation failed: {str(e)}")
            return {'success': False, 'error': str(e)}
    
    def translate_and_speak(self, text, target_language, save_audio=True, auto_play=True):
        """
        Translate text and generate audio
        
        Args:
            text (str): English text to translate
            target_language (str): Target language name
            save_audio (bool): Whether to save audio file
            auto_play (bool): Whether to play audio automatically
        
        Returns:
            dict: Combined result
        """
        logger.info(f"Translating and generating audio for {target_language}")
        
        # Translate
        translation_result = self.translate(text, target_language)
        
        if not translation_result['success']:
            return translation_result
        
        # Generate audio
        if save_audio:
            audio_result = self.generate_audio(
                translation_result['translated'],
                target_language,
                auto_play=auto_play
            )
            
            if audio_result['success']:
                translation_result['audio_file'] = audio_result['filepath']
                translation_result['language_code'] = audio_result['language_code']
            else:
                translation_result['audio_error'] = audio_result.get('error')
        
        return translation_result
    
    def translate_batch(self, texts, target_language, save_audio=False):
        """
        Translate multiple texts
        
        Args:
            texts (list): List of English texts to translate
            target_language (str): Target language name
            save_audio (bool): Whether to generate audio for each
        
        Returns:
            list: List of translation results
        """
        logger.info(f"Starting batch translation of {len(texts)} texts to {target_language}")
        results = []
        
        for i, text in enumerate(texts, 1):
            print_info(f"Translating text {i}/{len(texts)}...")
            result = self.translate_and_speak(text, target_language, save_audio, auto_play=False)
            results.append(result)
        
        logger.info("Batch translation completed")
        return results
    
    def list_supported_languages(self):
        """List all supported languages"""
        print_info("Supported Languages:")
        print("\n" + "=" * 60)
        
        sorted_langs = sorted(LANGUAGE_CODES.items())
        for i, (lang_name, lang_code) in enumerate(sorted_langs, 1):
            print(f"{i:3}. {lang_name.capitalize():20} ({lang_code})")
        
        print("=" * 60)
        print(f"\nTotal: {len(LANGUAGE_CODES)} languages supported\n")

def interactive_mode():
    """Run translator in interactive mode"""
    print_info("English to Any Language Translator with Audio")
    print_info("Type 'list' to see supported languages")
    print_info("Type 'quit' or 'exit' to stop\n")
    
    translator = EnglishToAnyTranslator()
    
    while True:
        try:
            text = input(f"\nEnter English text: ").strip()
            
            if text.lower() in ['quit', 'exit', 'q']:
                print_info("Goodbye!")
                break
            
            if text.lower() == 'list':
                translator.list_supported_languages()
                continue
            
            if not text:
                print_warning("Please enter some text")
                continue
            
            language = input("Target language: ").strip()
            
            if not language:
                print_warning("Please enter a target language")
                continue
            
            audio_choice = input("Generate audio? (y/n, default: y): ").strip().lower()
            save_audio = audio_choice != 'n'
            
            result = translator.translate_and_speak(text, language, save_audio=save_audio)
            
            if result['success']:
                output = f"Original (English): {result['original']}\n"
                output += f"Translated ({result['target_language']}): {result['translated']}\n"
                
                if 'audio_file' in result:
                    output += f"Audio File: {result['audio_file']}\n"
                    output += f"Language Code: {result['language_code']}"
                
                format_output_box("TRANSLATION RESULT", output)
                print_success("Translation completed!")
                
                if 'audio_error' in result:
                    print_warning(f"Audio generation failed: {result['audio_error']}")
            else:
                print_error(f"Translation failed: {result.get('error', 'Unknown error')}")
        
        except KeyboardInterrupt:
            print_info("\nGoodbye!")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            print_error(f"An error occurred: {str(e)}")

def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description='Translate English text to any language with audio output using Ollama'
    )
    parser.add_argument(
        'text',
        nargs='?',
        help='English text to translate (if not provided, runs in interactive mode)'
    )
    parser.add_argument(
        '-l', '--language',
        help='Target language name (e.g., Spanish, French, Hindi)'
    )
    parser.add_argument(
        '-m', '--model',
        default=OLLAMA_MODEL,
        help=f'Ollama model to use (default: {OLLAMA_MODEL})'
    )
    parser.add_argument(
        '--no-audio',
        action='store_true',
        help='Skip audio generation'
    )
    parser.add_argument(
        '--no-play',
        action='store_true',
        help='Do not auto-play audio'
    )
    parser.add_argument(
        '-o', '--output',
        help='Output audio filename'
    )
    parser.add_argument(
        '--list-languages',
        action='store_true',
        help='List all supported languages'
    )
    parser.add_argument(
        '-b', '--batch',
        action='store_true',
        help='Batch mode: read multiple lines from stdin'
    )
    
    args = parser.parse_args()
    
    translator = EnglishToAnyTranslator(model=args.model)
    
    # List languages
    if args.list_languages:
        translator.list_supported_languages()
        return
    
    # Check Ollama server
    print_info("Checking Ollama server...")
    if not check_ollama_server():
        print_error("Ollama server is not running!")
        print_info("Please start Ollama with: ollama serve")
        sys.exit(1)
    print_success("Ollama server is running")
    
    # Check model availability
    print_info(f"Checking model availability: {args.model}")
    if not check_model_availability(args.model):
        print_warning(f"Model '{args.model}' not found")
        print_info(f"Please pull the model with: ollama pull {args.model}")
        sys.exit(1)
    print_success(f"Model '{args.model}' is available")
    
    # Batch mode
    if args.batch:
        if not args.language:
            print_error("Target language required for batch mode (use -l)")
            sys.exit(1)
        
        print_info("Batch mode: Enter texts (one per line), press Ctrl+D when done")
        texts = sys.stdin.readlines()
        texts = [t.strip() for t in texts if t.strip()]
        results = translator.translate_batch(texts, args.language, save_audio=not args.no_audio)
        
        for i, result in enumerate(results, 1):
            if result['success']:
                print(f"\n{i}. {result['original']} -> {result['translated']}")
                if 'audio_file' in result:
                    print(f"   Audio: {result['audio_file']}")
            else:
                print(f"\n{i}. Error: {result.get('error')}")
        return
    
    # Single translation mode
    if args.text and args.language:
        result = translator.translate_and_speak(
            args.text,
            args.language,
            save_audio=not args.no_audio,
            auto_play=not args.no_play
        )
        
        if result['success']:
            output = f"Original (English): {result['original']}\n"
            output += f"Translated ({result['target_language']}): {result['translated']}\n"
            
            if 'audio_file' in result:
                output += f"Audio File: {result['audio_file']}\n"
                output += f"Language Code: {result['language_code']}"
            
            format_output_box("TRANSLATION RESULT", output)
            print_success("Translation completed!")
            
            if 'audio_error' in result:
                print_warning(f"Audio generation failed: {result['audio_error']}")
        else:
            print_error(f"Translation failed: {result.get('error', 'Unknown error')}")
            sys.exit(1)
    elif args.text and not args.language:
        print_error("Target language required (use -l or --language)")
        sys.exit(1)
    else:
        # Interactive mode
        interactive_mode()

if __name__ == '__main__':
    main()