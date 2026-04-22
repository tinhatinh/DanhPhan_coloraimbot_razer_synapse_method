# DanhPhan Color Aimbot - Razer Synapse Method

A color-based aimbot using Razer Synapse mouse control for smooth and precise targeting.

## Features

- **HSV Color Detection**: Advanced color detection using OpenCV HSV color space
- **Contour-based Targeting**: Uses contours for accurate target detection
- **Noise Filtering**: Minimum area filter to ignore small noise
- **Target Locking**: Locks onto target for 3 seconds to prevent jumping between multiple targets
- **Dual Hotkey Support**: Works with both Ctrl and Left Mouse Button
- **Smooth Tracking**: Configurable smoothing and speed for natural mouse movement
- **Razer Synapse Integration**: Uses Razer mouse control for hardware-level precision

## Requirements

- Windows 10/11
- Razer Synapse (must be running)
- Python 3.8+

## Installation

1. Install Python 3.8 or higher
2. Install required dependencies:
```bash
pip install -r requirements.txt
```

## Configuration

Edit `config.ini` to adjust detection window size.

Edit `main.py` to adjust:
- HSV color bounds
- Smoothing
- Speed
- Offset X/Y
- Hotkeys
- Lock duration
- Minimum contour area

## Usage

Run the aimbot:
```bash
python main.py
```

**Hotkeys:**
- **Ctrl** or **Left Mouse**: Activate aimbot
- **F1**: Reload config display
- **F2**: Exit

## Building EXE

Install PyInstaller:
```bash
pip install pyinstaller
```

Build EXE:
```bash
pyinstaller --onefile --add-data "logic;logic" --add-data "config.ini;." main.py
```

The EXE will be in `dist/main.exe`

## Notes

- Ensure Razer Synapse is running before launching
- Adjust HSV color bounds to match your target color
- Increase `min_contour_area` if detecting too much noise
- Adjust `smoothing` and `speed` for your preference
