import pydicom
import matplotlib.pyplot as plt
import os

def read_dcm_image(file_path):
    """
    อ่านไฟล์ DICOM (.dcm) และแสดงภาพ
    """
    # ตรวจสอบว่าไฟล์มีอยู่จริงหรือไม่
    if not os.path.exists(file_path):
        print(f"Error: File not found at {file_path}")
        return

    try:
        # อ่านไฟล์ DICOM
        ds = pydicom.dcmread(file_path)

        # ตรวจสอบว่ามีข้อมูลภาพ (pixel data) ในไฟล์หรือไม่
        if 'PixelData' in ds:
            # ดึงข้อมูลภาพ
            pixel_array = ds.pixel_array

            # แสดงภาพโดยใช้ matplotlib
            plt.imshow(pixel_array, cmap=plt.cm.gray)
            plt.title(f"DICOM Image: {os.path.basename(file_path)}")
            plt.xlabel(f"Image Size: {pixel_array.shape[1]}x{pixel_array.shape[0]} pixels")
            plt.ylabel("Intensity")
            plt.show()

            print("DICOM file successfully read and displayed.")

            # ตัวอย่างการเข้าถึงข้อมูล metadata อื่นๆ ในไฟล์
            if 'PatientName' in ds:
                print(f"Patient Name: {ds.PatientName}")
            if 'Modality' in ds:
                print(f"Modality: {ds.Modality}")
            if 'StudyDescription' in ds:
                print(f"Study Description: {ds.StudyDescription}")
        else:
            print("Error: No pixel data found in the DICOM file.")

    except Exception as e:
        print(f"An error occurred: {e}")

# --- การใช้งานโปรแกรม ---
# กำหนด path ไปยังไฟล์ .dcm ของคุณ
dcm_file_path = r"C:\Users\Pinga\Downloads\New folder\VHFCT1mm-Ankle (88).dcm"  # <-- แก้ไขตรงนี้ด้วย path จริงของไฟล์คุณ

# เรียกใช้ฟังก์ชัน
read_dcm_image(dcm_file_path)