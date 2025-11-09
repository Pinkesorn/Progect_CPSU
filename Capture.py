import cv2
import time
import os

# สร้างโฟลเดอร์สำหรับเก็บภาพ
output_dir = r"C:\Users\Pinga\Downloads\P\OK"

# เปิดกล้อง (0 คือ default webcam)
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("ไม่สามารถเปิดกล้องได้")
    exit()

print("เริ่มถ่ายภาพอัตโนมัติทุก 1 วินาที กด 'q' เพื่อหยุด")

image_count = 0
while True:
    ret, frame = cap.read()
    if not ret:
        print("ไม่สามารถอ่านภาพจากกล้องได้")
        break

    # Resize เป็น 224x224
    resized_frame = cv2.resize(frame, (224, 224))

    # บันทึกภาพ
    filename = os.path.join(output_dir, f"image_{image_count:04}.jpg")
    cv2.imwrite(filename, resized_frame)
    print(f"บันทึก {filename}")
    image_count += 1

    # แสดงภาพ (ถ้าไม่ต้องการสามารถ comment ได้)
    cv2.imshow("Preview", resized_frame)

    # รอ 1 วินาที และตรวจสอบว่าผู้ใช้กด 'q' หรือไม่
    if cv2.waitKey(1000) & 0xFF == ord('q'):
        print("หยุดการถ่ายภาพ")
        break

# ปิดกล้องและหน้าต่าง
cap.release()
cv2.destroyAllWindows()
