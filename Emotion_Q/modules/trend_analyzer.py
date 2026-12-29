import csv
import os
from datetime import datetime


class TrendAnalyzer:

    def __init__(self):

        self.file_path = "Data/logs/emotion_log.csv"

        os.makedirs(
            "Data/logs",
            exist_ok=True
        )

        if not os.path.exists(self.file_path):

            with open(
                self.file_path,
                "w",
                newline=""
            ) as file:

                writer = csv.writer(file)

                writer.writerow(
                    [
                        "timestamp",
                        "emotion",
                        "confidence"
                    ]
                )

    def log(self, emotion, confidence):

        with open(
            self.file_path,
            "a",
            newline=""
        ) as file:

            writer = csv.writer(file)

            writer.writerow(
                [
                    datetime.now().strftime(
                        "%Y-%m-%d %H:%M:%S"
                    ),
                    emotion,
                    confidence
                ]
            )