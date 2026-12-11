import os
import sqlite3
import uuid
from datetime import datetime
from functools import wraps
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    send_from_directory,
    session,
    abort,
)

app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
SLIP_DIR = os.path.join(INSTANCE_DIR, "slips")
DB_PATH = os.path.join(INSTANCE_DIR, "orders.db")

POSSIBLE_PRIVATE_DIRS = [
    os.path.join(INSTANCE_DIR, "private_files", "private_files"),
    os.path.join(INSTANCE_DIR, "private_files"),
    os.path.join(BASE_DIR, "private_files"),
]
PRIVATE_DIR = next(
    (d for d in POSSIBLE_PRIVATE_DIRS if os.path.exists(d)),
    os.path.join(INSTANCE_DIR, "private_files"),
)

os.makedirs(PRIVATE_DIR, exist_ok=True)
os.makedirs(SLIP_DIR, exist_ok=True)

app.secret_key = os.environ.get("SECRET_KEY", "ປ່ຽນເປັນຂໍ້ຄວາມລັບຍາວໆ_hsk_bookstore_secret_key")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "123456")

# True = ຊື້ PDF ແລ້ວດາວໂຫຼດໄດ້ທັນທີ | False = ລໍຖ້າ Admin ອະນຸມັດກ່ອນ
AUTO_APPROVE_PDF = True

BRANCHES = {
    "anusit": "ສາຂາອານຸສິດ",
    "houngaloun": "ສາຂາຮຸ່ງອາລຸນ",
}

PRODUCTS = [
    # ==================== ຊື້ເປັນໄຟລ໌ PDF ====================
    # --- ຊຸດເກົ່າ (PDF) ---
    {"id": 101, "title": "HSK 1 Textbook (PDF)",        "format": "pdf",  "author": "中文书店 • ຊຸດເກົ່າ • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ",     "price": 50000,  "color": "#0d9488", "level": "basic",    "file": "HSK-1-Textbook.pdf"},
    {"id": 102, "title": "HSK 2 Textbook (PDF)",        "format": "pdf",  "author": "中文书店 • ຊຸດເກົ່າ • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ",     "price": 50000,  "color": "#16a34a", "level": "basic",    "file": "HSK-2-Textbook.pdf"},
    {"id": 103, "title": "HSK 3 标准教程 (PDF)",         "format": "pdf",  "author": "中文书店 • ຊຸດເກົ່າ • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ",     "price": 55000,  "color": "#4f46e5", "level": "basic",    "file": "HSK3标准教程.pdf"},
    {"id": 104, "title": "HSK 4A Textbook (PDF)",       "format": "pdf",  "author": "中文书店 • ຊຸດເກົ່າ • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ",     "price": 65000,  "color": "#ea580c", "level": "advanced", "file": "HSK-4A-Textbook.pdf"},
    {"id": 105, "title": "HSK 4B Textbook (PDF)",       "format": "pdf",  "author": "中文书店 • ຊຸດເກົ່າ • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ",     "price": 65000,  "color": "#ea580c", "level": "advanced", "file": "HSK-4B-Textbook.pdf"},
    {"id": 106, "title": "HSK 5上 Textbook (PDF)",       "format": "pdf",  "author": "中文书店 • ຊຸດເກົ່າ • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ",     "price": 85000,  "color": "#9333ea", "level": "advanced", "file": "HSK-5A-Textbook.pdf"},
    {"id": 107, "title": "HSK 5下 Textbook (PDF)",       "format": "pdf",  "author": "中文书店 • ຊຸດເກົ່າ • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ",     "price": 85000,  "color": "#9333ea", "level": "advanced", "file": "HSK-5B-Textbook.pdf"},
    {"id": 108, "title": "HSK 6上 Textbook (PDF)",       "format": "pdf",  "author": "中文书店 • ຊຸດເກົ່າ • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ",     "price": 95000,  "color": "#dc2626", "level": "advanced", "file": "HSK-6A-Textbook.pdf"},
    {"id": 109, "title": "HSK 6下 Textbook (PDF)",       "format": "pdf",  "author": "中文书店 • ຊຸດເກົ່າ • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ",     "price": 95000,  "color": "#dc2626", "level": "advanced", "file": "HSK-6B-Textbook.pdf"},

    # --- ຊຸດໃໝ່ HSK 3.0 (PDF) ---
    {"id": 110, "title": "HSK 3.0 ระดับ 1 (PDF)",       "format": "pdf",  "author": "中文书店 • ຊຸດໃໝ່ HSK 3.0 • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ", "price": 50000,  "color": "#0d9488", "level": "basic",    "file": "hsk-course-1.pdf"},
    {"id": 111, "title": "HSK 3.0 ระดับ 2 (PDF)",       "format": "pdf",  "author": "中文书店 • ຊຸດໃໝ່ HSK 3.0 • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ", "price": 55000,  "color": "#16a34a", "level": "basic",    "file": "hsk-course-2.pdf"},
    {"id": 112, "title": "HSK 3.0 ระดับ 3 (PDF)",       "format": "pdf",  "author": "中文书店 • ຊຸດໃໝ່ HSK 3.0 • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ", "price": 60000,  "color": "#4f46e5", "level": "basic",    "file": "hsk-course-3.pdf"},
    {"id": 113, "title": "HSK 3.0 4A (PDF)",            "format": "pdf",  "author": "中文书店 • ຊຸດໃໝ່ HSK 3.0 • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ", "price": 65000,  "color": "#ea580c", "level": "advanced", "file": "hsk-course-4a.pdf"},
    {"id": 114, "title": "HSK 3.0 4B (PDF)",            "format": "pdf",  "author": "中文书店 • ຊຸດໃໝ່ HSK 3.0 • ໄຟລ໌ PDF ດາວໂຫຼດທັນທີ", "price": 70000,  "color": "#ea580c", "level": "advanced", "file": "hsk-course-4b.pdf"},

    # ==================== ຊື້ເປັນປຶ້ມເຫຼັ້ມ ====================
    # --- ຊຸດເກົ່າ (ປຶ້ມເຫຼັ້ມ) ---
    {"id": 201, "title": "HSK 1 Textbook (ປຶ້ມເຫຼັ້ມ)",      "format": "book", "author": "中文书店 • ຊຸດເກົ່າ • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 75000,  "color": "#0d9488", "level": "basic",    "file": "HSK-1-Textbook.pdf"},
    {"id": 202, "title": "HSK 2 Textbook (ປຶ້ມເຫຼັ້ມ)",      "format": "book", "author": "中文书店 • ຊຸດເກົ່າ • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 85000,  "color": "#16a34a", "level": "basic",    "file": "HSK-2-Textbook.pdf"},
    {"id": 203, "title": "HSK 3 标准教程 (ປຶ້ມເຫຼັ້ມ)",       "format": "book", "author": "中文书店 • ຊຸດເກົ່າ • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 95000,  "color": "#4f46e5", "level": "basic",    "file": "HSK3标准教程.pdf"},
    {"id": 204, "title": "HSK 4A Textbook (ປຶ້ມເຫຼັ້ມ)",     "format": "book", "author": "中文书店 • ຊຸດເກົ່າ • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 110000, "color": "#ea580c", "level": "advanced", "file": "HSK-4A-Textbook.pdf"},
    {"id": 205, "title": "HSK 4B Textbook (ປຶ້ມເຫຼັ້ມ)",     "format": "book", "author": "中文书店 • ຊຸດເກົ່າ • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 110000, "color": "#ea580c", "level": "advanced", "file": "HSK-4B-Textbook.pdf"},
    {"id": 206, "title": "HSK 5上 Textbook (ປຶ້ມເຫຼັ້ມ)",     "format": "book", "author": "中文书店 • ຊຸດເກົ່າ • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 125000, "color": "#9333ea", "level": "advanced", "file": "HSK-5A-Textbook.pdf"},
    {"id": 207, "title": "HSK 5下 Textbook (ປຶ້ມເຫຼັ້ມ)",     "format": "book", "author": "中文书店 • ຊຸດເກົ່າ • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 125000, "color": "#9333ea", "level": "advanced", "file": "HSK-5B-Textbook.pdf"},
    {"id": 208, "title": "HSK 6上 Textbook (ປຶ້ມເຫຼັ້ມ)",     "format": "book", "author": "中文书店 • ຊຸດເກົ່າ • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 130000, "color": "#dc2626", "level": "advanced", "file": "HSK-6A-Textbook.pdf"},
    {"id": 209, "title": "HSK 6下 Textbook (ປຶ້ມເຫຼັ້ມ)",     "format": "book", "author": "中文书店 • ຊຸດເກົ່າ • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 130000, "color": "#dc2626", "level": "advanced", "file": "HSK-6B-Textbook.pdf"},

    # --- ຊຸດໃໝ່ HSK 3.0 (ປຶ້ມເຫຼັ້ມ) ---
    {"id": 210, "title": "HSK 3.0 ระดับ 1 (ປຶ້ມເຫຼັ້ມ)",     "format": "book", "author": "中文书店 • ຊຸດໃໝ່ HSK 3.0 • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 85000,  "color": "#0d9488", "level": "basic",    "file": "hsk-course-1.pdf"},
    {"id": 211, "title": "HSK 3.0 ระดับ 2 (ປຶ້ມເຫຼັ້ມ)",     "format": "book", "author": "中文书店 • ຊຸດໃໝ່ HSK 3.0 • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 95000,  "color": "#16a34a", "level": "basic",    "file": "hsk-course-2.pdf"},
    {"id": 212, "title": "HSK 3.0 ระดับ 3 (ປຶ້ມເຫຼັ້ມ)",     "format": "book", "author": "中文书店 • ຊຸດໃໝ່ HSK 3.0 • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 110000, "color": "#4f46e5", "level": "basic",    "file": "hsk-course-3.pdf"},
    {"id": 213, "title": "HSK 3.0 4A (ປຶ້ມເຫຼັ້ມ)",          "format": "book", "author": "中文书店 • ຊຸດໃໝ່ HSK 3.0 • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 125000, "color": "#ea580c", "level": "advanced", "file": "hsk-course-4a.pdf"},
    {"id": 214, "title": "HSK 3.0 4B (ປຶ້ມເຫຼັ້ມ)",          "format": "book", "author": "中文书店 • ຊຸດໃໝ່ HSK 3.0 • ຮັບສາຂາອານຸສິດ / ຮຸ່ງອາລຸນ", "price": 125000, "color": "#ea580c", "level": "advanced", "file": "hsk-course-4b.pdf"},
]

BOOKS = PRODUCTS


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                book_id INTEGER,
                book_title TEXT,
                item_format TEXT DEFAULT 'pdf',
                branch TEXT DEFAULT '',
                address_detail TEXT DEFAULT '',
                price INTEGER,
                customer_name TEXT,
                contact TEXT,
                slip_filename TEXT,
                status TEXT DEFAULT 'pending',
                created_at TEXT DEFAULT ''
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT NOT NULL,
                target TEXT NOT NULL,
                contact TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        cols = [row["name"] for row in conn.execute("PRAGMA table_info(orders)").fetchall()]
        if "item_format" not in cols:
            conn.execute("ALTER TABLE orders ADD COLUMN item_format TEXT DEFAULT 'pdf'")
        if "branch" not in cols:
            conn.execute("ALTER TABLE orders ADD COLUMN branch TEXT DEFAULT ''")
        if "address_detail" not in cols:
            conn.execute("ALTER TABLE orders ADD COLUMN address_detail TEXT DEFAULT ''")
        if "created_at" not in cols:
            conn.execute("ALTER TABLE orders ADD COLUMN created_at TEXT DEFAULT ''")


init_db()


def add_notification(order_id, target, contact, message):
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_db() as conn:
        conn.execute(
            "INSERT INTO notifications (order_id, target, contact, message, created_at) VALUES (?, ?, ?, ?, ?)",
            (order_id, target, contact, message, now_str),
        )


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login", next=request.path))
        return f(*args, **kwargs)
    return decorated_function


def get_book(book_id):
    return next((b for b in PRODUCTS if b["id"] == book_id), None)


def find_actual_file(target_filename):
    if not os.path.exists(PRIVATE_DIR):
        return target_filename
    for f in os.listdir(PRIVATE_DIR):
        if f.lower() == target_filename.lower():
            return f
    return target_filename


@app.route("/")
def home():
    return render_template("index.html", books=PRODUCTS)


@app.route("/login", methods=["GET", "POST"])
def admin_login():
    error = None
    next_url = request.args.get("next") or url_for("admin")
    if request.method == "POST":
        password = request.form.get("password", "")
        next_url = request.form.get("next") or url_for("admin")
        if password == ADMIN_PASSWORD:
            session["is_admin"] = True
            if not next_url.startswith("/"):
                next_url = url_for("admin")
            return redirect(next_url)
        error = "ລະຫັດຜ່ານບໍ່ຖືກຕ້ອງ ກະລຸນາລອງໃໝ່"
    return render_template("login.html", error=error, next_url=next_url)


@app.route("/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("admin_login"))


@app.route("/messages")
def customer_messages():
    contact = request.args.get("contact", "").strip()
    order_id = request.args.get("order_id", "").strip().upper()
    with get_db() as conn:
        query = "SELECT * FROM notifications WHERE target = 'customer'"
        params = []
        if contact:
            query += " AND contact LIKE ?"
            params.append(f"%{contact}%")
        if order_id:
            query += " AND order_id = ?"
            params.append(order_id)
        query += " ORDER BY id DESC LIMIT 50"
        msgs = conn.execute(query, params).fetchall()
    return render_template("messages.html", messages=msgs, contact=contact, order_id=order_id)


@app.route("/checkout", methods=["POST"])
def checkout():
    book_id = int(request.form["book_id"])
    book = get_book(book_id)
    if not book:
        abort(404)

    customer_name = request.form.get("customer_name", "").strip()
    contact = request.form.get("contact", "").strip()
    slip = request.files.get("slip")

    item_format = book["format"]
    branch_key = request.form.get("branch", "anusit").strip() if item_format == "book" else ""
    branch_label = BRANCHES.get(branch_key, BRANCHES["anusit"]) if item_format == "book" else ""
    address_detail = request.form.get("address_detail", "").strip() if item_format == "book" else ""

    slip_filename = ""
    if slip and slip.filename:
        ext = os.path.splitext(slip.filename)[1]
        slip_filename = f"{uuid.uuid4().hex}{ext}"
        slip.save(os.path.join(SLIP_DIR, slip_filename))

    order_id = uuid.uuid4().hex[:8].upper()
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status = "approved" if (item_format == "pdf" and AUTO_APPROVE_PDF) else "pending"

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO orders (
                id, book_id, book_title, item_format, branch, address_detail,
                price, customer_name, contact, slip_filename, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_id, book["id"], book["title"], item_format, branch_label, address_detail,
                book["price"], customer_name, contact, slip_filename, status, now_str,
            ),
        )

    if item_format == "book":
        shop_msg = (
            f"[ສັ່ງຊື້ປຶ້ມເຫຼັ້ມ] ອໍເດີ #{order_id} | ລູກຄ້າ: {customer_name} ({contact}) | "
            f"ສິນຄ້າ: {book['title']} ({book['price']:,} ກີບ) | ສາຂາ: {branch_label} | "
            f"ທີ່ຢູ່/ລາຍລະອຽດ: {address_detail or '-'}"
        )
        cust_msg = (
            f"ຮັບອໍເດີປຶ້ມ #{order_id} ({book['title']}) ແລ້ວ! ຈຸດຮັບປຶ້ມ: {branch_label}. "
            f"ທີ່ຢູ່/ໝາຍເຫດ: {address_detail or '-'}. ຍອດຊຳລະ: {book['price']:,} ກີບ."
        )
    else:
        shop_msg = (
            f"[ຊື້ໄຟລ໌ PDF] ອໍເດີ #{order_id} | ລູກຄ້າ: {customer_name} ({contact}) | "
            f"ໄຟລ໌: {book['title']} ({book['price']:,} ກີບ) | ສະຖານະ: {status}"
        )
        cust_msg = (
            f"ຊຳລະເງິນສຳເລັດສຳລັບໄຟລ໌ #{order_id} ({book['title']}) {book['price']:,} ກີບ! "
            f"ສາມາດດາວໂຫຼດໄຟລ໌ໄດ້ທີ່ໜ້າອໍເດີຂອງທ່ານ."
        )

    add_notification(order_id, "shop", contact, shop_msg)
    add_notification(order_id, "customer", contact, cust_msg)

    return redirect(url_for("order_status", order_id=order_id))


@app.route("/order/<order_id>")
def order_status(order_id):
    with get_db() as conn:
        order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        msgs = conn.execute(
            "SELECT * FROM notifications WHERE order_id = ? AND target = 'customer' ORDER BY id DESC",
            (order_id,),
        ).fetchall()
    if not order:
        abort(404)
    return render_template("order.html", order=order, messages=msgs)


@app.route("/download/<order_id>")
def download_pdf(order_id):
    with get_db() as conn:
        order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        abort(404)

    book = get_book(order["book_id"])
    if not book:
        abort(404)

    if order["item_format"] == "book":
        return "⛔ ລາຍການນີ້ແມ່ນປຶ້ມເຫຼັ້ມ ກະລຸນາຮັບທີ່ສາຂາທີ່ເລືອກໄວ້", 403

    if order["status"] != "approved" and not AUTO_APPROVE_PDF:
        return "⛔ ຍັງບໍ່ໄດ້ຮັບການຢືນຢັນການຊຳລະເງິນເທື່ອ!", 403

    actual_file = find_actual_file(book["file"])
    return send_from_directory(PRIVATE_DIR, actual_file, as_attachment=True)


@app.route("/admin")
@admin_required
def admin():
    with get_db() as conn:
        orders = conn.execute("SELECT * FROM orders ORDER BY rowid DESC").fetchall()
        shop_notifications = conn.execute(
            "SELECT * FROM notifications WHERE target = 'shop' ORDER BY id DESC LIMIT 50"
        ).fetchall()
    return render_template("admin.html", orders=orders, shop_notifications=shop_notifications)


@app.route("/admin/approve/<order_id>", methods=["POST"])
@admin_required
def approve_order(order_id):
    with get_db() as conn:
        order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        conn.execute("UPDATE orders SET status = 'approved' WHERE id = ?", (order_id,))
    if order:
        add_notification(
            order_id,
            "customer",
            order["contact"],
            f"ອໍເດີ #{order_id} ({order['book_title']}) ໄດ້ຮັບການອະນຸມັດແລ້ວ!",
        )
    return redirect(url_for("admin"))


@app.route("/slips/<filename>")
@admin_required
def view_slip(filename):
    return send_from_directory(SLIP_DIR, filename)


@app.route("/robots.txt")
def serve_robots():
    return send_from_directory(BASE_DIR, "robots.txt", mimetype="text/plain")


@app.route("/sitemap.xml")
def serve_sitemap():
    return send_from_directory(BASE_DIR, "sitemap.xml", mimetype="application/xml")


if __name__ == "__main__":
    app.run(debug=True)