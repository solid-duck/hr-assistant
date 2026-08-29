import os
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
AI_API_KEY = os.getenv("OPENAI_API_KEY")
AI_API_URL = os.getenv("AI_API_URL")
MODEL_NAME = os.getenv("MODEL_NAME", "text-embedding-3-small")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")
LLM_MODEL_LOW = os.getenv("LLM_MODEL_LOW", "gpt-4o-mini")
PERSISTENT_DIR = os.getenv("PERSISTENT_DIR", "./chroma_db")
DOCUMENTS_DIR = os.getenv("DOCUMENTS_DIR", "./resumes")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "hr_documents")