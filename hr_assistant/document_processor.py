import os
import uuid
from hr_assistant.config import Config


class DocumentProcessor:
    @staticmethod
    def process_documents():
        documents = []
        metadatas = []
        ids = []

        if not os.path.exists(Config.DOCUMENTS_DIR):
            return documents, metadatas, ids

        for filename in os.listdir(Config.DOCUMENTS_DIR):
            if filename.endswith(".txt"):
                file_path = os.path.join(Config.DOCUMENTS_DIR, filename)
                with open(file_path, "r", encoding="utf-8") as file:
                    chunks = file.read().replace("\n", ".").split("### ")

                    for chunk in chunks:
                        if not chunk.isspace() and chunk != "":
                            documents.append(chunk)
                            metadatas.append({"source": filename})
                            ids.append(str(uuid.uuid4()))

        return documents, metadatas, ids

    @staticmethod
    def read_first_lines(file_path, n_lines=100):
        with open(file_path, "r", encoding="utf-8") as file:
            return [line.strip() for line, _ in zip(file, range(n_lines))]