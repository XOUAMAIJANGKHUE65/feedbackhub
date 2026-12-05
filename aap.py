import os
import sqlite3
import uuid
from flask import Flask, render_template, request, redirect, url_for, send_from_directory, abort
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, send_from_directory, session
app = Flask(__name__)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
SLIP_DIR = os.path.join(INSTANCE_DIR, "slips")
DB_PATH = os.path.join(INSTANCE_DIR, "orders.db")

# ຊອກຫາແຟ້ມ private_files ອັດຕະໂນມັດ (ຮອງຮັບທັງ instance/private_files/private_files, instance/private_files ແລະ private_files)
POSSIBLE_PRIVATE_DIRS = [
    os.path.join(INSTANCE_DIR, "private_files", "private_files"),
    os.path.join(INSTANCE_DIR, "private_files"),
    os.path.join(BASE_DIR, "private_files"),
]
PRIVATE_DIR = next((d for d in POSSIBLE_PRIVATE_DIRS if os.path.exists(d)), os.path.join(INSTANCE_DIR, "private_files"))

os.makedirs(PRIVATE_DIR, exist_ok=True)
os.makedirs(SLIP_DIR, exist_ok=True)

app.secret_key = "ປ່ຽນເປັນຂໍ້ຄວາມລັບຍາວໆ_hsk_bookstore_secret_key"

# ກຳນົດລະຫັດຜ່ານ Admin (ປ່ຽນໄດ້ຕາມຕ້ອງການ)
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "123456")


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not session.get("is_admin"):
            return redirect(url_for("admin_login", next=request.path))
        return f(*args, **kwargs)
    return decorated_function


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
        else:
            error = "ລະຫັດຜ່ານບໍ່ຖືກຕ້ອງ ກະລຸນາລອງໃໝ່"
    return render_template("login.html", error=error, next_url=next_url)


@app.route("/logout")
def admin_logout():
    session.pop("is_admin", None)
    return redirect(url_for("admin_login"))

# ລາຍການປຶ້ມ HSK 1 ຫາ 6 (ຄົບທັງ 4A-4B, 5A-5B, 6A-6B ແລະ ຊຸດ Course/3.0 ຕາມໄຟລ໌ທີ່ເຈົ້າມີ)
BOOKS = [
    # --- ຊຸດ HSK Standard Textbook (1 - 6B) ---
    {"id": 1,  "title": "HSK 1 Textbook",        "author": "中文书店 • ລະດັບພື້ນຖານ",   "price": 65000,  "color": "#0d9488", "level": "basic",    "file": "HSK-1-Textbook.pdf"},
    {"id": 2,  "title": "HSK 2 Textbook",        "author": "中文书店 • ລະດັບຕົ້ນ",      "price": 75000,  "color": "#16a34a", "level": "basic",    "file": "HSK-2-Textbook.pdf"},
    {"id": 3,  "title": "HSK 3 标准教程",         "author": "中文书店 • ລະດັບກາງຕົ້ນ",   "price": 95000,  "color": "#4f46e5", "level": "basic",    "file": "HSK3标准教程.pdf"},
    {"id": 4,  "title": "HSK 4A Textbook",       "author": "中文书店 • ລະດັບກາງ (ເຫຼັ້ມ 1)", "price": 110000, "color": "#ea580c", "level": "advanced", "file": "HSK-4A-Textbook.pdf"},
    {"id": 5,  "title": "HSK 4B Textbook",       "author": "中文书店 • ລະດັບກາງ (ເຫຼັ້ມ 2)", "price": 110000, "color": "#ea580c", "level": "advanced", "file": "HSK-4B-Textbook.pdf"},
    {"id": 6,  "title": "HSK 5A Textbook",       "author": "中文书店 • ລະດັບກາງສູງ (ເຫຼັ້ມ 1)", "price": 130000, "color": "#9333ea", "level": "advanced", "file": "HSK-5A-Textbook.pdf"},
    {"id": 7,  "title": "HSK 5B Textbook",       "author": "中文书店 • ລະດັບກາງສູງ (ເຫຼັ້ມ 2)", "price": 130000, "color": "#9333ea", "level": "advanced", "file": "HSK-5B-Textbook.pdf"},
    {"id": 8,  "title": "HSK 6A Textbook",       "author": "中文书店 • ລະດັບສູງ (ເຫຼັ້ມ 1)",  "price": 150000, "color": "#dc2626", "level": "advanced", "file": "HSK-6A-Textbook.pdf"},
    {"id": 9,  "title": "HSK 6B Textbook",       "author": "中文书店 • ລະດັບສູງ (ເຫຼັ້ມ 2)",  "price": 150000, "color": "#dc2626", "level": "advanced", "file": "HSK-6B-Textbook.pdf"},

    # --- ຊຸດ HSK Course / HSK 3.0 (1 - 4b) ---
    {"id": 10, "title": "HSK 1 Standard Course", "author": "中文书店 • ຊຸດໃໝ່ ລະດັບ 1",   "price": 65000,  "color": "#0d9488", "level": "basic",    "file": "hsk-course-1.pdf"},
    {"id": 11, "title": "HSK 2 Standard Course", "author": "中文书店 • ຊຸດໃໝ່ ລະດັບ 2",   "price": 75000,  "color": "#16a34a", "level": "basic",    "file": "hsk-course-2.pdf"},
    {"id": 12, "title": "HSK 3 Standard Course", "author": "中文书店 • ຊຸດໃໝ່ ລະດັບ 3",   "price": 95000,  "color": "#4f46e5", "level": "basic",    "file": "hsk-course-3.pdf"},
    {"id": 13, "title": "HSK 4A Standard Course","author": "中文书店 • ຊຸດໃໝ່ ລະດັບ 4A",  "price": 110000, "color": "#ea580c", "level": "advanced", "file": "hsk-course-4a.pdf"},
    {"id": 14, "title": "HSK 4B Standard Course","author": "中文书店 • ຊຸດໃໝ່ ລະດັບ 4B",  "price": 110000, "color": "#ea580c", "level": "advanced", "file": "hsk-course-4b.pdf"},
]


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                book_id INTEGER,
                book_title TEXT,
                price INTEGER,
                customer_name TEXT,
                contact TEXT,
                slip_filename TEXT,
                status TEXT DEFAULT 'pending'
            )
        """)


init_db()


def get_book(book_id):
    return next((b for b in BOOKS if b["id"] == book_id), None)


def find_actual_file(target_filename):
    """ຊອກຫາໄຟລ໌ PDF ແບບບໍ່ສົນໃຈຕົວພິມໃຫຍ່-ນ້ອຍ ເພື່ອປ້ອງກັນ Error 404"""
    if not os.path.exists(PRIVATE_DIR):
        return target_filename
    for f in os.listdir(PRIVATE_DIR):
        if f.lower() == target_filename.lower():
            return f
    return target_filename


@app.route("/")
def home():
    return render_template("index.html", books=BOOKS)


@app.route("/checkout", methods=["POST"])
def checkout():
    book_id = int(request.form["book_id"])
    book = get_book(book_id)
    if not book:
        abort(404)

    customer_name = request.form.get("customer_name", "").strip()
    contact = request.form.get("contact", "").strip()
    slip = request.files.get("slip")

    slip_filename = ""
    if slip and slip.filename:
        ext = os.path.splitext(slip.filename)[1]
        slip_filename = f"{uuid.uuid4().hex}{ext}"
        slip.save(os.path.join(SLIP_DIR, slip_filename))

    order_id = uuid.uuid4().hex[:8].upper()
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            "INSERT INTO orders (id, book_id, book_title, price, customer_name, contact, slip_filename, status) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (order_id, book["id"], book["title"], book["price"], customer_name, contact, slip_filename, "pending"),
        )

    return redirect(url_for("order_status", order_id=order_id))


@app.route("/order/<order_id>")
def order_status(order_id):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order:
        abort(404)
    return render_template("order.html", order=order)


@app.route("/download/<order_id>")
def download_pdf(order_id):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if not order or order["status"] != "approved":
        return "⛔ ຍັງບໍ່ໄດ້ຮັບການຢືນຢັນການຊຳລະເງິນເທື່ອ!", 403

    book = get_book(order["book_id"])
    if not book:
        abort(404)

    actual_file = find_actual_file(book["file"])
    return send_from_directory(PRIVATE_DIR, actual_file, as_attachment=True)


@app.route("/admin")
@admin_required
def admin():
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        orders = conn.execute("SELECT * FROM orders ORDER BY rowid DESC").fetchall()
    return render_template("admin.html", orders=orders)


@app.route("/admin/approve/<order_id>", methods=["POST"])
@admin_required
def approve_order(order_id):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("UPDATE orders SET status = 'approved' WHERE id = ?", (order_id,))
    return redirect(url_for("admin"))


@app.route("/slips/<filename>")
@admin_required
def view_slip(filename):
    return send_from_directory(SLIP_DIR, filename)


if __name__ == "__main__":
    app.run(debug=True)