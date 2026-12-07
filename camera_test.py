
import cv2
from ultralytics import YOLO

model = YOLO("yolo11n.pt")
cap = cv2.VideoCapture(0)

if not cap.isOpened():
    print("Camera not opening!")
    exit()

while True:
    ret, frame = cap.read()

    if not ret:
        break

    results = model(frame, verbose=False)

    count = 0

    for result in results:
        for box in result.boxes:
            if int(box.cls[0]) == 0:
                count += 1

    annotated = results[0].plot()

    cv2.putText(
        annotated,
        f"People Count: {count}",
        (20, 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (0, 255, 0),
        2
    )

    cv2.imshow("AI Classroom Camera", annotated)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()
