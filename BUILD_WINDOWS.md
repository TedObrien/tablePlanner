# Building Table Planner for Windows

## Prerequisites

1. **Windows PC** with Python 3.9+ installed
2. Install dependencies:
   ```
   pip install PySide6 openpyxl pyinstaller
   ```

## Build Steps

1. Copy the entire `table-planner` folder to your Windows machine

2. Open Command Prompt or PowerShell in the project folder

3. Run the build script:
   ```
   python build_windows.py
   ```

4. Wait for the build to complete (may take a few minutes the first time)

5. Find the executable at:
   ```
   dist\TablePlanner\TablePlanner.exe
   ```

## Distribution

To share the application:

1. Copy the entire `dist\TablePlanner` folder
2. Users can run `TablePlanner.exe` directly - no Python installation needed

The folder contains:
- `TablePlanner.exe` - the main application
- `demo_guests.xlsx` - demo file with sample guests
- `demo_project.xlsx` - demo file with tables and assignments
- Various DLL files (required by PySide6)

## Troubleshooting

**"Missing DLL" errors**: Make sure you built on the same Windows version you're targeting.

**Antivirus warnings**: Some antivirus software flags PyInstaller executables. You may need to add an exception.

**Build fails**: Try:
```
pip install --upgrade pyinstaller
```

## Creating a Single-File Executable

If you prefer one `.exe` file (slower to start, but easier to distribute):

Edit `build_windows.py` and change `--onedir` to `--onefile`.

Note: Single-file executables take longer to launch because they extract to a temp folder each time.
