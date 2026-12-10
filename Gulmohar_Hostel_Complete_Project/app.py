from flask import Flask, render_template, request, jsonify
import mysql.connector
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
import os
import requests

load_dotenv()

app = Flask(__name__)


# --- YAHAN APNA PASSWORD DALEIN ---
DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "Sumitsi@2004",
    "database": "gulmohar_db"
}

def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)

@app.route('/')
def home():
    return render_template('index.html')


# ================= LOGIN SYSTEM =================

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    identifier = (data.get('identifier') or '').strip()
    password = (data.get('password') or '').strip()
    role = data.get('role', 'student')

    if not identifier or not password:
        return jsonify({"success": False, "error": "Roll number aur password dono bharein"}), 400

    # ---------- ADMIN LOGIN ----------
    if role == 'admin':
        if identifier == 'warden@reckannauj.ac.in' and password == 'admin123':
            return jsonify({
                "success": True,
                "role": "admin",
                "name": "Dr. R.K. Sharma",
                "roll": None
            })
        return jsonify({"success": False, "error": "Galat Admin ID ya Password"}), 401

    # ---------- STUDENT LOGIN ----------
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM students WHERE roll_no = %s", (identifier,))
    student = cursor.fetchone()
    cursor.close()
    conn.close()

    if not student:
        return jsonify({"success": False, "error": "Ye Roll Number register nahi hai"}), 401

    stored = student['password'] or ''

    # Hashed ya plain text dono support
    if stored.startswith(('pbkdf2:', 'scrypt:', 'argon2')):
        ok = check_password_hash(stored, password)
    else:
        ok = (stored == password)

    if not ok:
        return jsonify({"success": False, "error": "Password galat hai"}), 401

    return jsonify({
        "success": True,
        "role": "student",
        "name": student['name'],
        "roll": student['roll_no']
    })


@app.route('/api/change-password', methods=['POST'])
def change_password():
    data = request.json
    roll = data.get('roll')
    old = data.get('oldPassword') or ''
    new = data.get('newPassword') or ''

    if len(new) < 6:
        return jsonify({"success": False, "error": "Naya password kam se kam 6 character ka ho"}), 400

    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT password FROM students WHERE roll_no = %s", (roll,))
    row = cursor.fetchone()

    if not row:
        cursor.close(); conn.close()
        return jsonify({"success": False, "error": "Student nahi mila"}), 404

    stored = row['password'] or ''
    if stored.startswith(('pbkdf2:', 'scrypt:', 'argon2')):
        ok = check_password_hash(stored, old)
    else:
        ok = (stored == old)

    if not ok:
        cursor.close(); conn.close()
        return jsonify({"success": False, "error": "Purana password galat hai"}), 401

    cur2 = conn.cursor()
    cur2.execute("UPDATE students SET password = %s WHERE roll_no = %s",
                 (generate_password_hash(new), roll))
    conn.commit()
    cur2.close(); cursor.close(); conn.close()
    return jsonify({"success": True, "message": "Password change ho gaya"})


@app.route('/api/reset-password/<int:id>', methods=['POST'])
def reset_password(id):
    new = (request.json.get('newPassword') or 'student123')
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE students SET password = %s WHERE id = %s",
                   (generate_password_hash(new), id))
    conn.commit()
    cursor.close(); conn.close()
    return jsonify({"success": True, "message": f"Password reset: {new}"})

# ================= LOGIN SYSTEM END =================


# --- APIs ---

@app.route('/api/students', methods=['GET'])
def get_students():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    # password column intentionally excluded
    cursor.execute("SELECT id, roll_no, name, branch, year, room_no, phone, fee_total, fee_paid FROM students")
    students = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(students)

@app.route('/api/students', methods=['POST'])
def add_student():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    sql = """INSERT INTO students (roll_no, name, branch, year, room_no, phone, fee_total, fee_paid, password) 
             VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)"""
    val = (data['rollNo'], data['name'], data['branch'], data['year'], data['roomNo'],
           data['phone'], data['feeTotal'], 0, 'student123')
    try:
        cursor.execute(sql, val)
        conn.commit()
        return jsonify({"message": "Student Added", "id": cursor.lastrowid})
    except Exception as e:
        return jsonify({"error": str(e)}), 400
    finally:
        cursor.close()
        conn.close()

@app.route('/api/students/<int:id>', methods=['PUT'])
def update_student(id):
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    sql = """UPDATE students SET name=%s, roll_no=%s, branch=%s, year=%s, room_no=%s, phone=%s, fee_total=%s WHERE id=%s"""
    val = (data['name'], data['rollNo'], data['branch'], data['year'], data['roomNo'], data['phone'], data['feeTotal'], id)
    cursor.execute(sql, val)
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Updated"})

@app.route('/api/students/<int:id>', methods=['DELETE'])
def delete_student(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM students WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Deleted"})

@app.route('/api/rooms', methods=['GET'])
def get_rooms():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM rooms")
    rooms = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(rooms)

@app.route('/api/complaints', methods=['GET'])
def get_complaints():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT c.*, s.name, s.room_no FROM complaints c JOIN students s ON c.student_roll = s.roll_no")
    complaints = cursor.fetchall()
    cursor.close()
    conn.close()
    for c in complaints:
        if c['date']: c['date'] = c['date'].isoformat()
    return jsonify(complaints)

@app.route('/api/complaints', methods=['POST'])
def add_complaint():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "INSERT INTO complaints (student_roll, category, description, date, status) VALUES (%s, %s, %s, %s, %s)"
    val = (data['roll'], data['cat'], data['desc'], datetime.now().date(), 'Pending')
    cursor.execute(sql, val)
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Complaint Registered"})

@app.route('/api/complaints/<int:id>', methods=['PUT'])
def update_complaint(id):
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE complaints SET status=%s WHERE id=%s", (data['status'], id))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Status Updated"})

@app.route('/api/leaves', methods=['GET'])
def get_leaves():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT l.*, s.name FROM leaves l JOIN students s ON l.student_roll = s.roll_no")
    leaves = cursor.fetchall()
    cursor.close()
    conn.close()
    for l in leaves:
        if l['from_date']: l['from'] = l['from_date'].isoformat()
        if l['to_date']: l['to'] = l['to_date'].isoformat()
        if l['applied_on']: l['appliedOn'] = l['applied_on'].isoformat()
    return jsonify(leaves)

@app.route('/api/leaves', methods=['POST'])
def add_leave():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "INSERT INTO leaves (student_roll, from_date, to_date, reason, status, applied_on) VALUES (%s, %s, %s, %s, %s, %s)"
    val = (data['roll'], data['from'], data['to'], data['reason'], 'Pending', datetime.now().date())
    cursor.execute(sql, val)
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Leave Applied"})

@app.route('/api/leaves/<int:id>', methods=['PUT'])
def update_leave(id):
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE leaves SET status=%s WHERE id=%s", (data['status'], id))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Status Updated"})


# ================= GATE PASS =================

@app.route('/api/gatepass/<int:id>')
def get_gatepass(id):
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT l.id, l.from_date, l.to_date, l.reason, l.status, l.applied_on,
               s.name, s.roll_no, s.room_no, s.phone, s.branch, s.year
        FROM leaves l
        JOIN students s ON l.student_roll = s.roll_no
        WHERE l.id = %s
    """, (id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()

    if not row:
        return jsonify({"success": False, "error": "Gate pass nahi mila"}), 404

    if row['status'] != 'Approved':
        return jsonify({"success": False, "error": "Sirf approved leave ka gate pass download ho sakta hai"}), 403

    return jsonify({
        "success": True,
        "id": row['id'],
        "name": row['name'],
        "roll": row['roll_no'],
        "room": row['room_no'],
        "phone": row['phone'],
        "branch": row['branch'],
        "year": row['year'],
        "from": row['from_date'].isoformat() if row['from_date'] else '',
        "to": row['to_date'].isoformat() if row['to_date'] else '',
        "reason": row['reason'],
        "appliedOn": row['applied_on'].isoformat() if row['applied_on'] else '',
        "issuedOn": datetime.now().strftime('%Y-%m-%d %H:%M')
    })

# ================= GATE PASS END =================


@app.route('/api/payments', methods=['GET'])
def get_payments():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM payments ORDER BY date DESC")
    payments = cursor.fetchall()
    cursor.close()
    conn.close()
    for p in payments:
        if p['date']: p['date'] = p['date'].isoformat()
    return jsonify(payments)

@app.route('/api/pay', methods=['POST'])
def pay_fee():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    sql_pay = "INSERT INTO payments (student_roll, amount, date, mode) VALUES (%s, %s, %s, %s)"
    val_pay = (data['roll'], data['amount'], datetime.now().date(), 'Online/Admin')
    cursor.execute(sql_pay, val_pay)
    sql_stu = "UPDATE students SET fee_paid = fee_paid + %s WHERE roll_no = %s"
    cursor.execute(sql_stu, (data['amount'], data['roll']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Payment Successful"})

@app.route('/api/mess', methods=['GET'])
def get_mess():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM mess_menu")
    mess = cursor.fetchall()
    cursor.close()
    conn.close()
    return jsonify(mess)

@app.route('/api/mess', methods=['PUT'])
def update_mess():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "UPDATE mess_menu SET breakfast=%s, lunch=%s, dinner=%s WHERE day=%s"
    cursor.execute(sql, (data['b'], data['l'], data['d'], data['day']))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Menu Updated"})

@app.route('/api/notices', methods=['GET'])
def get_notices():
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM notices ORDER BY date DESC")
    notices = cursor.fetchall()
    cursor.close()
    conn.close()
    for n in notices:
        if n['date']: n['date'] = n['date'].isoformat()
    return jsonify(notices)

@app.route('/api/notices', methods=['POST'])
def add_notice():
    data = request.json
    conn = get_db_connection()
    cursor = conn.cursor()
    sql = "INSERT INTO notices (title, content, priority, date) VALUES (%s, %s, %s, %s)"
    val = (data['title'], data['content'], data['priority'], datetime.now().date())
    cursor.execute(sql, val)
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Notice Posted"})

@app.route('/api/notices/<int:id>', methods=['DELETE'])
def delete_notice(id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM notices WHERE id=%s", (id,))
    conn.commit()
    cursor.close()
    conn.close()
    return jsonify({"message": "Notice Deleted"})   
# ================= GROQ AI CHATBOT =================

@app.route('/api/chat', methods=['POST'])
def chat_with_ai():
    data = request.json
    user_message = data.get('message', '')
    
    # .env se credentials uthana
    GROQ_API_KEY = os.getenv('GROQ_API_KEY')
    GROQ_MODEL = os.getenv('GROQ_MODEL', 'llama3-8b-8192') 
    
    if not GROQ_API_KEY:
        return jsonify({"reply": "Server Error: API Key missing"}), 500

    system_prompt = """You are the AI assistant for Gulmohar Hostel at REC Kannauj. 
    Answer questions about hostel rules, fees, mess menu, leave policy, and room allocation. 
    Keep answers short, polite, and helpful in Hinglish."""

    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message}
        ],
        "temperature": 0.7
    }
    
    try:
        response = requests.post("https://api.groq.com/openai/v1/chat/completions", json=payload, headers=headers)
        response_data = response.json()
        
        if 'choices' in response_data and len(response_data['choices']) > 0:
            ai_reply = response_data['choices'][0]['message']['content']
            return jsonify({"reply": ai_reply})
        else:
            print(f"Groq Error: {response_data}")
            return jsonify({"reply": "Sorry, main abhi process nahi kar pa raha."}), 500
            
    except Exception as e:
        print(f"Exception: {str(e)}")
        return jsonify({"reply": f"Server Error: {str(e)}"}), 500

if __name__ == '__main__':
    app.run(host="127.0.0.1", port=5050, debug=True)