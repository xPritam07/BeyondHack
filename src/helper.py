from langchain.document_loaders import PyPDFLoader, DirectoryLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings
import re

synonyms = {
    "money": "finance",
    "payment": "transaction",
    # --- Canonical Term: 'transaction' ---
    "payment": "transaction",
    "purchase": "transaction",
    "deposit": "transaction",
    "withdrawal": "transaction",
    "transfer": "transaction",
    "charge": "transaction",
    "expense": "transaction",
    "spending": "transaction",
    "debit": "transaction",
    "credit": "transaction", # Note: 'credit' is ambiguous, see below
    "spent": "transaction",
    "bought": "transaction",
    "paid": "transaction",

    # --- Canonical Term: 'investment' ---
    "investing": "investment",
    "stocks": "investment",
    "stock": "investment",
    "shares": "investment",
    "bonds": "investment",
    "mutual fund": "investment",
    "etf": "investment",
    "portfolio": "investment",
    "trading": "investment",
    "retirement": "investment",
    "401k": "investment",
    "ira": "investment",
    "assets": "investment",

    # --- Canonical Term: 'loan' ---
    "borrow": "loan",
    "mortgage": "loan",
    "financing": "loan",
    "debt": "loan",
    "advance": "loan",
    "credit": "loan", # Ambiguous: can mean 'loan' or 'transaction'
    "student loan": "loan",
    "car loan": "loan",
    "auto loan": "loan",
    "personal loan": "loan",

    # --- Canonical Term: 'account' ---
    "bank account": "account",
    "checking": "account",
    "savings": "account",
    "balance": "account",
    "statement": "account",
    "credit card": "account",
    "debit card": "account",
    "card": "account",

    # --- Canonical Term: 'budget' ---
    "spending plan": "budget",
    "expenses": "budget",
    "saving": "budget",
    "financial plan": "budget",
    "money management": "budget",

    # --- Canonical Term: 'interest_rate' ---
    "rate": "interest_rate",
    "apr": "interest_rate",
    "apy": "interest_rate",
    "interest": "interest_rate",
    "financing rate": "interest_rate",

    # --- Canonical Term: 'market' ---
    "stock market": "market",
    "dow jones": "market",
    "nasdaq": "market",
    "s&p 500": "market",
    "exchange": "market",

    # --- Canonical Term: 'tax' ---
    "taxes": "tax",
    "tax return": "tax",
    "tax filing": "tax",
    "income tax": "tax",

    # --- Canonical Term: 'finance' (General Bucket) ---
    "money": "finance",
    "cash": "finance",
    "funds": "finance",
    "capital": "finance",
    "wealth": "finance",
    "personal finance": "finance"
}

def load_data(data):
    loader= DirectoryLoader(data,
                            glob="*.pdf",
                            loader_cls=PyPDFLoader)

    documents=loader.load()

    return documents

def text_split(extracted_data):
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=50
    )
    text_chunks = text_splitter.split_documents(extracted_data)
    return text_chunks


def get_ollama_embeddings():
    embeddings = OllamaEmbeddings(
        model="nomic-embed-text:v1.5",
    )
    return embeddings

def normalize_text(text):
    text = text.lower()
    text = re.sub(r"[^\w\s]", "", text)  # remove punctuation
    return text

def filter_response(query, response_text):
    query_norm = normalize_text(query)
    # Replace synonyms
    for syn, keyword in synonyms.items():
        query_norm = query_norm.replace(syn, keyword)

    return response_text
