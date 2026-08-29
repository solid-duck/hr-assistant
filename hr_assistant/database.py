import chromadb
from openai import OpenAI
from config import Config

class OpenAIEmbeddingFunction:
    def __init__(self, api_key: str, model_name: str):
        self.client = OpenAI(api_key=api_key)
        self.model_name = model_name

    def __call__(self, input):
        if isinstance(input, str):
            input = [input]
        response = self.client.embeddings.create(input=list(input), model=self.model_name)
        return [item.embedding for item in response.data]


class Database:
    def __init__(self):
        self.openai_ef = OpenAIEmbeddingFunction(
            api_key=Config.OPENAI_KEY,
            model_name=Config.MODEL_NAME
        )
        self.client = chromadb.PersistentClient(path=Config.PERSISTENT_DIR)
        self._init_collection()

    def _init_collection(self):
        self.collection = self.client.get_or_create_collection(
            name=Config.COLLECTION_NAME, embedding_function=self.openai_ef
        )

    def delete_collection(self):
        self.client.delete_collection(Config.COLLECTION_NAME)
        self._init_collection()

    def add_documents(self, documents, metadatas, ids):
        self.collection.add(documents=documents, metadatas=metadatas, ids=ids)

    def query(self, query_text, n_results=1):
        return self.collection.query(query_texts=[query_text], n_results=n_results)

    def get_tracked_files(self):
        result = self.collection.get()
        tracked_files = {}

        if result and result["metadatas"]:
            for metadata in result["metadatas"]:
                if metadata["source"] not in tracked_files:
                    tracked_files[metadata["source"]] = {
                        "hash": metadata["hash"],
                        "last_modified": metadata["last_modified"],
                        "source": metadata["source"],
                    }

        return tracked_files

    def remove_document_by_source(self, source):
        result = self.collection.get(where={"source": source})
        if result and result["ids"]:
            self.collection.delete(ids=result["ids"])

    def get_stats(self):
        result = self.collection.get()
        valori_distinti = set(d["source"] for d in result["metadatas"]) if result and result["metadatas"] else set()
        numero_files = len(valori_distinti)
        totale_frammenti = self.collection.count()

        return f"""
            Nome Collezione: {self.collection.name} 
            Numero totale Frammenti: {totale_frammenti}
            Numero Files Elaborati: {numero_files}
        """