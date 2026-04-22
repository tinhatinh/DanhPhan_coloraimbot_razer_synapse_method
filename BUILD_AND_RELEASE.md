# Build and Release Instructions

## 1. Upload to GitHub

### Initialize Git Repository
```bash
cd C:\Users\Administrator\.gemini\antigravity\scratch\DanhPhan_coloraimbot_razor_synapse_method
git init
```

### Create GitHub Repository
1. Go to https://github.com/new
2. Repository name: `DanhPhan_coloraimbot_razor_synapse_method`
3. Make it Private (recommended)
4. Click "Create repository"

### Push to GitHub
```bash
git add .
git commit -m "Initial commit"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/DanhPhan_coloraimbot_razor_synapse_method.git
git push -u origin main
```

Replace `YOUR_USERNAME` with your GitHub username.

## 2. Build EXE

### Install PyInstaller
```bash
pip install pyinstaller
```

### Build EXE
```bash
cd C:\Users\Administrator\.gemini\antigravity\scratch\DanhPhan_coloraimbot_razor_synapse_method
pyinstaller --onefile --add-data "logic;logic" --add-data "config.ini;." --name "DanhPhanColorAimbot" main.py
```

The EXE will be in `dist/DanhPhanColorAimbot.exe`

### Test EXE
Run the EXE to test:
```bash
dist\DanhPhanColorAimbot.exe
```

## 3. Create GitHub Release

### Tag the Commit
```bash
git tag v1.0.0
git push origin v1.0.0
```

### Create Release on GitHub
1. Go to your repository on GitHub
2. Click "Releases" on the right sidebar
3. Click "Create a new release"
4. Tag: `v1.0.0`
5. Release title: `v1.0.0 - Initial Release`
6. Description:
```
## Features
- HSV Color Detection
- Contour-based Targeting
- Noise Filtering
- Target Locking (3 seconds)
- Dual Hotkey Support (Ctrl + Left Mouse)
- Razer Synapse Integration

## Requirements
- Windows 10/11
- Razer Synapse (must be running)

## Usage
Run DanhPhanColorAimbot.exe
- Ctrl or Left Mouse: Activate aimbot
- F1: Reload config
- F2: Exit
```
7. Attach the EXE file: Click "Attach files" and select `dist/DanhPhanColorAimbot.exe`
8. Click "Publish release"

## 4. Alternative: Auto-build with GitHub Actions (Optional)

Create `.github/workflows/build.yml`:
```yaml
name: Build EXE

on:
  release:
    types: [created]

jobs:
  build:
    runs-on: windows-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.10'
      - run: pip install pyinstaller
      - run: pip install -r requirements.txt
      - run: pyinstaller --onefile --add-data "logic;logic" --add-data "config.ini;." --name "DanhPhanColorAimbot" main.py
      - uses: actions/upload-artifact@v3
        with:
          name: DanhPhanColorAimbot
          path: dist/DanhPhanColorAimbot.exe
```

This will automatically build the EXE when you create a release.
