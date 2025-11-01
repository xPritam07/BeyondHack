"""
Utility functions for Ollama Language Tools
"""

import os
import logging
import requests
from datetime import datetime
from colorama import Fore, Style, init
from config import (
    OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT,
    LOG_FILE, LOG_FORMAT, LOG_LEVEL
)

# Initialize colorama for Windows
init(autoreset=True)

# Setup logging
def setup_logger(name):
    """Setup logger with file and console handlers"""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, LOG_LEVEL))
    
    # File handler
    if not logger.handlers:
        fh = logging.FileHandler(LOG_FILE, encoding='utf-8')
        fh.setLevel(logging.DEBUG)
        fh.setFormatter(logging.Formatter(LOG_FORMAT))
        logger.addHandler(fh)
        
        # Console handler
        ch = logging.StreamHandler()
        ch.setLevel(logging.INFO)
        ch.setFormatter(logging.Formatter('%(levelname)s - %(message)s'))
        logger.addHandler(ch)
    
    return logger

def print_success(message):
    """Print success message in green"""
    print(f"{Fore.GREEN}✓ {message}{Style.RESET_ALL}")

def print_error(message):
    """Print error message in red"""
    print(f"{Fore.RED}✗ {message}{Style.RESET_ALL}")

def print_info(message):
    """Print info message in cyan"""
    print(f"{Fore.CYAN}ℹ {message}{Style.RESET_ALL}")

def print_warning(message):
    """Print warning message in yellow"""
    print(f"{Fore.YELLOW}⚠ {message}{Style.RESET_ALL}")

def check_ollama_server():
    """Check if Ollama server is running"""
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False

def check_model_availability(model_name=OLLAMA_MODEL):
    """Check if the specified model is available"""
    try:
        response = requests.get(f"{OLLAMA_BASE_URL}/api/tags", timeout=5)
        if response.status_code == 200:
            models = response.json().get('models', [])
            return any(model['name'].startswith(model_name) for model in models)
        return False
    except requests.exceptions.RequestException:
        return False

def call_ollama_api(prompt, model=OLLAMA_MODEL, stream=False):
    """
    Call Ollama API with error handling and retries
    
    Args:
        prompt (str): The prompt to send to the model
        model (str): Model name to use
        stream (bool): Whether to stream the response
    
    Returns:
        str: The model's response or None if failed
    """
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"Calling Ollama API with model: {model}")
        logger.debug(f"Prompt: {prompt[:100]}...")
        
        response = requests.post(
            f"{OLLAMA_BASE_URL}/api/generate",
            json={
                'model': model,
                'prompt': prompt,
                'stream': stream
            },
            timeout=OLLAMA_TIMEOUT
        )
        
        if response.status_code == 200:
            result = response.json()['response'].strip()
            logger.info("API call successful")
            logger.debug(f"Response: {result[:100]}...")
            return result
        else:
            logger.error(f"API call failed with status code: {response.status_code}")
            return None
            
    except requests.exceptions.Timeout:
        logger.error("API call timed out")
        return None
    except requests.exceptions.ConnectionError:
        logger.error("Could not connect to Ollama server")
        return None
    except Exception as e:
        logger.error(f"Unexpected error during API call: {str(e)}")
        return None

def create_directory_if_not_exists(directory):
    """Create directory if it doesn't exist"""
    if not os.path.exists(directory):
        os.makedirs(directory)
        return True
    return False

def get_timestamp():
    """Get current timestamp as string"""
    return datetime.now().strftime("%Y%m%d_%H%M%S")

def sanitize_filename(filename):
    """Remove invalid characters from filename"""
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename

def validate_input(text, min_length=1, max_length=5000):
    """
    Validate user input
    
    Args:
        text (str): Input text to validate
        min_length (int): Minimum allowed length
        max_length (int): Maximum allowed length
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not text or not text.strip():
        return False, "Input cannot be empty"
    
    if len(text) < min_length:
        return False, f"Input too short (minimum {min_length} characters)"
    
    if len(text) > max_length:
        return False, f"Input too long (maximum {max_length} characters)"
    
    return True, None

def format_output_box(title, content):
    """Format output in a nice box"""
    width = 80
    print("\n" + "=" * width)
    print(f"{Fore.YELLOW}{title.center(width)}{Style.RESET_ALL}")
    print("=" * width)
    print(content)
    print("=" * width + "\n")