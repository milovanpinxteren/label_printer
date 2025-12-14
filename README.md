# QR Code Label Printer

A Python Tkinter application for scanning QR codes and printing them on Brother label printers with page numbering.

## Features

- Live camera view for QR code scanning
- Automatic QR code detection and decoding
- Print multiple labels with automatic page numbering (1/2, 2/2, etc.)
- Adjustable quantity input
- Optimized for multi-line address format
- Compatible with Brother QL-820NWB label printer

## Address Format

The application is designed to handle multi-line address QR codes like:
```
[addr]
93533   Route  24.1
François Brandthof 10
5026 DE Tilburg
2025-12-25
```

Each line is printed clearly on the label with:
- First line (route/code) in bold
- Remaining lines in regular font
- Page number in bottom right corner

## Requirements

- Python 3.7+
- Webcam/Camera
- Brother QL-820NWB label printer
- Arial font (usually pre-installed on Windows)

## Installation

1. Install the required dependencies:
```bash
pip install -r requirements.txt
```

2. (Windows only) You may need to install ZBar:
   - Download from: https://sourceforge.net/projects/zbar/files/
   - Or use: `pip install pyzbar`

## Configuration

Edit the following variables in `qr_label_printer.py` if needed:

- `self.printer_ip`: IP address of your Brother printer (default: `tcp://169.254.76.236`)
- `self.printer_model`: Model name (default: `QL-820NWB`)
- `self.label_size`: Label size (default: `62x29`)

## Usage

Run the application:
```bash
python qr_label_printer.py
```

### High-Volume Workflow (Optimized for 500+ labels)

The application is designed for fast, repetitive scanning:

1. **Camera is always on** - No need to start/stop
2. **Point camera at QR code** - Address appears automatically with green flash
3. **Set quantity** (if different from 1) - Default is 1 label
4. **Press Enter** - Prints labels and automatically clears for next scan
5. **Repeat** - Ready immediately for the next QR code

### Visual Feedback

- **Green flash** in address box when QR code detected
- **Blue status bar** when ready to print
- **Green status bar** when printing complete
- **Red status bar** on errors
- Page numbers on each label (1/2, 2/3, 3/3, etc.)

### Keyboard Shortcuts

- **Enter** - Print labels (works from anywhere in the window)

## Troubleshooting

- **Camera not opening**: Make sure your webcam is connected and not used by another application
- **QR code not detected**: Ensure good lighting and the QR code is clearly visible
- **Printer not found**: Verify the printer IP address and network connection
- **Font errors**: The app will use default fonts if Arial is not available
