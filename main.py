import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.core import FileManager
from app.ui import App

def main():
    manager = FileManager()
    app = App(manager)
    app.mainloop()

if __name__ == "__main__":
    main()