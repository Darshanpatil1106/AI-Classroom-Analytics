import cv2
from ultralytics import YOLO
from datetime import datetime
from db_config import get_connection

model = YOLO("yolo11n.pt")

CLASS_NAME = "CSE-A"
CAPACITY = 60

def count_people(frame):
    results = model(frame, verbose=False)
    count = 0
    boxes_to_draw = []
    for result in results:
        for box in result.boxes:
            if int(box.cls[0]) == 0:
                count += 1
                boxes_to_draw.append(box)
    return count, boxes_to_draw

def draw_boxes(frame, boxes):
    for box in boxes:
        x1, y1, x2, y2 = map(int, box.xyxy[0])
        conf = float(box.conf[0])
        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(frame, f"Person {conf:.2f}", (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
    return frame

def save_record(class_name, total, male, female, capacity):
    conn = get_connection()
    if conn is None:
        return
    cursor = conn.cursor()
    occupancy = round((total / capacity) * 100, 2) if capacity > 0 else 0
    now = datetime.now()
    query = """
        INSERT INTO classroom_records
        (class_name, record_date, record_time, student_count,
         male_count, female_count, classroom_capacity, occupancy_percentage)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
    """
    values = (class_name, now.date(), now.time().strftime("%H:%M:%S"),
              total, male, female, capacity, occupancy)
    cursor.execute(query, values)
    conn.commit()
    cursor.close()
    conn.close()
    print(f"[SAVED] {now.strftime('%H:%M:%S')} -> Total: {total}, Occupancy: {occupancy}%")

def main():
    print("Starting camera...")
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Camera open zaal nahi.")
        return

    print("Camera opened successfully!")
    frame_count = 0
    SAVE_INTERVAL = 150

    while True:
        ret, frame = cap.read()
        if not ret:
            print("Frame vachta aal nahi.")
            break

        total_count, boxes = count_people(frame)
        frame = draw_boxes(frame, boxes)

        male_count = int(total_count * 0.6)
        female_count = total_count - male_count

        cv2.putText(frame, f"Total: {total_count}  M:{male_count} F:{female_count}",
                    (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)

        cv2.imshow("Classroom People Counting", frame)

        frame_count += 1
        if frame_count % SAVE_INTERVAL == 0:
            save_record(CLASS_NAME, total_count, male_count, female_count, CAPACITY)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    cap.release()
    cv2.destroyAllWindows()

print("Script started")
if __name__ == "__main__":
    main()
    