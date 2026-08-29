import os

os.environ["ANONYMIZED_TELEMETRY"] = "False"

import chromadb
from openai import OpenAI
from hr_assistant.config import (
    AI_API_KEY,
    AI_API_URL,
    COLLECTION_NAME,
    MODEL_NAME,
    PERSISTENT_DIR,
)


class CustomOpenAIEmbeddingFunction:

    def __init__(self, api_key, model_name, api_base=None):
        self.client = OpenAI(api_key=api_key, base_url=api_base)
        self.model_name = model_name

    def __call__(self, input):
        response = self.client.embeddings.create(input=input, model=self.model_name)
        return [data.embedding for data in response.data]


class Database:

    def __init__(self):
        self.openai_ef = CustomOpenAIEmbeddingFunction(
            api_key=AI_API_KEY, api_base=AI_API_URL, model_name=MODEL_NAME
        )

        self.client = chromadb.PersistentClient(path=PERSISTENT_DIR)
        self.collection = self.client.get_or_create_collection(
            name=COLLECTION_NAME,
            embedding_function=self.openai_ef,
            metadata={"hnsw:space": "cosine"},
        )

    def add_documents(self, documents, metadatas, ids):
        self.collection.add(documents=documents, metadatas=metadatas, ids=ids)

    def query(self, query_text, n_results=1):
        return self.collection.query(query_texts=[query_text], n_results=n_results)

    def get_tracked_files(self):
        result = self.collection.get(include=["metadatas"])
        tracked_files = {}

        if result and result.get("metadatas"):
            for metadata in result["metadatas"]:
                if metadata and "source" in metadata:
                    source = metadata["source"]
                    if source not in tracked_files:
                        tracked_files[source] = {
                            "hash": metadata.get("hash", ""),
                            "last_modified": metadata.get("last_modified", 0),
                            "source": source,
                        }

        return tracked_files

    def remove_document_by_source(self, source):
        result = self.collection.get(where={"source": source})
        if result and result.get("ids"):
            self.collection.delete(ids=result["ids"])

    def get_stats(self):
        result = self.collection.get(include=["metadatas"])
        if result and result.get("metadatas"):
            valori_distinti = set(
                d["source"] for d in result["metadatas"] if d and "source" in d
            )
            numero_files = len(valori_distinti)
        else:
            numero_files = 0

        return f"""
            Nome Collezione: {self.collection.name}
            Numero totale Frammenti: {self.collection.count()}
            Numero Files Elaborati: {numero_files}
        """