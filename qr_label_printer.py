import tkinter as tk
from tkinter import ttk, messagebox
import cv2
import numpy as np
from PIL import Image, ImageTk, ImageDraw, ImageFont
from pyzbar import pyzbar
from brother_ql.backends.helpers import send
from brother_ql.raster import BrotherQLRaster
from brother_ql.conversion import convert
from pathlib import Path
import textwrap

"""
QR Code Label Printer for Brother QL-820NWB

FONT & LAYOUT CONFIGURATION:
To change settings, edit lines 45-56 in __init__ method:

Font sizes (first line has two parts on same line):
- self.order_id_font_size (Order ID "93533" on LEFT, Bold - largest)
- self.route_font_size (Route "Route 24.1" on RIGHT, Bold - smaller)
- self.address_font_size (Address lines, Regular)
- self.page_number_font_size (Page counter like 1/2, 2/2, Bold)

Layout spacing:
- self.order_id_spacing (Space after first line)
- self.address_line_spacing (Space between address lines)
- self.start_y_position (Top margin - increase to move everything down)
- self.page_number_y_position (Vertical position of page number, lower value = higher on label)
"""


class QRLabelPrinter:
    def __init__(self, root):
        self.root = root
        self.root.title("QR Code Label Printer")
        self.root.geometry("1000x600")

        # Printer configuration
        self.printer_ip = 'tcp://169.254.76.236'
        self.printer_model = 'QL-820NWB'
        self.label_size = '62x29'

        # ===== FONT CONFIGURATION (easily adjustable) =====
        self.order_id_font_size = 90    # Order ID (left side of line 1, e.g., "93533") - Bold, Large
        self.route_font_size = 50       # Route (right side of line 1, e.g., "Route 24.1") - Bold, Smaller
        self.address_font_size = 42     # Address lines - Regular
        self.page_number_font_size = 80 # Page number (1/2, 2/2) - Bold

        # Layout configuration
        self.order_id_spacing = 70      # Space after first line (order ID + route)
        self.address_line_spacing = 50  # Space between address lines
        self.start_y_position = 10      # Top margin (increase to move everything down)
        self.page_number_y_position = 180  # Y position for page number (lower = higher on label)
        # ==================================================

        # QR code scanning
        self.cap = None
        self.scanning = True
        self.scanned_text = None

        self.setup_ui()

        # Start camera automatically
        self.start_scanning()

        # Bind Enter key to print
        self.root.bind('<Return>', lambda event: self.print_labels())

    def setup_ui(self):
        # Title
        title_label = tk.Label(self.root, text="QR Code Label Printer",
                               font=("Arial", 18, "bold"))
        title_label.pack(pady=5)

        # Main container with two columns
        main_container = tk.Frame(self.root)
        main_container.pack(fill="both", expand=True, padx=10, pady=5)

        # LEFT SIDE - Camera
        left_frame = tk.Frame(main_container)
        left_frame.pack(side=tk.LEFT, fill="both", expand=True, padx=(0, 10))

        camera_frame = tk.LabelFrame(left_frame, text="Camera View (Always On)",
                                     font=("Arial", 11, "bold"), padx=5, pady=5)
        camera_frame.pack(fill="both", expand=True)

        self.camera_label = tk.Label(camera_frame, bg="black")
        self.camera_label.pack()

        # RIGHT SIDE - Controls
        right_frame = tk.Frame(main_container, width=350)
        right_frame.pack(side=tk.RIGHT, fill="both", padx=(10, 0))
        right_frame.pack_propagate(False)

        # Scanned content frame
        content_frame = tk.LabelFrame(right_frame, text="Scanned Address (Editable)",
                                      font=("Arial", 11, "bold"), padx=10, pady=10)
        content_frame.pack(pady=(0, 10), fill="both", expand=True)

        self.content_text = tk.Text(content_frame, height=7, font=("Arial", 10),
                                   wrap=tk.WORD, bg="white")
        self.content_text.pack(fill="both", expand=True)
        # Keep editable - no disabled state

        # Print settings frame
        settings_frame = tk.LabelFrame(right_frame, text="Print Settings",
                                       font=("Arial", 11, "bold"), padx=15, pady=15)
        settings_frame.pack(pady=(0, 10), fill="x")

        quantity_label = tk.Label(settings_frame, text="Number of labels:",
                                  font=("Arial", 12))
        quantity_label.pack(anchor="w", pady=(0, 5))

        self.quantity_spinbox = ttk.Spinbox(settings_frame, from_=1, to=100,
                                            width=15, font=("Arial", 16))
        self.quantity_spinbox.set(1)
        self.quantity_spinbox.pack(fill="x", pady=(0, 10))

        hint_label = tk.Label(settings_frame, text="Press Enter to print",
                            font=("Arial", 9, "italic"), fg="gray")
        hint_label.pack(anchor="w")

        # Print button
        self.print_button = tk.Button(right_frame, text="Print Labels\n(Enter)",
                                      command=self.print_labels,
                                      font=("Arial", 14, "bold"), bg="#2196F3",
                                      fg="white", padx=20, pady=20,
                                      state=tk.DISABLED)
        self.print_button.pack(fill="x", pady=(0, 10))

        # Status bar (bottom of window)
        self.status_label = tk.Label(self.root, text="Camera starting...",
                                     font=("Arial", 10), bd=1, relief=tk.SUNKEN,
                                     anchor=tk.W, bg="#f0f0f0")
        self.status_label.pack(side=tk.BOTTOM, fill=tk.X)

    def start_scanning(self):
        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            messagebox.showerror("Error", "Could not open camera")
            self.status_label.config(text="ERROR: Camera not available")
            return

        self.scanning = True
        self.status_label.config(text="Ready - Point camera at QR code")
        self.update_camera()

    def stop_scanning(self):
        self.scanning = False
        if self.cap:
            self.cap.release()
        self.camera_label.config(image='')
        self.status_label.config(text="Camera stopped")

    def update_camera(self):
        if not self.scanning:
            return

        ret, frame = self.cap.read()
        if ret:
            # Decode QR codes
            decoded_objects = pyzbar.decode(frame)

            for obj in decoded_objects:
                # Draw rectangle around QR code
                points = obj.polygon
                if len(points) > 4:
                    hull = cv2.convexHull(
                        np.array([point for point in points], dtype=np.float32)
                    )
                    points = hull

                n = len(points)
                for j in range(n):
                    cv2.line(frame, tuple(points[j]), tuple(points[(j+1) % n]),
                            (0, 255, 0), 3)

                # Get scanned text
                scanned_text = obj.data.decode('utf-8')

                # Update scanned content only if it's new
                if self.scanned_text != scanned_text:
                    self.scanned_text = scanned_text
                    self.content_text.config(bg="#e8f5e9")  # Light green flash
                    self.content_text.delete(1.0, tk.END)
                    self.content_text.insert(1.0, scanned_text)

                    # Flash back to white after a moment
                    self.root.after(500, lambda: self.content_text.config(bg="white"))

                    self.print_button.config(state=tk.NORMAL)
                    self.status_label.config(text=f"✓ QR detected - Press Enter to print",
                                           bg="#2196F3", fg="white")
                    self.root.after(2000, lambda: self.status_label.config(
                        bg="#f0f0f0", fg="black") if self.scanned_text else None)

            # Convert frame to ImageTk (smaller size for side-by-side layout)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frame = cv2.resize(frame, (560, 420))
            img = Image.fromarray(frame)
            imgtk = ImageTk.PhotoImage(image=img)
            self.camera_label.imgtk = imgtk
            self.camera_label.config(image=imgtk)

        # Schedule next update
        self.root.after(10, self.update_camera)

    def parse_address(self, text):
        """Parse address QR code format"""
        lines = text.strip().split('\n')

        # Remove [addr] prefix if present
        if lines and lines[0].strip().lower() == '[addr]':
            lines = lines[1:]

        return lines

    def print_label(self, text, page_num, total_pages):
        """Print a single label with the text and page number"""
        try:
            # Create image (larger for better text quality)
            img = Image.new("RGB", (696, 271), "white")
            d = ImageDraw.Draw(img)

            # Load fonts with configurable sizes
            try:
                order_id_font = ImageFont.truetype("arialbd.ttf", self.order_id_font_size)
                route_font = ImageFont.truetype("arialbd.ttf", self.route_font_size)
                address_font = ImageFont.truetype("arial.ttf", self.address_font_size)
                page_font = ImageFont.truetype("arialbd.ttf", self.page_number_font_size)
            except:
                order_id_font = ImageFont.load_default()
                route_font = ImageFont.load_default()
                address_font = ImageFont.load_default()
                page_font = ImageFont.load_default()

            # Parse address lines
            lines = self.parse_address(text)

            # Draw content with different spacing
            y_position = self.start_y_position

            for i, line in enumerate(lines[:5]):  # Max 5 lines to fit on label
                line = line.strip()

                if i == 0:
                    # First line: split into Order ID and Route on SAME line
                    # Example: "93533   Route  24.1" -> "93533" (large) + "Route  24.1" (smaller)
                    if 'route' in line.lower():
                        parts = line.lower().split('route')
                        order_id = line[:len(parts[0])].strip()
                        route = line[len(parts[0]):].strip()

                        # Draw order ID (large) on the left
                        d.text((10, y_position), order_id, fill=(0, 0, 0), font=order_id_font)

                        # Calculate width of order ID to position route next to it
                        order_id_bbox = d.textbbox((10, y_position), order_id, font=order_id_font)
                        order_id_width = order_id_bbox[2] - order_id_bbox[0]

                        # Draw route (smaller) on the same line, adjusted for different font size
                        # Align route baseline with order ID baseline
                        route_y_offset = (self.order_id_font_size - self.route_font_size) * 0.7
                        d.text((10 + order_id_width + 15, y_position + route_y_offset),
                               route, fill=(0, 0, 0), font=route_font)

                        y_position += self.order_id_spacing
                    else:
                        # If no "route" keyword, just draw as order ID
                        d.text((10, y_position), line, fill=(0, 0, 0), font=order_id_font)
                        y_position += self.order_id_spacing
                else:
                    # Address lines (regular font)
                    d.text((10, y_position), line, fill=(0, 0, 0), font=address_font)
                    y_position += self.address_line_spacing

            # Draw page number in bottom right (prominent)
            page_text = f"{page_num}/{total_pages}"
            # Get text bbox to align right
            bbox = d.textbbox((0, 0), page_text, font=page_font)
            text_width = bbox[2] - bbox[0]
            d.text((686 - text_width - 10, self.page_number_y_position), page_text, fill=(0, 0, 0), font=page_font)

            # Convert image to raster (exactly matching original code)
            qlr = BrotherQLRaster(self.printer_model)
            qlr.exception_on_warning = True

            # convert() modifies qlr and returns the data
            convert(qlr, [img], label=self.label_size, threshold=70, dither=True)

            # Get the data from the qlr object
            converted_data = qlr.data

            # Save raster data to file (matching original pattern)
            output_path = Path("temp.bin")
            with open(output_path, "wb") as f:
                f.write(converted_data)

            # Send data to printer (matching original pattern)
            send(output_path.read_bytes(), printer_identifier=self.printer_ip)

            # If we got here without exception, printing was successful
            return True

        except Exception as e:
            # Re-raise the exception to be caught by print_labels
            raise

    def print_labels(self):
        # Get current text from the editable text box
        current_text = self.content_text.get(1.0, tk.END).strip()

        if not current_text:
            messagebox.showwarning("Warning", "No address to print!")
            return

        try:
            quantity = int(self.quantity_spinbox.get())
            if quantity < 1:
                messagebox.showwarning("Warning", "Please enter a valid quantity (1 or more)")
                return
        except ValueError:
            messagebox.showwarning("Warning", "Please enter a valid number")
            return

        # Disable print button during printing
        self.print_button.config(state=tk.DISABLED)
        self.status_label.config(text=f"Printing {quantity} label(s)...")
        self.root.update()

        success_count = 0
        for i in range(1, quantity + 1):
            try:
                # Use the current text from the text box (may have been edited)
                result = self.print_label(current_text, i, quantity)
                if result:
                    success_count += 1
                self.status_label.config(text=f"Printing label {i}/{quantity}...")
                self.root.update()
            except Exception as e:
                messagebox.showerror("Print Error",
                                   f"Error printing label {i}/{quantity}:\n{str(e)}")
                break

        # Re-enable print button
        self.print_button.config(state=tk.NORMAL)

        if success_count == quantity:
            # Flash status bar green for visual feedback
            self.status_label.config(text=f"✓ Printed {quantity} label(s) - Ready for next",
                                   bg="#4CAF50", fg="white")
            self.root.after(1500, lambda: self.status_label.config(
                text="Ready - Point camera at QR code", bg="#f0f0f0", fg="black"))

            # Clear scanned content for next QR code
            self.scanned_text = None
            self.content_text.delete(1.0, tk.END)

            # Disable print button until next scan
            self.print_button.config(state=tk.DISABLED)

            # Reset quantity to 1
            self.quantity_spinbox.set(1)

            # Focus on the window to be ready for next Enter press
            self.root.focus_force()
        else:
            self.status_label.config(text=f"ERROR: Printed {success_count}/{quantity} labels",
                                   bg="#f44336", fg="white")
            messagebox.showerror("Print Error",
                              f"Only printed {success_count}/{quantity} labels")

    def on_closing(self):
        """Clean up when closing the window"""
        if self.scanning:
            self.stop_scanning()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = QRLabelPrinter(root)
    root.protocol("WM_DELETE_WINDOW", app.on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()
