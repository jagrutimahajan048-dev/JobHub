
from getpass import getpass
from app import app, db, User
from werkzeug.security import generate_password_hash

with app.app_context():
    email = input("Enter admin email: ").strip().lower()
    password = getpass("Create admin password: ")

    if len(password) < 8:
        print("Password must be at least 8 characters.")
    elif User.query.filter_by(email=email).first():
        print("This email is already registered. Choose another email.")
    else:
        admin = User(
            name="JobHub Admin",
            email=email,
            password=generate_password_hash(password),
            role="admin"
        )
        db.session.add(admin)
        db.session.commit()
        print("Admin account created successfully!")
