import cv2
import mediapipe as mp
import numpy as np
import tkinter as tk
from tkinter import filedialog, messagebox
import PIL.Image
import PIL.ImageTk
import PIL.ImageEnhance
import PIL.ImageDraw
import PIL.ImageFont
import os
import glob
import math
import time
from collections import deque
from statistics import mode, StatisticsError
import joblib 
import pydicom
import matplotlib.pyplot as plt


class GestureImageViewer:
    def __init__(self):
        """ตัวแสดงภาพควบคุมด้วยปุ่มลัดและท่าทาง - Image Viewer with Hotkeys and Gestures"""
        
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
        self.images_folder = "NO IMAGE FOLDER"
        self.image_files = []
        self.current_image_index = 0
        self.current_image = None
        self.original_image = None
        
        # Image transformation settings
        self.zoom_factor = 1.0
        self.brightness_factor = 1.0
        self.pan_x = 0
        self.pan_y = 0
        
        # Display settings - Match the fixed frame sizes
        self.display_width = 1000
        self.display_height = 600
        self.camera_width = 640
        self.camera_height = 300
        
        # Gesture control
        self.last_action_time = 0
        self.action_cooldown = 0.1
        self.action_cooldown_next_previous = 0.65
        
        # Camera settings
        self.camera_enabled = True
        self.camera_capture = None
        
        GESTURE_QUEUE_SIZE = 10
        self.gesture_queues = {
            'Left': deque(maxlen=GESTURE_QUEUE_SIZE),
            'Right': deque(maxlen=GESTURE_QUEUE_SIZE)
        }

        # start new test
        self.canvas_width = 1000
        self.canvas_height = 600
        # end new test

        # Initialize GUI
        self.setup_gui()
        self.load_images_from_folder()
        
        print("🖼️ ตัวแสดงภาพควบคุมด้วยปุ่มลัดและท่าทาง เริ่มต้นแล้ว!")
        print(f"📁 โฟลเดอร์รูปภาพ: {self.images_folder}")
        
    def setup_gui(self):
        """ตั้งค่าหน้าต่างหลัก - Setup the main GUI window"""
        self.root = tk.Tk()
        self.root.title("🖼️ ตัวแสดงภาพควบคุมด้วยปุ่มลัดและท่าทาง - Image Viewer with Hotkeys & Gestures")
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()


        self.root.geometry("1000x600")

        self.root.configure(bg='black')
        
        # Bind keyboard shortcuts
        self.root.bind('<KeyPress>', self.on_key_press)
        self.root.focus_set()
        
        # Main container with proper grid layout
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_columnconfigure(0, weight=3)  # Left side gets more space
        self.root.grid_columnconfigure(1, weight=1)  # Right side for controls
        
        # Left panel for images and camera
        left_panel = tk.Frame(self.root, bg='black')
        left_panel.grid(row=0, column=0, sticky='nsew', padx=10, pady=10)
        left_panel.grid_rowconfigure(0, weight=7)  # Main image gets most space
        left_panel.grid_rowconfigure(1, weight=3)  # Camera gets less space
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
        
        # Camera container
        camera_container = tk.Frame(left_panel, bg='gray20', relief=tk.RAISED, bd=2)
        camera_container.grid(row=1, column=0, sticky='nsew')
        camera_container.grid_rowconfigure(1, weight=1)
        camera_container.grid_columnconfigure(0, weight=1)
        
        # Camera title
        self.camera_title = tk.Label(camera_container, text="📷 กล้องควบคุมท่าทาง - Gesture Camera", 
                                    font=('Arial', 14, 'bold'), fg='white', bg='gray20')
        self.camera_title.grid(row=0, column=0, pady=10)
        
        # Camera display area - Fixed size frame
        camera_display_frame = tk.Frame(camera_container, bg='black', width=640, height=300)
        camera_display_frame.grid(row=1, column=0, padx=20, pady=(0, 20))
        camera_display_frame.grid_propagate(False)  # Don't let children resize the frame
        camera_display_frame.grid_rowconfigure(0, weight=1)
        camera_display_frame.grid_columnconfigure(0, weight=1)
        
        # Camera label inside the fixed frame
        self.camera_label = tk.Label(camera_display_frame, bg='black')
        self.camera_label.grid(row=0, column=0, sticky='nsew')
        
        # Right panel for controls
        control_panel = tk.Frame(self.root, bg='gray20', width=380)
        control_panel.grid(row=0, column=1, sticky='nsew', padx=(0, 10), pady=10)
        control_panel.grid_propagate(False)
        
        # Use pack inside the control panel for easier layout
        # Title
        title_label = tk.Label(control_panel, text="🖼️ ตัวควบคุมภาพ\nIMAGE CONTROLLER", 
                              font=('Arial', 16, 'bold'), fg='white', bg='gray20', justify=tk.CENTER)
        title_label.pack(pady=1)
        
        # Current image info
        self.info_label = tk.Label(control_panel, text="ไม่มีรูปภาพ - No images loaded", 
                                  font=('Arial', 12), fg='white', bg='gray20', wraplength=350)
        self.info_label.pack(pady=1)
        
        # Image settings display
        settings_frame = tk.LabelFrame(control_panel, text="⚙️ การตั้งค่าภาพ - Image Settings", 
                                      font=('Arial', 12, 'bold'), fg='white', bg='gray20')
        settings_frame.pack(fill=tk.X, pady=10, padx=10)
        
        self.zoom_label = tk.Label(settings_frame, text="🔍 ซูม: 100% - Zoom: 100%", 
                                  font=('Arial', 10), fg='white', bg='gray20')
        self.zoom_label.pack(anchor='w', pady=3)
        
        self.brightness_label = tk.Label(settings_frame, text="💡 แสง: 100% - Brightness: 100%", 
                                        font=('Arial', 10), fg='white', bg='gray20')
        self.brightness_label.pack(anchor='w', pady=3)
        
        self.pan_label = tk.Label(settings_frame, text="📍 ตำแหน่ง: (0, 0) - Pan: (0, 0)", 
                                 font=('Arial', 10), fg='white', bg='gray20')
        self.pan_label.pack(anchor='w', pady=3)
        
        # Current gesture display
        self.gesture_label = tk.Label(control_panel, text="🔍 รอท่าทาง... - Waiting for gesture", 
                                     font=('Arial', 11, 'bold'), fg='yellow', bg='gray20', wraplength=350)
        self.gesture_label.pack(pady=10)
        
        # Gesture controls info
        gesture_frame = tk.LabelFrame(control_panel, text="📱 การควบคุมด้วยท่าทาง - Gesture Controls", 
                                     font=('Arial', 11, 'bold'), fg='white', bg='gray20')
        gesture_frame.pack(fill=tk.X, pady=10, padx=10)
        
        gestures_info = [
            "ฝ่ามือเปิด → ซูมเข้า (Zoom In)",
            "กำมือ → ซูมออก (Zoom Out)", 
            "นิ้วโป้งขึ้น → ภาพต่อไป (Next)",
            "นิ้วโป้งลง → ภาพก่อน (Previous)",
            "ชี้ขึ้น → เพิ่มแสง (Brighter)",
            "โอเค → ลดแสง (Darker)",
            "สามนิ้ว → เลื่อนซ้าย (Pan Left)",
            "สองนิ้ว → เลื่อนขวา (Pan Right)",
            "ร็อค → เลื่อนขึ้น (Pan Up)",
            "ชากะ → เลื่อนลง (Pan Down)"
        ]
        
        for info in gestures_info:
            info_label = tk.Label(gesture_frame, text=info, font=('Arial', 8), 
                                 fg='white', bg='gray20', anchor='w')
            info_label.pack(fill=tk.X, pady=1)
        
        # Hotkeys info
        hotkey_frame = tk.LabelFrame(control_panel, text="⌨️ ปุ่มลัด - Hotkeys", 
                                    font=('Arial', 11, 'bold'), fg='white', bg='gray20')
        hotkey_frame.pack(fill=tk.X, pady=10, padx=10)
        
        hotkeys_info = [
            "Q/ESC = ออก (Exit)",
            "R = รีเซ็ต (Reset)",
            "C = กล้อง (Camera)",
            "N = ต่อไป (Next)",
            "P = ก่อน (Previous)",
            "+/- = ซูม (Zoom)",
            "↑ ↓ ← → = เลื่อน (Pan)",
            "B/D = แสง (Bright/Dark)"
        ]
        
        for info in hotkeys_info:
            info_label = tk.Label(hotkey_frame, text=info, font=('Arial', 9), 
                                 fg='yellow', bg='gray20', anchor='w')
            info_label.pack(fill=tk.X, pady=1)
        
        # Buttons
        button_frame = tk.Frame(control_panel, bg='gray20')
        button_frame.pack(fill=tk.X, pady=15, padx=10)
        
        tk.Button(button_frame, text="📁 โฟลเดอร์ - Folder", command=self.select_folder,
                 bg='blue', fg='white', font=('Arial', 10), height=2).pack(fill=tk.X, pady=2)
        
        tk.Button(button_frame, text="📷 กล้อง - Camera", command=self.toggle_camera,
                 bg='green', fg='white', font=('Arial', 10), height=2).pack(fill=tk.X, pady=2)
        
        tk.Button(button_frame, text="🔄 รีเซ็ต - Reset", command=self.reset_image,
                 bg='orange', fg='white', font=('Arial', 10), height=2).pack(fill=tk.X, pady=2)
        
        tk.Button(button_frame, text="❌ ออก - Exit", command=self.exit_app,
                 bg='red', fg='white', font=('Arial', 10), height=2).pack(fill=tk.X, pady=2)
        
        # Initialize camera off message
        self.show_camera_off_message()
    
    def on_key_press(self, event):
        """จัดการปุ่มลัด - Handle keyboard shortcuts"""
        key = event.keysym.lower()
        
        # Exit keys
        if key == 'q' or key == 'escape':
            print("🔑 กดปุ่มออก - Exit key pressed")
            self.exit_app()
        
        # Image navigation
        elif key == 'n':
            print("🔑 ภาพต่อไป - Next image")
            self.next_image()
        elif key == 'p':
            print("🔑 ภาพก่อน - Previous image")
            self.previous_image()
        
        # Zoom controls
        elif key == 'plus' or key == 'equal':
            print("🔑 ซูมเข้า - Zoom in")
            self.zoom_in()
        elif key == 'minus':
            print("🔑 ซูมออก - Zoom out")
            self.zoom_out()
        
        # Pan controls
        elif key == 'up':
            print("🔑 เลื่อนขึ้น - Pan up")
            self.pan_up()
        elif key == 'down':
            print("🔑 เลื่อนลง - Pan down")
            self.pan_down()
        elif key == 'left':
            print("🔑 เลื่อนซ้าย - Pan left")
            self.pan_left()
        elif key == 'right':
            print("🔑 เลื่อนขวา - Pan right")
            self.pan_right()

        # Brightness controls
        elif key == 'b':
            print("🔑 เพิ่มแสง - Brighter")
            self.brightness_up()
        elif key == 'd':
            print("🔑 ลดแสง - Darker")
            self.brightness_down()
        
        # Camera toggle
        elif key == 'c':
            print("🔑 เปิด/ปิดกล้อง - Toggle camera")
            self.toggle_camera()
        
        # Reset
        elif key == 'r':
            print("🔑 รีเซ็ตภาพ - Reset image")
            self.reset_image()
    
    def load_images_from_folder(self):
        """โหลดรูปภาพจากโฟลเดอร์ - Load all images from the specified folder"""
        
        # Supported image formats
        extensions = ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.gif', '*.tiff','*.dcm']
        self.image_files = []
        
        for extension in extensions:
            self.image_files.extend(glob.glob(os.path.join(self.images_folder, extension)))
        
        self.image_files.sort()
        
        if self.image_files:
            print(f"📸 พบรูปภาพ {len(self.image_files)} รูป")
            self.current_image_index = 0
            self.load_current_image()
        else:
            print("📁 ไม่พบรูปภาพในโฟลเดอร์")
            self.info_label.config(text="No images in folder")
            self.show_no_image_message()
    
    def show_no_image_message(self):
        """แสดงข้อความเมื่อไม่มีรูปภาพ - Show message when no images are available"""
        # Create a larger black image with text
        img = PIL.Image.new('RGB', (self.display_width, self.display_height), color='black')
        draw = PIL.ImageDraw.Draw(img)
        
        # Add text message
        message = "No images in folder\n\nClick 'Load Folder' to select another folder"
        
        try:
            # Try to use a system font
            font = PIL.ImageFont.truetype("arial.ttf", 24)
        except:
            # Fallback to default font
            font = PIL.ImageFont.load_default()
        
        # Calculate text position (center)
        bbox = draw.textbbox((0, 0), message, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = (self.display_width - text_width) // 2
        y = (self.display_height - text_height) // 2
        
        draw.text((x, y), message, fill='white', font=font, align='center')
        
        # Convert to PhotoImage and display
        photo = PIL.ImageTk.PhotoImage(img)
        self.image_label.config(image=photo)
        self.image_label.image = photo
        
        self.info_label.config(text=f"ไม่มีรูปภาพใน:\n{self.images_folder}")
    
    def load_current_image(self):
        """โหลดและแสดงรูปภาพปัจจุบัน - Load and display the current image"""
        if not self.image_files:
            self.show_no_image_message()
            return

        try:
            image_path = self.image_files[self.current_image_index]
        
            if image_path.lower().endswith('.dcm'):
                ds = pydicom.dcmread(image_path)
                pixel_array = ds.pixel_array
            
                # ตรวจสอบจำนวนมิติของ pixel_array
                if len(pixel_array.shape) == 2:
                    # ถ้าเป็น Grayscale (2 มิติ)
                    # โค้ดสำหรับภาพ Grayscale เหมือนเดิม
                    min_val = np.min(pixel_array)
                    max_val = np.max(pixel_array)
                    if max_val > min_val:
                        pixel_array = (255.0 * (pixel_array - min_val) / (max_val - min_val)).astype(np.uint8)
                    else:
                        pixel_array = np.zeros_like(pixel_array, dtype=np.uint8)
                    self.original_image = PIL.Image.fromarray(pixel_array, mode='L')
            
                elif len(pixel_array.shape) == 3:
                    # ถ้าเป็นภาพสี (3 มิติ)
                    # โค้ดสำหรับภาพสี
                    if pixel_array.shape[2] == 3:
                        # ถ้าเป็น RGB (มี 3 channels)
                        self.original_image = PIL.Image.fromarray(pixel_array, mode='RGB')
                    elif pixel_array.shape[2] == 4:
                        # ถ้าเป็น RGBA (มี 4 channels)
                        self.original_image = PIL.Image.fromarray(pixel_array, mode='RGBA')
                    else:
                        # หากเป็น 3 มิติ แต่ไม่ใช่ 3 หรือ 4 channels อาจต้องจัดการเป็นกรณีพิเศษ
                        raise ValueError("Unsupported 3D image format")
            
                else:
                    # กรณีอื่นๆ ที่ไม่รองรับ
                    raise ValueError("Unsupported DICOM image dimension")
        
            else:
                self.original_image = PIL.Image.open(image_path)

            print(f"📸 โหลดรูป: {os.path.basename(image_path)} - ขนาด: {self.original_image.size}")
        
            img_w, img_h = self.original_image.size
            self.min_zoom = min(self.canvas_width / img_w, self.canvas_height / img_h)
            self.max_zoom = self.min_zoom * 3.0
            self.zoom_factor = self.min_zoom

            self.brightness_factor = 1.0
            self.pan_x = 0
            self.pan_y = 0

            self.apply_transformations()
            self.update_info_display()
        
        except Exception as e:
            print(f"❌ ข้อผิดพลาดในการโหลดรูป: {e}")
            self.show_no_image_message()
    
    def apply_transformations(self):
        """ปรับแต่งภาพ - Apply zoom, brightness, and pan transformations to the image"""
        if self.original_image is None:
            print("❌ ไม่มีรูปภาพที่จะแสดง - No image to display")
            return
        
        img = self.original_image.copy()

        if self.brightness_factor != 1.0:
            enhancer = PIL.ImageEnhance.Brightness(img)
            img = enhancer.enhance(self.brightness_factor)

        new_w = int(img.width * self.zoom_factor)
        new_h = int(img.height * self.zoom_factor)
        img = img.resize((new_w, new_h), PIL.Image.LANCZOS)

        max_x_offset = max(0, new_w - self.canvas_width)
        max_y_offset = max(0, new_h - self.canvas_height)
        self.pan_x = max(0, min(self.pan_x, max_x_offset))
        self.pan_y = max(0, min(self.pan_y, max_y_offset))

        if new_w >= self.canvas_width and new_h >= self.canvas_height:
            cropped = img.crop((self.pan_x, self.pan_y,
                                self.pan_x + self.canvas_width,
                                self.pan_y + self.canvas_height))
            background = PIL.Image.new("RGB", (self.canvas_width, self.canvas_height), (255, 255, 255))
            background.paste(cropped, (0, 0))
            img_to_show = background
        else:
            background = PIL.Image.new("RGB", (self.canvas_width, self.canvas_height), (255, 255, 255))
            paste_x = (self.canvas_width - new_w) // 2
            paste_y = (self.canvas_height - new_h) // 2
            background.paste(img, (paste_x, paste_y))
            img_to_show = background

        self.tk_image = PIL.ImageTk.PhotoImage(img_to_show)
        self.image_label.config(image=self.tk_image)
        self.image_label.image = self.tk_image  # ป้องกัน garbage collect
        
        # self.current_image = final_img
        self.update_settings_display()
    
    def update_camera_display(self, frame):
        """อัปเดตการแสดงกล้อง - Update camera display"""
        if frame is not None:
            # Get frame dimensions
            frame_h, frame_w = frame.shape[:2]
            
            # Calculate scale to fit camera display area
            scale_w = self.camera_width / frame_w
            scale_h = self.camera_height / frame_h
            scale = min(scale_w, scale_h)
            
            # Calculate new size
            new_w = int(frame_w * scale)
            new_h = int(frame_h * scale)
            
            # Resize frame
            frame_resized = cv2.resize(frame, (new_w, new_h))
            frame_rgb = cv2.cvtColor(frame_resized, cv2.COLOR_BGR2RGB)
            
            # Create final image with black background
            final_frame = np.zeros((self.camera_height, self.camera_width, 3), dtype=np.uint8)
            
            # Calculate position to center the frame
            paste_x = (self.camera_width - new_w) // 2
            paste_y = (self.camera_height - new_h) // 2
            
            # Paste the frame onto the black background
            final_frame[paste_y:paste_y+new_h, paste_x:paste_x+new_w] = frame_rgb
            
            # Convert to PhotoImage
            photo = PIL.ImageTk.PhotoImage(image=PIL.Image.fromarray(final_frame))
            self.camera_label.config(image=photo)
            self.camera_label.image = photo
        else:
            # Show "No Camera" message
            self.show_camera_off_message()
    
    def update_info_display(self):
        """อัปเดตข้อมูลรูปภาพ - Update the image info display"""
        if self.image_files:
            filename = os.path.basename(self.image_files[self.current_image_index])
            thai_text = f"📸 รูปที่ {self.current_image_index + 1}/{len(self.image_files)}"
            eng_text = f"Image {self.current_image_index + 1}/{len(self.image_files)}"
            self.info_label.config(text=f"{thai_text}\n{eng_text}\n{filename}")
        else:
            self.info_label.config(text="ไม่มีรูปภาพ - No images loaded")
    
    def update_settings_display(self):
        """อัปเดตการแสดงการตั้งค่า - Update the settings display"""
        zoom_thai = f"ซูม: {int(self.zoom_factor * 100)}%"
        zoom_eng = f"Zoom: {int(self.zoom_factor * 100)}%"
        self.zoom_label.config(text=f"🔍 {zoom_thai} - {zoom_eng}")
        
        bright_thai = f"แสง: {int(self.brightness_factor * 100)}%"
        bright_eng = f"Brightness: {int(self.brightness_factor * 100)}%"
        self.brightness_label.config(text=f"💡 {bright_thai} - {bright_eng}")
        
        pan_thai = f"ตำแหน่ง: ({self.pan_x}, {self.pan_y})"
        pan_eng = f"Pan: ({self.pan_x}, {self.pan_y})"
        self.pan_label.config(text=f"📍 {pan_thai} - {pan_eng}")
    
    def select_folder(self):
        """เลือกโฟลเดอร์อื่น - Select a different folder for images"""
        folder = filedialog.askdirectory(title="เลือกโฟลเดอร์รูปภาพ - Select Images Folder")
        if folder:
            self.images_folder = folder
            self.load_images_from_folder()
    
    def toggle_camera(self):
        """เปิด/ปิดกล้อง - Toggle camera for gesture control"""
        self.camera_enabled = not self.camera_enabled
        if self.camera_enabled:
            print("📷 เปิดกล้องแล้ว - Camera enabled")
            self.camera_title.config(text="📷 กล้องควบคุมท่าทาง - Gesture Camera (ON)", fg='lightgreen')
            # Start camera if not already running
            if not self.camera_capture:
                self.root.after(500, self.start_gesture_control)
        else:
            print("📷 ปิดกล้องแล้ว - Camera disabled")
            self.camera_title.config(text="📷 กล้องควบคุมท่าทาง - Gesture Camera (OFF)", fg='red')
            # Release camera
            if self.camera_capture:
                self.camera_capture.release()
                self.camera_capture = None
            # Show camera off message
            self.show_camera_off_message()
    
    def show_camera_off_message(self):
        """แสดงข้อความเมื่อกล้องปิด - Show message when camera is off"""
        # Create black image with message
        img = PIL.Image.new('RGB', (self.camera_width, self.camera_height), color='black')
        draw = PIL.ImageDraw.Draw(img)
        
        message = "Camera OFF\nPress C to turn ON"
        
        try:
            font = PIL.ImageFont.truetype("arial.ttf", 20)
        except:
            font = PIL.ImageFont.load_default()
        
        # Calculate text position (center)
        bbox = draw.textbbox((0, 0), message, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
        
        x = (self.camera_width - text_width) // 2
        y = (self.camera_height - text_height) // 2
        
        draw.text((x, y), message, fill='white', font=font, align='center')
        
        # Convert to PhotoImage and display
        photo = PIL.ImageTk.PhotoImage(img)
        self.camera_label.config(image=photo)
        self.camera_label.image = photo
    
    def reset_image(self):
        """รีเซ็ตภาพเป็นค่าเดิม - Reset image to original state"""
        img_w, img_h = self.original_image.size
        self.min_zoom = min(self.canvas_width / img_w, self.canvas_height / img_h)
        self.max_zoom = self.max_zoom = self.min_zoom * 3.0 # ล็อคเอาไว้
        self.zoom_factor = self.min_zoom

        self.brightness_factor = 1.0
        self.pan_x = 0
        self.pan_y = 0

        self.apply_transformations()
        print("🔄 รีเซ็ตภาพแล้ว - Image reset to original")
    
    def exit_app(self):
        """ออกจากโปรแกรม - Exit the application"""
        print("🚪 กำลังออกจากโปรแกรม... - Exiting application...")
        if self.camera_capture:
            self.camera_capture.release()
        cv2.destroyAllWindows()
        self.root.quit()
        self.root.destroy()
        print("👋 ปิดโปรแกรมแล้ว - Application closed")
    
    # Image control actions
    def next_image(self,with_hand=False):
        """ภาพต่อไป - Go to next image"""
        if with_hand:
            current_time = time.time()
            if current_time - self.last_action_time > self.action_cooldown_next_previous:  
                if self.image_files and self.current_image_index <= len(self.image_files) - 1:
                    self.current_image_index += 1
                    if self.current_image_index == len(self.image_files):
                        self.current_image_index =0
                    self.load_current_image()
                    print(f"➡️ ภาพต่อไป: {self.current_image_index + 1}/{len(self.image_files)}")
                self.last_action_time = current_time
        else:
            if self.image_files and self.current_image_index <= len(self.image_files) - 1:
                self.current_image_index += 1
                if self.current_image_index == len(self.image_files):
                    self.current_image_index =0
                self.load_current_image()
                print(f"➡️ ภาพต่อไป: {self.current_image_index + 1}/{len(self.image_files)}")
    
    def previous_image(self,with_hand=False):
        """ภาพก่อนหน้า - Go to previous image"""
        if with_hand:
            current_time = time.time()
            if current_time - self.last_action_time > self.action_cooldown_next_previous:
                if self.image_files:
                    self.current_image_index -= 1
                    if self.current_image_index <= -1: 
                        self.current_image_index = len(self.image_files)-1
                    self.load_current_image()
                    print(f"⬅️ ภาพก่อนหน้า: {self.current_image_index + 1}/{len(self.image_files)}")
                    self.last_action_time = current_time
        else:
            if self.image_files:
                self.current_image_index -= 1
                if self.current_image_index <= -1:
                    self.current_image_index = len(self.image_files)-1
                self.load_current_image()
                print(f"⬅️ ภาพก่อนหน้า: {self.current_image_index + 1}/{len(self.image_files)}")
    
    def adjust_offset_after_zoom(self, old_zoom):
        ratio = self.zoom_factor / old_zoom
        self.pan_x = int((self.pan_x + self.canvas_width // 2) * ratio - self.canvas_width // 2)
        self.pan_y = int((self.pan_y + self.canvas_height // 2) * ratio - self.canvas_height // 2)

    def check_persistance(self)->bool:
        '''check image is exist'''
        return True if self.original_image else False
    
    def zoom_in(self):
        """ซูมเข้า - Zoom into the image"""
        current_time = time.time()
        if current_time - self.last_action_time > self.action_cooldown:
            old_zoom = self.zoom_factor
            self.zoom_factor = min(self.max_zoom, self.zoom_factor * 1.1)
            self.adjust_offset_after_zoom(old_zoom)
            self.apply_transformations()
            print(f"🔍 ซูมเข้า: {int(self.zoom_factor * 100)}%")
            self.last_action_time = current_time
    
    def zoom_out(self):
        """ซูมออก - Zoom out of the image"""
        current_time = time.time()
        if current_time - self.last_action_time > self.action_cooldown:
            old_zoom = self.zoom_factor
            self.zoom_factor = max(self.min_zoom, self.zoom_factor / 1.1)
            self.adjust_offset_after_zoom(old_zoom)
            self.apply_transformations()
            print(f"🔍 ซูมออก: {int(self.zoom_factor * 100)}%")
            self.last_action_time = current_time
    
    def brightness_up(self):
        """เพิ่มแสง - Increase image brightness"""
        current_time = time.time()
        if current_time - self.last_action_time > self.action_cooldown:
            self.brightness_factor = min(3.0, self.brightness_factor + 0.1)
            self.apply_transformations()
            print(f"💡 เพิ่มแสง: {int(self.brightness_factor * 100)}%")
            self.last_action_time = current_time
    
    def brightness_down(self):
        """ลดแสง - Decrease image brightness"""
        current_time = time.time()
        if current_time - self.last_action_time > self.action_cooldown:
            self.brightness_factor = max(0.1, self.brightness_factor - 0.1)
            self.apply_transformations()
            print(f"💡 ลดแสง: {int(self.brightness_factor * 100)}%")
            self.last_action_time = current_time
    
    def pan_left(self):
        """เลื่อนซ้าย - Pan image to the left"""
        current_time = time.time()
        if current_time - self.last_action_time > self.action_cooldown:
            self.pan_x -= 20
            self.apply_transformations()
            print(f"⬅️ เลื่อนซ้าย: ({self.pan_x}, {self.pan_y})")
            self.last_action_time = current_time
    
    def pan_right(self):
        """เลื่อนขวา - Pan image to the right"""
        current_time = time.time()
        if current_time - self.last_action_time > self.action_cooldown:
            if self.original_image:
                self.pan_x += 20
                self.apply_transformations()
                print(f"➡️ เลื่อนขวา: ({self.pan_x}, {self.pan_y})")
            self.last_action_time = current_time
    
    def pan_up(self):
        """เลื่อนขึ้น - Pan image up"""
        current_time = time.time()
        if current_time - self.last_action_time > self.action_cooldown:
            self.pan_y -= 20
            self.apply_transformations()
            print(f"⬆️ เลื่อนขึ้น: ({self.pan_x}, {self.pan_y})")
            self.last_action_time = current_time
    
    def pan_down(self):
        """เลื่อนลง - Pan image down"""
        current_time = time.time()
        if current_time - self.last_action_time > self.action_cooldown:
            if self.original_image:
                self.pan_y += 20
                self.apply_transformations()
                print(f"⬇️ เลื่อนลง: ({self.pan_x}, {self.pan_y})")
            self.last_action_time = current_time
    
    def start_gesture_control(self):
        """เริ่มควบคุมท่าทาง - Start the gesture control camera loop"""
        if not self.camera_enabled:
            return
            
        # Try to open camera
        try:
            self.camera_capture = cv2.VideoCapture(0)
            if not self.camera_capture.isOpened():
                print("❌ ไม่สามารถเปิดกล้องได้ - Could not open camera")
                self.camera_enabled = False
                self.camera_title.config(text="📷 กล้องควบคุมท่าทาง - Gesture Camera (ERROR)", fg='red')
                return
            
            # Set camera properties for better performance
            self.camera_capture.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera_capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.camera_capture.set(cv2.CAP_PROP_FPS, 30)
            
            print("📷 เริ่มควบคุมท่าทาง... - Starting gesture control...")
            
        except Exception as e:
            print(f"❌ ข้อผิดพลาดกล้อง - Camera error: {e}")
            self.camera_enabled = False
            self.camera_title.config(text="📷 กล้องควบคุมท่าทาง - Gesture Camera (ERROR)", fg='red')
            return
        
        def process_camera():
            if not self.camera_enabled or not self.camera_capture:
                return
                
            try:
                ret, frame = self.camera_capture.read()
                if not ret:
                    print("❌ ไม่สามารถอ่านเฟรมจากกล้อง - Cannot read frame from camera")
                    return
                
                # Flip frame for mirror effect
                frame = cv2.flip(frame, 1)
                frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                
                # Process with MediaPipe
                results = self.hands.process(frame_rgb)
                
                gesture = "unknown"
                h, w, _ = frame.shape

                if results.multi_hand_landmarks:
                    hand_landmarks = results.multi_hand_landmarks[0] 
                    handedness = results.multi_handedness[0]

                    landmark_list = []
         
                    for lm in hand_landmarks.landmark:
                        # Draw hand landmarks on frame
                        landmark_list.extend([lm.x, lm.y, lm.z])

                    hand_label = handedness.classification[0].label  # 'Left' or 'Right'
                    score = handedness.classification[0].score # confidence 
                    target = np.array([landmark_list]) # [x,y,z,...,x,y,z] 63 จาก 21 จุด จุดละ 3 แกน
                    # self.MODEL.predict(target) -> [class_number]
                    #arr[[class_number][0]] - > arr[0]
                    gesture = self.LABELS[self.MODEL.predict(target)[0]]

                    if self.check_persistance():
                        if gesture == 'Open_palm':
                            self.zoom_in()
                        elif gesture == 'Fist':
                            self.zoom_out()
                        elif gesture == 'Thumbs Up':
                            self.next_image(with_hand=True)
                        elif gesture == 'Thumbs Down':
                            self.previous_image(with_hand=True)
                        elif gesture == 'Index Up':
                            self.brightness_up()
                        elif gesture == 'OK':
                            self.brightness_down()
                        elif gesture == 'Three':
                            self.pan_left()
                        elif gesture == 'Peace':
                            self.pan_right()
                        elif gesture == 'Rock':
                            self.pan_up()
                        elif gesture == 'Shaka':
                            self.pan_down()

                    # เพิ่ม gesture ลง queue ฝั่งนั้น
                    self.gesture_queues[hand_label].append(gesture)
                    # หา stable gesture จาก mode ใน queue
                    try:
                        stable_gesture = mode(self.gesture_queues[hand_label])
                    except StatisticsError:
                        stable_gesture = self.gesture_queues[hand_label][-1]

                    cx = int(landmark_list[36] * w)
                    cy = int(landmark_list[37] * h)
                    self.mp_draw.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
                    cv2.putText(frame,f"{stable_gesture} : {hand_label} : {round(score,2)}", (cx - 50, cy - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    
                    # # Update gesture display with Thai
                    gesture_names_thai = {
                        'Open_palm': 'ฝ่ามือเปิด - OPEN PALM',
                        'Fist': 'กำมือ - FIST',
                        'Thumbs Up': 'นิ้วโป้งขึ้น - THUMBS UP',
                        'Three': 'สามนิ้้ว - THREE DOWN',
                        'Index Up': 'ชี้ขึ้น - INDEX UP',
                        'Peace': 'สองนิ้ว - TWO FINGERS',
                        'OK': 'โอเค - OK FINGERS',
                        'Thumbs Down': 'นิ้วโป้งลง - Thumbs Down',
                        'Rock': 'ร็อค - ROCK',
                        'Shaka': 'ชากะ - SHAKA',
                        'unknown': 'รอท่าทาง - WAITING'
                    }
                    gesture_text = f"🔍 {gesture_names_thai.get(stable_gesture, 'รอท่าทาง - WAITING')}"
                    self.gesture_label.config(text=gesture_text)
                

                # Update camera display in GUI
                self.update_camera_display(frame)
                
            except Exception as e:
                print(f"❌ ข้อผิดพลาดประมวลผลกล้อง - Camera processing error: {e}")
            
            # Schedule next frame processing
            if self.camera_enabled and self.camera_capture:
                self.root.after(33, process_camera)  # ~30 FPS
        
        # Start processing
        process_camera()
    
    def run(self):
        """เริ่มโปรแกรม - Run the application"""
        print("🖼️ เริ่มตัวแสดงภาพควบคุมด้วยปุ่มลัดและท่าทาง... - Starting Image Viewer...")
        
        # Start gesture control if camera is enabled
        if self.camera_enabled:
            self.root.after(300, self.start_gesture_control)  
        
        # Start GUI main loop
        self.root.mainloop()

def main():
    print("🖼️ ตัวแสดงภาพควบคุมด้วยปุ่มลัดและท่าทาง - Image Viewer with Hotkeys & Gestures")
    print("=" * 80)
    print("🎯 ควบคุมตัวแสดงภาพด้วยปุ่มลัดและท่าทาง! - Control with hotkeys and gestures!")
    print("📁 โฟลเดอร์เริ่มต้น - Default folder: Images_For_Gestures")
    print("=" * 80)
    print("⌨️ ปุ่มลัด - Hotkeys:")
    print("   Q/ESC = ออก - Exit")
    print("   N/→ = ภาพต่อไป - Next Image")
    print("   P/← = ภาพก่อน - Previous Image") 
    print("   +/= = ซูมเข้า - Zoom In")
    print("   - = ซูมออก - Zoom Out")
    print("   ↑↓←→ = เลื่อนภาพ - Pan Image")
    print("   B = เพิ่มแสง - Brighter")
    print("   D = ลดแสง - Darker")
    print("   C = เปิด/ปิดกล้อง - Toggle Camera")
    print("   R = รีเซ็ต - Reset")
    print("=" * 80)
    print("   🖐️ ท่าทาง - Gestures:")
    print("   🖐️ ฝ่ามือเปิด = ซูมเข้า - Open Palm = Zoom In")
    print("   ✊ กำมือ = ซูมออก - Fist = Zoom Out")
    print("   👍 นิ้วโป้งขึ้น = ภาพต่อไป - Thumbs Up = Next")
    print("   👎 นิ้วโป้งลง = ภาพก่อน - Thumbs Down = Previous")
    print("   ☝️ ชี้ขึ้น = เพิ่มแสง - Index Up = Brighter")
    print("   👇 ชี้ลง = ลดแสง - Index Down = Darker")
    print("   🤟 สามนิ้ว = เลื่อนซ้าย - Three Fingers = Pan Left")
    print("   ✌️ สองนิ้ว = เลื่อนขวา - Two Fingers = Pan Right")
    print("   🤘 ร็อค = เลื่อนขึ้น - Rock = Pan Up")
    print("   🤙 ชากะ = เลื่อนลง - Shaka = Pan Down")
    print("=" * 80)
    
    try:
        app = GestureImageViewer()
        app.run()
    except ImportError as e:
        print(f"❌ ขาดไลบรารี - Missing dependencies: {e}")
        print("💡 ติดตั้งด้วย - Install with: pip install opencv-python mediapipe pillow")
    except Exception as e:
        print(f"❌ ข้อผิดพลาด - Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()