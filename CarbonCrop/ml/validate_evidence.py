import time
from io import BytesIO
from pathlib import Path
from functools import lru_cache

from PIL import Image


# Candidate prompts are grouped by intended outcome.
AGRICULTURAL_LABELS = [
    "a photograph of agricultural soil in a field",
    "a close-up photograph of bare soil from farmland",
    "a photograph of a farmer collecting a soil sample",
    "a photograph of a crop field with growing plants",
    "a photograph of soil samples prepared for laboratory analysis",
    "a soil organic carbon and carbon dioxide laboratory test report",
    "a Eurofins Carbon Check soil carbon analysis report",
    "a soil laboratory report showing soil organic carbon percentage",
    "a soil test report showing carbon content in soil",
]

UNRELATED_LABELS = [
    "a software system architecture diagram",
    "a computer network architecture diagram",
    "a flowchart showing a software process",
    "a UML or technical design diagram",
    "a screenshot of source code",
    "a business presentation slide",
    "a bar chart or line graph",
    "a photograph of a person indoors",
    "a photograph of a building",
    "a photograph of a pen on a desk",
    "a photograph of a shopping receipt",
    "a photograph of an unrelated household object",
]

# Images in this group should not be automatically approved or rejected.
AMBIGUOUS_LABELS = [
    "a generic natural landscape with hills and sky",
    "a scenic landscape without visible farming activity",
    "a photograph of grass, trees, and open land",
    "a close-up of a natural object with no clear context",
    "an outdoor photograph where soil evidence is not identifiable",
]

ALL_IMAGE_LABELS = AGRICULTURAL_LABELS + UNRELATED_LABELS + AMBIGUOUS_LABELS
AGRICULTURAL_LABELS_SET = set(AGRICULTURAL_LABELS)
UNRELATED_LABELS_SET = set(UNRELATED_LABELS)
AMBIGUOUS_LABELS_SET = set(AMBIGUOUS_LABELS)


@lru_cache(maxsize=1)
def load_image_classifier():
    """Load CLIP once and reuse it across image submissions."""
    from transformers import pipeline

    return pipeline(
        task="zero-shot-image-classification",
        model="openai/clip-vit-base-patch32",
    )


def manual_review(reason, label="Inconclusive", score=None):
    return {
        "status": "manual_review",
        "relevant": None,
        "reason": reason,
        "label": label,
        "score": score,
    }


def validate_pdf_evidence(file_bytes: bytes, filename: str):
    """
    Preliminary PDF relevance screening using extracted text.
    This does not establish authenticity or scientific validity.
    """
    try:
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(file_bytes))

        if reader.is_encrypted:
            return manual_review(
                "The PDF is encrypted and needs further checking."
            )

        page_text = [
            page.extract_text() or ""
            for page in reader.pages[:10]
        ]
        text = " ".join(" ".join(page_text).lower().split())

        print(f"\n--- CARBONCROP PDF DEBUG: {filename} ---")
        print("Pages inspected:", min(len(reader.pages), 10))
        print("Extracted characters:", len(text))

        if len(text) < 80:
            print("Result: insufficient extractable text")
            print("---------------------------------------\n")
            return manual_review(
                "The PDF has too little extractable text. It may be scanned "
                "or image-based and needs OCR or further checking."
            )

        soil_terms = [
            "soil", "agricultural", "agriculture", "farmland",
            "crop field", "farm soil", "soil organic carbon",
            "carbon dioxide", "soil carbon",
        ]
        evidence_terms = [
            "soil organic carbon", "organic carbon", "soc",
            "soil sample", "soil analysis", "soil test",
            "laboratory report", "lab report", "soil ph",
            "soil texture", "soil nutrients", "soil moisture",
            "sample id", "carbon dioxide", "co2", "carbon check",
        ]
        unrelated_terms = [
            "software architecture", "system architecture",
            "network architecture", "source code", "internship",
            "job description", "job role", "resume",
            "curriculum vitae", "invoice",
        ]

        soil_hits = [term for term in soil_terms if term in text]
        evidence_hits = [term for term in evidence_terms if term in text]
        unrelated_hits = [term for term in unrelated_terms if term in text]

        print("Soil-related terms:", soil_hits)
        print("Evidence-related terms:", evidence_hits)
        print("Unrelated-document terms:", unrelated_hits)
        print("---------------------------------------\n")

        # Strong positive requires multiple relevant signals and no strong
        # unrelated-document signals.
        if soil_hits and evidence_hits and not unrelated_hits:
            return {
                "status": "screened",
                "relevant": True,
                "reason": (
                    "The PDF contains soil-related and soil-test terminology. "
                    "This is a preliminary relevance check, not authenticity "
                    "verification."
                ),
                "label": "Relevant evidence",
                "score": None,
            }

        if not soil_hits and unrelated_hits:
            return {
                "status": "screened",
                "relevant": False,
                "reason": "The PDF text appears unrelated to soil evidence.",
                "label": "Unrelated document",
                "score": None,
            }

        return manual_review(
            "The PDF text does not provide enough information for a reliable decision."
        )

    except Exception as exc:
        return manual_review(
            "PDF screening could not run. "
            f"{type(exc).__name__}: {exc}"
        )


def validate_image_evidence(file_bytes: bytes, filename: str):
    """
    Dispatch PDFs to text screening and images to CLIP.
    Relevance screening is not proof of authenticity.
    """
    extension = Path(filename).suffix.lower()

    if extension == ".pdf":
        return validate_pdf_evidence(file_bytes, filename)

    if extension not in {".png", ".jpg", ".jpeg"}:
        return manual_review(
            "This file type is not supported by automatic screening."
        )

    try:
        image = Image.open(BytesIO(file_bytes)).convert("RGB")
        classifier = load_image_classifier()

        start_time = time.perf_counter()
        predictions = classifier(
            image,
            candidate_labels=ALL_IMAGE_LABELS,
        )
        elapsed = time.perf_counter() - start_time

        predictions = sorted(
            predictions,
            key=lambda item: float(item["score"]),
            reverse=True,
        )

        print("\n--- CARBONCROP IMAGE DEBUG ---")
        print("Filename:", filename)
        print(f"Inference time: {elapsed:.2f} seconds")
        print("Top predictions:")
        for item in predictions[:8]:
            print(f"  {item['label']}: {float(item['score']):.4f}")

        best = predictions[0]
        best_label = best["label"]
        best_score = float(best["score"])

        # Find the strongest score in each outcome group.
        agricultural = [
            p for p in predictions if p["label"] in AGRICULTURAL_LABELS_SET
        ]
        unrelated = [
            p for p in predictions if p["label"] in UNRELATED_LABELS_SET
        ]
        ambiguous = [
            p for p in predictions if p["label"] in AMBIGUOUS_LABELS_SET
        ]

        if not agricultural or not unrelated or not ambiguous:
            return manual_review(
                "The image could not be compared across all evidence categories."
            )

        best_agricultural = agricultural[0]
        best_unrelated = unrelated[0]
        best_ambiguous = ambiguous[0]

        agricultural_score = float(best_agricultural["score"])
        unrelated_score = float(best_unrelated["score"])
        ambiguous_score = float(best_ambiguous["score"])

        print(
            f"Group scores — relevant: {agricultural_score:.4f}; "
            f"unrelated: {unrelated_score:.4f}; "
            f"ambiguous: {ambiguous_score:.4f}"
        )
        print("------------------------------\n")

        # If the image most closely matches an explicitly ambiguous scene,
        # keep it pending even when CLIP's score is high.
        if (
            best_label in AMBIGUOUS_LABELS_SET
            or (
                ambiguous_score >= 0.20
                and ambiguous_score >= agricultural_score - 0.05
                and ambiguous_score >= unrelated_score - 0.05
            )
        ):
            return manual_review(
                "The image does not clearly establish agricultural soil evidence. "
                "No automatic decision was made.",
                label="Inconclusive",
                score=ambiguous_score,
            )

        # Positive decision requires relevant labels to clearly outrank both
        # other groups. These are provisional screening thresholds.
        if (
            agricultural_score >= 0.35
            and agricultural_score - unrelated_score >= 0.15
            and agricultural_score - ambiguous_score >= 0.10
        ):
            return {
                "status": "screened",
                "relevant": True,
                "reason": (
                    "The image appears relevant to agricultural soil evidence. "
                    "Authenticity is not verified."
                ),
                "label": "Relevant evidence",
                "score": agricultural_score,
            }

              # Negative decision: unrelated content must clearly outrank
        # both relevant evidence and ambiguous scenes.
        if (
            unrelated_score >= 0.30
            and unrelated_score - agricultural_score >= 0.20
            and unrelated_score - ambiguous_score >= 0.15
        ):
            return {
                "status": "screened",
                "relevant": False,
                "reason": (
                    "The image appears unrelated to agricultural evidence."
                ),
                "label": "Unrelated image",
                "score": unrelated_score,
            }

        return manual_review(
            "The image does not clearly establish agricultural soil evidence. "
            "No automatic decision was made.",
            label="Inconclusive",
            score=best_score,
        )

    except Exception as exc:
        return manual_review(
            "Image screening could not run. "
            f"{type(exc).__name__}: {exc}"
        )