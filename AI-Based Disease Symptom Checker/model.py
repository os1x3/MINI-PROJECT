("""
Simple training and prediction utilities for the Disease Symptom Checker.

Creates a scikit-learn pipeline, trains it on `symptoms.csv`, and saves
the fitted pipeline as `model.pkl` in the same folder.
""")

import os
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
import joblib

_MODEL_PATH = os.path.join(os.path.dirname(__file__), "model.pkl")
_DATA_PATH = os.path.join(os.path.dirname(__file__), "symptoms.csv")


def _load_data():
	df = pd.read_csv(_DATA_PATH)
	df = df.dropna(subset=["disease", "symptoms"])  # basic cleaning
	X = df["symptoms"].astype(str).str.replace(";", ",")
	y = df["disease"].astype(str)
	return X.tolist(), y.tolist()


def train_and_save_model():
	X, y = _load_data()
	pipeline = Pipeline(
		[
			("tfidf", TfidfVectorizer(ngram_range=(1, 2), max_features=5000)),
			("clf", LogisticRegression(max_iter=1000)),
		]
	)
	pipeline.fit(X, y)
	joblib.dump(pipeline, _MODEL_PATH)
	print(f"Model trained and saved to {_MODEL_PATH}")
	return pipeline


def load_model():
	if os.path.exists(_MODEL_PATH):
		try:
			return joblib.load(_MODEL_PATH)
		except Exception as e:
			print(f"Failed to load model from {_MODEL_PATH}: {e}")
			return None
	return None


def predict(symptoms, topk=1):
	"""
	Predict disease from a list of symptoms or a symptoms string.

	Args:
		symptoms (list[str] | str): symptoms list or comma/semicolon-separated string
		topk (int): number of top predictions to return

	Returns:
		dict: {"predictions": [(disease, score), ...]}
	"""
	model = load_model()
	if model is None:
		model = train_and_save_model()

	if isinstance(symptoms, list):
		text = ", ".join(symptoms)
	else:
		text = str(symptoms)

	probs = None
	try:
		probs = model.predict_proba([text])[0]
		classes = model.classes_
		# Get top K + offset to ensure we capture enough signal, but topk is what we return
		pairs = sorted(zip(classes, probs), key=lambda x: x[1], reverse=True)[:topk]
		
		# Normalize scores for better UI presentation (so they sum to ~100% relative to each other)
		total_score_sum = sum(p[1] for p in pairs)
		if total_score_sum > 0:
			normalized_pairs = [(d, float(score / total_score_sum)) for d, score in pairs]
		else:
			normalized_pairs = [(d, float(score)) for d, score in pairs]
			
		return {"predictions": normalized_pairs}
	except Exception:
		pred = model.predict([text])[0]
		return {"predictions": [(pred, 1.0)]}


if __name__ == "__main__":
	train_and_save_model()

