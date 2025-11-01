"""
Configuration file for Ollama Language Tools
"""

# Ollama API Configuration
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "llama3.2"
OLLAMA_TIMEOUT = 120  # seconds

# Audio Configuration
AUDIO_OUTPUT_DIR = "audio_outputs"
DEFAULT_AUDIO_FORMAT = "mp3"

# Language Code Mappings for gTTS
LANGUAGE_CODES = {
    'afrikaans': 'af',
    'arabic': 'ar',
    'bengali': 'bn',
    'bosnian': 'bs',
    'catalan': 'ca',
    'czech': 'cs',
    'danish': 'da',
    'german': 'de',
    'greek': 'el',
    'english': 'en',
    'spanish': 'es',
    'estonian': 'et',
    'finnish': 'fi',
    'french': 'fr',
    'gujarati': 'gu',
    'hindi': 'hi',
    'croatian': 'hr',
    'hungarian': 'hu',
    'indonesian': 'id',
    'icelandic': 'is',
    'italian': 'it',
    'hebrew': 'iw',
    'japanese': 'ja',
    'javanese': 'jw',
    'khmer': 'km',
    'kannada': 'kn',
    'korean': 'ko',
    'latin': 'la',
    'latvian': 'lv',
    'malayalam': 'ml',
    'marathi': 'mr',
    'malay': 'ms',
    'myanmar': 'my',
    'nepali': 'ne',
    'dutch': 'nl',
    'norwegian': 'no',
    'polish': 'pl',
    'portuguese': 'pt',
    'romanian': 'ro',
    'russian': 'ru',
    'sinhala': 'si',
    'slovak': 'sk',
    'albanian': 'sq',
    'serbian': 'sr',
    'sundanese': 'su',
    'swedish': 'sv',
    'swahili': 'sw',
    'tamil': 'ta',
    'telugu': 'te',
    'thai': 'th',
    'filipino': 'tl',
    'turkish': 'tr',
    'ukrainian': 'uk',
    'urdu': 'ur',
    'vietnamese': 'vi',
    'chinese': 'zh-CN',
    'chinese-traditional': 'zh-TW'
}

# Logging Configuration
LOG_FILE = "language_tools.log"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_LEVEL = "INFO"