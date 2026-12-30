import secrets
from uuid import uuid4
from flask import send_from_directory
from werkzeug.utils import secure_filename
import os
from flask_cors import CORS
from flask import Flask, jsonify, request, session
from flask_sqlalchemy import SQLAlchemy
from pathlib import Path
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "jobhub-development-key"
)
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = os.getenv("RENDER") == "true"

CORS(app, supports_credentials=True)

# Database configuration
BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_DIR = BASE_DIR / "database"
DATABASE_DIR.mkdir(exist_ok=True)

DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace(
            "postgres://", "postgresql+psycopg://", 1
        )
    elif DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace(
            "postgresql://", "postgresql+psycopg://", 1
        )

    app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URL
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///" + (DATABASE_DIR / "jobhub.db").as_posix()
    )

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}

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
    status = db.Column(db.String(20), default="Active")


# 4. Applications Table
class Application(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    job_id = db.Column(db.Integer, db.ForeignKey("job.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    resume = db.Column(db.String(255))
    status = db.Column(db.String(30), default="pending")


# ADMIN ACCESS SECURITY
def get_admin():
    user_id = session.get("user_id")

    if not user_id:
        return None, (jsonify({"error": "Please login first"}), 401)

    user = db.session.get(User, user_id)

    if not user or user.role != "admin":
        return None, (jsonify({"error": "Admin access required"}), 403)

    return user, None


# ADMIN DASHBOARD STATISTICS
@app.route("/api/admin/stats", methods=["GET"])
def admin_stats():
    admin, error = get_admin()
    if error:
        return error

    return jsonify({
        "total_users": User.query.count(),
        "total_clients": User.query.filter_by(role="client").count(),
        "total_companies": User.query.filter_by(role="company").count(),
        "total_jobs": Job.query.count(),
        "total_applications": Application.query.count()
    })


# ADMIN - ALL USERS
@app.route("/api/admin/users", methods=["GET"])
def admin_users():
    admin, error = get_admin()
    if error:
        return error

    users = User.query.order_by(User.id.desc()).all()

    return jsonify([
        {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role,
            "phone": user.phone or "",
            "location": user.location or ""
        }
        for user in users
    ])


# ADMIN - ALL COMPANIES
@app.route("/api/admin/companies", methods=["GET"])
def admin_companies():
    admin, error = get_admin()
    if error:
        return error

    companies = db.session.query(Company, User).join(
        User, Company.user_id == User.id
    ).order_by(Company.id.desc()).all()

    return jsonify([
        {
            "id": company.id,
            "company_name": company.company_name,
            "email": user.email,
            "owner_name": user.name,
            "location": company.location or "",
            "is_verified": company.is_verified
        }
        for company, user in companies
    ])


# ADMIN - UPDATE COMPANY
@app.route("/api/admin/companies/<int:company_id>", methods=["PUT"])
def update_company(company_id):
    admin, error = get_admin()
    if error:
        return error

    company = db.session.get(Company, company_id)

    if not company:
        return jsonify({"error": "Company not found"}), 404

    data = request.get_json(silent=True) or {}
    company_name = data.get("company_name", "").strip()

    if not company_name:
        return jsonify({"error": "Company name is required"}), 400

    company.company_name = company_name
    db.session.commit()

    return jsonify({
        "message": "Company name updated successfully!",
        "company_name": company.company_name
    }), 200


# ADMIN - VERIFY / UNVERIFY COMPANY
@app.route("/api/admin/companies/<int:company_id>/verify", methods=["PUT"])
def verify_company(company_id):
    admin, error = get_admin()
    if error:
        return error

    company = db.session.get(Company, company_id)

    if not company:
        return jsonify({"error": "Company not found"}), 404

    data = request.get_json(silent=True) or {}
    company.is_verified = bool(data.get("is_verified"))

    db.session.commit()

    return jsonify({
        "message": "Company verified successfully!" if company.is_verified
        else "Company verification removed successfully!",
        "is_verified": company.is_verified
    }), 200


# ADMIN - ALL JOBS
@app.route("/api/admin/jobs", methods=["GET"])
def admin_jobs():
    admin, error = get_admin()
    if error:
        return error

    jobs = db.session.query(Job, Company).join(
        Company, Job.company_id == Company.id
    ).order_by(Job.id.desc()).all()

    return jsonify([
        {
            "id": job.id,
            "title": job.title,
            "company_name": company.company_name,
            "category": job.category or "",
            "location": job.location or "",
            "salary": job.salary or "",
            "job_type": job.job_type or "",
            "status": job.status
        }
        for job, company in jobs
    ])


# ADMIN - APPROVE JOB
@app.route("/api/admin/jobs/<int:job_id>/approve", methods=["PUT"])
def approve_job(job_id):
    admin, error = get_admin()
    if error:
        return error

    job = db.session.get(Job, job_id)

    if not job:
        return jsonify({"error": "Job not found"}), 404

    job.status = "Active"
    db.session.commit()

    return jsonify({
        "message": "Job approved successfully!"
    })


# ADMIN - REJECT JOB
@app.route("/api/admin/jobs/<int:job_id>/reject", methods=["PUT"])
def reject_job(job_id):
    admin, error = get_admin()
    if error:
        return error

    job = db.session.get(Job, job_id)

    if not job:
        return jsonify({"error": "Job not found"}), 404

    job.status = "Rejected"
    db.session.commit()

    return jsonify({
        "message": "Job rejected successfully!"
    })


# ADMIN - DELETE JOB
@app.route("/api/admin/jobs/<int:job_id>", methods=["DELETE"])
def delete_job(job_id):
    admin, error = get_admin()
    if error:
        return error

    job = db.session.get(Job, job_id)

    if not job:
        return jsonify({"error": "Job not found"}), 404

    Application.query.filter_by(job_id=job.id).delete()

    db.session.delete(job)
    db.session.commit()

    return jsonify({
        "message": "Job and its applications deleted successfully!"
    })


# ADMIN - ALL APPLICATIONS
@app.route("/api/admin/applications", methods=["GET"])
def admin_applications():
    admin, error = get_admin()
    if error:
        return error

    applications = db.session.query(
        Application, User, Job, Company
    ).join(
        User, Application.user_id == User.id
    ).join(
        Job, Application.job_id == Job.id
    ).join(
        Company, Job.company_id == Company.id
    ).order_by(Application.id.desc()).all()

    return jsonify([
        {
            "id": application.id,
            "applicant_name": user.name,
            "email": user.email,
            "job_title": job.title,
            "company_name": company.company_name,
            "status": application.status
        }
        for application, user, job, company in applications
    ])
# HOME PAGE
@app.route("/")
def home():
    return jsonify({
        "message": "Welcome to JobHub!",
        "status": "Backend Running Successfully"
    })


# HEALTH CHECK
@app.route("/api/health")
def health():
    return jsonify({
        "project": "JobHub",
        "backend": "Working"
    })


# DATABASE TABLES CHECK
@app.route("/api/tables")
def tables():
    return jsonify({
        "tables": ["users", "companies", "jobs", "applications"],
        "database": db.engine.dialect.name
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
        return jsonify({
            "error": "Password must be at least 8 characters"
        }), 400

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
        return jsonify({
            "error": "Invalid email or password"
        }), 401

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


# UPDATE USER PROFILE
@app.route("/api/profile", methods=["PUT"])
def update_profile():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"error": "Please login first"}), 401

    user = db.session.get(User, user_id)

    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json(silent=True) or {}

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


# USER LOGOUT
@app.route("/api/logout", methods=["POST"])
def logout():

    session.clear()

    return jsonify({
        "message": "Logout successful"
    })
# RESUME UPLOAD CONFIGURATION
UPLOAD_FOLDER = Path(__file__).resolve().parent / "uploads" / "resumes"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024


# RESUME UPLOAD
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

    if file.stream.read(5) != b"%PDF-":
        return jsonify({"error": "Invalid PDF file"}), 400

    file.stream.seek(0)

    saved_filename = f"user_{user.id}_resume.pdf"
    file.save(UPLOAD_FOLDER / saved_filename)

    user.resume_filename = saved_filename
    db.session.commit()

    return jsonify({
        "message": "Resume uploaded successfully!",
        "filename": saved_filename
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


# GET ACTIVE JOBS
@app.route("/api/jobs", methods=["GET"])
def get_jobs():

    keyword = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()

    query = db.session.query(
        Job, Company.company_name
    ).join(
        Company, Job.company_id == Company.id
    ).filter(
        Job.status == "Active",
        Company.is_verified == True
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

    results = query.order_by(Job.id.desc()).all()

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


# COMPANY POST JOB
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

    if not company.is_verified:
        return jsonify({
            "error": "Your company is not verified by Admin yet."
        }), 403

    data = request.get_json(silent=True) or {}

    title = data.get("title", "").strip()
    category = data.get("category", "").strip()
    location = data.get("location", "").strip()
    description = data.get("description", "").strip()
    salary = data.get("salary", "").strip()
    job_type = data.get("job_type", "").strip()

    if not all([title, category, location, description, job_type]):
        return jsonify({
            "error": "Please fill all required fields"
        }), 400

    job = Job(
        company_id=company.id,
        title=title,
        category=category,
        location=location,
        description=description,
        salary=salary,
        job_type=job_type,
        status="Pending"
    )

    db.session.add(job)
    db.session.commit()

    return jsonify({
        "message": "Job submitted for Admin approval",
        "job_id": job.id,
        "status": job.status
    }), 201


# COMPANY VIEW OWN JOBS
@app.route("/api/company/my-jobs", methods=["GET"])
def company_my_jobs():

    user_id = session.get("user_id")

    if not user_id:
        return jsonify({"error": "Please login first"}), 401

    user = db.session.get(User, user_id)

    if not user or user.role != "company":
        return jsonify({"error": "Company account required"}), 403

    company = Company.query.filter_by(user_id=user.id).first()

    if not company:
        return jsonify({"error": "Company profile not found"}), 404

    jobs = Job.query.filter_by(
        company_id=company.id
    ).order_by(Job.id.desc()).all()

    return jsonify([
        {
            "id": job.id,
            "title": job.title,
            "category": job.category,
            "location": job.location,
            "description": job.description,
            "salary": job.salary,
            "job_type": job.job_type,
            "status": job.status
        }
        for job in jobs
    ])
# CHECK ALL REGISTERED ROUTES
@app.route("/api/routes-check", methods=["GET"])
def routes_check():

    routes = []

    for rule in app.url_map.iter_rules():
        routes.append({
            "route": str(rule),
            "methods": list(rule.methods)
        })

    return jsonify({
        "message": "JobHub routes are working",
        "total_routes": len(routes),
        "routes": routes
    })


# TEST ROUTE
@app.route("/test", methods=["GET"])
def test():

    return jsonify({
        "message": "JobHub is working successfully!"
    })

# TEMPORARY ONE-TIME ADMIN SETUP
@app.route("/api/setup-admin", methods=["POST"])
def setup_admin():

    setup_token = os.getenv("ADMIN_SETUP_TOKEN")
    received_token = request.headers.get("X-Setup-Token", "")

    if not setup_token:
        return jsonify({"error": "Admin setup is disabled"}), 403

    if not secrets.compare_digest(setup_token, received_token):
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not email or len(password) < 12:
        return jsonify({
            "error": "Valid email and password of at least 12 characters required"
        }), 400

    if User.query.filter_by(role="admin").first():
        return jsonify({
            "error": "An admin account already exists"
        }), 409

    if User.query.filter_by(email=email).first():
        return jsonify({
            "error": "This email is already registered"
        }), 409

    admin = User(
        name="JobHub Admin",
        email=email,
        password=generate_password_hash(password),
        role="admin"
    )

    db.session.add(admin)
    db.session.commit()

    return jsonify({
        "message": "Admin account created successfully"
    }), 201
# CREATE DATABASE TABLES
with app.app_context():

    db.create_all()

    print("JobHub Database Created Successfully!")


# RUN APPLICATION LOCALLY
if __name__ == "__main__":

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False,
        use_reloader=False
    )