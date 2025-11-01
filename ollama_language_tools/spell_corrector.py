"""
Spell Correction Tool
Automatically corrects spelling errors in text using Ollama
"""

import sys
import argparse
import difflib
from utils import (
    setup_logger, print_success, print_error, print_info, print_warning,
    check_ollama_server, check_model_availability, call_ollama_api,
    validate_input, format_output_box
)
from config import OLLAMA_MODEL

logger = setup_logger(__name__)

class SpellCorrector:
    """Spell correction class using Ollama"""
    
    def __init__(self, model=OLLAMA_MODEL):
        """
        Initialize spell corrector
        
        Args:
            model (str): Ollama model to use
        """
        self.model = model
        logger.info(f"Initialized SpellCorrector with model: {model}")
    
    def correct(self, text, show_diff=True):
        """
        Correct spelling errors in text
        
        Args:
            text (str): Text with potential spelling errors
            show_diff (bool): Whether to show differences
        
        Returns:
            dict: Correction result with metadata
        """
        logger.info("Starting spell correction")
        
        # Validate input
        is_valid, error_msg = validate_input(text)
        if not is_valid:
            logger.error(f"Input validation failed: {error_msg}")
            return {'success': False, 'error': error_msg}
        
        # Create prompt
        prompt = f"""Correct all spelling and grammar errors in the following text.
Only output the corrected text, nothing else. Do not add explanations or comments.
Preserve the original formatting and structure.

Text: {text}

Corrected text:"""
        
        # Call API
        result = call_ollama_api(prompt, model=self.model)
        
        if result:
            logger.info("Spell correction successful")
            
            # Calculate differences
            differences = []
            if show_diff and text != result:
                differences = self._get_differences(text, result)
            
            return {
                'success': True,
                'original': text,
                'corrected': result,
                'has_changes': text != result,
                'differences': differences
            }
        else:
            logger.error("Spell correction failed")
            return {'success': False, 'error': 'Spell correction failed'}
    
    def _get_differences(self, original, corrected):
        """
        Get differences between original and corrected text
        
        Args:
            original (str): Original text
            corrected (str): Corrected text
        
        Returns:
            list: List of differences
        """
        original_words = original.split()
        corrected_words = corrected.split()
        
        differences = []
        matcher = difflib.SequenceMatcher(None, original_words, corrected_words)
        
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'replace':
                differences.append({
                    'type': 'replace',
                    'original': ' '.join(original_words[i1:i2]),
                    'corrected': ' '.join(corrected_words[j1:j2])
                })
            elif tag == 'delete':
                differences.append({
                    'type': 'delete',
                    'original': ' '.join(original_words[i1:i2])
                })
            elif tag == 'insert':
                differences.append({
                    'type': 'insert',
                    'corrected': ' '.join(corrected_words[j1:j2])
                })
        
        return differences
    
    def correct_batch(self, texts):
        """
        Correct spelling in multiple texts
        
        Args:
            texts (list): List of texts to correct
        
        Returns:
            list: List of correction results
        """
        logger.info(f"Starting batch correction of {len(texts)} texts")
        results = []
        
        for i, text in enumerate(texts, 1):
            print_info(f"Correcting text {i}/{len(texts)}...")
            result = self.correct(text, show_diff=False)
            results.append(result)
        
        logger.info("Batch correction completed")
        return results
    
    def correct_file(self, input_file, output_file=None):
        """
        Correct spelling in a file
        
        Args:
            input_file (str): Path to input file
            output_file (str): Path to output file (optional)
        
        Returns:
            dict: Correction result
        """
        logger.info(f"Correcting file: {input_file}")
        
        try:
            with open(input_file, 'r', encoding='utf-8') as f:
                text = f.read()
            
            result = self.correct(text, show_diff=False)
            
            if result['success'] and output_file:
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(result['corrected'])
                logger.info(f"Corrected text saved to: {output_file}")
                result['output_file'] = output_file
            
            return result
        
        except FileNotFoundError:
            logger.error(f"File not found: {input_file}")
            return {'success': False, 'error': f'File not found: {input_file}'}
        except Exception as e:
            logger.error(f"Error reading file: {str(e)}")
            return {'success': False, 'error': str(e)}

def interactive_mode():
    """Run spell corrector in interactive mode"""
    print_info("Spell Correction Tool")
    print_info("Type 'quit' or 'exit' to stop\n")
    
    corrector = SpellCorrector()
    
    while True:
        try:
            text = input(f"\nEnter text to correct: ").strip()
            
            if text.lower() in ['quit', 'exit', 'q']:
                print_info("Goodbye!")
                break
            
            if not text:
                print_warning("Please enter some text")
                continue
            
            result = corrector.correct(text)
            
            if result['success']:
                if result['has_changes']:
                    output = f"Original:  {result['original']}\n"
                    output += f"Corrected: {result['corrected']}\n"
                    
                    if result['differences']:
                        output += "\nChanges made:\n"
                        for i, diff in enumerate(result['differences'], 1):
                            if diff['type'] == 'replace':
                                output += f"  {i}. '{diff['original']}' → '{diff['corrected']}'\n"
                            elif diff['type'] == 'delete':
                                output += f"  {i}. Deleted: '{diff['original']}'\n"
                            elif diff['type'] == 'insert':
                                output += f"  {i}. Inserted: '{diff['corrected']}'\n"
                    
                    format_output_box("CORRECTION RESULT", output)
                    print_success("Correction completed!")
                else:
                    print_success("No spelling errors found!")
            else:
                print_error(f"Correction failed: {result.get('error', 'Unknown error')}")
        
        except KeyboardInterrupt:
            print_info("\nGoodbye!")
            break
        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            print_error(f"An error occurred: {str(e)}")

def main():
    """Main function"""
    parser = argparse.ArgumentParser(
        description='Correct spelling errors in text using Ollama'
    )
    parser.add_argument(
        'text',
        nargs='?',
        help='Text to correct (if not provided, runs in interactive mode)'
    )
    parser.add_argument(
        '-m', '--model',
        default=OLLAMA_MODEL,
        help=f'Ollama model to use (default: {OLLAMA_MODEL})'
    )
    parser.add_argument(
        '-f', '--file',
        help='Input file to correct'
    )
    parser.add_argument(
        '-o', '--output',
        help='Output file for corrected text'
    )
    parser.add_argument(
        '-b', '--batch',
        action='store_true',
        help='Batch mode: read multiple lines from stdin'
    )
    parser.add_argument(
        '--no-diff',
        action='store_true',
        help='Do not show differences'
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
    
    corrector = SpellCorrector(model=args.model)
    
    # File mode
    if args.file:
        result = corrector.correct_file(args.file, args.output)
        if result['success']:
            if result['has_changes']:
                print_success("File corrected successfully!")
                if args.output:
                    print_info(f"Output saved to: {args.output}")
                else:
                    print(f"\n{result['corrected']}")
            else:
                print_success("No spelling errors found in file!")
        else:
            print_error(f"Correction failed: {result.get('error', 'Unknown error')}")
            sys.exit(1)
        return
    
    # Batch mode
    if args.batch:
        print_info("Batch mode: Enter texts (one per line), press Ctrl+D when done")
        texts = sys.stdin.readlines()
        texts = [t.strip() for t in texts if t.strip()]
        results = corrector.correct_batch(texts)
        
        for i, result in enumerate(results, 1):
            if result['success']:
                status = "✓ Changed" if result['has_changes'] else "✓ No errors"
                print(f"\n{i}. {status}")
                print(f"   Original:  {result['original']}")
                print(f"   Corrected: {result['corrected']}")
            else:
                print(f"\n{i}. Error: {result.get('error')}")
        return
    
    # Single correction mode
    if args.text:
        result = corrector.correct(args.text, show_diff=not args.no_diff)
        if result['success']:
            if result['has_changes']:
                output = f"Original:  {result['original']}\n"
                output += f"Corrected: {result['corrected']}\n"
                
                if result['differences'] and not args.no_diff:
                    output += "\nChanges made:\n"
                    for i, diff in enumerate(result['differences'], 1):
                        if diff['type'] == 'replace':
                            output += f"  {i}. '{diff['original']}' → '{diff['corrected']}'\n"
                        elif diff['type'] == 'delete':
                            output += f"  {i}. Deleted: '{diff['original']}'\n"
                        elif diff['type'] == 'insert':
                            output += f"  {i}. Inserted: '{diff['corrected']}'\n"
                
                format_output_box("CORRECTION RESULT", output)
                print_success("Correction completed!")
            else:
                print_success("No spelling errors found!")
        else:
            print_error(f"Correction failed: {result.get('error', 'Unknown error')}")
            sys.exit(1)
    else:
        # Interactive mode
        interactive_mode()

if __name__ == '__main__':
    main()