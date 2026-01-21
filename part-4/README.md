# Part 4: REST API with Flask

## One-Line Summary
REST API with Flask + SQLAlchemy for database operations (JSON responses) with a **1:M relationship**: **Author → Books**

## What You'll Learn
- REST API concepts (GET, POST, PUT, DELETE)
- JSON responses with `jsonify()`
- API error handling and status codes
- Query parameters for filtering
- Testing APIs with **curl** and **Postman**
- Connecting from **JavaScript fetch()** (React-ready)

## Prerequisites
- Complete part-3 (Flask-SQLAlchemy)

## How to Run
```bash
cd part-4
python -m pip install -r requirements.txt
python app.py
```

Open:
- Browser UI: `http://localhost:5000/`
- Health check: `http://localhost:5000/api/health`

### If you get DB schema errors
If you previously ran an older version of this project (book-only schema), delete the sqlite file and restart:
- Delete `api_demo.db`
- Re-run `python app.py`

## REST API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/health` | Health check |
| GET | `/api/authors` | List authors |
| GET | `/api/authors/<id>?include_books=true` | Get one author (+ optional books) |
| POST | `/api/authors` | Create author |
| PUT | `/api/authors/<id>` | Update author |
| DELETE | `/api/authors/<id>` | Delete author (cascades to books) |
| GET | `/api/books` | List books (supports `?author_id=<id>`) |
| GET | `/api/books/<id>` | Get one book |
| POST | `/api/books` | Create book (requires `author_id`) |
| PUT | `/api/books/<id>` | Update book (supports moving `author_id`) |
| DELETE | `/api/books/<id>` | Delete book |
| GET | `/api/authors/<id>/books` | List books for an author |
| POST | `/api/authors/<id>/books` | Create book for an author |
| GET | `/api/books/search?q=<title>&author_id=<id>&year=<year>` | Search books |

## HTTP Status Codes

| Code | Meaning | When Used |
|------|---------|-----------|
| 200 | OK | Successful GET, PUT, DELETE |
| 201 | Created | Successful POST |
| 400 | Bad Request | Invalid data |
| 404 | Not Found | Resource doesn't exist |

## Curl Testing (Windows PowerShell-friendly)
PowerShell’s `curl` is sometimes an alias. Use `curl.exe` explicitly:

```bash
# Health
curl.exe http://localhost:5000/api/health

# 1) Create an author
curl.exe -X POST http://localhost:5000/api/authors -H "Content-Type: application/json" -d "{\"name\":\"Ada Lovelace\",\"email\":\"ada@example.com\"}"

# 2) List authors (copy an id)
curl.exe http://localhost:5000/api/authors

# 3) Create a book (replace author_id)
curl.exe -X POST http://localhost:5000/api/books -H "Content-Type: application/json" -d "{\"title\":\"Computing 101\",\"year\":1843,\"author_id\":1}"

# 4) List books
curl.exe http://localhost:5000/api/books

# 5) Update a book (replace book id)
curl.exe -X PUT http://localhost:5000/api/books/1 -H "Content-Type: application/json" -d "{\"year\":2026}"

# 6) Delete a book
curl.exe -X DELETE http://localhost:5000/api/books/1

# 7) Nested: list books for an author
curl.exe http://localhost:5000/api/authors/1/books
```

## Postman Setup (Quick)
- **Base URL**: `http://localhost:5000`
- **Headers**: add `Content-Type: application/json` for POST/PUT

Suggested requests:
- **GET** `/api/health`
- **POST** `/api/authors`

Body:
```json
{ "name": "Ada Lovelace", "email": "ada@example.com" }
```

- **POST** `/api/books`

Body:
```json
{ "title": "Computing 101", "year": 1843, "author_id": 1 }
```

- **PUT** `/api/books/1`

Body:
```json
{ "year": 2026 }
```

## HTML Templates + JS Connection
Open `http://localhost:5000/` and use the buttons/forms. This page uses **fetch()** to call your API, which matches how React will call it.

## Key Concepts

### JSON Response
```python
return jsonify({
    'success': True,
    'data': {...}
}), 200  # Status code
```

### Getting Request Data
```python
# JSON body (POST/PUT)
data = request.get_json()

# Query parameters (?key=value)
value = request.args.get('key')
```

### Model to Dictionary
```python
def to_dict(self):
    return {
        'id': self.id,
        'title': self.title,
        # ...
    }
```

## Key Files
```
part-4/
├── app.py
├── requirements.txt
├── templates/
│   └── index.html
└── static/
    └── app.js
```

## API Response Format
```json
{
    "success": true,
    "message": "Optional message",
    "data": { ... }
}
```

## Exercise
1. Add pagination: `/api/books?page=1&per_page=10`
2. Add sorting: `/api/books?sort=title&order=desc`
3. Create a simple frontend using JavaScript fetch()

## Next Step
→ Go to **part-5** to learn PostgreSQL/MySQL configuration
