import os
import uuid
import hashlib
from hr_assistant.config import Config
from hr_assistant.semantic_chunking import SemanticChunking
from markitdown import MarkItDown


class DocumentProcessor:

    SUPPORTED_EXTENSIONS = {
        ".txt": "text",
        ".pdf": "document",
        ".doc": "document",
        ".docx": "document",
        ".zip": "archive",
    }

    def __init__(self):
        self.md_converter = MarkItDown()

    @staticmethod
    def read_first_lines(file_path, n_lines=100):
        try:
            with open(file_path, "r", encoding="utf-8") as file:
                return [line.strip() for line, _ in zip(file, range(n_lines))]
        except Exception as e:
            return [f"Errore lettura file: {str(e)}"]

    @staticmethod
    def get_file_hash(file_path):
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    @staticmethod
    def get_document_metadata(file_path):
        return {
            "hash": DocumentProcessor.get_file_hash(file_path),
            "last_modified": os.path.getmtime(file_path),
            "source": os.path.basename(file_path),
        }

    def process_single_document(self, file_path):
        documents = []
        metadatas = []
        ids = []

        extension = os.path.splitext(file_path)[1].lower()

        if extension == ".txt":
            with open(file_path, "r", encoding="utf-8") as file:
                txt = file.read()
        else:
            try:
                result = self.md_converter.convert(file_path)
                txt = result.text_content
            except Exception as e:
                print(f"Errore conversione file {file_path}: {str(e)}")
                return [], [], []

    
        sc = SemanticChunking(Config.AI_API_KEY, 65, 3)
        chunks = sc.chunk_text(txt)
        
        file_metadata = DocumentProcessor.get_document_metadata(file_path)

        for chunk in chunks:
            if not chunk.isspace() and chunk != "":
                documents.append(chunk)
                metadatas.append(file_metadata)
                ids.append(str(uuid.uuid4()))

        return documents, metadatas, ids

    def process_documents(self, db):
        if not os.path.exists(Config.DOCUMENTS_DIR):
            os.makedirs(Config.DOCUMENTS_DIR)

        current_files = {
            f: DocumentProcessor.get_document_metadata(
                os.path.join(Config.DOCUMENTS_DIR, f)
            )
            for f in os.listdir(Config.DOCUMENTS_DIR)
            if os.path.splitext(f)[1].lower() in self.SUPPORTED_EXTENSIONS
        }

        existing_files = db.get_tracked_files()

        files_to_add = set(current_files.keys()) - set(existing_files.keys())
        files_to_remove = set(existing_files.keys()) - set(current_files.keys())

        files_to_update = {
            f
            for f in set(current_files.keys()) & set(existing_files.keys())
            if current_files[f]["hash"] != existing_files[f]["hash"]
        }

        for action, files in [("add", files_to_add), ("update", files_to_update)]:
            for filename in files:
                file_path = os.path.join(Config.DOCUMENTS_DIR, filename)
                documents, metadatas, ids = self.process_single_document(
                    file_path
                )

                if action == "update":
                    db.remove_document_by_source(filename)

                if documents:
                    db.add_documents(documents, metadatas, ids)

        for filename in files_to_remove:
            db.remove_document_by_source(filename)

        return len(files_to_add), len(files_to_update), len(files_to_remove)