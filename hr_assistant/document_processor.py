import os
import hashlib
from hr_assistant.config import DOCUMENTS_DIR


class DocumentProcessor:

    @staticmethod
    def get_file_hash(filepath):
        hasher = hashlib.md5()
        with open(filepath, "rb") as f:
            buf = f.read()
            hasher.update(buf)
        return hasher.hexdigest()

    @staticmethod
    def read_first_lines(filepath, num_lines=10):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                lines = [f.readline() for _ in range(num_lines)]
            return "".join(lines)
        except Exception as e:
            return f"Errore nella lettura del file: {str(e)}"

    @staticmethod
    def process_documents(db):
        added = 0
        updated = 0
        removed = 0

        if not os.path.exists(DOCUMENTS_DIR):
            os.makedirs(DOCUMENTS_DIR)
            return added, updated, removed

        current_files = {}
        for filename in os.listdir(DOCUMENTS_DIR):
            filepath = os.path.join(DOCUMENTS_DIR, filename)
            if os.path.isfile(filepath):
                file_hash = DocumentProcessor.get_file_hash(filepath)
                last_modified = os.path.getmtime(filepath)
                current_files[filename] = {
                    "hash": file_hash,
                    "last_modified": last_modified,
                    "filepath": filepath,
                }

        tracked_files = db.get_tracked_files()

        for filename, info in current_files.items():
            if filename not in tracked_files:
                DocumentProcessor._index_file(db, filename, info)
                added += 1
            else:
                tracked_info = tracked_files[filename]
                if (
                    info["hash"] != tracked_info.get("hash")
                    or info["last_modified"] != tracked_info.get("last_modified")
                ):
                    db.remove_document_by_source(filename)
                    DocumentProcessor._index_file(db, filename, info)
                    updated += 1

        for filename in tracked_files:
            if filename not in current_files:
                db.remove_document_by_source(filename)
                removed += 1

        return added, updated, removed

    @staticmethod
    def _index_file(db, filename, info):
        try:
            with open(info["filepath"], "r", encoding="utf-8") as f:
                content = f.read()

            chunks = [content[i : i + 1000] for i in range(0, len(content), 800)]
            documents = []
            metadatas = []
            ids = []

            for idx, chunk in enumerate(chunks):
                chunk_id = f"{filename}_chunk_{idx}"
                documents.append(chunk)
                metadatas.append(
                    {
                        "source": filename,
                        "hash": info["hash"],
                        "last_modified": info["last_modified"],
                    }
                )
                ids.append(chunk_id)

            if documents:
                db.add_documents(documents=documents, metadatas=metadatas, ids=ids)
        except Exception as e:
            print(f"Errore durante l'indicizzazione di {filename}: {e}")