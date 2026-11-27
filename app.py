import os
import uuid
from datetime import datetime, timezone
from functools import wraps

import boto3
from botocore.exceptions import ClientError
from flask import (
    Flask, render_template, request, jsonify, redirect, url_for, 
    session, flash, current_app, send_from_directory
)
from flask_migrate import Migrate
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

from config import Config
from models import (
    db, Student, Book, ChatSession, ChatMessage, 
    BookDownload, VectorChunk, Category, BookCategory
)

# Import RAG Service Module
from rag_indexer import index_book_to_rag, delete_book_from_rag, process_rag_chat


def parse_category_names(raw_categories):
    names = []
    seen = set()
    for value in (raw_categories or "").split(","):
        name = value.strip()
        if not name:
            continue
        if len(name) > 100:
            raise ValueError("Categories must be 100 characters or fewer.")
        normalized_name = name.casefold()
        if normalized_name not in seen:
            names.append(name)
            seen.add(normalized_name)
    return names


def sync_book_categories(book, category_names):
    existing_categories = {
        category.CategoryName.strip().casefold(): category
        for category in Category.query.all()
    }
    links = []

    for name in category_names:
        normalized_name = name.casefold()
        category = existing_categories.get(normalized_name)
        if category is None:
            category = Category(CategoryName=name)
            db.session.add(category)
            db.session.flush()
            existing_categories[normalized_name] = category
        links.append(BookCategory(CategoryID=category.CategoryID))

    book.categories = links


def create_app():
    app = Flask(__name__, static_folder='static', template_folder='templates')
    app.config.from_object(Config)

    # Initialize imported extension instances with the app
    db.init_app(app)
    migrate = Migrate(app, db)

    # Determine Storage Mode (S3 vs Local Fallback)
    USE_S3 = bool(app.config.get("AWS_ACCESS_KEY_ID") and app.config.get("S3_BUCKET_NAME"))
    UPLOAD_FOLDER = app.config.get("UPLOAD_FOLDER", os.path.join(app.root_path, "uploads"))

    # Ensure local upload directories exist
    os.makedirs(os.path.join(UPLOAD_FOLDER, "books"), exist_ok=True)
    os.makedirs(os.path.join(UPLOAD_FOLDER, "covers"), exist_ok=True)

    # Conditional S3 Client Initialization
    if USE_S3:
        s3_client = boto3.client(
            "s3",
            aws_access_key_id=app.config["AWS_ACCESS_KEY_ID"],
            aws_secret_access_key=app.config["AWS_SECRET_ACCESS_KEY"],
            region_name=app.config.get("AWS_REGION", "us-east-1")
        )
    else:
        s3_client = None
        app.logger.info("AWS S3 credentials not found. Running with local storage fallback.")

    # Storage Helper Functions
    def save_file_to_storage(file_obj, key):
        if USE_S3 and s3_client:
            s3_client.upload_fileobj(
                file_obj,
                app.config["S3_BUCKET_NAME"],
                key,
                ExtraArgs={"ContentType": file_obj.content_type}
            )
        else:
            destination = os.path.join(UPLOAD_FOLDER, key)
            os.makedirs(os.path.dirname(destination), exist_ok=True)
            file_obj.save(destination)

    def delete_file_from_storage(key):
        if not key:
            return
        if USE_S3 and s3_client:
            try:
                s3_client.delete_object(Bucket=app.config["S3_BUCKET_NAME"], Key=key)
            except Exception as e:
                app.logger.warning(f"Failed to delete S3 file {key}: {e}")
        else:
            file_path = os.path.join(UPLOAD_FOLDER, key)
            if os.path.exists(file_path):
                try:
                    os.remove(file_path)
                except Exception as e:
                    app.logger.warning(f"Failed to delete local file {file_path}: {e}")

    ALLOWED_EXTENSIONS = {'pdf', 'epub', 'txt'}
    ALLOWED_IMAGE_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}

    def allowed_file(filename):
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

    def allowed_image(filename):
        return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS

    # Local file serving route for fallback mode
    @app.route('/uploads/<path:filename>')
    def uploaded_file(filename):
        return send_from_directory(UPLOAD_FOLDER, filename)

    @app.template_filter('s3_url')
    def s3_url_filter(s3_key, expiration=3600):
        if not s3_key:
            return ''
        if str(s3_key).startswith(('http://', 'https://')):
            return s3_key

        if USE_S3 and s3_client:
            try:
                bucket_name = current_app.config.get("S3_BUCKET_NAME")
                return s3_client.generate_presigned_url(
                    'get_object',
                    Params={'Bucket': bucket_name, 'Key': s3_key},
                    ExpiresIn=expiration
                )
            except Exception as e:
                current_app.logger.error(f"Error generating presigned URL for {s3_key}: {e}")
                return ''
        else:
            return url_for('uploaded_file', filename=s3_key)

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

    # ── AI Chatbot API Endpoints ──────────────────────────────────────────────

    @app.route("/api/chat", methods=["POST"])
    @login_required
    def chat_api():
        """Handles chat messages from the right-sidebar AI Chatbot UI."""
        data = request.json or {}
        user_message = data.get("message", "").strip()
        session_id = data.get("session_id", session.get("user_id"))

        if not user_message:
            return jsonify({"error": "Message is required."}), 400

        try:
            reply = process_rag_chat(
                student_id=session["user_id"],
                session_id=session_id,
                user_message=user_message
            )
            return jsonify({"reply": reply, "session_id": session_id})
        except Exception as e:
            app.logger.error(f"Chat API Error: {e}")
            return jsonify({"error": "Failed to process chat query."}), 500

    @app.route("/api/chat/history/<int:session_id>", methods=["GET"])
    @login_required
    def chat_history_api(session_id):
        """Loads message history when restoring the chat sidebar."""
        messages = ChatMessage.query.filter_by(SessionID=session_id).order_by(ChatMessage.timestamp.asc()).all()
        history = [
            {"role": msg.Role, "content": msg.Content, "time": msg.timestamp.strftime("%H:%M")}
            for msg in messages
        ]
        return jsonify({"history": history})

    # ── Public & Core Routes ───────────────────────────────────────────────────

    @app.route("/")
    @login_required
    def index():
        total_books = Book.query.count()
        total_downloads = BookDownload.query.count()
        total_categories = Category.query.count()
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
        categories = Category.query.order_by(Category.CategoryName.asc()).all()
        selected_category_id = request.args.get("category_id", type=int)
        
        query = Book.query
        if selected_category_id:
            query = query.join(BookCategory).filter(
                BookCategory.CategoryID == selected_category_id
            ).distinct()
            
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
        book = Book.query.get_or_404(book_id)

        try:
            download_name = f"{secure_filename(book.Title)}.{book.file_type or 'pdf'}"

            # Log download record
            download_log = BookDownload(
                StudentID=session["user_id"],
                BookID=book.BookID,
                Downloaded_at=datetime.now(timezone.utc)
            )
            db.session.add(download_log)
            db.session.commit()

            if USE_S3 and s3_client:
                presigned_url = s3_client.generate_presigned_url(
                    "get_object",
                    Params={
                        "Bucket": app.config["S3_BUCKET_NAME"],
                        "Key": book.file_path,
                        "ResponseContentDisposition": f'attachment; filename="{download_name}"'
                    },
                    ExpiresIn=900
                )
                return redirect(presigned_url)
            else:
                return send_from_directory(
                    UPLOAD_FOLDER,
                    book.file_path,
                    as_attachment=True,
                    download_name=download_name
                )

        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Error downloading file {book.file_path}: {e}")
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
        if student_id == session.get("user_id"):
            flash("You cannot delete your own admin account.", "error")
            return redirect(url_for("admin_panel"))

        student = Student.query.get_or_404(student_id)

        try:
            db.session.delete(student)
            db.session.commit()
            flash("Student account deleted successfully.", "success")
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Delete student failed: {e}")
            flash(f"Error removing student account: {str(e)}", "error")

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
            try:
                category_names = parse_category_names(request.form.get("categories"))
            except ValueError as e:
                flash(str(e), "error")
                return redirect(url_for("create_book"))
            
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

            ext = file.filename.rsplit(".", 1)[1].lower()
            clean_filename = secure_filename(file.filename)
            s3_key = f"books/{uuid.uuid4().hex}_{clean_filename}"

            cover_s3_key = None
            if cover and cover.filename != "":
                if not allowed_image(cover.filename):
                    flash("Invalid cover image format. Allowed types: JPG, PNG, WEBP.", "error")
                    return redirect(url_for("create_book"))
                
                clean_cover = secure_filename(cover.filename)
                cover_s3_key = f"covers/{uuid.uuid4().hex}_{clean_cover}"

            try:
                save_file_to_storage(file, s3_key)

                if cover_s3_key:
                    save_file_to_storage(cover, cover_s3_key)

                new_book = Book(
                    Title=title,
                    Author=author if author else None,
                    ISBN=isbn if isbn else None,
                    Description=description if description else None,
                    file_path=s3_key,
                    cover_image=cover_s3_key,
                    file_type=ext,
                    is_indexed=False
                )
                
                sync_book_categories(new_book, category_names)
                db.session.add(new_book)
                db.session.commit()

                # Trigger RAG Ingestion (safely handles local vs S3)
                try:
                    index_book_to_rag(new_book, s3_client, app.config.get("S3_BUCKET_NAME"))
                except Exception as rag_err:
                    app.logger.warning(f"RAG indexing warning: {rag_err}")

                flash("Book created and uploaded successfully!", "success")
                return redirect(url_for("admin_panel"))

            except Exception as e:
                db.session.rollback()
                flash(f"Upload failed: {str(e)}", "error")
                return redirect(url_for("create_book"))

        categories = Category.query.order_by(Category.CategoryName.asc()).all()
        return render_template("create_book.html", categories=categories)

    @app.route("/admin/edit_book/<int:book_id>", methods=["GET", "POST"])
    @admin_required
    def edit_book(book_id):
        book = Book.query.get_or_404(book_id)

        if request.method == "POST":
            title = (request.form.get("title") or "").strip()
            author = (request.form.get("author") or "").strip()
            isbn = (request.form.get("isbn") or "").strip()
            description = (request.form.get("description") or "").strip()
            try:
                category_names = parse_category_names(request.form.get("categories"))
            except ValueError as e:
                flash(str(e), "error")
                return redirect(url_for("edit_book", book_id=book_id))
            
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
                sync_book_categories(book, category_names)

                if file and file.filename != "":
                    if not allowed_file(file.filename):
                        flash("Invalid replacement document format.", "error")
                        return redirect(url_for("edit_book", book_id=book_id))

                    ext = file.filename.rsplit(".", 1)[1].lower()
                    clean_filename = secure_filename(file.filename)
                    new_s3_key = f"books/{uuid.uuid4().hex}_{clean_filename}"

                    save_file_to_storage(file, new_s3_key)
                    delete_file_from_storage(book.file_path)

                    delete_book_from_rag(book.BookID)

                    book.file_path = new_s3_key
                    book.file_type = ext
                    book.is_indexed = False

                    db.session.commit()
                    try:
                        index_book_to_rag(book, s3_client, app.config.get("S3_BUCKET_NAME"))
                    except Exception as rag_err:
                        app.logger.warning(f"RAG re-indexing warning: {rag_err}")

                if cover and cover.filename != "":
                    if not allowed_image(cover.filename):
                        flash("Invalid replacement image format.", "error")
                        return redirect(url_for("edit_book", book_id=book_id))

                    clean_cover = secure_filename(cover.filename)
                    new_cover_key = f"covers/{uuid.uuid4().hex}_{clean_cover}"

                    save_file_to_storage(cover, new_cover_key)
                    delete_file_from_storage(book.cover_image)

                    book.cover_image = new_cover_key

                db.session.commit()
                flash("Book updated successfully!", "success")
                return redirect(url_for("admin_panel"))

            except Exception as e:
                db.session.rollback()
                flash(f"Failed to update book: {str(e)}", "error")
                return redirect(url_for("edit_book", book_id=book_id))

        category_names = ", ".join(
            link.category.CategoryName for link in book.categories
        )
        categories = Category.query.order_by(Category.CategoryName.asc()).all()
        return render_template(
            "edit_book.html",
            book=book,
            category_names=category_names,
            categories=categories
        )

    @app.route("/admin/delete_book/<int:book_id>", methods=["POST"])
    @admin_required
    def delete_book(book_id):
        book = Book.query.get_or_404(book_id)

        try:
            delete_file_from_storage(book.file_path)
            delete_file_from_storage(book.cover_image)

            delete_book_from_rag(book.BookID)

            db.session.delete(book)
            db.session.commit()
            
            flash("Book, storage files, and AI vector indexes deleted successfully.", "success")
        except Exception as e:
            db.session.rollback()
            app.logger.error(f"Delete failed: {e}")
            flash(f"Error removing book: {str(e)}", "error")

        return redirect(url_for("admin_panel"))

    return app


if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)