"""
Transliteration Tool
Converts text between different writing systems using Ollama
"""

import sys
import argparse
from utils import (
    setup_logger, print_success, print_error, print_info, print_warning,
    check_ollama_server, check_model_availability, call_ollama_api,
    validate_input, format_output_box
)
from config import OLLAMA_MODEL

logger = setup_logger(__name__)

class Transliterator:
    """Transliteration class using Ollama"""
    
    def __init__(self, model=OLLAMA_MODEL):
        """
        Initialize transliterator
        
        Args:
            model (str): Ollama model to use
        """
        self.model = model
        logger.info(f"Initialized Transliterator with model: {model}")
    
    def transliterate(self, text, target_script="Latin", source_script=None):
        """
        Transliterate text to target script
        
        Args:
            text (str): Text to transliterate
            target_script (str): Target writing system (e.g., Latin, Devanagari, Arabic)
            source_script (str): Source writing system (optional)
        
        Returns:
            dict: Transliteration result with metadata
        """
        logger.info(f"Starting transliteration to {target_script}")
        
        # Validate input
        is_valid, error_msg = validate_input(text)
        if not is_valid:
            logger.error(f"Input validation failed: {error_msg}")
            return {'success': False, 'error': error_msg}
        
        # Create prompt
        if source_script:
            prompt = f"""Transliterate the following text from {source_script} script to {target_script} script.
Only output the transliterated text, nothing else. Do not translate - only convert the writing system.

Text: {text}

{target_script} transliteration:"""
        else:
            prompt = f"""Transliterate the following text to {target_script} script.
Only output the transliterated text, nothing else. Do not translate - only convert the writing system.

Text: {text}

{target_script} transliteration:"""
        
        # Call API
        result = call_ollama_api(prompt, model=self.model)
        
        if result:
            logger.info("Transliteration successful")
            return {
                'success': True,
                'original': text,
                'transliterated': result,
                'source_script': source_script,
                'target_script': target_script
            }
        else:
            logger.error("Transliteration failed")
            return {'success': False, 'error': 'Transliteration failed'}
    
    def transliterate_batch(self, texts, target_script="Latin"):
        """
        Transliterate multiple texts
        
        Args:
            texts (list): List of texts to transliterate
            target_script (str): Target writing system
        
        Returns:
            list: List of transliteration results
        """
        logger.info(f"Starting batch transliteration of {len(texts)} texts")
        results = []
        
        for i, text in enumerate(texts, 1):
            print_info(f"Transliterating text {i}/{len(texts)}...")
            result = self.transliterate(text, target_script)
            results.append(result)
        
        logger.info("Batch transliteration completed")
        return results

def interactive_mode():
    """Run transliterator in interactive mode"""
    print_info("Transliteration Tool")
    print_info("Common scripts: Latin, Devanagari, Arabic, Cyrillic, Greek, Hebrew, Katakana, Hiragana")
    print_info("Type 'quit' or 'exit' to stop\n")
    
    transliterator = Transliterator()
    
    while True:
        try:
            text = input(f"\nEnter text to transliterate: ").strip()
            
            if text.lower() in ['quit', 'exit', 'q']:
                print_info("Goodbye!")
                break
            
            if not text:
                print_warning("Please enter some text")
                continue
            
            target = input("Target script (default: Latin): ").strip() or "Latin"
            
            result = transliterator.transliterate(text, target)
            
            if result['success']:
                output = f"Original: {result['original']}\n"
                output += f"Target Script: {result['target_script']}\n"
                output += f"Transliterated: {result['transliterated']}"
                format_output_box("TRANSLITERATION RESULT", output)
                print_success("Transliteration completed!")
            else:
                print_error(f"Transliteration failed: {result.get('error', 'Unknown error')}")
        
        except KeyboardInterrupt:
            print_info("\nGoodbye!")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            print_error(f"An error occurred: {str(e)}")

def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description='Transliterate text between writing systems using Ollama'
    )
    parser.add_argument(
        'text',
        nargs='?',
        help='Text to transliterate (if not provided, runs in interactive mode)'
    )
    parser.add_argument(
        '-t', '--target',
        default='Latin',
        help='Target script (default: Latin)'
    )
    parser.add_argument(
        '-s', '--source',
        help='Source script (optional)'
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
    
    transliterator = Transliterator(model=args.model)
    
    # Batch mode
    if args.batch:
        print_info("Batch mode: Enter texts (one per line), press Ctrl+D when done")
        texts = sys.stdin.readlines()
        texts = [t.strip() for t in texts if t.strip()]
        results = transliterator.transliterate_batch(texts, args.target)
        
        for i, result in enumerate(results, 1):
            if result['success']:
                print(f"\n{i}. {result['original']} -> {result['transliterated']}")
            else:
                print(f"\n{i}. Error: {result.get('error')}")
        return
    
    # Single transliteration mode
    if args.text:
        result = transliterator.transliterate(args.text, args.target, args.source)
        if result['success']:
            output = f"Original: {result['original']}\n"
            output += f"Target Script: {result['target_script']}\n"
            output += f"Transliterated: {result['transliterated']}"
            format_output_box("TRANSLITERATION RESULT", output)
            print_success("Transliteration completed!")
        else:
            print_error(f"Transliteration failed: {result.get('error', 'Unknown error')}")
            sys.exit(1)
    else:
        # Interactive mode
        interactive_mode()

if __name__ == '__main__':
    main()