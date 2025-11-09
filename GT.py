import tkinter as tk
from tkinter import filedialog, messagebox
import PIL.Image
import PIL.ImageTk
import PIL.ImageEnhance
import mediapipe as mp
import PIL.ImageDraw
import PIL.ImageFont
import joblib 
import os
import glob
import time

class ImageViewer:
    def __init__(self):
      # Initialize MediaPipe
        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.6
        )
        self.mp_draw = mp.solutions.drawing_utils
        self.MODEL = joblib.load(r"C:\Users\Pinga\Documents\P\weight_predictor_10FeatureForOK.pkl")
        self.LABELS = ['Fist', 'Index Up', 'OK', 'Open_palm', 'Peace','Rock','Shaka','Thumbs Down','Thumbs Up', 'Three']
        # Image viewer settings
        self.images_folder = r"C:\Users\Pinga\Documents\P\Images_For_Gestures"
        self.image_files = []
        self.current_image_index = 0
        self.current_image = None
        self.original_image = None
        

        self.zoom_factor = 1.0
        self.brightness_factor = 1.0
    
        self.display_width = 1000
        self.display_height = 600

        self.last_action_time = 0
        self.action_cooldown = 0.1

        self.setup_gui()
        self.load_images_from_folder()

    def setup_gui(self):

            """ตั้งค่าหน้าต่างหลัก - Setup the main GUI window"""
            self.root = tk.Tk()
            self.root.title("🖼️ ตัวแสดงภาพควบคุมด้วยปุ่มลัดและท่าทาง - Image Viewer with Hotkeys & Gestures")
            self.root.geometry("900x768")
            self.root.configure(bg='black')
        
            # Bind keyboard shortcuts
            self.root.bind('<KeyPress>', self.on_key_press)
            self.root.focus_set()
        
            # Main container with proper grid layout
            self.root.grid_rowconfigure(0, weight=1)
            self.root.grid_columnconfigure(0, weight=3)  # Left side gets more space
            self.root.grid_columnconfigure(1, weight=1)  # Right side for controls
        
            # Left panel for images only (ไม่มีส่วนกล้อง)
            left_panel = tk.Frame(self.root, bg='black')
            left_panel.grid(row=0, column=0, sticky='nsew', padx=10, pady=10)
            left_panel.grid_rowconfigure(0, weight=1)  # ให้แถวเดียวเต็มพื้นที่
            left_panel.grid_columnconfigure(0, weight=1)
        
            # Main image container
            image_container = tk.Frame(left_panel, bg='gray10', relief=tk.RAISED, bd=2)
            image_container.grid(row=0, column=0, sticky='nsew', pady=(0, 10))
            image_container.grid_rowconfigure(1, weight=1)
            image_container.grid_columnconfigure(0, weight=1)
        
            # Image title
            self.image_title = tk.Label(image_container, text="📸 รูปภาพหลัก - Main Image Display", 
                                font=('Arial', 16, 'bold'), fg='white', bg='gray10')
            self.image_title.grid(row=0, column=0, pady=10)
        
            # Image display area - Fixed size frame
            image_display_frame = tk.Frame(image_container, bg='black', width=1000, height=600)
            image_display_frame.grid(row=1, column=0, padx=20, pady=(0, 20))
            image_display_frame.grid_propagate(False)  # Don't let children resize the frame
            image_display_frame.grid_rowconfigure(0, weight=1)
            image_display_frame.grid_columnconfigure(0, weight=1)
        
            # Image label inside the fixed frame
            self.image_label = tk.Label(image_display_frame, bg='black')
            self.image_label.grid(row=0, column=0, sticky='nsew')
        
            # Right panel for controls
            control_panel = tk.Frame(self.root, bg='gray20', width=380)
            control_panel.grid(row=0, column=1, sticky='nsew', padx=(0, 10), pady=10)
            control_panel.grid_propagate(False)
        
            # Current image info
            self.info_label = tk.Label(control_panel, text="ไม่มีรูปภาพ - No images loaded", 
                                font=('Arial', 12), fg='white', bg='gray20', wraplength=350)
            self.info_label.pack(pady=10)
        
            # Image settings display
            settings_frame = tk.LabelFrame(control_panel, text="⚙️ การตั้งค่าภาพ - Image Settings", 
                                    font=('Arial', 12, 'bold'), fg='white', bg='gray20')
            #settings_frame.pack(fill=tk.X, pady=10, padx=10)
        
            self.zoom_label = tk.Label(settings_frame, fg='white', bg='gray20')
            self.zoom_label.pack(padx=5, pady=5)
        
            # Current gesture display (ถ้ามี)
            self.gesture_label = tk.Label(control_panel, fg='yellow', bg='gray20', wraplength=350)
            self.gesture_label.pack(pady=10)
        
            # Gesture controls info
            gesture_frame = tk.LabelFrame(control_panel, text="📱 การควบคุมด้วยท่าทาง - Gesture Controls", 
                                    font=('Arial', 11, 'bold'), fg='white', bg='gray20')
            gesture_frame.pack(fill=tk.X, pady=10, padx=10)
        
            # Hotkeys info
            hotkey_frame = tk.LabelFrame(control_panel, text="⌨️ Hotkeys", font=('Arial', 11, 'bold'), fg='white', bg='gray20')
            hotkey_frame.pack(fill=tk.X, pady=10, padx=10)
        
            hotkeys_info = [
            "Q/ESC = ออก (Exit)",
            "+/- = ซูม (Zoom)", 
            ]
        
            for info in hotkeys_info:
                info_label = tk.Label(hotkey_frame, text=info, font=('Arial', 9), 
                                fg='yellow', bg='gray20', anchor='w')
                info_label.pack(fill=tk.X, pady=1)
        
    
        

    def on_key_press(self, event):
        key = event.keysym.lower()
        if key in ['q', 'escape']:
            self.exit_app()
        elif key in ['plus', 'equal']:
            self.zoom_in()
        elif key == 'minus':
            self.zoom_out()

    def load_images_from_folder(self):
        if not os.path.exists(self.images_folder):
            os.makedirs(self.images_folder)
        extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.gif', '*.tiff']
        for ext in extensions:
            self.image_files.extend(glob.glob(os.path.join(self.images_folder, ext)))
        self.image_files.sort()
        if self.image_files:
            self.current_image_index = 0
            self.load_current_image()

    def load_current_image(self):
        if not self.image_files:
            self.info_label.config(text="No images in folder")
            return
        image_path = self.image_files[self.current_image_index]
        self.original_image = PIL.Image.open(image_path)
        self.zoom_factor = 1.0
        self.apply_transformations()
        filename = os.path.basename(image_path)
        self.info_label.config(text=f"Showing {filename} ({self.current_image_index + 1}/{len(self.image_files)})")

    def apply_transformations(self):
        if self.original_image is None:
            return
        img = self.original_image.copy()
        if self.brightness_factor != 1.0:
            enhancer = PIL.ImageEnhance.Brightness(img)
            img = enhancer.enhance(self.brightness_factor)

        orig_w, orig_h = img.size
        scale_w = self.display_width / orig_w
        scale_h = self.display_height / orig_h
        base_scale = min(scale_w, scale_h)
        final_scale = base_scale * self.zoom_factor

        new_w = int(orig_w * final_scale)
        new_h = int(orig_h * final_scale)
        img = img.resize((new_w, new_h), PIL.Image.Resampling.LANCZOS)

        final_img = PIL.Image.new('RGB', (self.display_width, self.display_height), color='black')
        paste_x = (self.display_width - new_w) // 2
        paste_y = (self.display_height - new_h) // 2
        final_img.paste(img, (paste_x, paste_y))

        photo = PIL.ImageTk.PhotoImage(final_img)
        self.image_label.config(image=photo)
        self.image_label.image = photo
        self.current_image = final_img

    def zoom_in(self):
        current_time = time.time()
        if current_time - self.last_action_time > self.action_cooldown:
            self.zoom_factor = min(5.0, self.zoom_factor * 1.2)
            self.apply_transformations()
            self.last_action_time = current_time

    def zoom_out(self):
        current_time = time.time()
        if current_time - self.last_action_time > self.action_cooldown:
            self.zoom_factor = max(0.2, self.zoom_factor / 1.2)
            self.apply_transformations()
            self.last_action_time = current_time

    def exit_app(self):
        self.root.destroy()

    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = ImageViewer()
    app.run()
