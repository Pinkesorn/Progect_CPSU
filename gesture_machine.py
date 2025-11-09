import cv2
import mediapipe as mp
from collections import deque
from statistics import mode, StatisticsError
#from gesture_selection import Handselection
from PIL import Image, ImageDraw, ImageFont
import joblib  # หรือใช้ pickle ก็ได้
import numpy as np
# Init MediaPipe
mp_hands = mp.solutions.hands
mp_drawing = mp.solutions.drawing_utils

hands = mp_hands.Hands(
    static_image_mode=False,
    max_num_hands=2,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)


# Start webcam
cap = cv2.VideoCapture(0)

# ==== 4. Load model ====
loaded_model = joblib.load(r"C:\Users\Pinga\Downloads\P\weight_predictor_10FeatureForOK.pkl")


labels = ['Fist', 'Index Up', 'OK', 'Open_palm', 'Peace','Rock','Shaka','Thumbs Down','Thumbs Up', 'Tree']
while cap.isOpened():
    success, frame = cap.read()
    if not success:
        break
    
    # Flip และ แปลง BGR → RGB
    frame = cv2.flip(frame, 1)
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    results = hands.process(rgb)

    data = []


    if results.multi_hand_landmarks:
        hand_landmarks = results.multi_hand_landmarks[0]  
        landmark_list = []
        for lm in hand_landmarks.landmark:
            # lm = landmarks.landmark
            landmark_list.extend([lm.x, lm.y, lm.z])
        data.append(landmark_list)
        
        mp_drawing.draw_landmarks(frame, hand_landmarks, mp_hands.HAND_CONNECTIONS)

        predict = np.array(data)
        predict = loaded_model.predict(predict)
        # print(predict)
        h, w, _ = frame.shape
        cx = int(lm.x * w)
        cy = int(lm.y * h)

        text = f"label Hand: {labels[predict[0]]}"

        cv2.putText(frame, text, (cx - 50, cy - 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)


    cv2.imshow("Hand Gesture Detection", frame)
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

cap.release()
cv2.destroyAllWindows()
