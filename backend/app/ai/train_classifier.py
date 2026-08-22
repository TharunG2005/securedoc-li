"""
Trains a lightweight TF-IDF + Logistic Regression classifier that sorts
legal/investigation documents into one of DOCUMENT_CATEGORIES.

This uses a small synthetic training set which is enough for a hackathon
demo. For production you'd replace this with real labeled case documents
(and likely a transformer-based embedding model, as noted in the project
brief as a future upgrade).

Run this once:
    python -m app.ai.train_classifier
"""
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

import sys
from pathlib import Path
sys.path.append(str(Path(__file__).resolve().parent.parent.parent))
from app.config import DATA_DIR, DOCUMENT_CATEGORIES

TRAINING_DATA = [
    # Evidence
    ("physical evidence photograph collected from crime scene chain of custody bag sealed number", "Evidence"),
    ("forensic evidence item recovered exhibit tag serial number logged into evidence locker", "Evidence"),
    ("cctv footage exported evidence video file timestamp camera location recorded", "Evidence"),
    ("fingerprint lifted from surface evidence bag sealed by investigating officer", "Evidence"),
    ("weapon recovered at scene tagged as evidence photographed and logged", "Evidence"),
    # Witness Statement
    ("i saw the suspect leave the building around 9pm witness statement signed", "Witness Statement"),
    ("witness testimony given to investigating officer regarding the incident on the night of", "Witness Statement"),
    ("statement of eyewitness who observed the altercation between the two parties", "Witness Statement"),
    ("deposition of witness recalling events leading up to the accident scene", "Witness Statement"),
    ("witness account provided under oath describing what they heard and saw", "Witness Statement"),
    # Complaint
    ("first information report complaint filed by the victim against the accused", "Complaint"),
    ("formal complaint lodged regarding harassment at the workplace by employee", "Complaint"),
    ("consumer complaint filed against company for defective product and refund request", "Complaint"),
    ("police complaint registered for theft of vehicle reported by owner", "Complaint"),
    ("complaint letter addressed to authority regarding noise disturbance and nuisance", "Complaint"),
    # Forensic Report
    ("forensic laboratory report analysis of blood sample dna profile matched", "Forensic Report"),
    ("autopsy report cause of death determined by forensic pathologist examination", "Forensic Report"),
    ("ballistic report analysis of bullet trajectory and firearm used in the incident", "Forensic Report"),
    ("toxicology report results of substance analysis conducted by forensic lab", "Forensic Report"),
    ("digital forensics report extraction of data from seized mobile device", "Forensic Report"),
    # Legal Notice
    ("legal notice hereby served upon you to comply within thirty days failing which", "Legal Notice"),
    ("notice of eviction served to tenant regarding breach of lease agreement", "Legal Notice"),
    ("cease and desist letter demanding immediate stop of infringing activity", "Legal Notice"),
    ("legal notice of termination of contract effective from the date mentioned below", "Legal Notice"),
    ("notice to appear before the court on the specified date and time", "Legal Notice"),
    # Court Record
    ("court order issued by the honorable judge in case number district court", "Court Record"),
    ("judgment delivered by the court after hearing arguments from both counsel", "Court Record"),
    ("court record of proceedings hearing dated case listed before the bench", "Court Record"),
    ("bail order granted to accused subject to conditions imposed by the court", "Court Record"),
    ("summons issued by the court directing the party to appear on the hearing date", "Court Record"),
]


def train_and_save():
    texts = [t for t, _ in TRAINING_DATA]
    labels = [c for _, c in TRAINING_DATA]

    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), min_df=1, stop_words="english")),
        ("clf", LogisticRegression(max_iter=1000)),
    ])
    pipeline.fit(texts, labels)

    model_path = DATA_DIR / "classifier.joblib"
    joblib.dump(pipeline, model_path)
    print(f"Trained classifier on {len(texts)} samples across {len(set(labels))} categories.")
    print(f"Saved to {model_path}")


if __name__ == "__main__":
    train_and_save()
