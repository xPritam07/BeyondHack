"""
Any Language to English Translation Tool
Translates text from any language to English using Ollama
"""

import sys
import argparse
from langdetect import detect, LangDetectException
from utils import (
    setup_logger, print_success, print_error, print_info, print_warning,
    check_ollama_server, check_model_availability, call_ollama_api,
    validate_input, format_output_box
)
from config import OLLAMA_MODEL

logger = setup_logger(__name__)

class AnyToEnglishTranslator:
    """Translator class for converting any language to English"""
    
    def __init__(self, model=OLLAMA_MODEL):
        """
        Initialize translator
        
        Args:
            model (str): Ollama model to use
        """
        self.model = model
        logger.info(f"Initialized AnyToEnglishTranslator with model: {model}")
    
    def detect_language(self, text):
        """
        Detect the language of input text
        
        Args:
            text (str): Input text
        
        Returns:
            str: Detected language code or 'unknown'
        """
        try:
            lang = detect(text)
            logger.info(f"Detected language: {lang}")
            return lang
        except LangDetectException:
            logger.warning("Could not detect language")
            return 'unknown'
    
    def translate(self, text, show_source_lang=True):
        """
        Translate text to English
        
        Args:
            text (str): Text to translate
            show_source_lang (bool): Whether to detect and show source language
        
        Returns:
            dict: Translation result with metadata
        """
        logger.info("Starting translation to English")
        
        # Validate input
        is_valid, error_msg = validate_input(text)
        if not is_valid:
            logger.error(f"Input validation failed: {error_msg}")
            return {'success': False, 'error': error_msg}
        
        # Detect source language
        source_lang = None
        if show_source_lang:
            source_lang = self.detect_language(text)
            if source_lang == 'en':
                print_warning("Input text appears to already be in English")
        
        # Create prompt
        prompt = f"""Translate the following text to English. 
Only output the English translation, nothing else.

Text: {text}

English translation:"""
        
        # Call API
        result = call_ollama_api(prompt, model=self.model)
        
        if result:
            logger.info("Translation successful")
            return {
                'success': True,
                'original': text,
                'translated': result,
                'source_language': source_lang,
                'target_language': 'en'
            }
        else:
            logger.error("Translation failed")
            return {'success': False, 'error': 'Translation failed'}
    
    def translate_batch(self, texts):
        """
        Translate multiple texts
        
        Args:
            texts (list): List of texts to translate
        
        Returns:
            list: List of translation results
        """
        logger.info(f"Starting batch translation of {len(texts)} texts")
        results = []
        
        for i, text in enumerate(texts, 1):
            print_info(f"Translating text {i}/{len(texts)}...")
            result = self.translate(text, show_source_lang=False)
            results.append(result)
        
        logger.info("Batch translation completed")
        return results

def interactive_mode():
    """Run translator in interactive mode"""
    print_info("Any Language to English Translator")
    print_info("Type 'quit' or 'exit' to stop\n")
    
    translator = AnyToEnglishTranslator()
    
    while True:
        try:
            text = input(f"\nEnter text (any language): ").strip()
            
            if text.lower() in ['quit', 'exit', 'q']:
                print_info("Goodbye!")
                break
            
            if not text:
                print_warning("Please enter some text")
                continue
            
            result = translator.translate(text)
            
            if result['success']:
                output = f"Original: {result['original']}\n"
                if result['source_language']:
                    output += f"Detected Language: {result['source_language']}\n"
                output += f"English: {result['translated']}"
                format_output_box("TRANSLATION RESULT", output)
                print_success("Translation completed!")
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
        description='Translate text from any language to English using Ollama'
    )
    parser.add_argument(
        'text',
        nargs='?',
        help='Text to translate (if not provided, runs in interactive mode)'
    )
    parser.add_argument(
        '-m', '--model',
        default=OLLAMA_MODEL,
        help=f'Ollama model to use (default: {OLLAMA_MODEL})'
    )
    parser.add_argument(
        '-b', '--batch',
        action='store_true',
        help='Batch mode: read multiple lines from stdin'
    )
    
    args = parser.parse_args()
    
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
    
    translator = AnyToEnglishTranslator(model=args.model)
    
    # Batch mode
    if args.batch:
        print_info("Batch mode: Enter texts (one per line), press Ctrl+D when done")
        texts = sys.stdin.readlines()
        texts = [t.strip() for t in texts if t.strip()]
        results = translator.translate_batch(texts)
        
        for i, result in enumerate(results, 1):
            if result['success']:
                print(f"\n{i}. {result['original']} -> {result['translated']}")
            else:
                print(f"\n{i}. Error: {result.get('error')}")
        return
    
    # Single translation mode
    if args.text:
        result = translator.translate(args.text)
        if result['success']:
            output = f"Original: {result['original']}\n"
            if result['source_language']:
                output += f"Detected Language: {result['source_language']}\n"
            output += f"English: {result['translated']}"
            format_output_box("TRANSLATION RESULT", output)
            print_success("Translation completed!")
        else:
            print_error(f"Translation failed: {result.get('error', 'Unknown error')}")
            sys.exit(1)
    else:
        # Interactive mode
        interactive_mode()

if __name__ == '__main__':
    main()