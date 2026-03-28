from flask import Flask, request, jsonify, session
from flask_cors import CORS
import psycopg2
import bcrypt
import random
from datetime import datetime, timedelta
import os

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'your-secret-key-here')
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True in production with HTTPS
_cors_origins = os.environ.get('CORS_ORIGINS', 'http://localhost,http://localhost:80').split(',')
CORS(app, supports_credentials=True, origins=_cors_origins)

# Database configuration
DB_CONFIG = {
    'host': os.environ.get('DB_HOST', 'localhost'),
    'database': os.environ.get('DB_NAME', 'abacus_game'),
    'user': os.environ.get('DB_USER', 'postgres'),
    'password': os.environ.get('DB_PASSWORD', 'password'),
    'port': os.environ.get('DB_PORT', '5432')
}

def get_db_connection():
    return psycopg2.connect(**DB_CONFIG)

@app.route("/api/register", methods=["POST"])
def register():
    data = request.json
    username = data.get('username')
    email = data.get('email')
    password = data.get('password')
    full_name = data.get('full_name')
    
    password_hash = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            INSERT INTO students (username, email, password_hash, full_name) 
            VALUES (%s, %s, %s, %s) RETURNING student_id
        """, (username, email, password_hash, full_name))
        
        student_id = cur.fetchone()[0]
        
        cur.execute("""
            INSERT INTO student_progress (student_id) VALUES (%s)
        """, (student_id,))
        
        conn.commit()
        cur.close()
        conn.close()
        
        return jsonify({"success": True, "message": "Registration successful"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route("/api/login", methods=["POST"])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT s.student_id, s.password_hash, s.is_active, sp.current_level, sp.total_coins
            FROM students s
            JOIN student_progress sp ON s.student_id = sp.student_id
            WHERE s.username = %s
        """, (username,))
        
        result = cur.fetchone()
        if not result:
            return jsonify({"success": False, "message": "Invalid credentials"})
        
        student_id, password_hash, is_active, current_level, total_coins = result
        
        if not is_active:
            return jsonify({"success": False, "message": "Account is locked"})
        
        if bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8')):
            session['student_id'] = student_id
            session['username'] = username
            session['current_level'] = current_level
            session['total_coins'] = total_coins
            session['login_time'] = datetime.now()
            
            cur.execute("""
                UPDATE students SET last_login = %s WHERE student_id = %s
            """, (datetime.now(), student_id))
            
            cur.execute("""
                INSERT INTO game_sessions (student_id, login_time) VALUES (%s, %s)
            """, (student_id, datetime.now()))
            
            conn.commit()
            cur.close()
            conn.close()
            
            return jsonify({
                "success": True, 
                "student_id": student_id,
                "current_level": current_level,
                "total_coins": total_coins
            })
        else:
            return jsonify({"success": False, "message": "Invalid credentials"})
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route("/api/start_round", methods=["POST"])
def start_round():
    if 'student_id' not in session:
        return jsonify({"success": False, "message": "Not logged in"})
    
    data = request.json
    level = int(data.get("level"))
    interval = int(data.get("interval"))
    
    numbers = [random.randint(1, level * 10) for _ in range(7)]
    session["numbers"] = numbers
    session["answer"] = sum(numbers)
    session["level"] = level
    
    return jsonify({
        "success": True,
        "level": level,
        "numbers": numbers,
        "interval": interval
    })

@app.route("/api/submit_answer", methods=["POST"])
def submit_answer():
    if 'student_id' not in session:
        return jsonify({"success": False, "message": "Not logged in"})
    
    data = request.json
    user_answer = int(data.get("answer"))
    correct_answer = session.get("answer", 0)
    numbers = session.get("numbers", [])
    level = session.get("level", 1)
    student_id = session['student_id']
    
    coins_earned = 10 if user_answer == correct_answer else 0
    result = "correct" if user_answer == correct_answer else "wrong"
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        # Update student progress
        cur.execute("""
            UPDATE student_progress 
            SET total_coins = total_coins + %s, updated_at = %s 
            WHERE student_id = %s
        """, (coins_earned, datetime.now(), student_id))
        
        # Record game result
        cur.execute("""
            INSERT INTO game_results (student_id, level_played, coins_earned, correct_answers, total_questions)
            VALUES (%s, %s, %s, %s, %s)
        """, (student_id, level, coins_earned, 1 if result == "correct" else 0, 1))
        
        # Get updated total coins
        cur.execute("""
            SELECT total_coins FROM student_progress WHERE student_id = %s
        """, (student_id,))
        total_coins = cur.fetchone()[0]
        
        conn.commit()
        cur.close()
        conn.close()
        
        session['total_coins'] = total_coins
        
        return jsonify({
            "success": True,
            "result": result,
            "coins": total_coins,
            "numbers": numbers,
            "correct_answer": correct_answer,
            "user_answer": user_answer
        })
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route("/api/admin/login", methods=["POST"])
def admin_login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT admin_id, password_hash FROM admins WHERE username = %s
        """, (username,))
        
        result = cur.fetchone()
        if not result:
            return jsonify({"success": False, "message": "Invalid credentials"})
        
        admin_id, password_hash = result
        
        if bcrypt.checkpw(password.encode('utf-8'), password_hash.encode('utf-8')):
            session['admin_id'] = admin_id
            session['is_admin'] = True
            
            cur.execute("""
                UPDATE admins SET last_login = %s WHERE admin_id = %s
            """, (datetime.now(), admin_id))
            
            conn.commit()
            cur.close()
            conn.close()
            
            return jsonify({"success": True, "admin_id": admin_id})
        else:
            return jsonify({"success": False, "message": "Invalid credentials"})
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route("/api/admin/students", methods=["GET"])
def get_all_students():
    if not session.get('is_admin'):
        return jsonify({"success": False, "message": "Admin access required"})
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            SELECT s.student_id, s.username, s.full_name, s.email, s.is_active,
                   sp.current_level, sp.total_coins, s.total_login_time
            FROM students s
            JOIN student_progress sp ON s.student_id = sp.student_id
            ORDER BY sp.total_coins DESC
        """)
        
        students = []
        for row in cur.fetchall():
            students.append({
                'student_id': row[0],
                'username': row[1],
                'full_name': row[2],
                'email': row[3],
                'is_active': row[4],
                'current_level': row[5],
                'total_coins': row[6],
                'total_login_time': row[7]
            })
        
        cur.close()
        conn.close()
        
        return jsonify({"success": True, "students": students})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route("/api/admin/toggle_student", methods=["POST"])
def toggle_student_status():
    if not session.get('is_admin'):
        return jsonify({"success": False, "message": "Admin access required"})
    
    data = request.json
    student_id = data.get('student_id')
    
    try:
        conn = get_db_connection()
        cur = conn.cursor()
        
        cur.execute("""
            UPDATE students SET is_active = NOT is_active WHERE student_id = %s
        """, (student_id,))
        
        conn.commit()
        cur.close()
        conn.close()
        
        return jsonify({"success": True, "message": "Student status updated"})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route("/api/logout", methods=["POST"])
def logout():
    if 'student_id' in session:
        student_id = session['student_id']
        login_time = session.get('login_time')
        
        if login_time:
            session_duration = int((datetime.now() - login_time).total_seconds() / 60)
            
            try:
                conn = get_db_connection()
                cur = conn.cursor()
                
                cur.execute("""
                    UPDATE students 
                    SET total_login_time = total_login_time + %s 
                    WHERE student_id = %s
                """, (session_duration, student_id))
                
                cur.execute("""
                    UPDATE game_sessions 
                    SET logout_time = %s, session_duration = %s 
                    WHERE student_id = %s AND logout_time IS NULL
                """, (datetime.now(), session_duration, student_id))
                
                conn.commit()
                cur.close()
                conn.close()
                
            except Exception as e:
                pass
    
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully"})

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000, debug=False)