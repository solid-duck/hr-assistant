import os


class Config:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    DOCUMENTS_DIR = os.path.join(BASE_DIR, "resumes")
    PERSISTENT_DIR = os.path.join(BASE_DIR, "data", "chromadb")

    COLLECTION_NAME = "CVs"
    MODEL_NAME = "text-embedding-3-small"
    LLM_MODEL = "gpt-4o-mini"

    OPENAI_KEY = os.getenv("OPENAI_API_KEY", "")
    AI_API_URL = os.getenv("AI_API_URL", "https://api.openai.com/v1/")
    AI_API_KEY = os.getenv("AI_API_KEY", OPENAI_KEY)