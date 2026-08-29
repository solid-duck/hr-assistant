import os
import chromadb
from langchain_openai import OpenAIEmbeddings
from hr_assistant.config import Config


class Database:

    def __init__(self):
        self.client = chromadb.PersistentClient(path=Config.PERSISTENT_DIR)

        self.embeddings = OpenAIEmbeddings(
            model=Config.MODEL_NAME, api_key=Config.OPENAI_KEY
        )

        self.collection = self.client.get_or_create_collection(
            name=Config.COLLECTION_NAME
        )

    def add_documents(self, documents, metadatas, ids):
        vectors = self.embeddings.embed_documents(documents)

        self.collection.add(
            documents=documents, embeddings=vectors, metadatas=metadatas, ids=ids
        )

    def query(self, query_text, n_results=1):
        query_vector = self.embeddings.embed_query(query_text)

        return self.collection.query(
            query_embeddings=[query_vector], n_results=n_results
        )

    def get_tracked_files(self):
        result = self.collection.get()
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
        result = self.collection.get()
        if result and result.get("metadatas"):
            valori_distinti = set(
                d["source"] for d in result["metadatas"] if d and "source" in d
            )
            numero_files = len(valori_distinti)
        else:
            numero_files = 0

        stats = {
            "numero_totale_documenti": self.collection.count(),
            "nome_collezione": self.collection.name,
        }
        return f"""
            Nome Collezione: {stats['nome_collezione']} 
            Numero totale Frammenti: {stats['numero_totale_documenti']}
            Numero Files Elaborati: {numero_files}
        """