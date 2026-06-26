from pathlib import Path
import app.utils as utils
from app.config import DEFAULT_PATH


class FileManager:
    def __init__(self):
        self.current_path: Path = DEFAULT_PATH
        self.history: list[Path] = []
        self.forward_stack: list[Path] = []
        self.clipboard: dict | None = None  # {"action": "copy"/"cut", "path": Path}

    # --- Навигация ---

    def navigate(self, path: Path) -> None:
        self.history.append(self.current_path)
        self.forward_stack.clear()
        self.current_path = Path(path)

    def go_back(self) -> bool:
        if not self.history:
            return False
        self.forward_stack.append(self.current_path)
        self.current_path = self.history.pop()
        return True

    def go_forward(self) -> bool:
        if not self.forward_stack:
            return False
        self.history.append(self.current_path)
        self.current_path = self.forward_stack.pop()
        return True

    def go_up(self) -> bool:
        parent = self.current_path.parent
        if parent == self.current_path:
            return False
        self.navigate(parent)
        return True

    def can_go_back(self) -> bool:
        return len(self.history) > 0

    def can_go_forward(self) -> bool:
        return len(self.forward_stack) > 0

    # --- Содержимое ---

    def get_contents(self) -> list[dict]:
        return utils.list_dir(self.current_path)

    def search(self, query: str) -> list[Path]:
        return utils.search_files(self.current_path, query)

    # --- Буфер обмена ---

    def copy(self, path: Path) -> None:
        self.clipboard = {"action": "copy", "path": path}

    def cut(self, path: Path) -> None:
        self.clipboard = {"action": "cut", "path": path}

    def paste(self) -> None:
        if not self.clipboard:
            return
        src = self.clipboard["path"]
        if self.clipboard["action"] == "copy":
            utils.copy_item(src, self.current_path)
        else:
            utils.move_item(src, self.current_path)
            self.clipboard = None

    def has_clipboard(self) -> bool:
        return self.clipboard is not None

    # --- Операции ---

    def delete(self, path: Path) -> None:
        utils.delete_item(path)

    def rename(self, path: Path, new_name: str) -> Path:
        return utils.rename_item(path, new_name)

    def create_folder(self, name: str) -> None:
        utils.create_folder(self.current_path, name)

    def get_info(self, path: Path) -> dict:
        return utils.get_file_info(path)