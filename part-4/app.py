"""
Part 4: REST API with Flask + MongoDB (1:M relationship + full CRUD)
=====================================================================
Build a JSON API for database operations (used by React/frontends, mobile apps, etc.)

What You'll Learn:
- REST API concepts (GET, POST, PUT, DELETE)
- JSON responses with jsonify
- API error handling + status codes
- 1:M relationship in MongoDB (Author -> Books)
- Testing APIs with curl or Postman
"""

from flask import Flask, request, jsonify, render_template
from flask_pymongo import PyMongo
from bson import ObjectId
from bson.errors import InvalidId
from datetime import datetime

app = Flask(__name__)
app.config['MONGO_URI'] = 'mongodb://localhost:27017/api_demo'

mongo = PyMongo(app)


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def serialize_doc(doc):
    """Convert MongoDB document to JSON-serializable dict."""
    if doc is None:
        return None
    doc['id'] = str(doc.pop('_id'))
    if 'created_at' in doc and doc['created_at']:
        doc['created_at'] = doc['created_at'].isoformat()
    if 'author_id' in doc and doc['author_id']:
        doc['author_id'] = str(doc['author_id'])
    return doc


def author_to_dict(author, include_books=False):
    """Convert author document to dict."""
    if author is None:
        return None
    data = serialize_doc(author.copy())
    if include_books:
        books = list(mongo.db.books.find({'author_id': ObjectId(data['id'])}))
        data['books'] = [book_to_dict(b, include_author=False) for b in books]
    return data


def book_to_dict(book, include_author=True):
    """Convert book document to dict."""
    if book is None:
        return None
    data = serialize_doc(book.copy())
    if include_author and 'author_id' in book:
        author = mongo.db.authors.find_one({'_id': ObjectId(book['author_id'])})
        data['author'] = author_to_dict(author, include_books=False) if author else None
    return data


def parse_object_id(id_str):
    """Parse string to ObjectId, return None if invalid."""
    try:
        return ObjectId(id_str)
    except (InvalidId, TypeError):
        return None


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
    authors = list(mongo.db.authors.find().sort('_id', -1))
    return jsonify({
        'success': True,
        'count': len(authors),
        'authors': [author_to_dict(a) for a in authors]
    })


@app.route('/api/authors/<author_id>', methods=['GET'])
def get_author(author_id):
    oid = parse_object_id(author_id)
    if not oid:
        return json_error('Invalid author ID format', 400)
    
    author = mongo.db.authors.find_one({'_id': oid})
    if not author:
        return json_error('Author not found', 404)
    
    include_books = request.args.get('include_books', 'false').lower() in ('1', 'true', 'yes')
    return jsonify({'success': True, 'author': author_to_dict(author, include_books=include_books)})


@app.route('/api/authors', methods=['POST'])
def create_author():
    data, err = get_json()
    if err:
        return err
    if not data.get('name'):
        return json_error('name is required', 400)

    email = data.get('email')
    if email:
        existing = mongo.db.authors.find_one({'email': email})
        if existing:
            return json_error('email already exists', 400)

    author_doc = {
        'name': data['name'].strip(),
        'email': email,
        'created_at': datetime.utcnow()
    }
    result = mongo.db.authors.insert_one(author_doc)
    author_doc['_id'] = result.inserted_id

    return jsonify({
        'success': True,
        'message': 'Author created',
        'author': author_to_dict(author_doc)
    }), 201


@app.route('/api/authors/<author_id>', methods=['PUT'])
def update_author(author_id):
    oid = parse_object_id(author_id)
    if not oid:
        return json_error('Invalid author ID format', 400)
    
    author = mongo.db.authors.find_one({'_id': oid})
    if not author:
        return json_error('Author not found', 404)
    
    data, err = get_json()
    if err:
        return err

    update_fields = {}
    if 'name' in data:
        update_fields['name'] = (data['name'] or '').strip()
    if 'email' in data:
        new_email = data['email'] or None
        if new_email and new_email != author.get('email'):
            existing = mongo.db.authors.find_one({'email': new_email, '_id': {'$ne': oid}})
            if existing:
                return json_error('email already exists', 400)
        update_fields['email'] = new_email

    if update_fields:
        mongo.db.authors.update_one({'_id': oid}, {'$set': update_fields})
    
    updated_author = mongo.db.authors.find_one({'_id': oid})
    return jsonify({'success': True, 'message': 'Author updated', 'author': author_to_dict(updated_author)})


@app.route('/api/authors/<author_id>', methods=['DELETE'])
def delete_author(author_id):
    oid = parse_object_id(author_id)
    if not oid:
        return json_error('Invalid author ID format', 400)
    
    author = mongo.db.authors.find_one({'_id': oid})
    if not author:
        return json_error('Author not found', 404)
    
    # Delete author and cascade to books
    mongo.db.books.delete_many({'author_id': oid})
    mongo.db.authors.delete_one({'_id': oid})
    
    return jsonify({'success': True, 'message': 'Author deleted'})


# -----------------------------
# Books CRUD (flat + nested)
# -----------------------------
@app.route('/api/books', methods=['GET'])
def get_books():
    query = {}
    author_id = request.args.get('author_id')
    if author_id:
        oid = parse_object_id(author_id)
        if not oid:
            return json_error('author_id must be a valid ID', 400)
        query['author_id'] = oid

    books = list(mongo.db.books.find(query).sort('_id', -1))
    return jsonify({
        'success': True,
        'count': len(books),
        'books': [book_to_dict(b) for b in books]
    })


@app.route('/api/books/<book_id>', methods=['GET'])
def get_book(book_id):
    oid = parse_object_id(book_id)
    if not oid:
        return json_error('Invalid book ID format', 400)
    
    book = mongo.db.books.find_one({'_id': oid})
    if not book:
        return json_error('Book not found', 404)
    
    return jsonify({'success': True, 'book': book_to_dict(book)})


@app.route('/api/books', methods=['POST'])
def create_book():
    data, err = get_json()
    if err:
        return err
    if not data.get('title'):
        return json_error('title is required', 400)
    if not data.get('author_id'):
        return json_error('author_id is required', 400)

    author_oid = parse_object_id(data['author_id'])
    if not author_oid:
        return json_error('Invalid author_id format', 400)
    
    author = mongo.db.authors.find_one({'_id': author_oid})
    if not author:
        return json_error('Author not found for author_id', 404)

    isbn = data.get('isbn')
    if isbn:
        existing = mongo.db.books.find_one({'isbn': isbn})
        if existing:
            return json_error('isbn already exists', 400)

    book_doc = {
        'title': data['title'].strip(),
        'year': data.get('year'),
        'isbn': isbn,
        'author_id': author_oid,
        'created_at': datetime.utcnow()
    }
    result = mongo.db.books.insert_one(book_doc)
    book_doc['_id'] = result.inserted_id

    return jsonify({
        'success': True,
        'message': 'Book created',
        'book': book_to_dict(book_doc)
    }), 201


@app.route('/api/books/<book_id>', methods=['PUT'])
def update_book(book_id):
    oid = parse_object_id(book_id)
    if not oid:
        return json_error('Invalid book ID format', 400)
    
    book = mongo.db.books.find_one({'_id': oid})
    if not book:
        return json_error('Book not found', 404)
    
    data, err = get_json()
    if err:
        return err

    update_fields = {}
    if 'title' in data:
        update_fields['title'] = (data['title'] or '').strip()
    if 'year' in data:
        update_fields['year'] = data['year']
    if 'isbn' in data:
        new_isbn = data['isbn'] or None
        if new_isbn and new_isbn != book.get('isbn'):
            existing = mongo.db.books.find_one({'isbn': new_isbn, '_id': {'$ne': oid}})
            if existing:
                return json_error('isbn already exists', 400)
        update_fields['isbn'] = new_isbn
    if 'author_id' in data:
        author_oid = parse_object_id(data['author_id'])
        if not author_oid:
            return json_error('Invalid author_id format', 400)
        author = mongo.db.authors.find_one({'_id': author_oid})
        if not author:
            return json_error('Author not found for author_id', 404)
        update_fields['author_id'] = author_oid

    if update_fields:
        mongo.db.books.update_one({'_id': oid}, {'$set': update_fields})
    
    updated_book = mongo.db.books.find_one({'_id': oid})
    return jsonify({'success': True, 'message': 'Book updated', 'book': book_to_dict(updated_book)})


@app.route('/api/books/<book_id>', methods=['DELETE'])
def delete_book(book_id):
    oid = parse_object_id(book_id)
    if not oid:
        return json_error('Invalid book ID format', 400)
    
    book = mongo.db.books.find_one({'_id': oid})
    if not book:
        return json_error('Book not found', 404)
    
    mongo.db.books.delete_one({'_id': oid})
    return jsonify({'success': True, 'message': 'Book deleted'})


@app.route('/api/authors/<author_id>/books', methods=['GET'])
def get_author_books(author_id):
    oid = parse_object_id(author_id)
    if not oid:
        return json_error('Invalid author ID format', 400)
    
    author = mongo.db.authors.find_one({'_id': oid})
    if not author:
        return json_error('Author not found', 404)
    
    books = list(mongo.db.books.find({'author_id': oid}).sort('_id', -1))
    return jsonify({
        'success': True,
        'count': len(books),
        'author': author_to_dict(author),
        'books': [book_to_dict(b, include_author=False) for b in books]
    })


@app.route('/api/authors/<author_id>/books', methods=['POST'])
def create_author_book(author_id):
    oid = parse_object_id(author_id)
    if not oid:
        return json_error('Invalid author ID format', 400)
    
    author = mongo.db.authors.find_one({'_id': oid})
    if not author:
        return json_error('Author not found', 404)
    
    data, err = get_json()
    if err:
        return err
    if not data.get('title'):
        return json_error('title is required', 400)

    isbn = data.get('isbn')
    if isbn:
        existing = mongo.db.books.find_one({'isbn': isbn})
        if existing:
            return json_error('isbn already exists', 400)

    book_doc = {
        'title': data['title'].strip(),
        'year': data.get('year'),
        'isbn': isbn,
        'author_id': oid,
        'created_at': datetime.utcnow()
    }
    result = mongo.db.books.insert_one(book_doc)
    book_doc['_id'] = result.inserted_id

    return jsonify({
        'success': True,
        'message': 'Book created for author',
        'book': book_to_dict(book_doc)
    }), 201


# =============================================================================
# BONUS: Search and Filter
# =============================================================================

# GET /api/books/search?q=python&author_id=...
@app.route('/api/books/search', methods=['GET'])
def search_books():
    query = {}

    # Filter by title (partial match, case-insensitive)
    title = request.args.get('q')
    if title:
        query['title'] = {'$regex': title, '$options': 'i'}

    # Filter by author_id
    author_id = request.args.get('author_id')
    if author_id:
        oid = parse_object_id(author_id)
        if not oid:
            return json_error('author_id must be a valid ID', 400)
        query['author_id'] = oid

    # Filter by year
    year = request.args.get('year')
    if year:
        try:
            query['year'] = int(year)
        except ValueError:
            return json_error('year must be an integer', 400)

    books = list(mongo.db.books.find(query))
    return jsonify({
        'success': True,
        'count': len(books),
        'books': [book_to_dict(b) for b in books]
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
        # Check if data already exists
        if mongo.db.authors.count_documents({}) == 0 and mongo.db.books.count_documents({}) == 0:
            # Create sample authors
            a1 = {
                'name': 'Eric Matthes',
                'email': 'eric@example.com',
                'created_at': datetime.utcnow()
            }
            a2 = {
                'name': 'Miguel Grinberg',
                'email': 'miguel@example.com',
                'created_at': datetime.utcnow()
            }
            a3 = {
                'name': 'Robert C. Martin',
                'email': 'unclebob@example.com',
                'created_at': datetime.utcnow()
            }
            
            result = mongo.db.authors.insert_many([a1, a2, a3])
            author_ids = result.inserted_ids

            # Create sample books
            sample_books = [
                {
                    'title': 'Python Crash Course',
                    'year': 2019,
                    'isbn': '978-1593279288',
                    'author_id': author_ids[0],
                    'created_at': datetime.utcnow()
                },
                {
                    'title': 'Flask Web Development',
                    'year': 2018,
                    'isbn': '978-1491991732',
                    'author_id': author_ids[1],
                    'created_at': datetime.utcnow()
                },
                {
                    'title': 'Clean Code',
                    'year': 2008,
                    'isbn': '978-0132350884',
                    'author_id': author_ids[2],
                    'created_at': datetime.utcnow()
                },
            ]
            mongo.db.books.insert_many(sample_books)
            print('Sample authors + books added to MongoDB!')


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
# KEY FUNCTIONS (MongoDB/PyMongo):
# =============================================================================
#
# mongo.db.collection.find()        - Query multiple documents
# mongo.db.collection.find_one()    - Query single document
# mongo.db.collection.insert_one()  - Insert one document
# mongo.db.collection.update_one()  - Update one document
# mongo.db.collection.delete_one()  - Delete one document
# ObjectId()                        - MongoDB document ID type
#
# =============================================================================
