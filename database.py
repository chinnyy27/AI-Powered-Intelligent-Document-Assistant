
import sqlite3

DB_NAME = "assistant_database.db"


def connect_db():
    return sqlite3.connect(DB_NAME)


def create_tables():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password TEXT NOT NULL
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS documents (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        filename TEXT,
        upload_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS document_chats (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT,
        filename TEXT,
        question TEXT,
        answer TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    conn.commit()
    conn.close()
def save_document(username, filename, document_text):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
    PRAGMA table_info(documents)
    """)
    columns = [column[1] for column in cursor.fetchall()]

    if "document_text" not in columns:
        cursor.execute("""
        ALTER TABLE documents
        ADD COLUMN document_text TEXT
        """)

    cursor.execute("""
    SELECT id FROM documents
    WHERE username = ? AND filename = ?
    """, (username, filename))

    existing = cursor.fetchone()

    if existing:
        cursor.execute("""
        UPDATE documents
        SET document_text = ?
        WHERE id = ?
        """, (document_text, existing[0]))
    else:
        cursor.execute("""
        INSERT INTO documents (username, filename, document_text)
        VALUES (?, ?, ?)
        """, (username, filename, document_text))

    conn.commit()
    conn.close()
def save_document(username, filename, document_text):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
    PRAGMA table_info(documents)
    """)
    columns = [column[1] for column in cursor.fetchall()]

    if "document_text" not in columns:
        cursor.execute("""
        ALTER TABLE documents
        ADD COLUMN document_text TEXT
        """)

    cursor.execute("""
    SELECT id FROM documents
    WHERE username = ? AND filename = ?
    """, (username, filename))

    existing = cursor.fetchone()

    if existing:
        cursor.execute("""
        UPDATE documents
        SET document_text = ?
        WHERE id = ?
        """, (document_text, existing[0]))
    else:
        cursor.execute("""
        INSERT INTO documents (username, filename, document_text)
        VALUES (?, ?, ?)
        """, (username, filename, document_text))

    conn.commit()
    conn.close()


def save_document_chat(username, filename, question, answer):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO document_chats
    (username, filename, question, answer)
    VALUES (?, ?, ?, ?)
    """, (username, filename, question, answer))

    conn.commit()
    conn.close()


def get_document_names(username):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT DISTINCT filename
    FROM documents
    WHERE username = ?
    ORDER BY upload_date DESC
    """, (username,))

    files = cursor.fetchall()
    conn.close()

    return [item[0] for item in files]


def get_document_chat(username, filename):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
    SELECT question, answer
    FROM document_chats
    WHERE username = ? AND filename = ?
    ORDER BY id ASC
    """, (username, filename))

    chats = cursor.fetchall()
    conn.close()

    return chats
    


def save_document(username, filename, document_text):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
    INSERT INTO documents (username, filename)
    VALUES (?, ?)
    """, (username, filename))

    conn.commit()
    conn.close()