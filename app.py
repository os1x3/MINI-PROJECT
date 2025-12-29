from flask import Flask, request, jsonify, Response
from flask_cors import CORS
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import os
import logging
import datetime
from typing import Tuple, Any

from model import predict

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.StreamHandler()]
)

app = Flask(__name__)
# Enable CORS for all domains on all routes, allowing credentials
CORS(app, resources={r"/*": {"origins": r".*"}}, supports_credentials=True)

# Configuration
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key')
# Use provided Supabase URL or fallback to local sqlite for dev if not set
# NOTE: The user provided: postgresql://postgres:[PASSWORD]@db.ekpeobpzepswzvjnrazl.supabase.co:5432/postgres
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('DATABASE_URL', 'sqlite:///local.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
login_manager = LoginManager()
login_manager.init_app(app)

# Models
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)

class AnalysisHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    symptoms = db.Column(db.Text, nullable=False)
    prediction = db.Column(db.String(150), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Create tables
with app.app_context():
    db.create_all()

@app.route("/", methods=["GET"])
def index() -> str:
    """Health check endpoint."""
    return "Disease Symptom Checker API"

@app.route("/register", methods=["POST"])
def register():
    data = request.get_json()
    if not data or 'username' not in data or 'password' not in data:
        return jsonify({"error": "Username and password required"}), 400
    
    if User.query.filter_by(username=data['username']).first():
        return jsonify({"error": "Username already exists"}), 400
    
    hashed_pw = generate_password_hash(data['password'], method='pbkdf2:sha256')
    new_user = User(username=data['username'], password_hash=hashed_pw)
    db.session.add(new_user)
    db.session.commit()
    
    return jsonify({"message": "User registered successfully"}), 201

@app.route("/login", methods=["POST"])
def login():
    data = request.get_json()
    user = User.query.filter_by(username=data.get('username')).first()
    
    if user and check_password_hash(user.password_hash, data.get('password')):
        login_user(user)
        return jsonify({"message": "Logged in successfully", "username": user.username}), 200
    
    return jsonify({"error": "Invalid credentials"}), 401

@app.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    return jsonify({"message": "Logged out"}), 200

@app.route("/user_info", methods=["GET"])
def user_info():
    if current_user.is_authenticated:
        return jsonify({"is_logged_in": True, "username": current_user.username})
    return jsonify({"is_logged_in": False})

@app.route("/history", methods=["GET"])
@login_required
def get_history():
    history = AnalysisHistory.query.filter_by(user_id=current_user.id).order_by(AnalysisHistory.timestamp.desc()).all()
    results = []
    for h in history:
        results.append({
            "symptoms": h.symptoms,
            "prediction": h.prediction,
            "confidence": h.confidence,
            "date": h.timestamp.isoformat()
        })
    return jsonify(results), 200

@app.route("/history", methods=["DELETE"])
@login_required
def clear_history():
    try:
        AnalysisHistory.query.filter_by(user_id=current_user.id).delete()
        db.session.commit()
        return jsonify({"message": "History cleared"}), 200
    except Exception as e:
        db.session.rollback()
        return jsonify({"error": str(e)}), 500

@app.route("/predict", methods=["POST"])
def predict_route() -> Tuple[Response, int]:
    """
    Predict disease based on symptoms.
    """
    try:
        data: Any = request.get_json(force=True)
        symptoms = data.get("symptoms") if data else None
        
        # Validation
        if not symptoms:
            return jsonify({"error": "provide 'symptoms' as list or string"}), 400
        if isinstance(symptoms, str) and not symptoms.strip():
             return jsonify({"error": "symptoms string cannot be empty"}), 400
        elif isinstance(symptoms, list) and not symptoms:
             return jsonify({"error": "symptoms list cannot be empty"}), 400

        logging.info(f"Predicting for symptoms: {symptoms}")
        result = predict(symptoms, topk=3)
        
        # Save to history if logged in
        if current_user.is_authenticated:
            # result['predictions'] is basically [[disease, score], ...]
            top_pred = result['predictions'][0]
            if isinstance(symptoms, list):
                symptoms_str = ", ".join(symptoms)
            else:
                symptoms_str = str(symptoms)

            new_entry = AnalysisHistory(
                user_id=current_user.id,
                symptoms=symptoms_str,
                prediction=top_pred[0],
                confidence=top_pred[1]
            )
            db.session.add(new_entry)
            db.session.commit()

        return jsonify(result), 200
        
    except Exception as e:
        logging.error("Error during prediction processing", exc_info=True)
        return jsonify({"error": str(e)}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug_mode = os.environ.get("DEBUG", "False").lower() == "true"
    logging.info(f"Starting server on port {port} (Debug: {debug_mode})")
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
