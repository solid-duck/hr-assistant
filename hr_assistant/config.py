import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    OPENAI_KEY = os.getenv("OPENAI_API_KEY")
    AI_API_KEY = os.getenv("OPENAI_API_KEY")
    AI_API_URL = os.getenv("AI_API_URL", "https://api.openai.com/v1/")
    MODEL_NAME = os.getenv("MODEL_NAME", "text-embedding-3-small")
    LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o")
    LLM_MODEL_LOW = os.getenv("LLM_MODEL_LOW", "gpt-4o-mini")
    PERSISTENT_DIR = os.getenv("PERSISTENT_DIR", "data/chromadb")
    DOCUMENTS_DIR = os.getenv("DOCUMENTS_DIR", "resumes")
    COLLECTION_NAME = os.getenv("COLLECTION_NAME", "CVs")