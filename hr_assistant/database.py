import chromadb
from openai import OpenAI
from hr_assistant.config import Config


class CustomOpenAIEmbeddingFunction:
    def __init__(self, api_key: str, model_name: str, api_base: str = None):
        self.client = OpenAI(api_key=api_key, base_url=api_base)
        self.model_name = model_name

    def __call__(self, input: list[str]) -> list[list[float]]:
        response = self.client.embeddings.create(
            input=input,
            model=self.model_name
        )
        return [data.embedding for data in response.data]


class Database:
    def __init__(self):
        self.openai_ef = CustomOpenAIEmbeddingFunction(
            api_key=Config.OPENAI_KEY,
            api_base=Config.AI_API_URL,
            model_name=Config.MODEL_NAME
        )
        self.client = chromadb.PersistentClient(path=Config.PERSISTENT_DIR)
        self.collection = self.client.get_or_create_collection(
            name=Config.COLLECTION_NAME, 
            embedding_function=self.openai_ef
        )

    def add_documents_if_empty(self, documents, metadatas, ids):
        if self.collection.count() == 0:
            self.collection.add(documents=documents, metadatas=metadatas, ids=ids)

    def query(self, query_text, n_results=1):
        return self.collection.query(query_texts=[query_text], n_results=n_results)

    def get_tracked_files(self):
        results = self.collection.get(include=["metadatas"])
        tracked_files = {}

        if results and results.get("metadatas"):
            for metadata in results["metadatas"]:
                if metadata and "source" in metadata:
                    file_path = metadata["source"]
                    file_hash = metadata.get("file_hash", "")
                    tracked_files[file_path] = file_hash

        return tracked_files

    def add_documents(self, documents, metadatas, ids):
        if documents:
            self.collection.add(documents=documents, metadatas=metadatas, ids=ids)

    def delete_by_source(self, file_path):
        self.collection.delete(where={"source": file_path})