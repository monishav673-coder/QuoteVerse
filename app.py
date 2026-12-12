from flask import Flask, render_template, jsonify
import requests
import sqlite3
from datetime import datetime

app = Flask(__name__)

DATABASE = "quotes.db"
API_URL = "https://dummyjson.com/quotes/random"


def create_table():
    conn = sqlite3.connect(DATABASE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS quotes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            quote_id INTEGER UNIQUE,
            quote_text TEXT NOT NULL,
            author TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def save_quote(quote_id, quote_text, author):
    conn = sqlite3.connect(DATABASE)
    try:
        conn.execute(
            """INSERT INTO quotes
            (quote_id, quote_text, author, created_at)
            VALUES (?, ?, ?, ?)""",
            (quote_id, quote_text, author,
             datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.commit()
    except sqlite3.IntegrityError:
        pass
    finally:
        conn.close()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/get-quote")
def get_quote():
    try:
        response = requests.get(API_URL, timeout=10)
        response.raise_for_status()
        data = response.json()

        quote_id = data["id"]
        quote_text = data["quote"]
        author = data["author"]

        save_quote(quote_id, quote_text, author)

        return jsonify({
            "id": quote_id,
            "text": quote_text,
            "author": author
        })

    except requests.RequestException:
        return jsonify({"message": "Quote service is unavailable."}), 503
    except (KeyError, ValueError):
        return jsonify({"message": "Invalid quote data received."}), 502


@app.route("/history")
def history():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row

    rows = conn.execute("""
        SELECT quote_text, author, created_at
        FROM quotes
        ORDER BY id DESC
        LIMIT 10
    """).fetchall()

    conn.close()

    return jsonify([dict(row) for row in rows])


create_table()

if __name__ == "__main__":
    app.run(debug=True)