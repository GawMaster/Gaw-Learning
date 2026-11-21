from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# ----------------------------------------------------------------------
# User & Session Management
# ----------------------------------------------------------------------

class Student(db.Model):
    __tablename__ = 'Students'

    StudentID = db.Column(db.Integer, primary_key=True)
    StudentName = db.Column(db.String(100), nullable=False)
    Password = db.Column(db.String(255), nullable=False)
    Email = db.Column(db.String(120), unique=True, nullable=False)
    Role = db.Column(db.String(50), default='student')
    Created_at = db.Column(db.DateTime, default=datetime.utcnow)
    Updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships with automatic cascade deletion
    downloads = db.relationship('BookDownload', backref='student', lazy=True, cascade="all, delete-orphan")
    chat_sessions = db.relationship('ChatSession', backref='student', lazy=True, cascade="all, delete-orphan")


class ChatSession(db.Model):
    __tablename__ = 'Chat_Session'

    SessionID = db.Column(db.Integer, primary_key=True)
    StudentID = db.Column(db.Integer, db.ForeignKey('Students.StudentID'), nullable=False)
    tokens_used = db.Column(db.Integer, default=0)
    Started_at = db.Column(db.DateTime, default=datetime.utcnow)
    Ended_at = db.Column(db.DateTime, nullable=True)

    messages = db.relationship('ChatMessage', backref='session', lazy=True, cascade="all, delete-orphan")
    
class ChatMessage(db.Model):
    __tablename__ = 'Chat_Message'

    MessageID = db.Column(db.Integer, primary_key=True)
    SessionID = db.Column(db.Integer, db.ForeignKey('Chat_Session.SessionID'), nullable=False)
    Role = db.Column(db.String(20), nullable=False) # e.g. 'user' or 'assistant'
    Content = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)


# ----------------------------------------------------------------------
# Books & RAG Storage
# ----------------------------------------------------------------------

class Book(db.Model):
    __tablename__ = 'Books'

    BookID = db.Column(db.Integer, primary_key=True)
    Title = db.Column(db.String(255), nullable=False)
    ISBN = db.Column(db.String(20), unique=True)
    Author = db.Column(db.String(255))
    Description = db.Column(db.Text)
    
    # Storage Fields (S3 Keys instead of local paths)
    file_path = db.Column(db.String(512), nullable=False)     # S3 object key (e.g., 'books/uuid_filename.pdf')
    file_type = db.Column(db.String(10))                     # 'pdf', 'epub', 'txt'
    cover_image = db.Column(db.String(512))                   # S3 key or URL for cover
    
    # RAG Status Tracking
    is_indexed = db.Column(db.Boolean, default=False)        # Set to True once vectors are ingested
    indexed_at = db.Column(db.DateTime, nullable=True)       # Timestamp of vector completion
    
    # Timestamps
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    downloads = db.relationship('BookDownload', backref='book', lazy=True)
    vector_chunks = db.relationship('VectorChunk', backref='book', lazy=True)
    categories = db.relationship('BookCategory', backref='book', lazy=True)

class BookDownload(db.Model):
    __tablename__ = 'Book_Downloads'

    DownloadNumber = db.Column(db.Integer, primary_key=True)
    StudentID = db.Column(db.Integer, db.ForeignKey('Students.StudentID'), nullable=False)
    BookID = db.Column(db.Integer, db.ForeignKey('Books.BookID'), nullable=False)
    Downloaded_at = db.Column(db.DateTime, default=datetime.utcnow)


class VectorChunk(db.Model):
    __tablename__ = 'Vector_Chunk'

    ChunkID = db.Column(db.Integer, primary_key=True)
    BookID = db.Column(db.Integer, db.ForeignKey('Books.BookID'), nullable=False)
    Text = db.Column(db.Text, nullable=False)
    # Using JSON or TEXT to store vector array/embedding data in MySQL
    Embedding = db.Column(db.JSON, nullable=True) 
    PageNumber = db.Column(db.Integer)


# ----------------------------------------------------------------------
# Categories / Authors
# ----------------------------------------------------------------------

class Category(db.Model):
    __tablename__ = 'Authors'  # Note: Named 'Authors' in your ERD diagram

    CategoryID = db.Column(db.Integer, primary_key=True)
    Category = db.Column(db.String(100), nullable=False)

    # Relationship
    book_categories = db.relationship('BookCategory', backref='category_rel', lazy=True)


class BookCategory(db.Model):
    __tablename__ = 'Book_Category'

    BookID = db.Column(db.Integer, db.ForeignKey('Books.BookID'), primary_key=True)
    Category = db.Column(db.Integer, db.ForeignKey('Authors.CategoryID'), primary_key=True)