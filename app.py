from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash
from config import Config
import boto3
from functools import wraps
from models import db, Student, Book, ChatSession, ChatMessage, BookDownload, VectorChunk, Category, BookCategory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime
from flask_migrate import Migrate
import uuid

def create_app():
    app = Flask(__name__, static_folder='static', template_folder='templates')
    app.config.from_object(Config)

    # Initialize imported extension instances with the app
    db.init_app(app)
    migrate = Migrate(app, db)  # Bind Flask-Migrate using the imported 'db'

    # Initialize S3 Client using App Configuration
    s3_client = boto3.client(
        "s3",
        aws_access_key_id=app.config["AWS_ACCESS_KEY_ID"],
        aws_secret_access_key=app.config["AWS_SECRET_ACCESS_KEY"],
        region_name=app.config["AWS_REGION"]
    )

    def allowed_file(filename):
        return "." in filename and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]


    # ── Auth Decorators ──────────────────────────────────────────────────────────
    def login_required(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not session.get("user_id"):
                return redirect(url_for("login"))
            return f(*args, **kwargs)
        return decorated

    def admin_required(f):
        @wraps(f)
        def decorated(*args, **kwargs):
            if not session.get("user_id"):
                return redirect(url_for("login"))
            if session.get("role") != "admin":
                flash("Admin access required.", "error")
                return redirect(url_for("index"))
            return f(*args, **kwargs)
        return decorated

    # ── Routes ─────────────────────────────────────────────────────────────────

    @app.context_processor
    def inject_now():
        return {"year": datetime.utcnow().year}

    

    @app.route('/')
    @login_required
    def index():
        # 1. Fetch total counts from MySQL
        total_books = Book.query.count()
        total_downloads = BookDownload.query.count()
        total_categories = Category.query.count()
        
        # 2. Fetch the 5 most recently uploaded books
        recent_books = Book.query.order_by(Book.uploaded_at.desc()).limit(5).all()

        return render_template(
            'index.html',
            total_books=total_books,
            total_downloads=total_downloads,
            total_categories=total_categories,
            recent_books=recent_books
        )

    @app.route("/books")
    @login_required
    def books():
        # Fetch all categories for filter buttons
        categories = Category.query.all()
        
        # Optional search / filter handling
        selected_category_id = request.args.get("category_id", type=int)
        query = Book.query
        
        if selected_category_id:
            query = query.filter(Book.CategoryID == selected_category_id)
            
        books_list = query.order_by(Book.Title.asc()).all()
        
        return render_template(
            "books.html",
            books=books_list,
            categories=categories,
            total_count=len(books_list)
        )
    
    @app.route("/books/<int:book_id>")
    @login_required
    def book_detail(book_id):
        return render_template("book_detail.html", book_id=book_id)
    
    @app.route("/about")
    def about():
        return render_template("about.html")

    @app.route("/admin_panel")
    @admin_required
    def admin_panel():
        students = Student.query.order_by(Student.StudentID.desc()).all()
        books = Book.query.order_by(Book.BookID.desc()).all()
        return render_template("admin_panel.html", students=students, books=books)
    
    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            # 1. Normalize email input
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""

            if not email or not password:
                return render_template("login.html", error="Invalid email or password")

            # 2. Query user by normalized email
            student = Student.query.filter_by(Email=email).first()

            # 3. Verify password hash (prevents plain-text matches)
            if student and check_password_hash(student.Password, password):
                # 4. Prevent Session Fixation: Clear existing session before setting new keys
                session.clear()
                
                # 5. Populate secure session variables
                session["user_id"] = student.StudentID
                session["user_name"] = student.StudentName
                session["role"] = student.Role
                session.permanent = True  # Enforces PERMANENT_SESSION_LIFETIME timeout

                return redirect(url_for("index"))

            # 6. Generic error message prevents User Enumeration attacks
            return render_template("login.html", error="Invalid email or password")

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        # Fully invalidate and purge session payload
        session.clear()
        flash("You have been logged out.", "info")
        return redirect(url_for("login"))
    
    @app.route("/register_student", methods=["GET", "POST"])
    @admin_required
    def register_student():
        if request.method == "POST":
            student_name = (request.form.get("student_name") or "").strip()
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            role = request.form.get("role", "student")

            # 1. Input Validation
            if not student_name or not email or not password:
                flash("All fields are required.", "error")
                return redirect(url_for("register_student"))

            # Restrict allowed roles to prevent privilege escalation attacks
            if role not in ["student", "admin"]:
                role = "student"

            # 2. Check for existing user
            existing_student = Student.query.filter_by(Email=email).first()
            if existing_student:
                flash("Email already registered.", "error")
                return redirect(url_for("register_student"))

            # 3. Securely Hash Password (scrypt / pbkdf2)
            hashed_password = generate_password_hash(
                password, 
                method='scrypt'  # Uses scrypt derivation; fallback to 'pbkdf2:sha256' if older Python/OpenSSL
            )

            # 4. Create record with hashed password
            new_student = Student(
                StudentName=student_name,
                Email=email,
                Password=hashed_password,
                Role=role
            )
            
            db.session.add(new_student)
            db.session.commit()

            flash("Student registered successfully!", "success")
            return redirect(url_for("admin_panel"))

        return render_template("register_student.html")

    # ── Edit Student ─────────────────────────────────────────────────────────────
    @app.route("/admin/edit_student/<int:student_id>", methods=["GET", "POST"])
    @admin_required
    def edit_student(student_id):
        student = Student.query.get_or_404(student_id)

        if request.method == "POST":
            student_name = (request.form.get("student_name") or "").strip()
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            role = request.form.get("role", "student")

            if not student_name or not email:
                flash("Name and email are required.", "error")
                return redirect(url_for("edit_student", student_id=student_id))

            # Check if email is taken by another student
            existing_student = Student.query.filter(Student.Email == email, Student.StudentID != student_id).first()
            if existing_student:
                flash("This email is already used by another account.", "error")
                return redirect(url_for("edit_student", student_id=student_id))

            student.StudentName = student_name
            student.Email = email
            
            if password:
                student.Password = generate_password_hash(password, method='scrypt')

            if role in ["student", "admin"]:
                student.Role = role

            db.session.commit()
            flash("Student details updated successfully!", "success")
            return redirect(url_for("admin_panel"))

        return render_template("edit_student.html", student=student)

    @app.route("/admin/create_book", methods=["GET", "POST"])
    @admin_required
    def create_book():
        if request.method == "POST":
            title = (request.form.get("title") or "").strip()
            author = (request.form.get("author") or "").strip()
            isbn = (request.form.get("isbn") or "").strip()
            description = (request.form.get("description") or "").strip()
            file = request.files.get("book_file")

            # Basic validations
            if not title:
                flash("Book title is required.", "error")
                return redirect(url_for("create_book"))

            if not file or file.filename == "":
                flash("Please upload a valid book file.", "error")
                return redirect(url_for("create_book"))

            if not allowed_file(file.filename):
                flash("Invalid file format. Allowed types: PDF, EPUB, TXT.", "error")
                return redirect(url_for("create_book"))

            # Extract file extension and construct unique S3 key
            ext = file.filename.rsplit(".", 1)[1].lower()
            clean_filename = secure_filename(file.filename)
            s3_key = f"books/{uuid.uuid4().hex}_{clean_filename}"

            try:
                # Stream upload file directly to S3 bucket
                s3_client.upload_fileobj(
                    file,
                    app.config["S3_BUCKET_NAME"],
                    s3_key,
                    ExtraArgs={"ContentType": file.content_type}
                )

                # Insert metadata into MySQL Database
                new_book = Book(
                    Title=title,
                    Author=author if author else None,
                    ISBN=isbn if isbn else None,
                    Description=description if description else None,
                    file_path=s3_key,
                    file_type=ext,
                    is_indexed=False
                )
                
                db.session.add(new_book)
                db.session.commit()

                flash("Book created and file successfully uploaded to S3!", "success")
                return redirect(url_for("admin_panel"))

            except Exception as e:
                db.session.rollback()
                flash(f"Upload failed: {str(e)}", "error")
                return redirect(url_for("create_book"))

        return render_template("create_book.html")

    return app

    



if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
