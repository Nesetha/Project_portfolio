from collections import deque
from collections import Counter


class EmotionMemory:

    def __init__(self, size=30):

        self.history = deque(maxlen=size)

    def add(self, emotion):

        self.history.append(emotion)

    def most_common(self):

        if len(self.history) == 0:
            return "Unknown"

        return Counter(self.history).most_common(1)[0][0]

    def stability_score(self):

        if len(self.history) == 0:
            return 0

        dominant = self.most_common()

        count = sum(
            1 for emotion in self.history
            if emotion == dominant
        )

        return round(
            (count / len(self.history)) * 100,
            1
        )