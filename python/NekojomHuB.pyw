"""NekojomHuB - entry point (windowed, no console). Double-click on Windows."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from ui.main_app import main

if __name__ == "__main__":
    main()
