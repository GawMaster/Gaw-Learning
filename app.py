from flask import Flask, render_template, request, jsonify, redirect, url_for, session, flash, current_app
from config import Config
import boto3
from functools import wraps
from models import db, Student, Book, ChatSession, ChatMessage, BookDownload, VectorChunk, Category, BookCategory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime, timezone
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

    ALLOWED_EXTENSIONS = {'pdf', 'epub', 'txt'}
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

    def allowed_file(filename):
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

    def allowed_image(filename):
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS
    
    def generate_presigned_url(s3_key, expiration=3600):
        """Generates a temporary presigned URL for an S3 object."""
        if not s3_key:
            return None
        try:
            return s3_client.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": current_app.config["S3_BUCKET_NAME"],
                    "Key": s3_key
                },
                ExpiresIn=expiration
            )
        except ClientError as e:
            current_app.logger.error(f"S3 presigned URL error for {s3_key}: {e}")
            return None

    @app.template_filter('s3_url')
    def s3_url_filter(s3_key, expiration=3600):
        if not s3_key:
            return ''
        
        # If key is already a full HTTPS URL
        if str(s3_key).startswith(('http://', 'https://')):
            return s3_key

        try:
            # Pull the actual bucket name from Flask configuration
            bucket_name = current_app.config.get("S3_BUCKET_NAME")
            
            url = s3_client.generate_presigned_url(
                'get_object',
                Params={
                    'Bucket': bucket_name,  # Uses your real bucket name
                    'Key': s3_key
                },
                ExpiresIn=expiration
            )
            return url
        except Exception as e:
            current_app.logger.error(f"Error generating presigned URL for {s3_key}: {e}")
            return ''

    @app.context_processor
    def inject_now():
        return {"year": datetime.now(timezone.utc).year}
        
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

   # ── Public & Core Routes ───────────────────────────────────────────────────

    @app.route("/")
    @login_required
    def index():
        total_books = Book.query.count()
        total_downloads = BookDownload.query.count()
        total_categories = Category.query.count()
        
        # Matches the 'uploaded_at' column in your MySQL schema
        recent_books = Book.query.order_by(Book.uploaded_at.desc()).limit(5).all()

        return render_template(
            "index.html",
            total_books=total_books,
            total_downloads=total_downloads,
            total_categories=total_categories,
            recent_books=recent_books
        )

    @app.route("/books")
    @login_required
    def books():
        categories = Category.query.all()
        selected_category_id = request.args.get("category_id", type=int)
        
        query = Book.query
        if selected_category_id:
            query = query.filter(Book.CategoryID == selected_category_id)
            
        books_list = query.order_by(Book.Title.asc()).all()
        
        return render_template(
            "books.html",
            books=books_list,
            categories=categories,
            selected_category_id=selected_category_id,
            total_count=len(books_list)
        )

    @app.route("/books/<int:book_id>")
    @login_required
    def book_detail(book_id):
        book = Book.query.get_or_404(book_id)
        return render_template("book_detail.html", book=book)

    @app.route("/books/download/<int:book_id>")
    @login_required
    def download_book(book_id):
        """Generates a secure temporary presigned URL for downloading S3 files."""
        book = Book.query.get_or_404(book_id)

        try:
            # Determine clean download filename and file extension
            download_name = f"{secure_filename(book.Title)}.{book.file_type or 'pdf'}"

            # Generate temporary download link (valid for 15 minutes)
            presigned_url = s3_client.generate_presigned_url(
                "get_object",
                Params={
                    "Bucket": app.config["S3_BUCKET_NAME"],
                    "Key": book.file_path,
                    "ResponseContentDisposition": f'attachment; filename="{download_name}"'
                },
                ExpiresIn=900
            )

            # Record download metric in MySQL
            download_log = BookDownload(
                StudentID=session["user_id"],
                BookID=book.BookID,
                DownloadedAt=datetime.now(timezone.utc)
            )
            db.session.add(download_log)
            db.session.commit()

            return redirect(presigned_url)

        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error generating download presigned URL: {e}")
            flash("Unable to download the file right now. Please try again later.", "error")
            return redirect(url_for("book_detail", book_id=book_id))

    @app.route("/about")
    def about():
        return render_template("about.html")

    # ── Auth Routes ─────────────────────────────────────────────────────────────

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""

            if not email or not password:
                return render_template("login.html", error="Invalid email or password")

            student = Student.query.filter_by(Email=email).first()

            if student and check_password_hash(student.Password, password):
                session.clear()
                session["user_id"] = student.StudentID
                session["user_name"] = student.StudentName
                session["role"] = student.Role
                session.permanent = True

                return redirect(url_for("index"))

            return render_template("login.html", error="Invalid email or password")

        return render_template("login.html")

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out.", "info")
        return redirect(url_for("login"))

    # ── Admin Panel & Student Management ────────────────────────────────────────

    @app.route("/admin_panel")
    @admin_required
    def admin_panel():
        students = Student.query.order_by(Student.StudentID.desc()).all()
        books = Book.query.order_by(Book.BookID.desc()).all()
        return render_template("admin_panel.html", students=students, books=books)

    @app.route("/register_student", methods=["GET", "POST"])
    @admin_required
    def register_student():
        if request.method == "POST":
            student_name = (request.form.get("student_name") or "").strip()
            email = (request.form.get("email") or "").strip().lower()
            password = request.form.get("password") or ""
            role = request.form.get("role", "student")

            if not student_name or not email or not password:
                flash("All fields are required.", "error")
                return redirect(url_for("register_student"))

            if role not in ["student", "admin"]:
                role = "student"

            existing_student = Student.query.filter_by(Email=email).first()
            if existing_student:
                flash("Email already registered.", "error")
                return redirect(url_for("register_student"))

            hashed_password = generate_password_hash(password, method='scrypt')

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

    @app.route("/admin/delete_student/<int:student_id>", methods=["POST"])
    @admin_required
    def delete_student(student_id):
        """Deletes a student account. Prevents admins from self-deleting."""
        if student_id == session.get("user_id"):
            flash("You cannot delete your own admin account.", "error")
            return redirect(url_for("admin_panel"))

        student = Student.query.get_or_404(student_id)
        db.session.delete(student)
        db.session.commit()
        
        flash("Student account deleted successfully.", "success")
        return redirect(url_for("admin_panel"))

   # ── Admin Book Management (Create, Edit, Delete) ────────────────────────────

    @app.route("/admin/create_book", methods=["GET", "POST"])
    @admin_required
    def create_book():
        if request.method == "POST":
            title = (request.form.get("title") or "").strip()
            author = (request.form.get("author") or "").strip()
            isbn = (request.form.get("isbn") or "").strip()
            description = (request.form.get("description") or "").strip()
            
            file = request.files.get("book_file")
            cover = request.files.get("cover_image")

            if not title:
                flash("Book title is required.", "error")
                return redirect(url_for("create_book"))

            if not file or file.filename == "":
                flash("Please upload a valid book file.", "error")
                return redirect(url_for("create_book"))

            if not allowed_file(file.filename):
                flash("Invalid file format. Allowed types: PDF, EPUB, TXT.", "error")
                return redirect(url_for("create_book"))

            # Process main document upload
            ext = file.filename.rsplit(".", 1)[1].lower()
            clean_filename = secure_filename(file.filename)
            s3_key = f"books/{uuid.uuid4().hex}_{clean_filename}"

            # Process optional cover image upload
            cover_s3_key = None
            if cover and cover.filename != "":
                if not allowed_image(cover.filename):
                    flash("Invalid cover image format. Allowed types: JPG, PNG, WEBP.", "error")
                    return redirect(url_for("create_book"))
                
                clean_cover = secure_filename(cover.filename)
                cover_s3_key = f"covers/{uuid.uuid4().hex}_{clean_cover}"

            try:
                # 1. Upload main document to S3
                s3_client.upload_fileobj(
                    file,
                    app.config["S3_BUCKET_NAME"],
                    s3_key,
                    ExtraArgs={"ContentType": file.content_type}
                )

                # 2. Upload cover image to S3 if provided
                if cover_s3_key:
                    s3_client.upload_fileobj(
                        cover,
                        app.config["S3_BUCKET_NAME"],
                        cover_s3_key,
                        ExtraArgs={"ContentType": cover.content_type}
                    )

                new_book = Book(
                    Title=title,
                    Author=author if author else None,
                    ISBN=isbn if isbn else None,
                    Description=description if description else None,
                    file_path=s3_key,
                    cover_image=cover_s3_key,  # Column matches schema
                    file_type=ext,
                    is_indexed=False
                )
                
                db.session.add(new_book)
                db.session.commit()

                flash("Book created and uploaded successfully!", "success")
                return redirect(url_for("admin_panel"))

            except Exception as e:
                db.session.rollback()
                flash(f"Upload failed: {str(e)}", "error")
                return redirect(url_for("create_book"))

        return render_template("create_book.html")


    @app.route("/admin/edit_book/<int:book_id>", methods=["GET", "POST"])
    @admin_required
    def edit_book(book_id):
        """Updates book metadata and optionally replaces document file and cover image on AWS S3."""
        book = Book.query.get_or_404(book_id)

        if request.method == "POST":
            title = (request.form.get("title") or "").strip()
            author = (request.form.get("author") or "").strip()
            isbn = (request.form.get("isbn") or "").strip()
            description = (request.form.get("description") or "").strip()
            
            file = request.files.get("book_file")
            cover = request.files.get("cover_image")

            if not title:
                flash("Book title is required.", "error")
                return redirect(url_for("edit_book", book_id=book_id))

            book.Title = title
            book.Author = author if author else None
            book.ISBN = isbn if isbn else None
            book.Description = description if description else None

            try:
                # Handle document file replacement
                if file and file.filename != "":
                    if not allowed_file(file.filename):
                        flash("Invalid replacement document format.", "error")
                        return redirect(url_for("edit_book", book_id=book_id))

                    ext = file.filename.rsplit(".", 1)[1].lower()
                    clean_filename = secure_filename(file.filename)
                    new_s3_key = f"books/{uuid.uuid4().hex}_{clean_filename}"

                    # Upload new file
                    s3_client.upload_fileobj(
                        file,
                        app.config["S3_BUCKET_NAME"],
                        new_s3_key,
                        ExtraArgs={"ContentType": file.content_type}
                    )

                    # Delete old file from S3
                    if book.file_path:
                        try:
                            s3_client.delete_object(
                                Bucket=app.config["S3_BUCKET_NAME"],
                                Key=book.file_path
                            )
                        except Exception as delete_err:
                            app.logger.warning(f"Could not delete old S3 file {book.file_path}: {delete_err}")

                    book.file_path = new_s3_key
                    book.file_type = ext
                    book.is_indexed = False  # Reset index flag so RAG re-indexes the new document

                # Handle cover image replacement
                if cover and cover.filename != "":
                    if not allowed_image(cover.filename):
                        flash("Invalid replacement image format.", "error")
                        return redirect(url_for("edit_book", book_id=book_id))

                    clean_cover = secure_filename(cover.filename)
                    new_cover_key = f"covers/{uuid.uuid4().hex}_{clean_cover}"

                    # Upload new cover
                    s3_client.upload_fileobj(
                        cover,
                        app.config["S3_BUCKET_NAME"],
                        new_cover_key,
                        ExtraArgs={"ContentType": cover.content_type}
                    )

                    # Delete old cover from S3
                    if book.cover_image:
                        try:
                            s3_client.delete_object(
                                Bucket=app.config["S3_BUCKET_NAME"],
                                Key=book.cover_image
                            )
                        except Exception as delete_err:
                            app.logger.warning(f"Could not delete old cover S3 file {book.cover_image}: {delete_err}")

                    book.cover_image = new_cover_key

                db.session.commit()
                flash("Book updated successfully!", "success")
                return redirect(url_for("admin_panel"))

            except Exception as e:
                db.session.rollback()
                flash(f"Failed to update book on S3: {str(e)}", "error")
                return redirect(url_for("edit_book", book_id=book_id))

        return render_template("edit_book.html", book=book)


    @app.route("/admin/delete_book/<int:book_id>", methods=["POST"])
    @admin_required
    def delete_book(book_id):
        """Removes book metadata from MySQL and deletes document and cover image from AWS S3."""
        book = Book.query.get_or_404(book_id)

        try:
            # 1. Delete document object from AWS S3
            if book.file_path:
                try:
                    s3_client.delete_object(
                        Bucket=app.config["S3_BUCKET_NAME"],
                        Key=book.file_path
                    )
                except Exception as e:
                    app.logger.warning(f"Failed to delete document from S3: {e}")

            # 2. Delete cover image object from AWS S3
            if book.cover_image:
                try:
                    s3_client.delete_object(
                        Bucket=app.config["S3_BUCKET_NAME"],
                        Key=book.cover_image
                    )
                except Exception as e:
                    app.logger.warning(f"Failed to delete cover image from S3: {e}")

            # 3. Remove DB record
            db.session.delete(book)
            db.session.commit()
            
            flash("Book and associated S3 files deleted successfully.", "success")
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Delete failed: {e}")
            flash(f"Error removing book: {str(e)}", "error")

        return redirect(url_for("admin_panel"))
    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)