from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Image
)
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.colors import HexColor
from flask import send_file
import tempfile
from reportlab.lib.pagesizes import A4, landscape
from reportlab.pdfgen import canvas
from reportlab.lib import colors
from flask import send_file

import uuid

from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify,
    send_from_directory
)

from datetime import datetime
from docx import Document
from dotenv import load_dotenv
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

from utils.auth import (
    login_required,
    admin_required,
    instructor_required,
    student_required
)

import os
import re
import json
import requests
import mysql.connector
import razorpay
import cloudinary.uploader

app = Flask(__name__)
load_dotenv()
def get_db_connection():
    conn = mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT")),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME")
    )
    return conn
RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET")
# TEMPORARY DEBUG CHECK
print("RAZORPAY KEY ID:", repr(RAZORPAY_KEY_ID))
print("SECRET LOADED:", bool(RAZORPAY_KEY_SECRET))
print("SECRET LENGTH:", len(RAZORPAY_KEY_SECRET or ""))
client = razorpay.Client(
    auth=(RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET)
)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")
# ✅ Upload folder config (IMPORTANT)
UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

import mysql.connector
from werkzeug.security import generate_password_hash, check_password_hash


print("DB_HOST =", os.getenv("DB_HOST"))
print("DB_NAME =", os.getenv("DB_NAME"))
print("DB_USER =", os.getenv("DB_USER"))
print("DB_PORT =", os.getenv("DB_PORT"))
def get_db():
    return mysql.connector.connect(
        host=os.getenv("DB_HOST"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME"),
        port=int(os.getenv("DB_PORT"))
    )



def parse_quiz_docx(file_path, lesson_id):
    count = 0

    print("LESSON ID =", lesson_id)

    doc = Document(file_path)

    conn = get_db()
    cursor = conn.cursor()

    question = ""
    options = {}
    answer = ""

    for para in doc.paragraphs:

        print("RAW =", para.text)

        text = para.text.strip()

        if not text:
            continue

        if text.startswith("TOPIC"):
            continue

        # -------------------------
        # New Question
        # -------------------------

        if re.match(r'^\d+\.', text):

            if question:

                cursor.execute("""
                    INSERT INTO quiz_questions
                    (
                        lesson_id,
                        question,
                        option_a,
                        option_b,
                        option_c,
                        option_d,
                        correct_answer
                    )
                    VALUES (%s,%s,%s,%s,%s,%s,%s)
                """, (
                    lesson_id,
                    question,
                    options.get("A", ""),
                    options.get("B", ""),
                    options.get("C", ""),
                    options.get("D", ""),
                    answer
                ))

                count += 1
                print("INSERTED =", count, question)

            options = {}
            answer = ""

            q = text.split(".", 1)[1].strip()

            if "A)" in q and "B)" in q and "C)" in q and "D)" in q:

                question = q.split("A)")[0].strip()

                partA = q.split("A)")[1]
                optionA = partA.split("B)")[0].strip()

                partB = partA.split("B)")[1]
                optionB = partB.split("C)")[0].strip()

                partC = partB.split("C)")[1]
                optionC = partC.split("D)")[0].strip()

                partD = partC.split("D)")[1]

                if "Answer:" in partD:
                    optionD = partD.split("Answer:")[0].strip()
                    answer = partD.split("Answer:")[1].strip()
                else:
                    optionD = partD.strip()

                options["A"] = optionA
                options["B"] = optionB
                options["C"] = optionC
                options["D"] = optionD

            else:
                question = q

        elif text.startswith("A)"):
            options["A"] = text[2:].strip()

        elif text.startswith("B)"):
            options["B"] = text[2:].strip()

        elif text.startswith("C)"):
            options["C"] = text[2:].strip()

        elif text.startswith("D)"):
            options["D"] = text[2:].strip()

        elif text.startswith("Answer:"):
            answer = text.replace("Answer:", "").strip()

    if question:

        cursor.execute("""
            INSERT INTO quiz_questions
            (
                lesson_id,
                question,
                option_a,
                option_b,
                option_c,
                option_d,
                correct_answer
            )
            VALUES (%s,%s,%s,%s,%s,%s,%s)
        """, (
            lesson_id,
            question,
            options.get("A", ""),
            options.get("B", ""),
            options.get("C", ""),
            options.get("D", ""),
            answer
        ))

        count += 1
        print("INSERTED =", count, question)

    conn.commit()

    print("TOTAL INSERTED =", count)

    cursor.close()
    conn.close()
from datetime import datetime
from dateutil.relativedelta import relativedelta

# 05/12/2026
# @app.route("/payment-success")
# def payment_success():

#     if "user_id" not in session:
#         return redirect("/login")

#     course_id = request.args.get("course_id")
#     payment_id = request.args.get("payment_id")

#     conn = get_db()
#     cursor = conn.cursor()

#     purchase_date = datetime.now()
#     expiry_date = purchase_date + relativedelta(months=6)

#     cursor.execute("""
#         INSERT INTO purchases
#         (
#             user_id,
#             email,
#             course_id,
#             amount,
#             payment_id,
#             payment_status,
#             purchase_date,
#             expiry_date
#         )
#         VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
#     """, (
#         session["user_id"],
#         session["email"],
#         course_id,
#         1.00,
#         payment_id,
#         "success",
#         purchase_date,
#         expiry_date
#     ))

#     conn.commit()

#     cursor.close()
#     conn.close()

#     return redirect(f"/course/{course_id}")


@app.route("/payment-success", methods=["POST"])
def payment_success():

    if "user_id" not in session:
        return jsonify({"success": False, "error": "Please login first"}), 401

    data = request.get_json(silent=True) or {}

    course_id = data.get("course_id")
    payment_id = data.get("razorpay_payment_id")
    order_id = data.get("razorpay_order_id")
    signature = data.get("razorpay_signature")

    if not all([course_id, payment_id, order_id, signature]):
        return jsonify({"success": False, "error": "Payment details missing"}), 400

    conn = None
    cursor = None

    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature
        })

        payment = client.payment.fetch(payment_id)
        order = client.order.fetch(order_id)

        if payment["status"] != "captured":
            return jsonify({"success": False, "error": "Payment not captured"}), 400

        if payment["order_id"] != order_id:
            return jsonify({"success": False, "error": "Order mismatch"}), 400

        expected_receipt = f"course-{course_id}-user-{session['user_id']}"

        if order["receipt"] != expected_receipt:
            return jsonify({"success": False, "error": "Invalid course order"}), 400

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, price FROM courses WHERE id=%s",
            (course_id,)
        )
        course = cursor.fetchone()

        if not course:
            return jsonify({"success": False, "error": "Course not found"}), 404

        expected_amount = int(round(float(course["price"]) * 100))

        if (
            payment["amount"] != expected_amount
            or order["amount"] != expected_amount
            or payment["currency"] != "INR"
        ):
            return jsonify({"success": False, "error": "Payment amount mismatch"}), 400
# 05/12/2026
        # cursor.execute(
        #     "SELECT id FROM purchases WHERE payment_id=%s",
        #     (payment_id,)
        # )

        # if cursor.fetchone():
        #     return jsonify({"success": True, "message": "Course already activated"})
        
        
                # Check whether this payment ID already exists
        cursor.execute("""
            SELECT id, user_id, course_id
            FROM purchases
            WHERE payment_id = %s
        """, (payment_id,))

        existing_payment = cursor.fetchone()

        if existing_payment:
            if (
                existing_payment["user_id"] == session["user_id"]
                and existing_payment["course_id"] == int(course_id)
            ):
                return jsonify({
                    "success": True,
                    "message": "Course already activated"
                })

            return jsonify({
                "success": False,
                "error": "Payment already used for another account or course"
            }), 400
        
        
        
        
        

        purchase_date = datetime.now()
        expiry_date = purchase_date + relativedelta(months=6)

        cursor.execute("""
            INSERT INTO purchases
            (user_id, email, course_id, amount, payment_id,
             payment_status, purchase_date, expiry_date)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            session["user_id"],
            session["email"],
            course_id,
            course["price"],
            payment_id,
            "success",
            purchase_date,
            expiry_date
        ))

        cursor.execute("""
            SELECT id FROM enrollments
            WHERE user_id=%s AND course_id=%s
        """, (session["user_id"], course_id))

        if not cursor.fetchone():
            cursor.execute("""
                INSERT INTO enrollments (user_id, course_id)
                VALUES (%s, %s)
            """, (session["user_id"], course_id))

        conn.commit()

        return jsonify({
            "success": True,
            "message": "Payment verified and course activated",
            "course_id": course_id
        })

    except razorpay.errors.SignatureVerificationError:
        return jsonify({"success": False, "error": "Invalid payment signature"}), 400

    except Exception:
        if conn:
            conn.rollback()
        app.logger.exception("Payment verification failed")
        return jsonify({"success": False, "error": "Payment verification failed"}), 500

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()





@app.route('/')
def home():

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    search = request.args.get('search')

    query = "SELECT * FROM courses"
    params = []

    if search:
        query += " WHERE title LIKE %s"
        params.append(f"%{search}%")

    cursor.execute(query, tuple(params))
    courses = cursor.fetchall()

    cursor.execute(
        "SELECT * FROM courses ORDER BY id DESC LIMIT 8"
    )
    new_courses = cursor.fetchall()

    purchased_courses = []

    if 'user_id' in session:
        cursor.execute("""
            SELECT course_id
            FROM purchases
            WHERE user_id=%s
            AND payment_status='success'
            AND expiry_date >= NOW()
        """, (session['user_id'],))

        purchased_courses = [
            row['course_id'] for row in cursor.fetchall()
        ]

    # Fetch active homepage sections
    cursor.execute("""
        SELECT *
        FROM homepage_settings
        WHERE is_active = 1
    """)

    homepage_settings = {
        row['section_key']: row
        for row in cursor.fetchall()
    }

    cursor.close()
    conn.close()

    return render_template(
        "home.html",
        courses=courses,
        new_courses=new_courses,
        purchased_courses=purchased_courses,
        homepage_settings=homepage_settings
    )

    
    

    
# ---------------- REGISTER ----------------
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']

        # ✅ Always Student
        role = "student"

        hashed_password = generate_password_hash(password)

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT id FROM users WHERE email=%s",
            (email,)
        )

        if cursor.fetchone():
            flash("Email already registered.", "danger")
            cursor.close()
            conn.close()
            return redirect(url_for("register"))

        cursor.execute("""
            INSERT INTO users
            (name,email,password,role)
            VALUES(%s,%s,%s,%s)
        """,(
            name,
            email,
            hashed_password,
            role
        ))

        conn.commit()

        cursor.close()
        conn.close()


        flash("Registration Successful. Please Login.", "success")

        course_id = request.form.get("course_id")

        if course_id and course_id.isdigit():
            return redirect(
                url_for("login", course_id=course_id)
            )

        return redirect(url_for("login"))

    return render_template("register.html")




# ---------------- LOGIN ----------------
@app.route('/login', methods=['GET', 'POST'])
def login():

    course_id = request.args.get("course_id")

    if request.method == 'POST':

        course_id = request.form.get("course_id")
        email = request.form['email'].strip()
        password = request.form['password'].strip()

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email=%s",
            (email,)
        )

        user = cursor.fetchone()

        cursor.close()
        conn.close()

        print("USER DATA:", user)

        if user:
            print("DB ROLE:", user[4])

        if user and check_password_hash(user[3], password):

            # Save user session
            session['user_id'] = user[0]
            session['user_name'] = user[1]
            session['email'] = user[2]
            session['role'] = user[4]

            print("LOGIN USER:", user)
            print("SAVED SESSION ROLE:", repr(session.get("role")))
            print("LOGIN SUCCESS → ROLE:", session['role'])

            # Redirect to Dashboard after successful login
            return redirect(url_for('dashboard'))

        else:
            flash("Invalid email or password.", "danger")

    return render_template('login.html')




# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    user_id = session['user_id']
    role = session.get('role')

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    purchased_course_ids = []

    if role == "admin":
        cursor.execute("""
            SELECT *
            FROM courses
            ORDER BY id DESC
        """)
        courses = cursor.fetchall()

    elif role == "instructor":
        cursor.execute("""
            SELECT *
            FROM courses
            WHERE instructor_id = %s
            ORDER BY id DESC
        """, (user_id,))
        courses = cursor.fetchall()

    else:
        # All available courses for students
        cursor.execute("""
            SELECT *
            FROM courses
            ORDER BY id DESC
        """)
        courses = cursor.fetchall()

        # Get only active and successfully purchased courses
        cursor.execute("""
            SELECT DISTINCT course_id
            FROM purchases
            WHERE user_id = %s
              AND payment_status = 'success'
              AND expiry_date >= NOW()
        """, (user_id,))

        purchased_rows = cursor.fetchall()

        purchased_course_ids = [
            row['course_id'] for row in purchased_rows
        ]

    cursor.close()
    conn.close()

    return render_template(
        'dashboard.html',
        courses=courses,
        purchased_course_ids=purchased_course_ids,
        progress_percent=0,
        user_name=session.get('user_name'),
        role=role
    )


# ---------------- ALL COURSES ----------------

@app.route('/courses')
def courses():

    category = request.args.get("category")

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    if category == "python":
        cursor.execute(
            "SELECT * FROM courses WHERE title LIKE '%python%'"
        )

    elif category == "ai":
        cursor.execute(
            "SELECT * FROM courses WHERE title LIKE '%ai%' OR title LIKE '%machine%'"
        )

    elif category == "web":
        cursor.execute(
            "SELECT * FROM courses WHERE title LIKE '%react%' OR title LIKE '%node%' OR title LIKE '%web%'"
        )

    elif category == "cyber":
        cursor.execute(
            "SELECT * FROM courses WHERE title LIKE '%cyber%'"
        )

    elif category == "data":
        cursor.execute(
            "SELECT * FROM courses WHERE title LIKE '%data%'"
        )

    else:
        cursor.execute("SELECT * FROM courses")

    courses = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "courses.html",
        courses=courses,
        role=session.get("role"),
        user_name=session.get("user_name")
    )


# 05/12/2026
# # ---------------- RAZORPAY ORDER CREATION 05/12/2026----------------

# @app.route("/create-order/<int:course_id>", methods=["POST"])
# def create_order(course_id):

#     if "user_id" not in session:
#         return jsonify({"error": "Please login first"}), 401

#     if session.get("role") != "student":
#         return jsonify({"error": "Only students can purchase courses"}), 403

#     conn = get_db()
#     cursor = conn.cursor(dictionary=True)

#     try:
#         cursor.execute(
#             "SELECT id, title, price FROM courses WHERE id=%s",
#             (course_id,)
#         )

#         course = cursor.fetchone()

#         if not course:
#             return jsonify({"error": "Course not found"}), 404

#         amount = int(round(float(course["price"]) * 100))

#         if amount <= 0:
#             return jsonify({"error": "This course does not require payment"}), 400

#         order_data = {
#             "amount": amount,
#             "currency": "INR",
#             "receipt": f"course-{course_id}-user-{session['user_id']}"
#         }

#         order = client.order.create(data=order_data)

#         return jsonify({
#             "order_id": order["id"],
#             "amount": amount,
#             "currency": "INR",
#             "key": RAZORPAY_KEY_ID,
#             "course_id": course_id,
#             "course_title": course["title"]
#         })

#     except Exception:
#         app.logger.exception("Razorpay order creation failed")
#         return jsonify({"error": "Unable to create payment order"}), 500

#     finally:
#         cursor.close()
#         conn.close()



# ---------------- RAZORPAY ORDER CREATION ----------------

@app.route("/create-order/<int:course_id>", methods=["POST"])
def create_order(course_id):
    print("\n========== SESSION DEBUG ==========")
    print("USER ID:", session.get("user_id"))
    print("USER ROLE:", repr(session.get("role")))
    print("===================================\n")

    if "user_id" not in session:
        return jsonify({"error": "Please login first"}), 401

    if session.get("role") != "student":
        return jsonify({"error": "Only students can purchase courses"}), 403

    conn = None
    cursor = None

    try:
        # Check Razorpay credentials
        if not RAZORPAY_KEY_ID or not RAZORPAY_KEY_SECRET:
            app.logger.error("Razorpay credentials are missing")
            return jsonify({"error": "Payment configuration missing"}), 500

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute(
            "SELECT id, title, price FROM courses WHERE id=%s",
            (course_id,)
        )

        course = cursor.fetchone()

        if not course:
            return jsonify({"error": "Course not found"}), 404

        amount = int(round(float(course["price"]) * 100))

        if amount <= 0:
            return jsonify({"error": "Invalid course amount"}), 400

        order_data = {
            "amount": amount,
            "currency": "INR",
            "receipt": f"course-{course_id}-user-{session['user_id']}"
        }

        order = client.order.create(data=order_data)

        return jsonify({
            "order_id": order["id"],
            "amount": order["amount"],
            "currency": order["currency"],
            "key": RAZORPAY_KEY_ID,
            "course_id": course_id,
            "course_title": course["title"]
        })

    except Exception as e:
        app.logger.exception("Razorpay order creation failed")

        return jsonify({
            "error": "Unable to create payment order. Check server logs."
        }), 500

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()



# 05/12/2026
# # ---------------- ENROLL ----------------
# @app.route('/enroll/<int:course_id>')
# def enroll(course_id):

#     # 🔐 अगर login नहीं है → login page
#     if 'user_id' not in session:
#         return redirect('/login')

#     # 🔐 अगर student नहीं है
#     if session.get('role') != 'student':
#         return "Only students can enroll ❌"

#     user_id = session['user_id']

#     conn = get_db()
#     cursor = conn.cursor()

#     cursor.execute(
#         "SELECT * FROM enrollments WHERE student_id=%s AND course_id=%s",
#         (user_id, course_id)
#     )

#     if cursor.fetchone():
#         return redirect(url_for('dashboard'))

#     cursor.execute(
#         "INSERT INTO enrollments (student_id, course_id) VALUES (%s, %s)",
#         (user_id, course_id)
#     )
#     conn.commit()

#     cursor.close()
#     conn.close()

#     return redirect(url_for('dashboard'))







# ---------------- ADD COURSE ----------------
@app.route('/add-course', methods=['GET', 'POST'])
@login_required
@instructor_required  # @admin_required
def add_course():

    if request.method == "POST":

        title = request.form.get('title')
        description = request.form.get('description')
        video_url = request.form.get('video_url')
        price = request.form.get('price', 0)
        category = request.form.get('category')
        level = request.form.get('level')

        # ---------------- ADDITIONAL COURSE INFORMATION ----------------
        duration = request.form.get('duration')
        learning_outcomes = request.form.get('learning_outcomes')
        prerequisites = request.form.get('prerequisites')
        tools_required = request.form.get('tools_required')
        target_audience = request.form.get('target_audience')
        career_outcomes = request.form.get('career_outcomes')

        # ---------------- THUMBNAIL UPLOAD (CLOUDINARY) ----------------
        thumbnail_file = request.files.get('thumbnail_file')
        thumbnail_path = ""

        if not thumbnail_file or thumbnail_file.filename == "":
            flash("Please upload a course thumbnail.", "error")
            return redirect(url_for('add_course'))

        allowed_extensions = {'png', 'jpg', 'jpeg', 'webp', 'gif'}

        original_filename = secure_filename(thumbnail_file.filename)
        extension = (
            original_filename.rsplit('.', 1)[-1].lower()
            if '.' in original_filename else ''
        )

        if extension not in allowed_extensions:
            flash("Only PNG, JPG, JPEG, WEBP and GIF images are allowed.", "error")
            return redirect(url_for('add_course'))

        # Upload thumbnail to Cloudinary
        try:
            upload_result = cloudinary.uploader.upload(
                thumbnail_file,
                folder="lms/thumbnails",
                resource_type="image"
            )

            thumbnail_path = upload_result["secure_url"]

        except Exception as e:
            print("Cloudinary thumbnail upload error:", str(e))
            flash("Thumbnail upload failed. Please try again.", "error")
            return redirect(url_for('add_course'))

        # ---------------- PDF UPLOAD ----------------
        pdf_file = request.files.get("course_pdf")
        pdf_path = ""

        if pdf_file and pdf_file.filename != "":
            filename = secure_filename(pdf_file.filename)

            os.makedirs(
                os.path.join(app.root_path, "uploads", "pdfs"),
                exist_ok=True
            )

            pdf_file.save(
                os.path.join(app.root_path, "uploads", "pdfs", filename)
            )

            pdf_path = "pdfs/" + filename

        # ---------------- DEFAULT VIDEO URL ----------------
        if not video_url:
            title_lower = str(title).lower()

            if "python" in title_lower:
                video_url = "https://www.youtube.com/embed/rfscVS0vtbw"
            elif "java" in title_lower:
                video_url = "https://www.youtube.com/embed/eIrMbAQSU34"
            elif "react" in title_lower:
                video_url = "https://www.youtube.com/embed/bMknfKXIFA8"
            elif "javascript" in title_lower:
                video_url = "https://www.youtube.com/embed/PkZNo7MFNFg"
            else:
                video_url = "https://www.youtube.com/embed/rfscVS0vtbw"

        # ---------------- SAVE COURSE IN DATABASE ----------------
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO courses (
                title,
                description,
                instructor_id,
                video_url,
                price,
                category,
                level,
                thumbnail,
                pdf_path,
                duration,
                learning_outcomes,
                prerequisites,
                tools_required,
                target_audience,
                career_outcomes
            )
            VALUES (
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s,
                %s, %s, %s, %s, %s
            )
        """, (
            title,
            description,
            session['user_id'],
            video_url,
            price,
            category,
            level,
            thumbnail_path,
            pdf_path,
            duration,
            learning_outcomes,
            prerequisites,
            tools_required,
            target_audience,
            career_outcomes
        ))

        conn.commit()
        course_id = cursor.lastrowid

        # Generate AI Quiz
        generate_ai_quiz(title, course_id)

        cursor.close()
        conn.close()

        return redirect(url_for("add_lesson", course_id=course_id))

    return render_template('add_course.html')







@app.route('/edit-course/<int:course_id>', methods=['GET', 'POST'])
@login_required
@instructor_required
def edit_course(course_id):

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    # Existing course fetch
    cursor.execute(
        "SELECT * FROM courses WHERE id=%s",
        (course_id,)
    )
    course = cursor.fetchone()

    if not course:
        cursor.close()
        conn.close()
        return "Course not found", 404

    if request.method == "POST":

        title = request.form.get('title')
        description = request.form.get('description')
        price = request.form.get('price', 0)
        category = request.form.get('category')
        level = request.form.get('level')
        video_url = request.form.get('video_url')

        # New course information
        duration = request.form.get('duration')
        learning_outcomes = request.form.get('learning_outcomes')
        prerequisites = request.form.get('prerequisites')
        tools_required = request.form.get('tools_required')
        target_audience = request.form.get('target_audience')
        career_outcomes = request.form.get('career_outcomes')

        # Keep existing thumbnail and PDF
        thumbnail_path = course.get('thumbnail') or ""
        pdf_path = course.get('pdf_path') or ""

        # Optional new thumbnail - CLOUDINARY
        thumbnail_file = request.files.get('thumbnail_file')

        if thumbnail_file and thumbnail_file.filename:

            original_filename = secure_filename(thumbnail_file.filename)

            extension = (
                original_filename.rsplit('.', 1)[-1].lower()
                if '.' in original_filename else ''
            )

            if extension not in ['jpg', 'jpeg', 'png', 'webp', 'gif']:
                cursor.close()
                conn.close()
                return "Invalid thumbnail format", 400

            try:
                upload_result = cloudinary.uploader.upload(
                    thumbnail_file,
                    folder="lms/thumbnails",
                    resource_type="image"
                )

                thumbnail_path = upload_result["secure_url"]

            except Exception as e:
                print("Cloudinary thumbnail upload error:", str(e))
                cursor.close()
                conn.close()
                flash("Thumbnail upload failed. Please try again.", "error")
                return redirect(url_for('edit_course', course_id=course_id))

        # Optional new PDF
        pdf_file = request.files.get('course_pdf')

        if pdf_file and pdf_file.filename:

            filename = secure_filename(pdf_file.filename)

            if not filename.lower().endswith('.pdf'):
                cursor.close()
                conn.close()
                return "Only PDF files are allowed", 400

            pdf_folder = os.path.join(
                app.root_path, 'uploads', 'pdfs'
            )
            os.makedirs(pdf_folder, exist_ok=True)

            pdf_file.save(os.path.join(pdf_folder, filename))
            pdf_path = "pdfs/" + filename

        # Update selected course only
        cursor.execute("""
            UPDATE courses
            SET title=%s,
                description=%s,
                price=%s,
                category=%s,
                level=%s,
                video_url=%s,
                thumbnail=%s,
                pdf_path=%s,
                duration=%s,
                learning_outcomes=%s,
                prerequisites=%s,
                tools_required=%s,
                target_audience=%s,
                career_outcomes=%s
            WHERE id=%s
        """, (
            title,
            description,
            price,
            category,
            level,
            video_url,
            thumbnail_path,
            pdf_path,
            duration,
            learning_outcomes,
            prerequisites,
            tools_required,
            target_audience,
            career_outcomes,
            course_id
        ))

        conn.commit()

        cursor.close()
        conn.close()

        return redirect(url_for('manage_course', course_id=course_id))

    cursor.close()
    conn.close()

    return render_template(
        'edit_course.html',
        course=course
    )





@app.route('/add-assignment/<int:course_id>')
@login_required
@instructor_required
def add_assignment(course_id):
    if request.method == 'POST':
        title = request.form['title']

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO assignments (course_id, title) VALUES (%s,%s)",
            (course_id, title)
        )
        conn.commit()

        cursor.close()
        conn.close()

        return redirect(url_for('dashboard'))

    return render_template('add_assignment.html', course_id=course_id)

@app.route('/assignments/<int:course_id>')
def view_assignments(course_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM assignments WHERE course_id=%s",
        (course_id,)
    )
    assignments = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('assignments.html', assignments=assignments, course_id=course_id)



@app.route('/submit/<int:assignment_id>', methods=['POST'])
def submit_assignment(assignment_id):
    print("🔥 SUBMIT CLICKED") 
    import os
    import uuid
    from datetime import datetime

    file = request.files['file']

    # original filename
    original_name = file.filename

    # extension
    ext = original_name.split('.')[-1]

    # short name
    short_name = original_name.split('.')[0].replace(" ", "_")[:10]

    # timestamp
    timestamp = datetime.now().strftime("%Y%m%dT%H%M%S")

    # random id
    random_id = str(uuid.uuid4())[:4]

    # final filename
    filename = f"{session['user_id']}_{timestamp}_{random_id}_{short_name}.{ext}"

    # save file
    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))


    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO submissions (assignment_id, student_id, file) VALUES (%s,%s,%s)",
        (assignment_id, session['user_id'], filename)
    )
    conn.commit()

    cursor.execute("SELECT course_id FROM assignments WHERE id=%s", (assignment_id,))
    course = cursor.fetchone()
    course_id = course[0]

    # 🔥 फिर close
    cursor.close()
    conn.close()

    flash("Assignment Submitted Successfully ✅")
    return redirect(url_for('view_assignments', course_id=course_id))

# ---------------- ADMIN APPROVE COURSE ----------------
@app.route('/approve/<int:course_id>')
@login_required
@admin_required
def approve(course_id):
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE courses SET status='approved' WHERE id=%s",
        (course_id,)
    )
    conn.commit()

    cursor.close()
    conn.close()

    return redirect(url_for('dashboard'))


# ---------------- LOGOUT ----------------
@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/submissions/<int:assignment_id>')
def view_submissions_new(assignment_id):

    conn = get_db()
    cursor = conn.cursor(dictionary=True)   # 👈 बहुत जरूरी

    cursor.execute("""
        SELECT s.id, s.file, s.marks, u.name
        FROM submissions s
        JOIN users u ON s.student_id = u.id
        WHERE s.assignment_id = %s
    """, (assignment_id,))

    data = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('submissions.html', data=data)

@app.route('/give-marks/<int:submission_id>', methods=['POST'])
def give_marks(submission_id):
    marks = request.form['marks']

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE submissions SET marks=%s WHERE id=%s",
        (marks, submission_id)
    )
    conn.commit()

    cursor.execute("SELECT assignment_id FROM submissions WHERE id=%s", (submission_id,))
    assignment = cursor.fetchone()

    cursor.close()
    conn.close()

    return redirect(url_for('view_submissions_new', assignment_id=assignment[0]))

@app.route('/my-marks')
def my_marks():
    if session.get('role') != 'student':
        return "Access Denied ❌"

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT a.title, s.marks
        FROM submissions s
        JOIN assignments a ON s.assignment_id = a.id
        WHERE s.student_id = %s
    """, (session['user_id'],))

    data = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template('my_marks.html', data=data)


@app.route('/course/<int:course_id>')
def course_detail(course_id):

    selected_lesson_id = request.args.get("lesson", type=int)
    # Login check
    if 'user_id' not in session:
        flash("Please login first.", "warning")
        return redirect(url_for("login"))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    # Course
    cursor.execute("SELECT * FROM courses WHERE id=%s", (course_id,))
    course = cursor.fetchone()

    if not course:
        cursor.close()
        conn.close()
        return "Course not found", 404

    user_id = session.get('user_id')

  # ===========================
# 🔒 Role Based Access
# ===========================

    user_role = session.get("role")

    # Sirf Student ke liye purchase check
    if user_role == "student":

        cursor.execute("""
            SELECT *
            FROM purchases
            WHERE user_id=%s
            AND course_id=%s
            AND payment_status='success'
            AND expiry_date >= NOW()
        """, (user_id, course_id))

        purchased = cursor.fetchone()

        if not purchased:
            cursor.close()
            conn.close()

            flash(
                "Please purchase this course first to access the content.",
                "warning"
            )

            return redirect(url_for("courses"))

# Admin aur Instructor ko direct access

    # Lessons
    cursor.execute("""
        SELECT *
        FROM lessons
        WHERE course_id=%s
        ORDER BY lesson_order ASC
    """, (course_id,))

    lessons = cursor.fetchall()

    # Selected lesson decide karo
    if selected_lesson_id:
            current_lesson = next(
            (lesson for lesson in lessons if lesson["id"] == selected_lesson_id),
            None
            )
    else:
            current_lesson = lessons[0] if lessons else None

    selected_lesson = request.args.get("lesson")
    print("Selected Lesson =", selected_lesson)

    
    # ==========================
    # Lesson Unlock Logic
    # ==========================

    user_role = session.get("role")

    # Admin aur Instructor: All lessons unlocked
    if user_role in ("admin", "instructor"):

        for lesson in lessons:
            lesson["locked"] = False

    # Student: Unlock next lesson after passing previous quiz
    else:

        cursor.execute("""
            SELECT lp.lesson_id
            FROM lesson_progress lp
            JOIN lessons l ON l.id = lp.lesson_id
            WHERE lp.student_id = %s
            AND lp.quiz_passed = 1
            AND l.course_id = %s
        """, (user_id, course_id))

        passed_lessons = [
            row["lesson_id"] for row in cursor.fetchall()
        ]

        for i in range(len(lessons)):

            # First lesson is always unlocked
            if i == 0:
                lessons[i]["locked"] = False

            else:
                previous_id = lessons[i - 1]["id"]
                lessons[i]["locked"] = previous_id not in passed_lessons

    # ==========================
    # Completed Lessons
    # ==========================

    cursor.execute("""
        SELECT lesson_id
        FROM progress
        WHERE user_id = %s
    """, (user_id,))

    completed_lessons = [
        row["lesson_id"] for row in cursor.fetchall()
    ]

    # ==========================
    # Last Watched Lesson
    # ==========================

    cursor.execute("""
        SELECT lesson_id
        FROM progress
        WHERE user_id = %s
        AND last_watched = TRUE
        ORDER BY id DESC
        LIMIT 1
    """, (user_id,))

    last = cursor.fetchone()
    last_lesson_id = last["lesson_id"] if last else None

    # ==========================
    # Course Progress
    # ==========================

    total = len(lessons)
    completed = len(completed_lessons)

    progress_percent = (
        int((completed / total) * 100)
        if total > 0 else 0
    )

    if progress_percent > 100:
        progress_percent = 100

    # ==========================
    # Close Database
    # ==========================

    cursor.close()
    conn.close()

    # ==========================
    # Render Course Detail Page
    # ==========================

    return render_template(
        "course_detail.html",
        course=course,
        lessons=lessons,
        completed_lessons=completed_lessons,
        last_lesson_id=last_lesson_id,
        progress_percent=progress_percent,
        course_id=course_id,
        current_lesson=current_lesson
    )


# 05/12/2026
# @app.route('/lesson/<int:lesson_id>')
# def lesson_detail(lesson_id):

#     if 'user_id' not in session:
#         return redirect(url_for('login'))

#     conn = get_db()
#     cursor = conn.cursor(dictionary=True)

#     cursor.execute("""
#         SELECT *
#         FROM lessons
#         WHERE id=%s
#     """, (lesson_id,))

#     lesson = cursor.fetchone()

#     if not lesson:
#         cursor.close()
#         conn.close()
#         return "Lesson not found", 404

#     cursor.close()
#     conn.close()

#     return render_template(
#         "lesson_detail.html",
#         lesson=lesson
#     )


@app.route('/lesson/<int:lesson_id>')
def lesson_detail(lesson_id):

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT *
        FROM lessons
        WHERE id=%s
    """, (lesson_id,))

    lesson = cursor.fetchone()

    if not lesson:
        cursor.close()
        conn.close()
        return "Lesson not found", 404

    # Student ke liye active purchase verify karo
    if session.get("role") == "student":

        cursor.execute("""
            SELECT id
            FROM purchases
            WHERE user_id=%s
            AND course_id=%s
            AND payment_status='success'
            AND expiry_date >= NOW()
            LIMIT 1
        """, (session["user_id"], lesson["course_id"]))

        purchase = cursor.fetchone()

        if not purchase:
            cursor.close()
            conn.close()
            flash("Please purchase this course first.", "warning")
            return redirect(url_for("courses"))

    cursor.close()
    conn.close()

    return render_template(
        "lesson_detail.html",
        lesson=lesson
    )



@app.route("/manage-course/<int:course_id>")
@login_required
def manage_course(course_id):

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM courses WHERE id=%s",
        (course_id,)
    )
    course = cursor.fetchone()

    cursor.execute("""
        SELECT *
        FROM lessons
        WHERE course_id=%s
        ORDER BY lesson_order
    """, (course_id,))

    lessons = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "manage_course.html",
        course=course,
        lessons=lessons
    )
    

@app.route("/delete-lesson/<int:lesson_id>")
@login_required
def delete_lesson(lesson_id):

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    # Lesson ka course_id nikaalo
    cursor.execute(
        "SELECT course_id FROM lessons WHERE id=%s",
        (lesson_id,)
    )

    lesson = cursor.fetchone()

    if not lesson:
        cursor.close()
        conn.close()
        return "Lesson Not Found"

    course_id = lesson["course_id"]

    # Lesson delete karo
    cursor.execute(
        "DELETE FROM lessons WHERE id=%s",
        (lesson_id,)
    )

    conn.commit()

    cursor.close()
    conn.close()

    return redirect(url_for("manage_course", course_id=course_id))
    
    

@app.route("/delete-course/<int:course_id>")
@login_required
def delete_course(course_id):

    conn = get_db()
    cursor = conn.cursor()

    # course ke lessons delete
    cursor.execute(
        "DELETE FROM lessons WHERE course_id=%s",
        (course_id,)
    )

    # course delete
    cursor.execute(
        "DELETE FROM courses WHERE id=%s",
        (course_id,)
    )

    conn.commit()

    cursor.close()
    conn.close()

    return redirect(url_for("courses"))


    
    
@app.route("/edit-lesson/<int:lesson_id>", methods=["GET", "POST"])
@login_required
def edit_lesson(lesson_id):

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    if request.method == "POST":

        title = request.form["title"]
        description = request.form["description"]
        youtube_url = request.form["youtube_url"]
        lesson_order = request.form["lesson_order"]

        pdf_path = request.form.get("old_pdf", "")
        ppt_path = request.form.get("old_ppt", "")
        quiz_docx_path = request.form.get("old_quiz_docx", "")

        pdf = request.files.get("pdf_file")

        if pdf and pdf.filename:
            filename = secure_filename(pdf.filename)

            os.makedirs("uploads/pdfs", exist_ok=True)

            pdf.save(os.path.join("uploads/pdfs", filename))

            print("PDF SAVED:", filename)
            print("FULL PATH:", os.path.abspath(os.path.join("uploads/pdfs", filename)))
            print("EXISTS:", os.path.exists(os.path.join("uploads/pdfs", filename)))

            pdf_path = "uploads/pdfs/" + filename

        ppt = request.files.get("ppt_file")

        if ppt and ppt.filename:
            filename = secure_filename(ppt.filename)

            os.makedirs("uploads/ppts", exist_ok=True)

            ppt.save(os.path.join("uploads/ppts", filename))
            
            
            
            print("PPT SAVED:", filename)
            print("FULL PATH:", os.path.abspath(os.path.join("uploads/ppts", filename)))
            print("EXISTS:", os.path.exists(os.path.join("uploads/ppts", filename)))
            

            ppt_path = "uploads/ppts/" + filename



            # ==========================
            # Quiz DOCX Upload
            # ==========================

        quiz_docx = request.files.get("quiz_docx")

        print("QUIZ FILE =", quiz_docx)

        if quiz_docx:
            print("FILENAME =", quiz_docx.filename)

        if quiz_docx and quiz_docx.filename:

            filename = secure_filename(quiz_docx.filename)

            os.makedirs("uploads/quizzes", exist_ok=True)

            quiz_path = os.path.join("uploads/quizzes", filename)

            quiz_docx.save(quiz_path)
            quiz_docx_path = quiz_path

            print("QUIZ PATH =", quiz_docx_path)

            # Purane quiz delete
            cursor.execute(
            "DELETE FROM quiz_questions WHERE lesson_id=%s",
            (lesson_id,)
            )

            conn.commit()
            print("CURRENT LESSON ID =", lesson_id)
            print("IMPORTING INTO LESSON =", lesson_id)
                # Naya quiz import
            parse_quiz_docx(quiz_path, lesson_id)

            print("QUIZ UPDATED")

            

        cursor.execute("""
        UPDATE lessons
        SET
            title=%s,
            description=%s,
            youtube_url=%s,
            pdf_file=%s,
            ppt_file=%s,
            quiz_docx=%s,
            lesson_order=%s
        WHERE id=%s
        """, (
            title,
            description,
            youtube_url,
            pdf_path,
            ppt_path,
            quiz_docx_path,
            lesson_order,
            lesson_id
        ))

        conn.commit()

        cursor.execute(
            "SELECT course_id FROM lessons WHERE id=%s",
            (lesson_id,)
        )

        lesson = cursor.fetchone()

        cursor.close()
        conn.close()

        return redirect(
            url_for(
                "manage_course",
                course_id=lesson["course_id"]
            )
        )

    cursor.execute(
        "SELECT * FROM lessons WHERE id=%s",
        (lesson_id,)
    )

    lesson = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template(
        "edit_lesson.html",
        lesson=lesson
    )
    

@app.route('/mark_complete/<int:lesson_id>')
def mark_complete(lesson_id):

    # 🔥 user_id लो
    user_id = session.get('user_id')

    # ❗ अगर login नहीं है
    if not user_id:
        return "User not logged in ❌"

    conn = get_db()
    cursor = conn.cursor()

    # 🔥 पहले old last_watched reset करो
    cursor.execute("""
    UPDATE progress SET last_watched=0 
    WHERE user_id=%s
    """, (user_id,))
    
    cursor.execute("""
    SELECT course_id
    FROM lessons
    WHERE id=%s
    """, (lesson_id,))

    lesson = cursor.fetchone()
    course_id = lesson[0]

    # 🔥 insert/update
    cursor.execute("""
    INSERT INTO progress
    (user_id, course_id, lesson_id, completed, last_watched)
    VALUES (%s, %s, %s, 1, 1)
    """, (user_id, course_id, lesson_id))

    conn.commit()

    cursor.close()
    conn.close()

    return "done"

@app.route('/mark_last_watched/<int:lesson_id>')
def mark_last_watched(lesson_id):
    user_id = session.get('user_id')

    conn = get_db()
    cursor = conn.cursor()

    # reset old
    cursor.execute("UPDATE progress SET last_watched = 0 WHERE user_id = %s", (user_id,))

    # set new
    cursor.execute("""
        UPDATE progress 
        SET last_watched = 1 
        WHERE user_id = %s AND lesson_id = %s
    """, (user_id, lesson_id))

    conn.commit()
    cursor.close()
    conn.close()

    return "OK"


@app.route('/buy/<int:course_id>')
def buy_course(course_id):

    if 'user_id' not in session:
        return redirect(url_for('login'))

    flash("Please use the Buy Course button to complete payment.", "warning")
    return redirect(url_for('courses'))


@app.route('/my-courses')
def my_courses():

    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

# 05/12/2026
    # cursor.execute("""
    #     SELECT courses.*
    #     FROM purchases
    #     JOIN courses
    #     ON purchases.course_id = courses.id
    #     WHERE purchases.user_id=%s
    # """, (user_id,))

    
    cursor.execute("""
        SELECT DISTINCT c.*
        FROM purchases p
        JOIN courses c
            ON p.course_id = c.id
        WHERE p.user_id = %s
          AND p.payment_status = 'success'
          AND p.expiry_date >= NOW()
    """, (user_id,))


    courses = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'my_courses.html',
        courses=courses
    )


@app.route("/create-test-db")
def create_test_db():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS courses (
        id INT AUTO_INCREMENT PRIMARY KEY,
        title VARCHAR(255)
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quizzes (
        id INT AUTO_INCREMENT PRIMARY KEY,
        course_id INT,
        question TEXT,
        option1 TEXT,
        option2 TEXT,
        option3 TEXT,
        option4 TEXT,
        correct_answer TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS quiz_results (
        id INT AUTO_INCREMENT PRIMARY KEY,
        user_id INT,
        course_id INT,
        score INT,
        passed TINYINT(1)
    )
    """)

    cursor.execute("""
    INSERT INTO courses (title)
    VALUES (%s)
    """, ("Python Course",))

    conn.commit()
    cursor.close()
    conn.close()

    return "DB Created"

@app.route("/tables")
def tables():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("SHOW TABLES")

    tables = cursor.fetchall()

    cursor.close()
    conn.close()

    return str(tables)



@app.route("/quiz/<int:lesson_id>", methods=["GET", "POST"])
def quiz(lesson_id):

        if "user_id" not in session:
            return redirect(url_for("login"))

        user_id = session["user_id"]

        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        # Lesson se course_id nikalo
        cursor.execute("""
            SELECT course_id
            FROM lessons
            WHERE id=%s
        """, (lesson_id,))




        lesson = cursor.fetchone()

        if not lesson:
            cursor.close()
            conn.close()
            return "Lesson not found"

        course_id = lesson["course_id"]

        print("URL LESSON ID =", lesson_id)

                # Verify active purchase for students
        if session.get("role") == "student":
            cursor.execute("""
                SELECT id
                FROM purchases
                WHERE user_id = %s
                  AND course_id = %s
                  AND payment_status = 'success'
                  AND expiry_date >= NOW()
                LIMIT 1
            """, (user_id, course_id))

            purchase = cursor.fetchone()

            if not purchase:
                cursor.close()
                conn.close()
                flash("Please purchase this course first.", "warning")
                return redirect(url_for("courses"))

        cursor.execute("""
        SELECT *
        FROM quiz_questions
        WHERE lesson_id=%s
        ORDER BY id
        """, (lesson_id,))

        quizzes = cursor.fetchall()

        print("TOTAL QUIZZES =", len(quizzes))

        for q in quizzes:
            print(q)



        # POST
        if request.method == "POST":
            
            import uuid
            
            certificate_id = "AIC-" + str(uuid.uuid4())[:8].upper()      

            score = 0

            for quiz in quizzes:
                print("------------------")
                print("Question :", f"question_{quiz['id']}")
                print("Selected :", request.form.get(f"question_{quiz['id']}"))
                print("Correct  :", quiz["correct_answer"])
                selected = request.form.get(f"question_{quiz['id']}")
                print("------------------------")
                print("Selected :", selected)
                print("Correct  :", quiz["correct_answer"])
                if selected and selected.strip().upper() == quiz["correct_answer"].strip().upper():
                    score += 1

            total = len(quizzes)

            status = "Passed"
            certificate_id = None

            if status == "Passed":
                certificate_id = str(uuid.uuid4())[:8].upper()

            if total > 0 and score < total * 0.5:
                status = "Failed"

            # Result Save
            cursor.execute("""
                INSERT INTO results
                (
                    student_id,
                    course_id,
                    score,
                    total,
                    status,
                    certificate_id
                )
                VALUES
                (%s,%s,%s,%s,%s,%s)
            """, (
                user_id,
                course_id,
                score,
                total,
                status,
                certificate_id
            ))

            conn.commit()

            cursor.close()
            conn.close()
            
            
            # Lesson Progress Save
            if status == "Passed":

                conn = get_db()
                cursor = conn.cursor()

                cursor.execute("""
                    INSERT INTO lesson_progress
                    (
                        student_id,
                        lesson_id,
                        quiz_passed
                    )
                    VALUES
                    (%s,%s,1)
                    ON DUPLICATE KEY UPDATE
                    quiz_passed=1
                """, (
                    user_id,
                    lesson_id
                ))

                conn.commit()

            cursor.close()
            conn.close()

            # Course ke saare lessons lao
            conn = get_db()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT id
                FROM lessons
                WHERE course_id=%s
                ORDER BY id
                """, (course_id,))

            all_lessons = cursor.fetchall()


            lesson_ids = [row["id"] for row in all_lessons]

            print("lesson_ids =", lesson_ids)
            print("lesson_id =", lesson_id)

            current_index = lesson_ids.index(int(lesson_id))

            is_last_lesson = (current_index == len(lesson_ids) - 1)

            next_lesson_id = None

            if not is_last_lesson:
                next_lesson_id = lesson_ids[current_index + 1]

            cursor.close()
            conn.close()



            percentage = round((score / total) * 100) if total else 0

            return render_template(
               "quiz_results.html",
                score=score,
                total=total,
                percentage=percentage,
                status=status,
                lesson_id=lesson_id,
                course_id=course_id,
                next_lesson_id=next_lesson_id,
                is_last_lesson=is_last_lesson
            )

        cursor.close()
        conn.close()

        return render_template(
            "quiz.html",
            quizzes=quizzes,
            lesson_id=lesson_id,
            course_id=course_id
        )
        
   
   
@app.route("/certificate/<int:course_id>")
def certificate(course_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    # ==========================================
    # CHECK COURSE COMPLETION
    # ==========================================

    cursor.execute("""
        SELECT COUNT(*) AS total_lessons
        FROM lessons
        WHERE course_id=%s
    """, (course_id,))
    total_lessons = cursor.fetchone()["total_lessons"]

    cursor.execute("""
        SELECT COUNT(*) AS completed_lessons
        FROM lesson_progress lp
        JOIN lessons l ON l.id = lp.lesson_id
        WHERE lp.student_id=%s
        AND lp.quiz_passed=1
        AND l.course_id=%s
    """, (user_id, course_id))

    completed_lessons = cursor.fetchone()["completed_lessons"]

    if completed_lessons < total_lessons:
        cursor.close()
        conn.close()

        return f"""
        <h2>⚠ Course Not Completed</h2>
        <p>Please complete all lessons and quizzes before downloading certificate.</p>
        <a href='/course/{course_id}'>⬅ Back To Course</a>
        """

    # ==========================================
    # CERTIFICATE DATA
    # ==========================================

    cursor.execute("""
        SELECT
            r.certificate_id,
            r.completed_at,
            u.name,
            c.title
        FROM results r
        JOIN users u ON u.id = r.student_id
        JOIN courses c ON c.id = r.course_id
        WHERE r.student_id=%s
        AND r.course_id=%s
        AND r.status='Passed'
        ORDER BY r.id DESC
        LIMIT 1
    """, (user_id, course_id))

    data = cursor.fetchone()

    cursor.close()
    conn.close()

    if not data:
        return "Certificate not found."

    # ==========================================
    # CREATE PDF
    # ==========================================

    temp = tempfile.NamedTemporaryFile(
        delete=False,
        suffix=".pdf"
    )

    pdf = canvas.Canvas(
        temp.name,
        pagesize=landscape(A4)
    )

    width, height = landscape(A4)

    # ==========================================
    # FILE PATHS
    # ==========================================

    logo_path = os.path.join(
        "static",
        "images",
        "certificate",
        "AICore_System_logo.jpeg"
    )

    stamp_path = os.path.join(
        "static",
        "images",
        "certificate",
        "stamp.png"
    )

    sign_path = os.path.join(
        "static",
        "images",
        "certificate",
        "sign.png"
    )

    # ==========================================
    # OUTER BORDER
    # ==========================================

    pdf.setStrokeColor(colors.HexColor("#1E3A8A"))
    pdf.setLineWidth(5)

    pdf.rect(
        20,
        20,
        width - 40,
        height - 40
    )

    # ==========================================
    # WATERMARK LOGO
    # ==========================================

    if os.path.exists(logo_path):

        pdf.saveState()

        try:
            pdf.setFillAlpha(0.08)
        except:
            pass

        pdf.drawImage(
            logo_path,
            width / 2 - 120,
            height / 2 - 120,
            width=240,
            height=240,
            mask="auto"
        )

        pdf.restoreState()

    # ==========================================
    # TOP LOGO
    # ==========================================

    if os.path.exists(logo_path):

        pdf.drawImage(
            logo_path,
            width / 2 - 50,
            height - 120,
            width=100,
            height=90,
            mask="auto"
        )

    # ==========================================
    # COMPANY NAME
    # ==========================================

    pdf.setFillColor(colors.HexColor("#1E3A8A"))
    pdf.setFont("Helvetica-Bold", 28)

    pdf.drawCentredString(
        width / 2,
        height - 150,
        "AICORE SYSTEM"
    )

    # ==========================================
    # CERTIFICATE TITLE
    # ==========================================

    pdf.setFillColor(colors.HexColor("#2563EB"))
    pdf.setFont("Helvetica-Bold", 22)

    pdf.drawCentredString(
        width / 2,
        height - 190,
        "CERTIFICATE OF COMPLETION"
    )

    # ==========================================
    # PRESENTED TO
    # ==========================================

    pdf.setFillColor(colors.black)
    pdf.setFont("Helvetica", 14)

    pdf.drawCentredString(
        width / 2,
        height - 240,
        "This Certificate is proudly presented to"
    )

    # ==========================================
    # STUDENT NAME
    # ==========================================

    pdf.setFont("Helvetica-Bold", 30)

    pdf.drawCentredString(
        width / 2,
        height - 290,
        str(data["name"])
    )

    # ==========================================
    # COURSE NAME
    # ==========================================

    pdf.setFont("Helvetica", 16)

    pdf.drawCentredString(
        width / 2,
        height - 340,
        "For successfully completing the course"
    )

    pdf.setFont("Helvetica-Bold", 20)

    pdf.drawCentredString(
        width / 2,
        height - 375,
        str(data["title"])
    )

    # ==========================================
    # CERTIFICATE DETAILS
    # ==========================================

    pdf.setFont("Helvetica", 12)

    pdf.drawCentredString(
        width / 2,
        height - 430,
        f"Certificate ID : {data['certificate_id']}"
    )

    date_only = str(data["completed_at"]).split(" ")[0]

    pdf.drawCentredString(
        width / 2,
        height - 450,
        f"Date : {date_only}"
    )

    # ==========================================
    # STAMP
    # ==========================================

    if os.path.exists(stamp_path):

        pdf.drawImage(
            stamp_path,
            85,
            85,
            width=120,
            height=150,
            mask="auto"
        )

    # ==========================================
    # SIGNATURE IMAGE
    # ==========================================

    if os.path.exists(sign_path):

        pdf.drawImage(
            sign_path,
            width - 245,
            115,
            width=90,
            height=35,
            mask="auto"
        )

    # ==========================================
    # SIGNATURE LINE
    # ==========================================
    pdf.setStrokeColor(colors.HexColor("#1E3A8A"))
    pdf.setLineWidth(2)
    pdf.line(
        width - 280,
        110,
        width - 120,
        110
    )

    pdf.setFont("Helvetica-Bold", 12)

    pdf.drawCentredString(
        width - 200,
        90,
        "Usha Kumari"
    )

    pdf.setFont("Helvetica", 11)

    pdf.drawCentredString(
        width - 200,
        72,
        "CEO & Director"
    )
    
    pdf.drawCentredString(
        width - 200,
        56,
        "AICORE SYSTEM"
    )

    # ==========================================
    # FOOTER BAR
    # ==========================================

    pdf.setFillColor(colors.HexColor("#1E3A8A"))

    pdf.rect(
        20,
        20,
        width - 40,
        25,
        fill=1
    )

    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica", 8)

    pdf.drawCentredString(
        width / 2,
        30,
        "www.aicoresystem.in | Ahmedabad, Gujarat | helpdesk@aicoresystem.in"
    )

    # ==========================================
    # SAVE PDF
    # ==========================================

    pdf.save()

    return send_file(
        temp.name,
        as_attachment=True,
        download_name="AICore_Certificate.pdf"
    )


    
@app.route("/my-results")
def my_results():

    conn = get_db()

    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT * FROM results
        WHERE student_id=%s
    """, (1,))

    results = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "my_results.html",
        results=results
    )

@app.route("/student-dashboard")
def student_dashboard():

    conn = get_db()

    cursor = conn.cursor(dictionary=True)

    # RESULTS
    cursor.execute("""
    SELECT * FROM results
    WHERE student_id=%s
    """, (1,))

    results = cursor.fetchall()

    # COURSES
    cursor.execute("""
    SELECT * FROM courses
    """)

    courses = cursor.fetchall()

    conn.close()

    return render_template(
        "student_dashboard.html",
        results=results,
        courses=courses
    )

@app.route("/create-results-table")
def create_results_table():

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS results (
        id INT AUTO_INCREMENT PRIMARY KEY,
        student_id INT,
        course_id INT,
        score INT,
        total INT,
        status VARCHAR(50)
    )
    """)

    conn.commit()
    cursor.close()
    conn.close()

    return "Results Table Created"

def generate_ai_quiz(course_name, course_id):

    print("AI Quiz Function Working")

    import requests
    import json

    prompt = f"""
    Generate 50 MCQ quiz questions for {course_name} course.

    Return ONLY JSON format like this:

    [
        {{
            "question": "What is Python?",
            "option1": "Language",
            "option2": "Car",
            "option3": "Bike",
            "option4": "Phone",
            "answer": "Language"
        }}
    ]
    """

    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",

        headers={
"Authorization": f"Bearer {os.getenv('OPENROUTER_API_KEY')}",
            "HTTP-Referer": "http://localhost:5000",
            "X-Title": "My LMS",
            "Content-Type": "application/json"
        },

        json={
            "model": "deepseek/deepseek-chat",
            "messages": [
                {
                    "role": "user",
                    "content": prompt
                }
            ]
        }
    )

    data = response.json()

    print("AI RESPONSE:")
    print(data)

    if "choices" not in data:
        print("AI FAILED")
        return

    text = data["choices"][0]["message"]["content"]

    print(text)

    text = text.replace("```json", "")
    text = text.replace("```", "")
    text = text.strip()

    try:
        quizzes = json.loads(text)

    except Exception as e:
        print("JSON ERROR:", e)
        print(text)
        return

    conn = get_db()
    cursor = conn.cursor()

    for quiz in quizzes:

        cursor.execute("""
        INSERT INTO quizzes
        (course_id, question, option1, option2, option3, option4, correct_answer)

        VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            course_id,
            quiz["question"],
            quiz["option1"],
            quiz["option2"],
            quiz["option3"],
            quiz["option4"],
            quiz["answer"]
        ))

    conn.commit()
    cursor.close()
    conn.close()

    print("50 AI quizzes added successfully")



@app.route("/add_lesson/<int:course_id>", methods=["GET", "POST"])
def add_lesson(course_id):

    if request.method == "POST":

        title = request.form["title"]
        description = request.form["description"]
        youtube_url = request.form["youtube_url"]

        # Auto convert YouTube link to Embed URL
        if "youtu.be/" in youtube_url:
            video_id = youtube_url.split("/")[-1]
            youtube_url = f"https://www.youtube-nocookie.com/embed/{video_id}"

        elif "watch?v=" in youtube_url:
            video_id = youtube_url.split("watch?v=")[1].split("&")[0]
            youtube_url = f"https://www.youtube-nocookie.com/embed/{video_id}"

        lesson_order = request.form["lesson_order"]

        # ---------------- PDF Upload ----------------

        pdf_path = ""

        pdf = request.files.get("pdf_file")

        if pdf and pdf.filename:

            filename = secure_filename(pdf.filename)

            os.makedirs("uploads/pdfs", exist_ok=True)

            pdf.save(os.path.join("uploads/pdfs", filename))

            pdf_path = "uploads/pdfs/" + filename

            print("=" * 50)
            print("PDF SAVED")
            print("Filename :", filename)
            print("=" * 50)

        # ---------------- PPT Upload ----------------

        ppt_path = ""

        ppt = request.files.get("ppt_file")

        if ppt and ppt.filename:

            filename = secure_filename(ppt.filename)

            os.makedirs("uploads/ppts", exist_ok=True)

            ppt.save(os.path.join("uploads/ppts", filename))

            ppt_path = "uploads/ppts/" + filename

            print("=" * 50)
            print("PPT SAVED")
            print("Filename :", filename)
            print("=" * 50)

        # ---------------- Quiz DOCX Upload ----------------

        quiz_path = ""

        quiz = request.files.get("quiz_docx")

        if quiz and quiz.filename:

            filename = secure_filename(quiz.filename)

            os.makedirs("uploads/quizzes", exist_ok=True)

            quiz.save(os.path.join("uploads/quizzes", filename))

            quiz_path = "uploads/quizzes/" + filename

            print("=" * 50)
            print("QUIZ SAVED")
            print("Filename :", filename)
            print("=" * 50)

        # ---------------- Database ----------------

        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
        INSERT INTO lessons
        (
            course_id,
            title,
            description,
            youtube_url,
            pdf_file,
            ppt_file,
            quiz_docx,
            lesson_order
        )
        VALUES
        (
            %s,%s,%s,%s,%s,%s,%s,%s
        )
        """, (
            course_id,
            title,
            description,
            youtube_url,
            pdf_path,
            ppt_path,
            quiz_path,
            lesson_order
        ))

        conn.commit()
        lesson_id = cursor.lastrowid

        if quiz_path:
            parse_quiz_docx(quiz_path, lesson_id)

        cursor.close()
        conn.close()

        return redirect(url_for("course_detail", course_id=course_id))

    return render_template("add_lesson.html", course_id=course_id)



@app.route("/check-purchase/<int:course_id>")
def check_purchase(course_id):

    if "user_id" not in session:
        return {"purchased": False}

    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id
        FROM purchases
        WHERE user_id=%s
        AND course_id=%s
        AND payment_status='success'
        AND expiry_date >= NOW()
    """,(session["user_id"],course_id))

    purchased = cursor.fetchone() is not None

    cursor.close()
    conn.close()

    return {"purchased": purchased}



@app.route("/search-courses")
def search_courses():
    q = request.args.get("q", "")

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        SELECT id,title
        FROM courses
        WHERE title LIKE %s
    """, (f"%{q}%",))

    courses = cursor.fetchall()

    cursor.close()
    conn.close()

    return jsonify(courses)




# @app.route("/quiz/<int:course_id>")
# def quiz_page(course_id):

#     conn = get_db()

#     cursor = conn.cursor(dictionary=True)

#     cursor.execute(
#         "SELECT * FROM quizzes WHERE course_id=%s ORDER BY RAND() LIMIT 100",
#         (course_id,)
#     )

#     quizzes = cursor.fetchall()

#     conn.close()

#     return render_template(
#         "quiz.html",
#         quizzes=quizzes
#     )



# @app.route("/my_courses")
# def my_courses_page():

#     return render_template("my_courses.html")


import os

@app.route('/uploads/<path:filename>')
def uploaded_files(filename):
    return send_from_directory(
        os.path.join(app.root_path, 'uploads'),
        filename
    )

# if __name__ == "__main__":
#     app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))



@app.route('/admin/homepage', methods=['GET', 'POST'])
@login_required
@admin_required
def admin_homepage():

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    if request.method == 'POST':

        section_key = request.form.get('section_key', '').strip()
        title = request.form.get('title', '').strip()
        subtitle = request.form.get('subtitle', '').strip()
        button_text = request.form.get('button_text', '').strip()
        button_link = request.form.get('button_link', '').strip()

        if not section_key or not title:
            flash("Section key and title are required.")
            cursor.close()
            conn.close()
            return redirect(url_for('admin_homepage'))

        if not section_key.replace('_', '').isalnum():
            flash("Invalid section key.")
            cursor.close()
            conn.close()
            return redirect(url_for('admin_homepage'))

        cursor.execute("""
            INSERT INTO homepage_settings
            (section_key, title, subtitle, button_text, button_link, is_active)
            VALUES (%s, %s, %s, %s, %s, 1)
            ON DUPLICATE KEY UPDATE
                title = VALUES(title),
                subtitle = VALUES(subtitle),
                button_text = VALUES(button_text),
                button_link = VALUES(button_link)
        """, (
            section_key, title, subtitle,
            button_text, button_link
        ))

        conn.commit()
        flash("Homepage feature saved successfully!")

        cursor.close()
        conn.close()

        return redirect(url_for('admin_homepage'))

    # Load selected feature for editing
    edit_id = request.args.get('edit', type=int)
    edit_section = None

    if edit_id:
        cursor.execute(
            "SELECT * FROM homepage_settings WHERE id=%s",
            (edit_id,)
        )
        edit_section = cursor.fetchone()

    cursor.execute("""
        SELECT *
        FROM homepage_settings
        ORDER BY id DESC
    """)

    sections = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        'admin_homepage.html',
        sections=sections,
        edit_section=edit_section,
        user_name=session.get('user_name'),
        role=session.get('role'),
        active_page='admin-homepage'
    )


@app.route('/admin/homepage/toggle/<int:section_id>', methods=['POST'])
@login_required
@admin_required
def toggle_homepage_section(section_id):

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute("""
        UPDATE homepage_settings
        SET is_active = CASE
            WHEN is_active = 1 THEN 0
            ELSE 1
        END
        WHERE id=%s
    """, (section_id,))

    conn.commit()

    cursor.close()
    conn.close()

    flash("Homepage feature status updated!")

    return redirect(url_for('admin_homepage'))



@app.route('/course-description/<int:course_id>')
def public_course_description(course_id):

    conn = get_db()
    cursor = conn.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM courses WHERE id=%s",
        (course_id,)
    )
    course = cursor.fetchone()

    if not course:
        cursor.close()
        conn.close()
        return "Course not found", 404

    cursor.execute("""
        SELECT id, title, description, lesson_order,
               pdf_file, ppt_file, quiz_docx, youtube_url
        FROM lessons
        WHERE course_id=%s
        ORDER BY lesson_order ASC
    """, (course_id,))

    lessons = cursor.fetchall()

    cursor.close()
    conn.close()

    purchased = False

    if session.get("user_id"):
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id FROM purchases
            WHERE user_id=%s
              AND course_id=%s
              AND payment_status='success'
              AND expiry_date >= NOW()
            LIMIT 1
        """, (session["user_id"], course_id))

        purchased = cursor.fetchone() is not None

        cursor.close()
        conn.close()

    return render_template(
        "course_description.html",
        course=course,
        lessons=lessons,
        purchased=purchased
    )



if __name__ == "__main__":
    app.run(
        host="127.0.0.1",
        port=5001,
        debug=True,
        use_reloader=False
    )
