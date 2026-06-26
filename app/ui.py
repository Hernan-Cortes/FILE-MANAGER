import os
import sys
import threading
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
from pathlib import Path

from app.config import WINDOW_SIZE, FILE_ICONS, tr
import app.config as config
from app.core import FileManager
import app.utils as utils


def open_file(path: Path) -> None:
    try:
        if sys.platform == "win32":
            os.startfile(path)
        elif sys.platform == "darwin":
            os.system(f'open "{path}"')
        else:
            os.system(f'xdg-open "{path}"')
    except Exception as e:
        messagebox.showerror(tr("error"), str(e))


# ══════════════════════════════════════════════════════════════════════════════
#  Окно поиска дубликатов
# ══════════════════════════════════════════════════════════════════════════════

class DuplicatesWindow(tk.Toplevel):
    def __init__(self, parent, root_path: Path):
        super().__init__(parent)
        self.parent = parent
        self.title(tr("dup_title"))
        self.geometry("800x520")
        self.minsize(600, 400)
        self.root_path = root_path
        self._stop = threading.Event()
        
        # Получаем текущую палитру от главного окна
        self.colors = parent.THEMES[parent.current_theme]
        self.configure(bg=self.colors["bg_main"])

        self.top_lbl = tk.Label(self, text=f"{tr('dup_search_in')} {root_path}", anchor=tk.W,
                 font=("Segoe UI", 9), fg=self.colors["fg_muted"], bg=self.colors["bg_main"])
        self.top_lbl.pack(fill=tk.X, padx=14, pady=(12, 2))

        self.progress_var = tk.DoubleVar()
        self.progress = ttk.Progressbar(self, variable=self.progress_var, maximum=100, style="Horizontal.TProgressbar")
        self.progress.pack(fill=tk.X, padx=14, pady=6)

        self.status_lbl = tk.Label(self, text=tr("dup_scanning"), anchor=tk.W,
                                   font=("Segoe UI", 9), fg=self.colors["fg_text"], bg=self.colors["bg_main"])
        self.status_lbl.pack(fill=tk.X, padx=14, pady=(0, 6))

        self.frame = tk.Frame(self, bg=self.colors["bg_main"])
        self.frame.pack(fill=tk.BOTH, expand=True, padx=14, pady=6)

        cols = ("file", "size", "path")
        self.tree = ttk.Treeview(self.frame, columns=cols, show="headings", selectmode="browse")
        self.tree.heading("file", text=tr("dup_col_file"))
        self.tree.heading("size", text=tr("dup_col_size"))
        self.tree.heading("path", text=tr("dup_col_path"))
        self.tree.column("file", width=200)
        self.tree.column("size", width=80)
        self.tree.column("path", width=420)

        sb = ttk.Scrollbar(self.frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(fill=tk.BOTH, expand=True)

        self.btn_frame = tk.Frame(self, bg=self.colors["bg_main"])
        self.btn_frame.pack(fill=tk.X, padx=14, pady=12)
        ttk.Button(self.btn_frame, text=tr("dup_btn_delete"),
                   command=self._delete_selected).pack(side=tk.LEFT, padx=4)
        ttk.Button(self.btn_frame, text=tr("dup_btn_open"),
                   command=self._open_folder).pack(side=tk.LEFT, padx=4)
        self.btn_stop = ttk.Button(self.btn_frame, text=tr("dup_btn_stop"),
                                   command=self._stop_search)
        self.btn_stop.pack(side=tk.RIGHT, padx=4)

        self.tree.tag_configure("group", background=self.colors["bg_panel"],
                                foreground=self.colors["fg_text"],
                                font=("Segoe UI", 9, "bold"))

        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self._start_search()

    def _start_search(self):
        self._stop.clear()
        t = threading.Thread(target=utils.find_duplicates, args=(
            self.root_path, self._stop, self._on_progress, self._on_done,
        ), daemon=True)
        t.start()

    def _on_progress(self, scanned: int, total: int):
        pct = (scanned / total * 100) if total else 0
        self.after(0, lambda: self.progress_var.set(pct))
        self.after(0, lambda: self.status_lbl.config(
            text=tr("dup_scanned_count").format(scanned, total)))

    def _on_done(self, groups: list):
        self.after(0, lambda: self._show_results(groups))

    def _show_results(self, groups: list):
        self.tree.delete(*self.tree.get_children())
        self.btn_stop.config(state=tk.DISABLED)

        if not groups:
            self.status_lbl.config(text=tr("dup_not_found"))
            self.progress_var.set(100)
            return

        total_files = sum(len(g) for g in groups)
        self.status_lbl.config(
            text=tr("dup_found").format(len(groups), total_files))
        self.progress_var.set(100)

        for i, group in enumerate(groups, 1):
            size = utils.format_size(group[0].stat().st_size)
            group_node = self.tree.insert("", tk.END, values=(
                tr("dup_group_prefix").format(i, len(group), size), "", ""
            ), tags=("group",))
            self.tree.item(group_node, open=True)
            for p in group:
                self.tree.insert(group_node, tk.END, values=(
                    p.name, size, str(p.parent),
                ), tags=(str(p),))

    def _get_selected_path(self) -> Path | None:
        sel = self.tree.selection()
        if not sel:
            return None
        tags = self.tree.item(sel[0], "tags")
        if not tags or tags[0] == "group":
            return None
        return Path(tags[0])

    def _delete_selected(self):
        path = self._get_selected_path()
        if not path:
            messagebox.showinfo(tr("dup_select_title"), tr("dup_select_msg"))
            return
        if messagebox.askyesno(tr("dup_confirm_delete_title"), tr("dup_confirm_delete_msg").format(path)):
            try:
                path.unlink()
                self.tree.delete(self.tree.selection()[0])
            except Exception as e:
                messagebox.showerror(tr("error"), str(e))

    def _open_folder(self):
        path = self._get_selected_path()
        if path:
            open_file(path.parent)

    def _stop_search(self):
        self._stop.set()
        self.btn_stop.config(state=tk.DISABLED)
        self.status_lbl.config(text=tr("dup_stopped"))

    def _on_close(self):
        self._stop.set()
        self.destroy()


# ══════════════════════════════════════════════════════════════════════════════
#  Главное окно
# ══════════════════════════════════════════════════════════════════════════════

class App(tk.Tk):
    def __init__(self, manager: FileManager):
        super().__init__()
        self.manager = manager
        self.title(tr("window_title"))
        self.geometry(WINDOW_SIZE)
        self.minsize(800, 500)

        # Конфигурация тем
        self.current_theme = "light"
        self.THEMES = {
            "light": {
                "bg_main": "#ffffff",
                "bg_panel": "#f8f9fa",
                "bg_sash": "#e9ecef",
                "fg_text": "#212529",
                "fg_muted": "#6c757d",
                "accent": "#0078d4",
                "select": "#e9ecef",
                "hover": "#dee2e6",
                "entry_bg": "#ffffff"
            },
            "dark": {
                "bg_main": "#1e1e1e",
                "bg_panel": "#252526",
                "bg_sash": "#333333",
                "fg_text": "#d4d4d4",
                "fg_muted": "#858585",
                "accent": "#0078d4",
                "select": "#2a2d2e",
                "hover": "#2d2d30",
                "entry_bg": "#3c3c3c"
            }
        }

        self._search_stop = threading.Event()
        self._search_stop.set()

        self._setup_modern_styles()

        self._build_toolbar()
        self._build_main()
        self._build_statusbar()
        self._build_context_menu()

        # Применяем тему в первый раз
        self._apply_theme()

        self.search_var.trace_add("write", lambda *_: self._on_search_type())
        self.refresh()

    def _setup_modern_styles(self):
        """Инициализация ttk стилей под плоский дизайн."""
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        # Базовая общая конфигурация
        self.style.configure(".", font=("Segoe UI", 10), borderwidth=0, relief="flat")
        self.style.configure("TButton", borderwidth=0, focuscolor="none", padding=(6, 4))
        self.style.configure("TEntry", borderwidth=0, relief="flat", padding=5)
        self.style.configure("TCombobox", borderwidth=0, relief="flat")
        self.style.configure("Treeview", rowheight=28, borderwidth=0, font=("Segoe UI", 10))
        self.style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), relief="flat", padding=6)
        self.style.configure("Horizontal.TProgressbar", thickness=6, borderwidth=0)

    def _apply_theme(self):
        """Динамическое обновление цветов всех компонентов под выбранную тему."""
        colors = self.THEMES[self.current_theme]
        
        # Обновление ttk стилей
        self.style.configure(".", background=colors["bg_main"], foreground=colors["fg_text"])
        self.style.configure("TButton", background=colors["bg_panel"], foreground=colors["fg_text"])
        self.style.map("TButton",
            background=[("active", colors["hover"]), ("disabled", colors["bg_main"])],
            foreground=[("disabled", colors["fg_muted"])]
        )
        self.style.configure("TEntry", fieldbackground=colors["entry_bg"], foreground=colors["fg_text"])
        self.style.configure("TCombobox", fieldbackground=colors["entry_bg"], background=colors["bg_panel"], foreground=colors["fg_text"])
        self.style.map("TCombobox", fieldbackground=[("readonly", colors["entry_bg"])], foreground=[("readonly", colors["fg_text"])])

        self.style.configure("Treeview", background=colors["bg_main"], fieldbackground=colors["bg_main"], foreground=colors["fg_text"])
        self.style.map("Treeview", background=[("selected", colors["select"])], foreground=[("selected", colors["fg_text"])])
        self.style.configure("Treeview.Heading", background=colors["bg_panel"], foreground=colors["fg_text"])
        self.style.map("Treeview.Heading", background=[("active", colors["hover"])])
        
        self.style.configure("Horizontal.TProgressbar", background=colors["accent"], troughcolor=colors["bg_panel"])

        # Обновление классических tk компонентов
        self.configure(bg=colors["bg_main"])
        self.toolbar_frame.configure(bg=colors["bg_panel"])
        self.pane.configure(bg=colors["bg_sash"])
        self.left_frame.configure(bg=colors["bg_main"])
        self.right_frame.configure(bg=colors["bg_main"])
        self.statusbar_frame.configure(bg=colors["bg_panel"])
        self.status_left.configure(bg=colors["bg_panel"], fg=colors["fg_muted"])
        self.status_right.configure(bg=colors["bg_panel"], fg=colors["fg_muted"])
        
        # Обновление тегов списков
        self.file_list.tag_configure("group", background=colors["bg_panel"])
        
        # Перерисовка контекстного меню
        self._build_context_menu()

    def _toggle_theme(self):
        """Переключение между светлой и темной темами."""
        self.current_theme = "dark" if self.current_theme == "light" else "light"
        self.btn_theme.config(text="☀️" if self.current_theme == "dark" else "🌙")
        self._apply_theme()

    # ------------------------------------------------------------------ #
    #  Построение интерфейса                                              #
    # ------------------------------------------------------------------ #

    def _build_toolbar(self):
        self.toolbar_frame = tk.Frame(self, bd=0, bg="#f3f3f3", pady=6, padx=8)
        self.toolbar_frame.pack(side=tk.TOP, fill=tk.X)

        self.btn_back = ttk.Button(self.toolbar_frame, text="←", width=3, command=self._go_back)
        self.btn_back.pack(side=tk.LEFT, padx=2)

        self.btn_forward = ttk.Button(self.toolbar_frame, text="→", width=3, command=self._go_forward)
        self.btn_forward.pack(side=tk.LEFT, padx=2)

        ttk.Button(self.toolbar_frame, text="↑", width=3, command=self._go_up).pack(side=tk.LEFT, padx=2)
        ttk.Button(self.toolbar_frame, text="⟳", width=3, command=self.refresh).pack(side=tk.LEFT, padx=2)

        self.btn_duplicates = ttk.Button(self.toolbar_frame, text=tr("btn_duplicates"), command=self._find_duplicates)
        self.btn_duplicates.pack(side=tk.LEFT, padx=(8, 2))

        self.addr_var = tk.StringVar()
        addr_entry = ttk.Entry(self.toolbar_frame, textvariable=self.addr_var, font=("Segoe UI", 10))
        addr_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(8, 4))
        addr_entry.bind("<Return>", self._navigate_from_bar)

        self.search_var = tk.StringVar()
        self.search_entry = ttk.Entry(self.toolbar_frame, textvariable=self.search_var, width=18, font=("Segoe UI", 10))
        self.search_entry.pack(side=tk.LEFT, padx=2)
        self.search_entry.bind("<Escape>", lambda e: self._clear_search())

        self.btn_search = ttk.Button(self.toolbar_frame, text="🔍", width=3, command=self._search)
        self.btn_search.pack(side=tk.LEFT)

        self.btn_clear = ttk.Button(self.toolbar_frame, text="✕", width=3, command=self._clear_search)
        
        # Селектор языка
        self.lang_var = tk.StringVar(value=config.CURRENT_LANG.upper())
        self.lang_combo = ttk.Combobox(self.toolbar_frame, textvariable=self.lang_var, values=["EN", "RU"], width=4, state="readonly")
        self.lang_combo.pack(side=tk.RIGHT, padx=4)
        self.lang_combo.bind("<<ComboboxSelected>>", self._change_language)

        # Кнопка переключения темы (Луна по умолчанию на светлой теме)
        self.btn_theme = ttk.Button(self.toolbar_frame, text="🌙", width=3, command=self._toggle_theme)
        self.btn_theme.pack(side=tk.RIGHT, padx=4)

    def _build_main(self):
        self.pane = tk.PanedWindow(self, orient=tk.HORIZONTAL, sashwidth=4, bg="#dcdcdc", bd=0)
        self.pane.pack(fill=tk.BOTH, expand=True)

        # Левая панель
        self.left_frame = tk.Frame(self.pane, bg="#ffffff")
        self.tree = ttk.Treeview(self.left_frame, show="tree", selectmode="browse")
        sb_l = ttk.Scrollbar(self.left_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=sb_l.set)
        sb_l.pack(side=tk.RIGHT, fill=tk.Y)
        self.tree.pack(fill=tk.BOTH, expand=True, padx=(2, 0), pady=2)
        self.pane.add(self.left_frame, minsize=160)

        self._populate_tree()
        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)

        # Правая панель
        self.right_frame = tk.Frame(self.pane, bg="#ffffff")
        cols = ("name", "size", "type", "modified")
        self.file_list = ttk.Treeview(self.right_frame, columns=cols, show="headings", selectmode="browse")

        for col, label_key, width in [
            ("name",     "col_name",     360),
            ("size",     "col_size",   90),
            ("type",     "col_type",      80),
            ("modified", "col_modified", 140),
        ]:
            self.file_list.heading(col, text=tr(label_key), command=lambda c=col: self._sort_by(c))
            self.file_list.column(col, width=width, anchor=tk.W)

        sb_r = ttk.Scrollbar(self.right_frame, orient=tk.VERTICAL, command=self.file_list.yview)
        self.file_list.configure(yscrollcommand=sb_r.set)
        sb_r.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_list.pack(fill=tk.BOTH, expand=True, padx=(0, 2), pady=2)
        self.pane.add(self.right_frame, minsize=400)

        self.file_list.bind("<Double-1>",        self._on_double_click)
        self.file_list.bind("<Button-3>",        self._show_context_menu)
        self.file_list.bind("<<TreeviewSelect>>", self._on_file_select)

    def _build_statusbar(self):
        self.statusbar_frame = tk.Frame(self, bd=0, bg="#f3f3f3", height=24)
        self.statusbar_frame.pack(side=tk.BOTTOM, fill=tk.X)
        self.status_left = tk.Label(self.statusbar_frame, text="", anchor=tk.W, padx=8, font=("Segoe UI", 9))
        self.status_left.pack(side=tk.LEFT, fill=tk.Y)
        self.status_right = tk.Label(self.statusbar_frame, text="", anchor=tk.E, padx=8, font=("Segoe UI", 9))
        self.status_right.pack(side=tk.RIGHT, fill=tk.Y)

    def _build_context_menu(self):
        if hasattr(self, "ctx"):
            self.ctx.destroy()
            
        colors = self.THEMES[self.current_theme]
        self.ctx = tk.Menu(self, tearoff=0, bg=colors["bg_main"], fg=colors["fg_text"], 
                           activebackground=colors["accent"], activeforeground="#ffffff", bd=1, relief="flat")
            
        self.ctx.add_command(label=tr("ctx_open"),       command=self._ctx_open)
        self.ctx.add_separator()
        self.ctx.add_command(label=tr("ctx_copy"),    command=self._ctx_copy)
        self.ctx.add_command(label=tr("ctx_cut"),      command=self._ctx_cut)
        self.ctx.add_command(label=tr("ctx_paste"),      command=self._ctx_paste)
        self.ctx.add_separator()
        self.ctx.add_command(label=tr("ctx_rename"), command=self._ctx_rename)
        self.ctx.add_command(label=tr("ctx_delete"),       command=self._ctx_delete)
        self.ctx.add_separator()
        self.ctx.add_command(label=tr("ctx_new_folder"),   command=self._ctx_new_folder)
        self.ctx.add_separator()
        self.ctx.add_command(label=tr("ctx_properties"),      command=self._ctx_properties)

    # ------------------------------------------------------------------ #
    #  Логика смены языка                                                 #
    # ------------------------------------------------------------------ #

    def _change_language(self, event=None):
        config.CURRENT_LANG = self.lang_var.get().lower()
        
        self.title(tr("window_title"))
        self.btn_duplicates.config(text=tr("btn_duplicates"))
        
        self.file_list.heading("name", text=tr("col_name"))
        self.file_list.heading("size", text=tr("col_size"))
        self.file_list.heading("type", text=tr("col_type"))
        self.file_list.heading("modified", text=tr("col_modified"))
        
        self._apply_theme()
        self._populate_tree()
        self.refresh()

    # ------------------------------------------------------------------ #
    #  Дерево                                                             #
    # ------------------------------------------------------------------ #

    def _populate_tree(self):
        self.tree.delete(*self.tree.get_children())
        roots = [
            (tr("root_home"),        Path.home()),
            (tr("root_desktop"), Path.home() / "Desktop"),
        ]
        if sys.platform == "win32":
            import string
            for letter in string.ascii_uppercase:
                p = Path(f"{letter}:\\")
                if p.exists():
                    roots.append((f"💾 {letter}:\\", p))
        else:
            roots.append(("📂 /", Path("/")))

        for label, path in roots:
            node = self.tree.insert("", tk.END, text=label, values=[str(path)])
            self.tree.insert(node, tk.END, text="...")

        self.tree.bind("<<TreeviewOpen>>", self._on_tree_expand)

    def _on_tree_expand(self, event):
        node = self.tree.focus()
        path = Path(self.tree.item(node, "values")[0])
        children = self.tree.get_children(node)
        if children and self.tree.item(children[0], "text") == "...":
            self.tree.delete(children[0])
            try:
                for entry in sorted(path.iterdir(), key=lambda e: e.name.lower()):
                    if entry.is_dir():
                        child = self.tree.insert(node, tk.END,
                                                 text=f"📁 {entry.name}",
                                                 values=[str(entry)])
                        self.tree.insert(child, tk.END, text="...")
            except PermissionError:
                pass

    def _on_tree_select(self, event):
        node = self.tree.focus()
        vals = self.tree.item(node, "values")
        if vals:
            self._clear_search(silent=True)
            self.manager.navigate(Path(vals[0]))
            self.refresh()

    # ------------------------------------------------------------------ #
    #  Список файлов                                                      #
    # ------------------------------------------------------------------ #

    def refresh(self):
        self.addr_var.set(str(self.manager.current_path))
        self.btn_back.state(["!disabled"] if self.manager.can_go_back() else ["disabled"])
        self.btn_forward.state(["!disabled"] if self.manager.can_go_forward() else ["disabled"])

        self.file_list.delete(*self.file_list.get_children())
        try:
            items = self.manager.get_contents()
        except PermissionError as e:
            messagebox.showerror(tr("error_access"), str(e))
            return

        for item in items:
            icon = FILE_ICONS.get(item["ext"], FILE_ICONS["default"])
            self.file_list.insert("", tk.END, values=(
                f"{icon} {item['name']}",
                item["size"],
                item["ext"] if item["ext"] != "dir" else tr("folder"),
                item["modified"],
            ), tags=(str(item["path"]),))

        dirs  = sum(1 for i in items if i["is_dir"])
        files = len(items) - dirs
        self.status_left.config(
            text=tr("status_format").format(len(items), dirs, files))
        self.status_right.config(text="")

    def _get_selected_path(self) -> Path | None:
        sel = self.file_list.selection()
        if not sel:
            return None
        return Path(self.file_list.item(sel[0], "tags")[0])

    def _on_double_click(self, event):
        path = self._get_selected_path()
        if not path:
            return
        if path.is_dir():
            self._clear_search(silent=True)
            self.manager.navigate(path)
            self.refresh()
        else:
            open_file(path)

    def _on_file_select(self, event):
        path = self._get_selected_path()
        if path and path.is_file():
            try:
                self.status_right.config(text=utils.format_size(path.stat().st_size))
            except Exception:
                pass

    def _show_context_menu(self, event):
        row = self.file_list.identify_row(event.y)
        if row:
            self.file_list.selection_set(row)
        state = tk.NORMAL if self.manager.has_clipboard() else tk.DISABLED
        self.ctx.entryconfig(tr("ctx_paste"), state=state)
        self.ctx.post(event.x_root, event.y_root)

    # ------------------------------------------------------------------ #
    #  Навигация                                                          #
    # ------------------------------------------------------------------ #

    def _go_back(self):
        if self.manager.go_back():
            self.refresh()

    def _go_forward(self):
        if self.manager.go_forward():
            self.refresh()

    def _go_up(self):
        if self.manager.go_up():
            self.refresh()

    def _navigate_from_bar(self, event=None):
        path = Path(self.addr_var.get())
        if path.is_dir():
            self._clear_search(silent=True)
            self.manager.navigate(path)
            self.refresh()
        else:
            messagebox.showerror(tr("error"), f"{tr('error_path_not_found')}: {path}")

    # ------------------------------------------------------------------ #
    #  Поиск                                                              #
    # ------------------------------------------------------------------ #

    def _on_search_type(self):
        query = self.search_var.get().strip()
        if query:
            self._search()
        else:
            self._search_stop.set()
            self.btn_clear.pack_forget()
            self.btn_search.config(state=tk.NORMAL)
            self.refresh()

    def _search(self):
        query = self.search_var.get().strip()
        if not query:
            return

        self._search_stop.set()
        self._search_stop = threading.Event()

        self.file_list.delete(*self.file_list.get_children())
        self.status_left.config(text=tr("search_loading"))
        self.btn_search.config(state=tk.DISABLED)
        self.btn_clear.pack(side=tk.LEFT)

        stop_event = self._search_stop

        def callback(results: list, done: bool):
            self.after(0, lambda: self._update_search_results(results, done, query))

        t = threading.Thread(
            target=utils.search_files,
            args=(self.manager.current_path, query, stop_event, callback),
            daemon=True,
        )
        t.start()

    def _update_search_results(self, results: list, done: bool, query: str):
        if self.search_var.get().strip() != query:
            return

        self.file_list.delete(*self.file_list.get_children())
        for path in results:
            try:
                stat = path.stat()
                icon = (FILE_ICONS["dir"] if path.is_dir()
                        else FILE_ICONS.get(path.suffix.lower(), FILE_ICONS["default"]))
                self.file_list.insert("", tk.END, values=(
                    f"{icon} {path.name}",
                    utils.format_size(stat.st_size) if path.is_file() else "",
                    tr("folder") if path.is_dir() else path.suffix,
                    str(path.parent),
                ), tags=(str(path),))
            except (OSError, PermissionError):
                continue

        status_msg = tr("search_done") if done else tr("search_progress")
        self.status_left.config(text=status_msg.format(len(results), query))
        if done:
            self.btn_search.config(state=tk.NORMAL)

    def _clear_search(self, silent=False):
        self._search_stop.set()
        if self.search_var.trace_info():
            self.search_var.trace_remove("write", self.search_var.trace_info()[0][1])
        self.search_var.set("")
        self.search_var.trace_add("write", lambda *_: self._on_search_type())

        self.btn_clear.pack_forget()
        self.btn_search.config(state=tk.NORMAL)
        if not silent:
            self.refresh()

    # ------------------------------------------------------------------ #
    #  Дубликаты                                                          #
    # ------------------------------------------------------------------ #

    def _find_duplicates(self):
        DuplicatesWindow(self, self.manager.current_path)

    # ------------------------------------------------------------------ #
    #  Контекстное меню                                                   #
    # ------------------------------------------------------------------ #

    def _ctx_open(self):
        path = self._get_selected_path()
        if path:
            if path.is_dir():
                self.manager.navigate(path)
                self.refresh()
            else:
                open_file(path)

    def _ctx_copy(self):
        path = self._get_selected_path()
        if path:
            self.manager.copy(path)

    def _ctx_cut(self):
        path = self._get_selected_path()
        if path:
            self.manager.cut(path)

    def _ctx_paste(self):
        try:
            self.manager.paste()
            self.refresh()
        except Exception as e:
            messagebox.showerror(tr("ctx_paste_error"), str(e))

    def _ctx_rename(self):
        path = self._get_selected_path()
        if not path:
            return
        new_name = simpledialog.askstring(tr("prompt_rename_title"), tr("prompt_rename_msg"),
                                          initialvalue=path.name)
        if new_name and new_name != path.name:
            try:
                self.manager.rename(path, new_name)
                self.refresh()
            except Exception as e:
                messagebox.showerror(tr("error"), str(e))

    def _ctx_delete(self):
        path = self._get_selected_path()
        if not path:
            return
        if messagebox.askyesno(tr("confirm_delete_title"),
                                tr("confirm_delete_msg").format(path.name)):
            try:
                self.manager.delete(path)
                self.refresh()
            except Exception as e:
                messagebox.showerror(tr("error"), str(e))

    def _ctx_new_folder(self):
        name = simpledialog.askstring(tr("prompt_new_folder_title"), tr("prompt_new_folder_msg"))
        if name:
            try:
                self.manager.create_folder(name)
                self.refresh()
            except Exception as e:
                messagebox.showerror(tr("error"), str(e))

    def _ctx_properties(self):
        path = self._get_selected_path()
        if not path:
            return
        info = self.manager.get_info(path)
        msg = "\n".join([
            f"{tr('prop_name')}       {info['name']}",
            f"{tr('prop_path')}      {info['path']}",
            f"{tr('prop_type')}       {tr('folder') if info['is_dir'] else info['ext']}",
            f"{tr('prop_size')}    {info['size']}",
            f"{tr('prop_modified')}   {info['modified']}",
            f"{tr('prop_created')}    {info['created']}",
        ])
        messagebox.showinfo(tr("prop_title"), msg)

    # ------------------------------------------------------------------ #
    #  Сортировка                                                         #
    # ------------------------------------------------------------------ #

    def _sort_by(self, col: str):
        items = [(self.file_list.set(k, col), k)
                 for k in self.file_list.get_children("")]
        items.sort(key=lambda t: t[0].lower())
        for index, (_, k) in enumerate(items):
            self.file_list.move(k, "", index)