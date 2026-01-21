"""
Part 4: REST API with Flask (1:M relationship + full CRUD)
=========================================================
Build a JSON API for database operations (used by React/frontends, mobile apps, etc.)

What You'll Learn:
- REST API concepts (GET, POST, PUT, DELETE)
- JSON responses with jsonify
- API error handling + status codes
- 1:M relationship in SQLAlchemy (Author -> Books)
- Testing APIs with curl or Postman
"""

from flask import Flask, request, jsonify, render_template
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from sqlalchemy.exc import IntegrityError

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///api_demo.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)


# =============================================================================
# MODELS
# =============================================================================

class Author(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(200), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    books = db.relationship(
        'Book',
        back_populates='author',
        cascade='all, delete-orphan',
        lazy=True,
    )

    def to_dict(self, include_books: bool = False):
        data = {
            'id': self.id,
            'name': self.name,
            'email': self.email,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
        if include_books:
            data['books'] = [b.to_dict(include_author=False) for b in self.books]
        return data


class Book(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    year = db.Column(db.Integer)
    isbn = db.Column(db.String(20), unique=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    author_id = db.Column(db.Integer, db.ForeignKey('author.id'), nullable=False)
    author = db.relationship('Author', back_populates='books')

    def to_dict(self, include_author: bool = True):  # Convert model to dictionary for JSON response
        data = {
            'id': self.id,
            'title': self.title,
            'year': self.year,
            'isbn': self.isbn,
            'author_id': self.author_id,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        if include_author:
            data['author'] = self.author.to_dict(include_books=False) if self.author else None
        return data


def json_error(message: str, status_code: int = 400, **extra):
    payload = {'success': False, 'error': message}
    payload.update(extra)
    return jsonify(payload), status_code


def get_json():
    data = request.get_json(silent=True)
    if data is None:
        return None, json_error('Invalid or missing JSON body', 400)
    return data, None


# =============================================================================
# REST API ROUTES
# =============================================================================

@app.route('/api/health', methods=['GET'])
def health():
    return jsonify({'success': True, 'status': 'ok'})


# -----------------------------
# Authors CRUD
# -----------------------------
@app.route('/api/authors', methods=['GET'])
def get_authors():
    authors = Author.query.order_by(Author.id.desc()).all()
    return jsonify({'success': True, 'count': len(authors), 'authors': [a.to_dict() for a in authors]})


@app.route('/api/authors/<int:author_id>', methods=['GET'])
def get_author(author_id):
    author = Author.query.get(author_id)
    if not author:
        return json_error('Author not found', 404)
    include_books = request.args.get('include_books', 'false').lower() in ('1', 'true', 'yes')
    return jsonify({'success': True, 'author': author.to_dict(include_books=include_books)})


@app.route('/api/authors', methods=['POST'])
def create_author():
    data, err = get_json()
    if err:
        return err
    if not data.get('name'):
        return json_error('name is required', 400)

    author = Author(name=data['name'].strip(), email=(data.get('email') or None))
    db.session.add(author)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return json_error('email already exists', 400)

    return jsonify({'success': True, 'message': 'Author created', 'author': author.to_dict()}), 201


@app.route('/api/authors/<int:author_id>', methods=['PUT'])
def update_author(author_id):
    author = Author.query.get(author_id)
    if not author:
        return json_error('Author not found', 404)
    data, err = get_json()
    if err:
        return err

    if 'name' in data:
        author.name = (data['name'] or '').strip()
    if 'email' in data:
        author.email = data['email'] or None

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return json_error('email already exists', 400)
    return jsonify({'success': True, 'message': 'Author updated', 'author': author.to_dict()})


@app.route('/api/authors/<int:author_id>', methods=['DELETE'])
def delete_author(author_id):
    author = Author.query.get(author_id)
    if not author:
        return json_error('Author not found', 404)
    db.session.delete(author)  # cascades to books
    db.session.commit()
    return jsonify({'success': True, 'message': 'Author deleted'})


# -----------------------------
# Books CRUD (flat + nested)
# -----------------------------
@app.route('/api/books', methods=['GET'])
def get_books():
    query = Book.query
    author_id = request.args.get('author_id')
    if author_id:
        try:
            query = query.filter_by(author_id=int(author_id))
        except ValueError:
            return json_error('author_id must be an integer', 400)

    books = query.order_by(Book.id.desc()).all()
    return jsonify({'success': True, 'count': len(books), 'books': [b.to_dict() for b in books]})


@app.route('/api/books/<int:book_id>', methods=['GET'])
def get_book(book_id):
    book = Book.query.get(book_id)
    if not book:
        return json_error('Book not found', 404)
    return jsonify({'success': True, 'book': book.to_dict()})


@app.route('/api/books', methods=['POST'])
def create_book():
    data, err = get_json()
    if err:
        return err
    if not data.get('title'):
        return json_error('title is required', 400)
    if data.get('author_id') is None:
        return json_error('author_id is required', 400)

    author = Author.query.get(data['author_id'])
    if not author:
        return json_error('Author not found for author_id', 404)

    book = Book(
        title=data['title'].strip(),
        year=data.get('year'),
        isbn=data.get('isbn'),
        author_id=author.id,
    )
    db.session.add(book)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return json_error('isbn already exists', 400)

    return jsonify({'success': True, 'message': 'Book created', 'book': book.to_dict()}), 201


@app.route('/api/books/<int:book_id>', methods=['PUT'])
def update_book(book_id):
    book = Book.query.get(book_id)
    if not book:
        return json_error('Book not found', 404)
    data, err = get_json()
    if err:
        return err

    if 'title' in data:
        book.title = (data['title'] or '').strip()
    if 'year' in data:
        book.year = data['year']
    if 'isbn' in data:
        book.isbn = data['isbn'] or None
    if 'author_id' in data:
        author = Author.query.get(data['author_id'])
        if not author:
            return json_error('Author not found for author_id', 404)
        book.author_id = author.id

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return json_error('isbn already exists', 400)

    return jsonify({'success': True, 'message': 'Book updated', 'book': book.to_dict()})


@app.route('/api/books/<int:book_id>', methods=['DELETE'])
def delete_book(book_id):
    book = Book.query.get(book_id)
    if not book:
        return json_error('Book not found', 404)
    db.session.delete(book)
    db.session.commit()
    return jsonify({'success': True, 'message': 'Book deleted'})


@app.route('/api/authors/<int:author_id>/books', methods=['GET'])
def get_author_books(author_id):
    author = Author.query.get(author_id)
    if not author:
        return json_error('Author not found', 404)
    books = Book.query.filter_by(author_id=author_id).order_by(Book.id.desc()).all()
    return jsonify({'success': True, 'count': len(books), 'author': author.to_dict(), 'books': [b.to_dict() for b in books]})


@app.route('/api/authors/<int:author_id>/books', methods=['POST'])
def create_author_book(author_id):
    author = Author.query.get(author_id)
    if not author:
        return json_error('Author not found', 404)
    data, err = get_json()
    if err:
        return err
    if not data.get('title'):
        return json_error('title is required', 400)

    book = Book(
        title=data['title'].strip(),
        year=data.get('year'),
        isbn=data.get('isbn'),
        author_id=author.id,
    )
    db.session.add(book)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return json_error('isbn already exists', 400)
    return jsonify({'success': True, 'message': 'Book created for author', 'book': book.to_dict()}), 201


# =============================================================================
# BONUS: Search and Filter
# =============================================================================

# GET /api/books/search?q=python&author_id=1
@app.route('/api/books/search', methods=['GET'])
def search_books():
    query = Book.query

    # Filter by title (partial match)
    title = request.args.get('q')  # Query parameter: ?q=python
    if title:
        query = query.filter(Book.title.ilike(f'%{title}%'))  # Case-insensitive LIKE

    # Filter by author_id
    author_id = request.args.get('author_id')
    if author_id:
        try:
            query = query.filter_by(author_id=int(author_id))
        except ValueError:
            return json_error('author_id must be an integer', 400)

    # Filter by year
    year = request.args.get('year')
    if year:
        try:
            query = query.filter_by(year=int(year))
        except ValueError:
            return json_error('year must be an integer', 400)

    books = query.all()

    return jsonify({
        'success': True,
        'count': len(books),
        'books': [book.to_dict() for book in books]
    })


# =============================================================================
# SIMPLE WEB PAGE FOR TESTING
# =============================================================================

@app.route('/')
def index():
    return render_template('index.html')


# =============================================================================
# INITIALIZE DATABASE WITH SAMPLE DATA
# =============================================================================

def init_db():
    with app.app_context():
        db.create_all()

        # NOTE: If you previously ran an older version of this project, you may have an
        # existing sqlite DB with the old schema. If you get "no such column" errors,
        # delete the `api_demo.db` file and re-run.

        if Author.query.count() == 0 and Book.query.count() == 0:
            a1 = Author(name='Eric Matthes', email='eric@example.com')
            a2 = Author(name='Miguel Grinberg', email='miguel@example.com')
            a3 = Author(name='Robert C. Martin', email='unclebob@example.com')
            db.session.add_all([a1, a2, a3])
            db.session.flush()

            sample_books = [
                Book(title='Python Crash Course', year=2019, isbn='978-1593279288', author_id=a1.id),
                Book(title='Flask Web Development', year=2018, isbn='978-1491991732', author_id=a2.id),
                Book(title='Clean Code', year=2008, isbn='978-0132350884', author_id=a3.id),
            ]
            db.session.add_all(sample_books)
            db.session.commit()
            print('Sample authors + books added!')


if __name__ == '__main__':
    init_db()
    app.run(debug=True)


# =============================================================================
# REST API CONCEPTS:
# =============================================================================
#
# HTTP Method | CRUD      | Typical Use
# ------------|-----------|---------------------------
# GET         | Read      | Retrieve data
# POST        | Create    | Create new resource
# PUT         | Update    | Update entire resource
# PATCH       | Update    | Update partial resource
# DELETE      | Delete    | Remove resource
#
# =============================================================================
# HTTP STATUS CODES:
# =============================================================================
#
# Code | Meaning
# -----|------------------
# 200  | OK (Success)
# 201  | Created
# 400  | Bad Request (client error)
# 404  | Not Found
# 500  | Internal Server Error
#
# =============================================================================
# KEY FUNCTIONS:
# =============================================================================
#
# jsonify()           - Convert Python dict to JSON response
# request.get_json()  - Get JSON data from request body
# request.args.get()  - Get query parameters (?key=value)
#
# =============================================================================
