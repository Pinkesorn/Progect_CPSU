import os
import cv2
import time
import glob
import joblib
import threading
import numpy as np
import mediapipe as mp
from collections import deque
from statistics import mode, StatisticsError
from tkinter import Tk, Frame, Label, Button, filedialog
import tkinter as tk
from PIL import Image, ImageTk, ImageEnhance, ImageDraw, ImageFont

class GestureImageViewer:
    def __init__(self):
        self.labels = ['Fist', 'I Love You', 'Index Up', 'Open_palm', 'Peace',
                       'Rock', 'Shaka', 'Thumbs Down', 'Thumbs Up', 'Tree']

        self.model = joblib.load(r"C:\\Users\\Pinga\\Downloads\\P\\weight_predictor_105_R.pkl")

        self.mp_hands = mp.solutions.hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        self.mp_draw = mp.solutions.drawing_utils

        self.images_folder = r"C:\\Users\\Pinga\\Downloads\\project_gesture\\Images_For_Gestures"
        self.image_files = []
        self.current_image_index = 0
        self.current_image = None
        self.original_image = None

        self.zoom_factor = 1.0
        self.brightness_factor = 1.0
        self.pan_x = 0
        self.pan_y = 0

        self.display_width = 1000
        self.display_height = 600
        self.camera_width = 640
        self.camera_height = 300

        self.last_action_time = 0
        self.action_cooldown = 0.7

        self.camera_enabled = True
        self.camera_capture = None

        self.root = Tk()
        self.root.title("🖼️ Gesture Controlled Image Viewer")
        self.root.geometry("1600x1000")

        self.image_label = Label(self.root)
        self.image_label.pack()

        self.camera_label = Label(self.root)
        self.camera_label.pack()

        self.gesture_text = tk.StringVar()
        self.gesture_text.set("🔍 รอท่าทาง... - Waiting for gesture")
        Label(self.root, textvariable=self.gesture_text, font=("Arial", 16), fg="green").pack()

        Button(self.root, text="📂 Load Folder", command=self.select_folder).pack()
        Button(self.root, text="▶️ Start Camera", command=self.toggle_camera).pack()
        Button(self.root, text="❌ Exit", command=self.exit_app).pack()

        self.load_images_from_folder()

    def select_folder(self):
        folder = filedialog.askdirectory(title="Select Folder")
        if folder:
            self.images_folder = folder
            self.load_images_from_folder()

    def load_images_from_folder(self):
        self.image_files = []
        for ext in ['*.jpg', '*.jpeg', '*.png']:
            self.image_files.extend(glob.glob(os.path.join(self.images_folder, ext)))
        self.image_files.sort()
        if self.image_files:
            self.current_image_index = 0
            self.load_current_image()

    def load_current_image(self):
        if not self.image_files:
            return
        path = self.image_files[self.current_image_index]
        self.original_image = Image.open(path)
        self.apply_transformations()

    def apply_transformations(self):
        if self.original_image is None:
            return
        img = self.original_image.copy()
        if self.brightness_factor != 1.0:
            enhancer = ImageEnhance.Brightness(img)
            img = enhancer.enhance(self.brightness_factor)

        orig_w, orig_h = img.size
        base_scale = min(self.display_width / orig_w, self.display_height / orig_h)
        final_scale = base_scale * self.zoom_factor

        new_w, new_h = int(orig_w * final_scale), int(orig_h * final_scale)
        img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

        final_img = Image.new('RGB', (self.display_width, self.display_height), 'black')
        paste_x = (self.display_width - new_w) // 2
        paste_y = (self.display_height - new_h) // 2
        final_img.paste(img, (paste_x, paste_y))

        photo = ImageTk.PhotoImage(final_img)
        self.image_label.config(image=photo)
        self.image_label.image = photo

    def toggle_camera(self):
        if not self.camera_capture:
            self.start_camera()

    def start_camera(self):
        self.camera_capture = cv2.VideoCapture(0)
        self.root.after(10, self.process_camera)

    def process_camera(self):
        if not self.camera_capture or not self.camera_capture.isOpened():
            return
        ret, frame = self.camera_capture.read()
        if not ret:
            return

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        if results.multi_hand_landmarks:
            for hand_landmarks in results.multi_hand_landmarks:
                lm_list = []
                for lm in hand_landmarks.landmark:
                    lm_list.extend([lm.x, lm.y, lm.z])

                prediction = self.model.predict([lm_list])[0]
                gesture = self.labels[prediction]
                self.gesture_text.set(f"🔍 ตรวจพบ: {gesture}")
                self.mp_draw.draw_landmarks(frame, hand_landmarks, self.mp_hands.HAND_CONNECTIONS)
                break
        else:
            self.gesture_text.set("🔍 รอท่าทาง... - Waiting")

        img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(img)
        imgtk = ImageTk.PhotoImage(img)
        self.camera_label.imgtk = imgtk
        self.camera_label.config(image=imgtk)

        self.root.after(10, self.process_camera)

    def exit_app(self):
        if self.camera_capture:
            self.camera_capture.release()
        cv2.destroyAllWindows()
        self.root.destroy()

    def run(self):
        self.root.mainloop()

if __name__ == '__main__':
    app = GestureImageViewer()
    app.run()
