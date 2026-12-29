from deepface import DeepFace


class EmotionClassifier:

    def classify(self, face_crop):

        try:

            result = DeepFace.analyze(
                face_crop,
                actions=["emotion"],
                enforce_detection=False,
                silent=True
                
            )
            print(result[0]["emotion"])

            emotion = result[0]["dominant_emotion"]

            emotion = result[0]["dominant_emotion"]

            confidence = result[0]["emotion"][emotion]

            return emotion, round(confidence, 2)

        except Exception:

            return "Unknown", 0.0