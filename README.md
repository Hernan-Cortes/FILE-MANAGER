# 📂 Python Advanced File Manager

![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20macOS%20%7C%20Linux-lightgrey.svg)
![Dependencies](https://img.shields.io/badge/dependencies-None%20(Pure%20Stdlib)-orange.svg)

A lightweight, fast, and cross-platform desktop file manager featuring a graphical user interface powered by `Tkinter`. The core philosophy of this project is **zero external dependencies**—it runs completely out-of-the-box using Python's standard library while maintaining a rich, production-grade feature set[cite: 1, 4].

---

## ✨ Features

*   **⚡ Async Multi-Threaded Engine:** File operations, deep recursive searching, and duplicate analysis run asynchronously to ensure a completely stutter-free UI[cite: 4, 5].
*   **🎨 Flat Modern UI:** Clean interface styled on top of the `clam` theme engine[cite: 4]. Includes full out-of-the-box support for hot-swapping between **Light ☀️ and Dark 🌙** themes[cite: 4].
*   **🔁 Smart Two-Stage Duplicate Finder:** Optimizes scan times by first grouping files by size and only running an MD5 binary chunk-hash validation on candidate matches.
*   **🌐 Full i18n Localization:** Instant interface translation switching between English (EN) and Russian (RU)[cite: 2, 4].
*   **📋 Virtual Clipboard:** Advanced state-tracking clipboard backing up standard Copy, Cut, and Paste operations for files and directories.
*   **🔍 Live Predictive Search:** Deep system search that automatically throttles into batches and completely bypasses heavy system trash folders (such as `node_modules`, `.git`, or `$Recycle.Bin`)[cite: 4, 5].
*   **🧭 Intuitive Navigation:** Includes full History Tracking (Back / Forward / Up)[cite: 3, 4], a lazy-loaded side directory tree[cite: 4], single-click column-based sorting[cite: 4], and a manual path entry bar[cite: 4].

---

## 🛠 Tech Stack

*   **Language:** Python 3.10+
*   **GUI Framework:** `tkinter` + `ttk` (with a custom flat aesthetic over the `clam` engine)[cite: 4].
*   **File System I/O:** `pathlib` (for robust object-oriented pathing), `shutil`, and `os`[cite: 1, 4, 5].
*   **Asynchrony:** `threading` coupled with `threading.Event` structures for safe cross-thread GUI triggers[cite: 4, 5].
*   **Cryptography:** `hashlib` (MD5 algorithm tailored for safe chunked stream-reading)[cite: 5].

---

## 📦 Project Structure

```text
├── app/
│   ├── __init__.py
│   ├── config.py       # Configuration, i18n dictionary, themes, and file icon mappings
│   ├── core.py         # Business logic layer (FileManager state, history, and clipboard)
│   ├── ui.py           # Presentation layer (Main App window and DuplicatesWindow)
│   └── utils.py        # File I/O utilities, asynchronous searching, and hashing functions
├── main.py             # Main execution script and entry point
└── README.md           # Documentation
└── .gitignore
```

![Gif](assets/gif_interface_duplicates.gif)