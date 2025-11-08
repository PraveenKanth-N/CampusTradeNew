# app.py
import os
import sqlite3
import re
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_from_directory
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

APP_ROOT = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(APP_ROOT, "campus_trade.db")
UPLOAD_FOLDER = os.path.join(APP_ROOT, "static", "uploads")
ALLOWED_EXT = {'png', 'jpg', 'jpeg', 'gif'}

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.secret_key = "replace_with_a_secure_random_key"

# --------------------------
# Helpers
# --------------------------
def get_db():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn

def vit_email(email):
    # adjust domain if needed; currently requires @vitstudent.ac.in
    return re.match(r'^[a-zA-Z0-9._%+-]+@vitstudent\.ac\.in$', email)

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXT

# --------------------------
# Routes
# --------------------------
@app.route('/')
def home():
    return render_template('index.html')

# ---- register ----
@app.route('/register', methods=['GET','POST'])
def register():
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        role = request.form.get('role', 'buyer')

        if not (name and email and password):
            flash("Please fill all fields.", "error")
            return redirect(url_for('register'))

        if not vit_email(email):
            flash("Only @vitstudent.ac.in emails are allowed.", "error")
            return redirect(url_for('register'))

        hashed = generate_password_hash(password)
        conn = get_db()
        cur = conn.cursor()
        try:
            # dealers require admin approval (approved=0), others auto-approved
            approved_flag = 0 if role == 'dealer' else 1
            cur.execute("INSERT INTO users (name,email,password,role,approved) VALUES (?, ?, ?, ?, ?)",
                        (name, email, hashed, role, approved_flag))
            conn.commit()
            flash("Registered successfully. If you applied as dealer, wait for admin approval.", "success")
        except sqlite3.IntegrityError:
            flash("Email already registered. Please login.", "error")
        finally:
            conn.close()
        return redirect(url_for('login'))
    return render_template('register.html')

# ---- login ----
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        conn = get_db()
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE email=?", (email,))
        user = cur.fetchone()
        conn.close()
        if user and check_password_hash(user['password'], password):
            # if dealer but not approved:
            if user['role']=='dealer' and user['approved']==0:
                flash("Dealer application pending admin approval.", "error")
                return redirect(url_for('login'))
            # set session
            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_email'] = user['email']
            session['user_role'] = user['role']
            flash("Login successful.", "success")
            return redirect(url_for('dashboard'))
        flash("Invalid credentials.", "error")
        return redirect(url_for('login'))
    return render_template('login.html')

# ---- logout ----
@app.route('/logout')
def logout():
    session.clear()
    flash("Logged out.", "success")
    return redirect(url_for('login'))

# ---- dashboard redirect by role ----
@app.route('/dashboard')
def dashboard():
    if 'user_role' not in session:
        return redirect(url_for('login'))
    role = session['user_role']
    if role == 'seller':
        return redirect(url_for('seller'))
    if role == 'buyer':
        return redirect(url_for('buyer'))
    if role == 'dealer':
        return redirect(url_for('dealer'))
    if role == 'admin':
        return redirect(url_for('admin'))
    return redirect(url_for('home'))

# ---- seller: upload item ----
@app.route('/seller', methods=['GET','POST'])
def seller():
    if 'user_role' not in session or session['user_role'] != 'seller':
        flash("Please login as seller.", "error")
        return redirect(url_for('login'))

    if request.method == 'POST':
        name = request.form.get('name','').strip()
        price = request.form.get('price','').strip()
        description = request.form.get('description','').strip()
        file = request.files.get('image')

        if not (name and price and description):
            flash("Please complete all fields.", "error")
            return redirect(url_for('seller'))

        filename = None
        if file and file.filename != '':
            if allowed_file(file.filename):
                filename = secure_filename(f"{session['user_id']}_{int(__import__('time').time())}_{file.filename}")
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            else:
                flash("Invalid image type.", "error")
                return redirect(url_for('seller'))

        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO items (name, price, description, image_path, seller_id, status) VALUES (?, ?, ?, ?, ?, ?)",
                    (name, float(price), description, filename, session['user_id'], 'pending'))
        conn.commit()
        conn.close()
        flash("Item submitted for admin approval.", "success")
        return redirect(url_for('seller'))

    return render_template('seller.html')

# ---- admin panel: view & approve items and dealers ----
@app.route('/admin')
def admin():
    if 'user_role' not in session or session['user_role'] != 'admin':
        flash("Please login as admin.", "error")
        return redirect(url_for('login'))

    conn = get_db()
    cur = conn.cursor()
    # fetch items joined with seller email (use aliases to avoid ambiguity)
    cur.execute("""
        SELECT items.id AS item_id, items.name AS item_name, items.price, items.description, items.image_path, items.status, users.email AS seller_email
        FROM items JOIN users ON items.seller_id = users.id
        ORDER BY items.id DESC
    """)
    items = cur.fetchall()
    # fetch dealer applicants
    cur.execute("SELECT id, name, email, role, approved FROM users WHERE role='dealer' ORDER BY id")
    dealers = cur.fetchall()
    conn.close()
    return render_template('admin.html', items=items, dealers=dealers)

@app.route('/admin/approve_item/<int:item_id>')
def admin_approve_item(item_id):
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE items SET status='approved' WHERE id=?", (item_id,))
    conn.commit()
    conn.close()
    flash("Item approved.", "success")
    return redirect(url_for('admin'))

@app.route('/admin/reject_item/<int:item_id>')
def admin_reject_item(item_id):
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE items SET status='rejected' WHERE id=?", (item_id,))
    conn.commit()
    conn.close()
    flash("Item rejected.", "info")
    return redirect(url_for('admin'))

@app.route('/admin/approve_dealer/<int:user_id>')
def admin_approve_dealer(user_id):
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE users SET approved=1 WHERE id=?", (user_id,))
    conn.commit()
    conn.close()
    flash("Dealer approved.", "success")
    return redirect(url_for('admin'))

# ---- buyer: view approved items and buy ----
@app.route('/buyer')
def buyer():
    if 'user_role' not in session or session['user_role'] != 'buyer':
        flash("Please login as buyer.", "error")
        return redirect(url_for('login'))

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, name, price, description, image_path, status FROM items WHERE status IN ('approved') ORDER BY id DESC")
    items = cur.fetchall()
    conn.close()
    return render_template('buyer.html', items=items)

@app.route('/buy/<int:item_id>')
def buy(item_id):
    if 'user_role' not in session or session['user_role'] != 'buyer':
        flash("Please login as buyer to purchase.", "error")
        return redirect(url_for('login'))

    conn = get_db()
    cur = conn.cursor()
    # fetch item price and check status
    cur.execute("SELECT id, price, status, promoted_by_dealer_id FROM items WHERE id=?", (item_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        flash("Item not found.", "error")
        return redirect(url_for('buyer'))
    if row['status'] == 'sold':
        conn.close()
        flash("Item already sold.", "error")
        return redirect(url_for('buyer'))

    # create order
    cur.execute("INSERT INTO orders (buyer_id, item_id, price) VALUES (?, ?, ?)",
                (session['user_id'], item_id, row['price']))
    # mark item sold
    cur.execute("UPDATE items SET status='sold' WHERE id=?", (item_id,))
    # if promoted_by_dealer_id set, add coins to that dealer automatically
    dealer_id = row['promoted_by_dealer_id']
    if dealer_id:
        # award 5 coins when a promoted product sells
        cur.execute("UPDATE users SET coins = coins + 5 WHERE id=?", (dealer_id,))
    conn.commit()
    conn.close()

    flash(f"Purchase recorded. Item sold to {session['user_email']}.", "success")
    return redirect(url_for('buyer'))

# ---- dealer: request promotion (upload proof) ----
@app.route('/dealer', methods=['GET','POST'])
def dealer():
    if 'user_role' not in session or session['user_role'] != 'dealer':
        flash("Please login as dealer.", "error")
        return redirect(url_for('login'))

    conn = get_db()
    cur = conn.cursor()
    # list approved items that are not sold
    cur.execute("SELECT id, name FROM items WHERE status='approved' ORDER BY id")
    items = cur.fetchall()
    # get dealer coin count
    cur.execute("SELECT coins, approved FROM users WHERE id=?", (session['user_id'],))
    userrow = cur.fetchone()
    conn.close()

    if request.method == 'POST':
        item_id = request.form.get('item_id')
        proof = request.files.get('proof')
        if not item_id or not proof or proof.filename == '':
            flash("Choose item and upload proof image.", "error")
            return redirect(url_for('dealer'))

        if not allowed_file(proof.filename):
            flash("Invalid proof file type.", "error")
            return redirect(url_for('dealer'))

        filename = secure_filename(f"promo_{session['user_id']}_{int(__import__('time').time())}_{proof.filename}")
        proof.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        conn = get_db()
        cur = conn.cursor()
        cur.execute("INSERT INTO promotions (dealer_id, item_id, proof_path, approved) VALUES (?, ?, ?, ?)",
                    (session['user_id'], int(item_id), filename, 0))
        conn.commit()
        conn.close()
        flash("Promotion proof uploaded. Admin will review and approve it.", "success")
        return redirect(url_for('dealer'))

    # show page
    coins = userrow['coins'] if userrow else 0
    approved_flag = userrow['approved'] if userrow else 0
    return render_template('dealer.html', items=items, coins=coins, approved=approved_flag)

# ---- admin promotions review ----
@app.route('/admin/promotions')
def admin_promotions():
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        SELECT promotions.id, promotions.dealer_id, promotions.item_id, promotions.proof_path, promotions.approved, users.name as dealer_name, items.name as item_name
        FROM promotions
        JOIN users ON promotions.dealer_id = users.id
        JOIN items ON promotions.item_id = items.id
        ORDER BY promotions.id DESC
    """)
    promos = cur.fetchall()
    conn.close()
    return render_template('admin_promotions.html', promos=promos)

@app.route('/admin/approve_promo/<int:promo_id>')
def admin_approve_promo(promo_id):
    if 'user_role' not in session or session['user_role'] != 'admin':
        return redirect(url_for('login'))
    conn = get_db()
    cur = conn.cursor()
    # approve promotion: set approved=1 and set items.promoted_by_dealer_id
    cur.execute("SELECT dealer_id, item_id FROM promotions WHERE id=?", (promo_id,))
    row = cur.fetchone()
    if row:
        dealer_id = row['dealer_id']
        item_id = row['item_id']
        cur.execute("UPDATE promotions SET approved=1 WHERE id=?", (promo_id,))
        cur.execute("UPDATE items SET promoted_by_dealer_id=? WHERE id=?", (dealer_id, item_id))
    conn.commit()
    conn.close()
    flash("Promotion approved.", "success")
    return redirect(url_for('admin_promotions'))

# ---- static uploads route (if needed) ----
@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

# --------------------------
# run
# --------------------------
if __name__ == "__main__":
    app.run(debug=True)
