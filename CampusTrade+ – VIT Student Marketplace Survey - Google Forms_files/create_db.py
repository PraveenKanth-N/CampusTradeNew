# create_db.py
import sqlite3
from werkzeug.security import generate_password_hash
import os

DB = "campus_trade.db"

# remove old DB only if you want a fresh start (optional)
# if os.path.exists(DB):
#     os.remove(DB)

conn = sqlite3.connect(DB)
c = conn.cursor()

# users table
c.execute('''
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT UNIQUE,
    password TEXT,
    role TEXT DEFAULT 'buyer',
    coins INTEGER DEFAULT 0,
    approved INTEGER DEFAULT 0
)
''')

# items table
c.execute('''
CREATE TABLE IF NOT EXISTS items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    price REAL,
    description TEXT,
    image_path TEXT,
    seller_id INTEGER,
    status TEXT DEFAULT 'pending',
    promoted_by_dealer_id INTEGER DEFAULT NULL,
    FOREIGN KEY (seller_id) REFERENCES users(id)
)
''')

# orders table
c.execute('''
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    buyer_id INTEGER,
    item_id INTEGER,
    price REAL,
    order_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (buyer_id) REFERENCES users(id),
    FOREIGN KEY (item_id) REFERENCES items(id)
)
''')

# promotions table (stores dealer promotion proofs)
c.execute('''
CREATE TABLE IF NOT EXISTS promotions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dealer_id INTEGER,
    item_id INTEGER,
    proof_path TEXT,
    approved INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (dealer_id) REFERENCES users(id),
    FOREIGN KEY (item_id) REFERENCES items(id)
)
''')

conn.commit()

# Insert sample users (if not already present)
def add_user(name, email, password, role, approved=1, coins=0):
    hashed = generate_password_hash(password)
    try:
        c.execute('INSERT INTO users (name,email,password,role,coins,approved) VALUES (?, ?, ?, ?, ?, ?)',
                  (name, email, hashed, role, coins, approved))
    except sqlite3.IntegrityError:
        pass  # user already exists

add_user("Admin", "admin@vitstudent.ac.in", "admin123", "admin", approved=1)
add_user("Kishore B", "kishore.b@vitstudent.ac.in", "kishore123", "seller", approved=1)
add_user("Rahul S", "rahul.s@vitstudent.ac.in", "rahul123", "buyer", approved=1)
add_user("Dealer One", "dealer1@vitstudent.ac.in", "dealer123", "dealer", approved=1, coins=85)

conn.commit()
conn.close()
print("✅ Database created/updated (campus_trade.db). Sample users inserted.")
