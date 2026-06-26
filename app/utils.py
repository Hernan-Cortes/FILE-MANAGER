import os
import hashlib
import threading
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import shutil


def format_size(size_bytes: int) -> str:
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / 1024 ** 2:.1f} MB"
    else:
        return f"{size_bytes / 1024 ** 3:.1f} GB"


def list_dir(path: Path) -> list[dict]:
    items = []
    try:
        for entry in sorted(path.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower())):
            try:
                stat = entry.stat()
                items.append({
                    "name": entry.name,
                    "path": entry,
                    "is_dir": entry.is_dir(),
                    "size": format_size(stat.st_size) if not entry.is_dir() else "",
                    "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%d.%m.%Y %H:%M"),
                    "ext": entry.suffix.lower() if not entry.is_dir() else "dir",
                })
            except (PermissionError, OSError):
                continue
    except PermissionError:
        raise PermissionError(f"Нет доступа к: {path}")
    return items


def get_file_info(path: Path) -> dict:
    stat = path.stat()
    return {
        "name": path.name,
        "path": str(path),
        "size": format_size(stat.st_size),
        "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%d.%m.%Y %H:%M"),
        "created": datetime.fromtimestamp(stat.st_ctime).strftime("%d.%m.%Y %H:%M"),
        "ext": path.suffix.lower(),
        "is_dir": path.is_dir(),
    }


def copy_item(src: Path, dst: Path) -> None:
    if src.is_dir():
        shutil.copytree(src, dst / src.name)
    else:
        shutil.copy2(src, dst / src.name)


def move_item(src: Path, dst: Path) -> None:
    shutil.move(str(src), dst / src.name)


def delete_item(path: Path) -> None:
    if path.is_dir():
        shutil.rmtree(path)
    else:
        path.unlink()


def rename_item(path: Path, new_name: str) -> Path:
    new_path = path.parent / new_name
    path.rename(new_path)
    return new_path


def create_folder(parent: Path, name: str) -> None:
    (parent / name).mkdir(parents=True, exist_ok=True)


def search_files(root: Path, query: str, stop_event: threading.Event, callback):
    """
    Рекурсивный поиск в отдельном потоке.
    Вызывает callback(results_so_far, done=False/True) по мере нахождения.
    stop_event.set() — прерывает поиск снаружи.
    """
    query = query.lower()
    results = []

    for dirpath, dirnames, filenames in os.walk(root):
        if stop_event.is_set():
            break
        # Исключаем системные папки чтобы не зависать
        dirnames[:] = [d for d in dirnames if not d.startswith('.') and d not in
                       ('$Recycle.Bin', 'System Volume Information', '__pycache__', 'node_modules')]
        for name in dirnames + filenames:
            if stop_event.is_set():
                break
            if query in name.lower():
                results.append(Path(dirpath) / name)
                # Отправляем промежуточные результаты каждые 20 находок
                if len(results) % 20 == 0:
                    callback(results[:], done=False)

    callback(results, done=True)


def _file_hash(path: Path, block_size: int = 65536) -> str | None:
    """MD5-хэш файла для сравнения содержимого."""
    h = hashlib.md5()
    try:
        with open(path, "rb") as f:
            while chunk := f.read(block_size):
                h.update(chunk)
        return h.hexdigest()
    except (PermissionError, OSError):
        return None


def find_duplicates(root: Path, stop_event: threading.Event, progress_callback, done_callback):
    """
    Ищет дубликаты файлов в root.
    Сначала группирует по размеру, потом хэширует только совпадающие по размеру.
    progress_callback(scanned, total_by_size) — прогресс
    done_callback(groups) — список групп дубликатов [[Path, Path, ...], ...]
    """
    # Шаг 1: собрать все файлы и сгруппировать по размеру
    size_map = defaultdict(list)
    for dirpath, dirnames, filenames in os.walk(root):
        if stop_event.is_set():
            done_callback([])
            return
        dirnames[:] = [d for d in dirnames if not d.startswith('.') and d not in
                       ('$Recycle.Bin', 'System Volume Information', '__pycache__', 'node_modules')]
        for fname in filenames:
            p = Path(dirpath) / fname
            try:
                size = p.stat().st_size
                if size > 0:  # пустые файлы игнорируем
                    size_map[size].append(p)
            except (PermissionError, OSError):
                continue

    # Только размеры где больше одного файла — кандидаты
    candidates = {size: paths for size, paths in size_map.items() if len(paths) > 1}
    total = sum(len(v) for v in candidates.values())

    # Шаг 2: хэшировать кандидатов
    hash_map = defaultdict(list)
    scanned = 0
    for paths in candidates.values():
        for p in paths:
            if stop_event.is_set():
                done_callback([])
                return
            h = _file_hash(p)
            if h:
                hash_map[h].append(p)
            scanned += 1
            progress_callback(scanned, total)

    # Группы где больше одного файла — настоящие дубликаты
    groups = [paths for paths in hash_map.values() if len(paths) > 1]
    done_callback(groups)