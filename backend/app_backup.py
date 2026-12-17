from flask import send_from_directory
from werkzeug.utils import secure_filename
import os
from flask_cors import CORS
from flask import Flask, jsonify, request, session
from flask_sqlalchemy import SQLAlchemy
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash
app = Flask(__name__)

app.config["SECRET_KEY"] = "jobhub-development-key"
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False


CORS(
    app,
    resources={
        r"/api/*": {
            "origins": [
                "http://127.0.0.1:5501"
            ]
        }
    },
    supports_credentials=True
)


# Database configuration
BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(exist_ok=True)

app.config["SECRET_KEY"] = "jobhub-development-key"

app.config["SQLALCHEMY_DATABASE_URI"] = (
    "sqlite:///" + (DATABASE_DIR / "jobhub.db").as_posix()
)

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)


# 1. Users Table
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False)

    phone = db.Column(db.String(20))
    location = db.Column(db.String(150))
    about = db.Column(db.Text)
    education = db.Column(db.String(150))
    college = db.Column(db.String(200))
    skills = db.Column(db.Text)
    resume_filename = db.Column(db.String(255))

# 2. Companies Table
class Company(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    company_name = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(150))
    is_verified = db.Column(db.Boolean, default=False)


# 3. Jobs Table
class Job(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    company_id = db.Column(db.Integer, db.ForeignKey("company.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(100))
    location = db.Column(db.String(150))
    description = db.Column(db.Text)
    salary = db.Column(db.String(100))
    job_type = db.Column(db.String(50))
    status = db.Column(db.String(20),default="Active")

# 4. Applications Table
class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("job.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    resume = db.Column(db.String(255))
    status = db.Column(db.String(30), default="pending")


@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to JobHub!",
        "status": "Backend Running Successfully"
    })


@app.route("/api/health")
def health():
    return jsonify({
        "project": "JobHub",
        "backend": "Working"
    })


@app.route("/api/tables")
def tables():
    return jsonify({
        "tables": ["users", "companies", "jobs", "applications"],
        "database": "SQLite"
    })


# USER REGISTRATION
@app.route("/api/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")
    role = data.get("role", "").strip().lower()

    if not name or not email or not password or not role:
        return jsonify({"error": "All fields are required"}), 400

    if role not in ["client", "company"]:
        return jsonify({"error": "Invalid registration role"}), 400

    if len(password) < 8:
        return jsonify({"error": "Password must be at least 8 characters"}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({"error": "Email already registered"}), 409

    user = User(
        name=name,
        email=email,
        password=generate_password_hash(password),
        role=role
    )

    db.session.add(user)
    db.session.flush()

    if role == "company":

        company_name = data.get("company_name", "").strip()

        if not company_name:
            db.session.rollback()
            return jsonify({"error": "Company name is required"}), 400

        company = Company(
            user_id=user.id,
            company_name=company_name,
            is_verified=False
        )

        db.session.add(company)

    db.session.commit()

    return jsonify({
        "message": "Registration successful",
        "role": role
    }), 201


# USER LOGIN
@app.route("/api/login", methods=["POST"])
def login():

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    user = User.query.filter_by(email=email).first()

    if not user or not check_password_hash(user.password, password):
        return jsonify({"error": "Invalid email or password"}), 401

    session["user_id"] = user.id
    session["role"] = user.role

    return jsonify({
        "message": "Login successful",
        "name": user.name,
        "role": user.role
    })


# CURRENT LOGGED-IN USER

@app.route("/api/me")
def current_user():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"error": "Please login first"}), 401

    user = db.session.get(User, user_id)

    if not user:
        session.clear()
        return jsonify({"error": "User not found"}), 404

    company = None

    if user.role == "company":
        company = Company.query.filter_by(user_id=user.id).first()

    return jsonify({
        "debug_marker": "NEW_CODE_RUNNING",
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "company_name": company.company_name if company else "",
        "phone": user.phone or "",
        "location": user.location or "",
        "about": user.about or "",
        "education": user.education or "",
        "college": user.college or "",
        "skills": user.skills or "",
        "resume_filename": user.resume_filename or ""
    })

@app.route("/api/profile", methods=["PUT"])
def update_profile():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"error": "Please login first"}), 401

    user = db.session.get(User, user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json() or {}

    user.name = data.get("name", user.name)
    user.phone = data.get("phone", user.phone)
    user.location = data.get("location", user.location)
    user.about = data.get("about", user.about)
    user.education = data.get("education", user.education)
    user.college = data.get("college", user.college)
    user.skills = data.get("skills", user.skills)

    db.session.commit()

    return jsonify({
        "message": "Profile updated successfully",
        "name": user.name
    }), 200

# RESUME UPLOAD
UPLOAD_FOLDER = Path(__file__).resolve().parent / "uploads" / "resumes"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


@app.route("/api/resume/upload", methods=["POST"])
def upload_resume():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"error": "Please login first"}), 401

    user = db.session.get(User, user_id)

    if not user or user.role != "client":
        return jsonify({"error": "Client account required"}), 403

    if "resume" not in request.files:
        return jsonify({"error": "Please select a PDF file"}), 400

    file = request.files["resume"]

    if not file.filename:
        return jsonify({"error": "No file selected"}), 400

    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"error": "Only PDF files allowed"}), 400

    filename = secure_filename(file.filename)

    if not filename:
        return jsonify({"error": "Invalid filename"}), 400

    # Verify PDF file signature
    if file.stream.read(5) != b"%PDF-":
        return jsonify({"error": "Invalid PDF file"}), 400

    file.stream.seek(0)

    saved_filename = f"user_{user.id}_resume.pdf"
    file.save(UPLOAD_FOLDER / saved_filename)

    user.resume_filename = saved_filename
    db.session.commit()

    return jsonify({
        "message": "Resume uploaded successfully!",
        "filename": filename
    }), 200


# VIEW RESUME
@app.route("/api/resume/view")
def view_resume():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"error": "Please login first"}), 401

    user = db.session.get(User, user_id)

    if not user or not user.resume_filename:
        return jsonify({"error": "Resume not found"}), 404

    return send_from_directory(
        UPLOAD_FOLDER,
        user.resume_filename,
        mimetype="application/pdf",
        as_attachment=False
    )

# USER LOGOUT
@app.route("/api/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({
        "message": "Logout successful"
    })


@app.route("/api/jobs", methods=["GET"])
def get_jobs():
    keyword = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()

    query = db.session.query(Job, Company.company_name).join(
        Company, Job.company_id == Company.id
    )

    if keyword:
        query = query.filter(
            db.or_(
                Job.title.ilike(f"%{keyword}%"),
                Job.location.ilike(f"%{keyword}%"),
                Job.description.ilike(f"%{keyword}%")
            )
        )

    if category:
        query = query.filter(Job.category == category)

    results = query.all()

    return jsonify([
        {
            "id": job.id,
            "title": job.title,
            "company": company_name,
            "company_name": company_name,
            "category": job.category,
            "location": job.location,
            "description": job.description,
            "salary": job.salary,
            "job_type": job.job_type
        }
        for job, company_name in results
    ])

@app.route("/api/company/jobs", methods=["POST"])
def post_job():
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"error": "Please login first"}), 401

    user = db.session.get(User, user_id)

    if not user or user.role != "company":
        return jsonify({"error": "Company account required"}), 403

    company = Company.query.filter_by(user_id=user.id).first()

    if not company:
        return jsonify({"error": "Company profile not found"}), 404

    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()
    category = data.get("category", "").strip()
    location = data.get("location", "").strip()
    description = data.get("description", "").strip()
    salary = data.get("salary", "").strip()
    job_type = data.get("job_type", "").strip()

    if not all([title, category, location, description, job_type]):
        return jsonify({"error": "Please fill all required fields"}), 400

    job = Job(
        company_id=company.id,
        title=title,
        category=category,
        location=location,
        description=description,
        salary=salary,
        job_type=job_type
    )

    db.session.add(job)
    db.session.commit()

    return jsonify({
        "message": "Job posted successfully",
        "job_id": job.id
    }), 201

@app.route("/api/routes-check")
def routes_check():
    return jsonify({
        "routes": [str(rule) for rule in app.url_map.iter_rules()]
    })
@app.route("/test")
def test():
    return "JobHub Test Working!"
if __name__ == "__main__":
    with app.app_context():
        db.create_all()

        from sqlalchemy import inspect, text

        inspector = inspect(db.engine)
        columns = [col["name"] for col in inspector.get_columns("user")]

        if "resume_filename" not in columns:
            db.session.execute(
                text("ALTER TABLE user ADD COLUMN resume_filename VARCHAR(255)")
            )
            db.session.commit()
            print("Resume column added successfully!")

        print("JobHub Database Created Successfully!")

    app.run(debug=False, use_reloader=False)
    