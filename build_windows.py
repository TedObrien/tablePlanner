#!/usr/bin/env python3
"""
Build script for creating a Windows executable.

Requirements:
    pip install pyinstaller

Usage:
    python build_windows.py

This will create:
    dist/TablePlanner/TablePlanner.exe
"""

import subprocess
import sys
import os

def main():
    # Ensure we're in the project directory
    script_dir = os.path.dirname(os.path.abspath(__file__))
    os.chdir(script_dir)

    # PyInstaller command
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--name=TablePlanner',
        '--windowed',  # No console window
        '--onedir',    # Create a directory with exe and dependencies
        # Include demo files
        '--add-data=demo_guests.xlsx;.',
        '--add-data=demo_project.xlsx;.',
        # PySide6 hidden imports that may be needed
        '--hidden-import=PySide6.QtCore',
        '--hidden-import=PySide6.QtGui',
        '--hidden-import=PySide6.QtWidgets',
        # Clean build
        '--clean',
        '--noconfirm',
        # Entry point
        'main.py'
    ]

    print("Building TablePlanner.exe...")
    print(f"Command: {' '.join(cmd)}")
    print()

    result = subprocess.run(cmd)

    if result.returncode == 0:
        print()
        print("=" * 50)
        print("Build successful!")
        print("Executable created at: dist/TablePlanner/TablePlanner.exe")
        print()
        print("To distribute, copy the entire 'dist/TablePlanner' folder.")
        print("=" * 50)
    else:
        print()
        print("Build failed!")
        sys.exit(1)

if __name__ == '__main__':
    main()
