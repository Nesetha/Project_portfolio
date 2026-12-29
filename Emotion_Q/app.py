import cv2

from modules.emotion_classifer import EmotionClassifier
from modules.detector import FaceDetector
from modules.emotion_memory import EmotionMemory
from modules.trend_analyzer import TrendAnalyzer


detector = FaceDetector()
classifier = EmotionClassifier()
memory = EmotionMemory()
trend = TrendAnalyzer()

cap = cv2.VideoCapture(0)

while True:

    success, frame = cap.read()

    if not success:
        break

    faces = detector.detect(frame)

    for (x1, y1, x2, y2) in faces:
        face_crop = frame[y1:y2, x1:x2]

        emotion, confidence = classifier.classify(face_crop)

        memory.add(emotion)

    dominant_emotion = memory.most_common()

    stability = memory.stability_score()

    trend.log(
        emotion,
        confidence
    )
    cv2.rectangle(
            frame,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

    cv2.putText(
            frame,
            f"{emotion} ({confidence:.1f}%)",
            (x1, y1 - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )
    cv2.putText(
        frame,
        f"Trend: {dominant_emotion}",
        (x1, y1 - 40),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 255),
        2
    )

    cv2.putText(
        frame,
        f"Stability: {stability}%",
        (x1, y2 + 25),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 255, 0),
        2
    )

    cv2.imshow(
        "Emotion Analysis System",
        frame
    )

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

cap.release()
cv2.destroyAllWindows()