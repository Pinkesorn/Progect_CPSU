import math
class Handselection():
    def __init__(self):
        pass
    
    def is_fist(self,landmarks):
        """
        ตรวจว่านิ้วทั้งหมด (ยกเว้นโป้ง) งอหรือไม่
        ใช้ตำแหน่งปลายนิ้วเทียบกับข้อนิ้วกลาง
        """
        finger_tips = [8, 12, 16, 20]
        finger_pips = [6, 10, 14, 18]
        
        folded = 0
        for tip, pip in zip(finger_tips, finger_pips):
            if landmarks[tip].y > landmarks[pip].y:
                folded += 1
    
        return folded == 4  # กำหมดทุกนิ้ว

    def is_open_palm(self,landmarks):
        return all(
            landmarks[tip].y < landmarks[pip].y
            for tip, pip in [(8, 6), (12, 10), (16, 14), (20, 18)]
        )

    def is_index_up(self,landmarks):
        index_up = landmarks[8].y < landmarks[6].y
        others_down = all(
            landmarks[tip].y > landmarks[pip].y
            for tip, pip in [(12, 10), (16, 14), (20, 18)]
        )
        return index_up and others_down

    def is_i_love_you(self,landmarks, label):
        # Palm Facing: จุด 5 (นิ้วชี้ด้านนอก) และ 17 (นิ้วนางด้านนอก)
        is_palm = landmarks[5].x < landmarks[17].x if label == 'Right' else landmarks[5].x > landmarks[17].x

        # Thumb กางออก (ปรับทิศตามด้านและ palm/back)
        if label == 'Right':
            thumb_open = landmarks[4].x < landmarks[3].x if is_palm else landmarks[4].x > landmarks[3].x
        else:  # Left
            thumb_open = landmarks[4].x > landmarks[3].x if is_palm else landmarks[4].x < landmarks[3].x

        index_up = landmarks[8].y < landmarks[6].y
        pinky_up = landmarks[20].y < landmarks[18].y

        middle_down = landmarks[12].y > landmarks[10].y
        ring_down = landmarks[16].y > landmarks[14].y

        return thumb_open and index_up and pinky_up and middle_down and ring_down

    def is_victory(self,landmarks):
        # นิ้วชี้ กับ นิ้วกลาง ต้องชูขึ้น (tip.y < pip.y)
        index_up = landmarks[8].y < landmarks[6].y
        middle_up = landmarks[12].y < landmarks[10].y
        
        # นิ้วนาง กับ นิ้วก้อย ต้องหุบลง (tip.y > pip.y)
        ring_down = landmarks[16].y > landmarks[14].y
        pinky_down = landmarks[20].y > landmarks[18].y

        # นิ้วโป้ง หุบ หรือไม่สำคัญมาก จะตรวจแบบนิ้วโป้ง tip อยู่ต่ำกว่าข้อกลาง หรือข้าง ๆ ก็ได้
        thumb_down = landmarks[4].x > landmarks[3].x  # สำหรับมือขวา ลองปรับตามมือซ้ายด้วยถ้าต้องการ

        return index_up and middle_up and ring_down and pinky_down

    def is_rock_on(self,landmarks, label):
        # นิ้วชี้ชูขึ้น
        index_up = landmarks[8].y < landmarks[6].y
        # นิ้วก้อยชูขึ้น
        pinky_up = landmarks[20].y < landmarks[18].y
        # นิ้วกลางหุบ
        middle_down = landmarks[12].y > landmarks[10].y
        # นิ้วนางหุบ
        ring_down = landmarks[16].y > landmarks[14].y

        # นิ้วโป้งกางออก (เช็ค x ตามมือซ้าย-ขวา)
        if label == 'Right':
            thumb_open = landmarks[4].x < landmarks[3].x
        else:
            thumb_open = landmarks[4].x > landmarks[3].x

        return index_up and pinky_up and middle_down and ring_down and thumb_open

    def is_three(self,landmarks, label):
        # นิ้วชี้ เหยียดตรง
        index_up = landmarks[8].y < landmarks[6].y
        # นิ้วกลาง เหยียดตรง
        middle_up = landmarks[12].y < landmarks[10].y
        # นิ้วนาง เหยียดตรง
        ring_up = landmarks[16].y < landmarks[14].y
        
        # นิ้วโป้งพับเก็บเข้าหาฝ่ามือ หรือซ่อนใต้ชี้กับกลาง
        # ตรวจจากตำแหน่ง x เทียบกับนิ้วชี้และนิ้วกลาง
        # โดยทั่วไปนิ้วโป้งอยู่ด้านนอกสุดของมือ ขึ้นกับฝั่งมือซ้ายขวา
        if label == "Right":
            thumb_folded = landmarks[4].x > landmarks[8].x and landmarks[4].x > landmarks[12].x
        else:  # Left hand
            thumb_folded = landmarks[4].x < landmarks[8].x and landmarks[4].x < landmarks[12].x
        
        # นิ้วก้อย ไม่ต้องตรวจ หรือจะเช็คก็ได้ (ใส่ True ไว้เลย)
        pinky_any = True
        
        return index_up and middle_up and ring_up and thumb_folded and pinky_any




    def is_thumb_up(self,landmarks, label):
        """
        ตรวจว่านิ้วโป้งชูขึ้น และนิ้วอื่นงอ
        โดยดูแนวของนิ้วโป้ง และตำแหน่งนิ้วอื่น
        """
        # นิ้วโป้งชี้ขึ้น (แกน y ลดลง) สำหรับมือขวา
        thumb_tip = landmarks[4]
        thumb_mcp = landmarks[2]

        # ถ้าเป็นมือขวา นิ้วโป้งอยู่ทางขวาและยกขึ้น
        if label == 'Right':
            thumb_up = thumb_tip.y < thumb_mcp.y and thumb_tip.x > thumb_mcp.x
        else:  # มือซ้าย นิ้วโป้งอยู่ทางซ้ายและยกขึ้น
            thumb_up = thumb_tip.y < thumb_mcp.y and thumb_tip.x < thumb_mcp.x

        # ตรวจว่านิ้วอื่นงอ
        finger_tips = [8, 12, 16, 20]
        finger_pips = [6, 10, 14, 18]

        folded = 0
        for tip, pip in zip(finger_tips, finger_pips):
            if landmarks[tip].y > landmarks[pip].y:
                folded += 1

        return thumb_up and folded == 4


    def is_call_me_hand(self,landmarks):
        thumb_up = landmarks[4].y < landmarks[3].y
        pinky_up = landmarks[20].y < landmarks[18].y

        fingers_down = all([
            landmarks[8].y > landmarks[6].y,   # ชี้พับลง
            landmarks[12].y > landmarks[10].y, # กลางพับลง
            landmarks[16].y > landmarks[14].y  # นางพับลง
        ])

        return thumb_up and pinky_up and fingers_down



    def is_ok_sign(self,landmarks):
        """
        ตรวจจับท่า OK 👌:
        - ปลายนิ้วโป้งแตะปลายนิ้วชี้ (ใกล้กัน)
        - นิ้วอื่น (กลาง, นาง, ก้อย) ยกขึ้น
        """
        def calc_distance(a, b):
            return math.hypot(a.x - b.x, a.y - b.y)
        # วัดระยะระหว่างปลายนิ้วโป้ง (4) กับ ปลายนิ้วชี้ (8)
        thumb_tip = landmarks[4]
        index_tip = landmarks[8]
        thumb_index_dist = calc_distance(thumb_tip, index_tip)

        # ตรวจว่านิ้วอื่นยืดตรง (ปลายสูงกว่าข้อกลาง)
        extended_fingers = 0
        for tip, pip in [(12, 10), (16, 14), (20, 18)]:  # middle, ring, pinky
            if landmarks[tip].y < landmarks[pip].y:
                extended_fingers += 1

        return thumb_index_dist < 0.05 and extended_fingers >= 2
    

    def select_condition(self,lm,label) -> str:
        # ตรวจสอบท่าทาง
        if self.is_call_me_hand(lm):
            gesture = "shaka"
        elif self.is_three(lm, label):
            gesture = "three"       # ปัญหา
        elif self.is_thumb_up(lm,label): # ปัญหา
            gesture = "thumbs_up" 
        elif self.is_fist(lm):           # ปัญหา
            gesture = "fist"
        elif self.is_open_palm(lm):
            gesture = "open_palm"   # ปัญหา
        elif self.is_index_up(lm):
            gesture = "index_up"
        elif self.is_i_love_you(lm, label):
            gesture = "i_love_you"
        elif self.is_victory(lm):
            gesture = "victory"
        elif self.is_rock_on(lm,label):
            gesture = "rock"
        elif self.is_ok_sign(lm):
            gesture = "ok"
        else:
            gesture = "unknown"
        return gesture