from pathlib import Path


class LocalStorage:
    """Local filesystem storage with a stable interface for future object storage."""

    def __init__(self, root_directory: str) -> None:
        self.root = Path(root_directory).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def document_path(self, user_id: str, stored_filename: str) -> Path:
        user_directory = (self.root / "documents" / user_id).resolve()
        user_directory.mkdir(parents=True, exist_ok=True)
        path = (user_directory / stored_filename).resolve()
        if self.root not in path.parents:
            raise ValueError("Storage path escaped the configured root.")
        return path

    def save(self, user_id: str, stored_filename: str, content: bytes) -> Path:
        path = self.document_path(user_id, stored_filename)
        path.write_bytes(content)
        return path

    def delete(self, user_id: str, stored_filename: str) -> None:
        path = self.document_path(user_id, stored_filename)
        if path.exists():
            path.unlink()

