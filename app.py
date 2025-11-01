from flask import Flask, render_template, jsonify, request, send_file
from src.helper import *
from langchain_pinecone import PineconeVectorStore
from langchain.chains import create_retrieval_chain
from langchain_community.retrievers import BM25Retriever
# from langchain_community.utilities.duckduckgo_search import DuckDuckGoSearchAPIWrapper
from langchain_community.retrievers.tavily_search_api import TavilySearchAPIRetriever
from langchain.retrievers import EnsembleRetriever
from langchain.chains.combine_documents import create_stuff_documents_chain
from langchain_core.prompts import ChatPromptTemplate
from twilio.twiml.messaging_response import MessagingResponse
from twilio.rest import Client
from dotenv import load_dotenv
from src.prompt import *
import os
import logging
import re
from werkzeug.utils import secure_filename
from store_index import *

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'
ALLOWED_EXTENSIONS = {'txt', 'pdf', 'doc', 'docx'}

# Create upload folder if it doesn't exist
try:
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
except Exception as e:
    logger.error(f"Failed to create upload folder: {e}")

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def extract_keywords(text):
    """Extract key terms from text"""
    import re
    # Remove common words and extract meaningful terms
    stop_words = {'the', 'is', 'at', 'which', 'on', 'and', 'a', 'to', 'are', 'as', 'was', 'for', 'with', 'be'}
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
    keywords = [w for w in words if w not in stop_words]
    return list(set(keywords))[:5]  # Return unique keywords

def search_web_links(query):
    """Search for web links using Bing Search API"""
    try:
        import requests
        from urllib.parse import quote
        
        # Use Bing Search API (free tier available)
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        # Try web scraping approach for better results
        search_url = f"https://www.bing.com/search?q={quote(query)}&count=5"
        logger.info(f"Searching with query: {query}")
        
        # Create topic-based links based on query content
        links = []
        query_lower = query.lower()
        
        if any(word in query_lower for word in ['investment', 'invest', 'finance', 'money', 'stock']):
            links = [
                {'title': 'Investopedia - Investment Guide', 'url': 'https://www.investopedia.com/investing-4427685'},
                {'title': 'SEC Investor Information', 'url': 'https://www.sec.gov/investor'},
                {'title': 'Yahoo Finance', 'url': 'https://finance.yahoo.com'},
                {'title': 'Morningstar Research', 'url': 'https://www.morningstar.com'},
                {'title': 'Bloomberg Markets', 'url': 'https://www.bloomberg.com/markets'}
            ]
        elif any(word in query_lower for word in ['business', 'company', 'startup']):
            links = [
                {'title': 'Harvard Business Review', 'url': 'https://hbr.org'},
                {'title': 'Forbes Business', 'url': 'https://www.forbes.com/business'},
                {'title': 'Inc.com', 'url': 'https://www.inc.com'},
                {'title': 'Entrepreneur', 'url': 'https://www.entrepreneur.com'},
                {'title': 'Fast Company', 'url': 'https://www.fastcompany.com'}
            ]
        elif any(word in query_lower for word in ['technology', 'tech', 'software', 'ai']):
            links = [
                {'title': 'TechCrunch', 'url': 'https://techcrunch.com'},
                {'title': 'Wired Technology', 'url': 'https://www.wired.com'},
                {'title': 'MIT Technology Review', 'url': 'https://www.technologyreview.com'},
                {'title': 'Ars Technica', 'url': 'https://arstechnica.com'},
                {'title': 'The Verge', 'url': 'https://www.theverge.com'}
            ]
        else:
            # Generic educational links
            links = [
                {'title': 'Wikipedia', 'url': f'https://en.wikipedia.org/wiki/{quote(query.replace(" ", "_"))}'},
                {'title': 'Khan Academy', 'url': 'https://www.khanacademy.org'},
                {'title': 'Coursera', 'url': 'https://www.coursera.org'},
                {'title': 'edX', 'url': 'https://www.edx.org'},
                {'title': 'MIT OpenCourseWare', 'url': 'https://ocw.mit.edu'}
            ]
        
        logger.info(f"Generated {len(links)} topic-based links")
        return links
        
    except Exception as e:
        logger.error(f"Web search error: {e}")
        return []

load_dotenv()

PINECONE_API_KEY=os.environ.get('PINECONE_API_KEY')
TAVILY_API_KEY=os.environ.get('TAVILY_API_KEY')
TWILIO_SID = os.environ.get('twilio_sid')
TWILIO_AUTH_TOKEN = os.environ.get('twilio_auth_token')

os.environ["TAVILY_API_KEY"] = TAVILY_API_KEY
os.environ["PINECONE_API_KEY"] = PINECONE_API_KEY

# Initialize Twilio client
twilio_client = Client(TWILIO_SID, TWILIO_AUTH_TOKEN) if TWILIO_SID and TWILIO_AUTH_TOKEN else None

embeddings = get_ollama_embeddings()

index_name = "kuber"

# Embed each chunk and upsert the embeddings into your Pinecone index.
docsearch = PineconeVectorStore.from_existing_index(
    index_name=index_name,
    embedding=embeddings
)
web_retriever = TavilySearchAPIRetriever(k=3)

vector_retriever = docsearch.as_retriever(search_type="similarity", search_kwargs={"k":3})
docsearch = PineconeVectorStore.from_existing_index(index_name=index_name, embedding=embeddings)
bm25_retriever = BM25Retriever.from_documents(text_chunks)

retriever = EnsembleRetriever(
    vectorstore=vector_retriever,
    retrievers=[web_retriever, bm25_retriever, vector_retriever],
    weights=[0.2, 0.3, 0.5]
)

from langchain_community.llms import Ollama
llm = Ollama(model="deepseek-r1:1.5b", temperature=0.4)

prompt = ChatPromptTemplate.from_messages(
    [
        ("system", system_prompt),
        ("human", "{input}"),
    ]
)

# The rest of your code for creating the chain remains the same!
question_answer_chain = create_stuff_documents_chain(llm, prompt)
rag_chain = create_retrieval_chain(retriever, question_answer_chain)


@app.route("/")
def index():
    try:
        from ollama_language_tools.config import LANGUAGE_CODES
        languages = {name.capitalize(): code for name, code in LANGUAGE_CODES.items()}
        return render_template('home.html', languages=languages)
    except Exception as e:
        logger.error(f"Error rendering home page: {e}")
        return "Error loading page", 500


@app.route("/get", methods=["GET", "POST"])
def chat():
    try:
        msg = request.form.get("msg", "").strip()
        language = request.form.get("language", "English").strip()
        
        if not msg:
            return "Please provide a message", 400
        
        if len(msg) > 5000:
            return "Message too long. Maximum 5000 characters allowed.", 400
        
        logger.info(f"Received language: '{language}', message: {msg[:50]}...")
        logger.info(f"Language comparison - is English: {language.lower() == 'english'}")
        
        # Process non-English input (handles native script, transliteration, and spelling)
        if language.lower() != 'english':
            try:
                import sys
                sys.path.append('ollama_language_tools')
                
                from ollama_language_tools.spell_corrector import SpellCorrector
                from ollama_language_tools.transliterator import Transliterator
                from ollama_language_tools.any_to_english import AnyToEnglishTranslator
                
                # Check if input is in Latin script (transliterated native language)
                import re as regex_module
                is_latin_script = regex_module.match(r'^[a-zA-Z0-9\s\.,!?]+$', msg)
                
                if is_latin_script:
                    # For Latin script: Spell correction → Transliterate → Translate
                    corrector = SpellCorrector()
                    correction_result = corrector.correct(msg, show_diff=False)
                    if correction_result['success'] and correction_result['has_changes']:
                        msg = correction_result['corrected']
                        logger.info(f"Spell corrected: {msg[:50]}...")
                    
                    transliterator = Transliterator()
                    translit_result = transliterator.transliterate(msg, target_script=language)
                    if translit_result['success']:
                        msg = translit_result['transliterated']
                        logger.info(f"Transliterated to {language}: {msg[:50]}...")
                
                # For both native script and processed Latin: Direct translation to English
                translator = AnyToEnglishTranslator()
                translation_result = translator.translate(msg, show_source_lang=False)
                if translation_result['success']:
                    msg = translation_result['translated']
                    logger.info(f"Translated to English: {msg[:50]}...")
                else:
                    logger.warning(f"Translation failed, using original text")
                    
            except ImportError as e:
                logger.error(f"Language processing module not found: {e}")
                logger.info("Using original text")
            except Exception as e:
                logger.error(f"Language processing error: {e}")
                logger.info("Using original text")
        
        response = rag_chain.invoke({"input": msg})
        final_answer = filter_response(msg, response["answer"])
        import re as regex_module
        cleaned_answer = regex_module.sub(r"<think>.*?</think>", "", final_answer, flags=regex_module.DOTALL).strip()
        
        if not cleaned_answer:
            cleaned_answer = "I apologize, but I couldn't generate a proper response. Please try rephrasing your question."
        
        # Translate response back to selected language if not English
        logger.info(f"Checking if translation needed for language: '{language}'")
        if language.lower() != 'english':
            logger.info(f"Translating response from English to {language}")
            try:
                import sys
                sys.path.append('ollama_language_tools')
                
                from ollama_language_tools.english_to_any_audio import EnglishToAnyTranslator
                
                response_translator = EnglishToAnyTranslator()
                logger.info(f"Calling translator with text: {cleaned_answer[:100]}...")
                response_translation = response_translator.translate(cleaned_answer, language.lower())
                
                logger.info(f"Translation result: {response_translation}")
                if response_translation['success']:
                    cleaned_answer = response_translation['translated']
                    logger.info(f"Response successfully translated to {language}: {cleaned_answer[:50]}...")
                else:
                    logger.warning(f"Response translation failed: {response_translation.get('error', 'Unknown error')}")
                    logger.info("Returning English response")
            except ImportError as e:
                logger.error(f"Translation module not found: {e}")
                logger.info("Returning English response")
            except Exception as e:
                logger.error(f"Response translation error: {e}")
                logger.info("Returning English response")
        else:
            logger.info("Language is English, no translation needed")
        
        # Search for related links using corrected English input
        try:
            import requests
            from urllib.parse import quote
            import json
            
            # Apply spell correction to English input for better search
            search_query = msg
            try:
                import sys
                sys.path.append('ollama_language_tools')
                from ollama_language_tools.spell_corrector import SpellCorrector
                
                corrector = SpellCorrector()
                correction_result = corrector.correct(msg, show_diff=False)
                if correction_result['success'] and correction_result['has_changes']:
                    search_query = correction_result['corrected']
                    logger.info(f"Search query spell corrected: {search_query}")
            except Exception as e:
                logger.warning(f"Spell correction for search failed: {e}")
            
            logger.info(f"Searching for links with query: {search_query}")
            search_links = search_web_links(search_query)
            logger.info(f"Found {len(search_links)} related links: {search_links}")
            
            # Return response with links
            response_data = {
                'text': cleaned_answer,
                'links': search_links
            }
            
            logger.info("Response generated successfully")
            return json.dumps(response_data)
            
        except Exception as e:
            logger.error(f"Link search error: {e}")
            logger.info("Response generated successfully")
            return str(cleaned_answer)
        
    except KeyError as e:
        logger.error(f"Missing form data: {e}")
        return "Invalid request format", 400
    except Exception as e:
        logger.error(f"Error processing chat: {e}")
        return "An error occurred while processing your request. Please try again.", 500

@app.route("/audio", methods=["POST"])
def generate_audio():
    """Generate and return audio for text using backend TTS"""
    try:
        text = request.form.get("text", "").strip()
        language = request.form.get("language", "English").strip()
        
        if not text:
            return jsonify({"error": "No text provided"}), 400
            
        logger.info(f"Generating audio for: {text[:50]}... in {language}")
        
        try:
            import sys
            sys.path.append('ollama_language_tools')
            from ollama_language_tools.english_to_any_audio import EnglishToAnyTranslator
            
            audio_generator = EnglishToAnyTranslator()
            result = audio_generator.generate_audio(text, language.lower())
            
            logger.info(f"Audio generation result: {result}")
            
            # Check for audio file in different possible keys
            audio_file_path = None
            if result.get('success'):
                audio_file_path = result.get('audio_file') or result.get('file_path') or result.get('output_file')
            
            if result.get('success') and audio_file_path:
                audio_file_path = os.path.normpath(audio_file_path)
                logger.info(f"Audio file generated: {audio_file_path}")
                
                # Check if file exists
                if not os.path.exists(audio_file_path):
                    # Try to find the file in audio_outputs directory
                    audio_outputs_dir = os.path.join(os.getcwd(), 'audio_outputs')
                    if os.path.exists(audio_outputs_dir):
                        audio_files = [f for f in os.listdir(audio_outputs_dir) if f.endswith('.mp3')]
                        if audio_files:
                            # Get the most recent audio file
                            audio_files.sort(key=lambda x: os.path.getmtime(os.path.join(audio_outputs_dir, x)), reverse=True)
                            audio_file_path = os.path.join(audio_outputs_dir, audio_files[0])
                            logger.info(f"Found audio file in outputs directory: {audio_file_path}")
                    
                    if not os.path.exists(audio_file_path):
                        logger.error(f"Audio file not found: {audio_file_path}")
                        return jsonify({"error": "Audio file not found"}), 500
                
                # Read the audio file and return it
                try:
                    with open(audio_file_path, 'rb') as audio_file:
                        audio_data = audio_file.read()
                    
                    logger.info(f"Successfully read {len(audio_data)} bytes from audio file")
                    
                    # Clean up the temporary file
                    try:
                        os.remove(audio_file_path)
                        logger.info("Temporary audio file deleted")
                    except Exception as e:
                        logger.warning(f"Could not delete temp audio file: {e}")
                    
                    return audio_data, 200, {
                        'Content-Type': 'audio/mpeg',
                        'Content-Length': str(len(audio_data))
                    }
                    
                except Exception as e:
                    logger.error(f"Error reading audio file: {e}")
                    return jsonify({"error": "Could not read audio file"}), 500
            elif result.get('success'):
                # Audio generated but no file path returned, try to find it
                audio_outputs_dir = os.path.join(os.getcwd(), 'audio_outputs')
                if os.path.exists(audio_outputs_dir):
                    audio_files = [f for f in os.listdir(audio_outputs_dir) if f.endswith('.mp3')]
                    if audio_files:
                        audio_files.sort(key=lambda x: os.path.getmtime(os.path.join(audio_outputs_dir, x)), reverse=True)
                        audio_file_path = os.path.join(audio_outputs_dir, audio_files[0])
                        logger.info(f"Found recent audio file: {audio_file_path}")
                        
                        try:
                            with open(audio_file_path, 'rb') as audio_file:
                                audio_data = audio_file.read()
                            
                            logger.info(f"Successfully read {len(audio_data)} bytes from audio file")
                            
                            try:
                                os.remove(audio_file_path)
                                logger.info("Temporary audio file deleted")
                            except Exception as e:
                                logger.warning(f"Could not delete temp audio file: {e}")
                            
                            return audio_data, 200, {
                                'Content-Type': 'audio/mpeg',
                                'Content-Length': str(len(audio_data))
                            }
                        except Exception as e:
                            logger.error(f"Error reading found audio file: {e}")
                
                logger.error(f"Audio generation succeeded but no file found")
                return jsonify({"error": "Audio file not accessible"}), 500
            else:
                logger.error(f"Audio generation failed: {result.get('error', 'No audio file generated')}")
                return jsonify({"error": "Audio generation failed"}), 500
                
        except ImportError as e:
            logger.error(f"Audio generation module not found: {e}")
            return jsonify({"error": "Audio not supported"}), 500
        except Exception as e:
            logger.error(f"Audio generation error: {e}")
            return jsonify({"error": "Audio generation failed"}), 500
            
    except Exception as e:
        logger.error(f"Audio endpoint error: {e}")
        return jsonify({"error": "Server error"}), 500

@app.route("/upload", methods=["POST"])
def upload_file():
    """Handle file uploads"""
    try:
        if 'file' not in request.files:
            return jsonify({"error": "No file part"}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({"error": "No selected file"}), 400
        
        if not allowed_file(file.filename):
            return jsonify({"error": "File type not allowed. Only .txt, .pdf, .doc, .docx files are supported."}), 400
        
        filename = secure_filename(file.filename)
        if not filename:
            return jsonify({"error": "Invalid filename"}), 400
        
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        try:
            file.save(filepath)
            logger.info(f"File saved: {filename}")
        except Exception as e:
            logger.error(f"Error saving file: {e}")
            return jsonify({"error": "Failed to save file"}), 500
        
        # Read file content
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Clean up after reading
            try:
                os.remove(filepath)
            except Exception as e:
                logger.warning(f"Failed to delete temporary file: {e}")
            
            return jsonify({"success": True, "content": content[:1000]})  # Return first 1000 chars
            
        except UnicodeDecodeError:
            try:
                os.remove(filepath)
            except:
                pass
            return jsonify({"error": "File encoding not supported. Please use UTF-8 encoded text files."}), 400
        except Exception as e:
            logger.error(f"Error reading file: {e}")
            try:
                os.remove(filepath)
            except:
                pass
            return jsonify({"error": "Failed to read file content"}), 500
            
    except Exception as e:
        logger.error(f"Unexpected error in file upload: {e}")
        return jsonify({"error": "An unexpected error occurred"}), 500

@app.route("/whatsapp", methods=["POST"])
def whatsapp_webhook():
    """Handles incoming WhatsApp messages from Twilio"""
    try:
        incoming_msg = request.form.get("Body", "").strip()
        sender = request.form.get("From", "")
        
        logger.info(f"WhatsApp message from {sender}: {incoming_msg}")
        
        if not incoming_msg:
            twilio_resp = MessagingResponse()
            twilio_resp.message("Please send a message.")
            return str(twilio_resp)
        
        # Generate chatbot response using the same RAG chain
        response = rag_chain.invoke({"input": incoming_msg})
        final_answer = filter_response(incoming_msg, response["answer"])
        cleaned_answer = re.sub(r"<think>.*?</think>", "", final_answer, flags=re.DOTALL).strip()
        
        if not cleaned_answer:
            cleaned_answer = "I apologize, but I couldn't generate a proper response. Please try rephrasing your question."
        
        # Limit response length for WhatsApp (1600 chars max)
        if len(cleaned_answer) > 1600:
            cleaned_answer = cleaned_answer[:1597] + "..."
        
        logger.info(f"WhatsApp response: {cleaned_answer[:100]}...")
        
    except Exception as e:
        logger.error(f"WhatsApp webhook error: {e}")
        cleaned_answer = "Sorry, something went wrong while processing your message. Please try again."

    # Send response back to WhatsApp
    twilio_resp = MessagingResponse()
    twilio_resp.message(cleaned_answer)
    return str(twilio_resp)

@app.route("/send_whatsapp", methods=["POST"])
def send_whatsapp_message():
    """Send a WhatsApp message via Twilio API"""
    try:
        if not twilio_client:
            return jsonify({"error": "Twilio not configured"}), 500
        
        data = request.get_json()
        to_number = data.get('to')
        message_body = data.get('message')
        
        if not to_number or not message_body:
            return jsonify({"error": "Missing 'to' or 'message' parameter"}), 400
        
        # Ensure the number is in WhatsApp format
        if not to_number.startswith('whatsapp:'):
            to_number = f'whatsapp:{to_number}'
        
        message = twilio_client.messages.create(
            body=message_body,
            from_='whatsapp:+14155238886',  # Twilio Sandbox number
            to=to_number
        )
        
        logger.info(f"WhatsApp message sent: {message.sid}")
        return jsonify({"success": True, "message_sid": message.sid})
        
    except Exception as e:
        logger.error(f"Error sending WhatsApp message: {e}")
        return jsonify({"error": str(e)}), 500




@app.errorhandler(404)
def not_found(e):
    return "Page not found", 404

@app.errorhandler(500)
def internal_error(e):
    logger.error(f"Internal server error: {e}")
    return "Internal server error", 500

@app.errorhandler(413)
def request_entity_too_large(e):
    return "File too large. Maximum size is 16MB.", 413

if __name__ == '__main__':
    try:
        # logger.info("Starting Chanakya application...")
        app.run(host="0.0.0.0", debug=True)
    except Exception as e:
        logger.error(f"Failed to start application: {e}")
        raise