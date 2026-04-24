from flask import Flask, render_template, Response, jsonify, session, redirect, request
import cv2, mediapipe as mp, time, math
import mysql.connector
import numpy as np
from datetime import date, datetime
import json
import os

# ================= WEB PUSH NOTIFICATIONS =================
try:
    from pywebpush import webpush, WebPushException
    from py_vapid import Vapid01
    WEB_PUSH_AVAILABLE = True
except ImportError as e:
    WEB_PUSH_AVAILABLE = False
    print(f"⚠️  Web Push packages not available: {e}")

app = Flask(__name__)
app.secret_key = "secret123"

# Web Push VAPID Keys - Generate once or load from file
VAPID_KEYS_FILE = "vapid_keys.json"

def generate_vapid_keys():
    """Generate VAPID keys for Web Push"""
    try:
        vapid_obj = Vapid01()
        vapid_obj.generate_keys()
        
        # Get PEM format (bytes) and decode to string
        public_key = vapid_obj.public_pem().decode() if isinstance(vapid_obj.public_pem(), bytes) else vapid_obj.public_pem()
        private_key = vapid_obj.private_pem().decode() if isinstance(vapid_obj.private_pem(), bytes) else vapid_obj.private_pem()
        
        keys = {
            'public_key': public_key,
            'private_key': private_key
        }
        return keys
    except Exception as e:
        print(f"Error generating VAPID keys: {e}")
        return None

def load_or_create_vapid_keys():
    """Load VAPID keys from file or create new ones"""
    import base64
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.backends import default_backend
    
    if os.path.exists(VAPID_KEYS_FILE):
        try:
            with open(VAPID_KEYS_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            print(f"Error loading VAPID keys: {e}")
    
    # Generate new keys
    keys = generate_vapid_keys()
    if keys:
        try:
            with open(VAPID_KEYS_FILE, 'w') as f:
                json.dump(keys, f)
            print("✅ VAPID keys generated and saved to vapid_keys.json")
        except Exception as e:
            print(f"Error saving VAPID keys: {e}")
    return keys

def extract_public_key_for_browser(private_pem_str):
    """Extract public key in URL-safe base64 format from private key PEM"""
    try:
        import base64
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.backends import default_backend
        
        # Load the private key from PEM
        private_key = serialization.load_pem_private_key(
            private_pem_str.encode() if isinstance(private_pem_str, str) else private_pem_str,
            password=None,
            backend=default_backend()
        )
        
        # Get the public key
        public_key = private_key.public_key()
        
        # Get raw format (65 bytes for NIST256)
        # We need to use the public_bytes_raw method if available, otherwise construct it
        try:
            raw_public = public_key.public_bytes_raw()
        except AttributeError:
            # Fallback: Extract from public numbers
            from cryptography.hazmat.primitives.asymmetric import ec
            if isinstance(public_key, ec.EllipticCurvePublicKey):
                public_numbers = public_key.public_numbers()
                # For P-256, we need x and y coordinates (32 bytes each) with a 04 prefix
                x_bytes = public_numbers.x.to_bytes(32, byteorder='big')
                y_bytes = public_numbers.y.to_bytes(32, byteorder='big')
                raw_public = b'\x04' + x_bytes + y_bytes
            else:
                raise ValueError("Unsupported key type")
        
        # Convert to URL-safe base64
        public_b64 = base64.urlsafe_b64encode(raw_public).decode().rstrip('=')
        return public_b64
    except Exception as e:
        print(f"Error extracting public key: {e}")
        return None

# Initialize VAPID keys
VAPID_KEYS = load_or_create_vapid_keys() if WEB_PUSH_AVAILABLE else None

# Store user push subscriptions (in production, use database)
push_subscriptions = {}

# ================= MYSQL =================

def get_db():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        password="0000",
        database="eye_strain"
    )

# ================= CAMERA =================

camera = cv2.VideoCapture(0)

LEFT_EYE = [33,160,158,133,153,144]
RIGHT_EYE = [362,385,387,263,373,380]

blink = 0
closed = False
start_time = None

live_data = {
    "blink_count":0,
    "time_sec":0,
    "eye_redness":0,
    "sclera_darkness":0,
    "stress_level":"N/A",
    "strain_level":"N/A"
}

# ================= EYE METRICS =================

def calculate_eye_metrics(frame, f):
    h,w,_ = frame.shape

    def crop(ids):
        xs=[int(f[i].x*w) for i in ids]
        ys=[int(f[i].y*h) for i in ids]
        if not xs or not ys: return None
        return frame[min(ys):max(ys), min(xs):max(xs)]

    def redness(c):
        if c is None or c.size==0: return 0
        hsv=cv2.cvtColor(c,cv2.COLOR_BGR2HSV)
        mask=cv2.inRange(hsv,(0,80,50),(10,255,255))+cv2.inRange(hsv,(160,80,50),(180,255,255))
        return min(int(np.sum(mask>0)/(c.shape[0]*c.shape[1])*100),100)

    def darkness(c):
        if c is None or c.size==0: return 0
        g=cv2.cvtColor(c,cv2.COLOR_BGR2GRAY)
        return min(int(np.sum(g<80)/(c.shape[0]*c.shape[1])*100),100)

    l = crop(LEFT_EYE)
    r = crop(RIGHT_EYE)

    return max(redness(l),redness(r)), max(darkness(l),darkness(r))

# ================= MEDIAPIPE =================

BaseOptions = mp.tasks.BaseOptions
FaceLandmarker = mp.tasks.vision.FaceLandmarker
FaceLandmarkerOptions = mp.tasks.vision.FaceLandmarkerOptions
RunningMode = mp.tasks.vision.RunningMode

def dist(a,b): return math.hypot(a.x-b.x,a.y-b.y)

def ear(e):
    return (dist(e[1],e[5]) + dist(e[2],e[4])) / (2 * dist(e[0],e[3]))

options = FaceLandmarkerOptions(
    base_options=BaseOptions(model_asset_path="face_landmarker.task"),
    running_mode=RunningMode.VIDEO,
    num_faces=1
)

landmarker = FaceLandmarker.create_from_options(options)

# ================= VIDEO =================

def gen_frames():
    global blink, closed

    while True:
        ok, frame = camera.read()
        if not ok:
            continue

        rgb=cv2.cvtColor(frame,cv2.COLOR_BGR2RGB)
        mp_img=mp.Image(image_format=mp.ImageFormat.SRGB,data=rgb)
        res=landmarker.detect_for_video(mp_img,int(time.time()*1000))

        if res.face_landmarks:
            f=res.face_landmarks[0]

            red,dark = calculate_eye_metrics(frame,f)
            live_data["eye_redness"]=red
            live_data["sclera_darkness"]=dark

            ratio=(ear([f[i] for i in LEFT_EYE])+ear([f[i] for i in RIGHT_EYE]))/2

            if ratio < 0.20 and not closed:
                blink+=1
                closed=True
            elif ratio >= 0.20:
                closed=False

        live_data["blink_count"]=blink

        if start_time:
            elapsed_time = int(time.time() - start_time)
            # Cap at 60 seconds as safety measure (client-side is primary)
            live_data["time_sec"] = min(elapsed_time, 60)

        _,buf=cv2.imencode(".jpg",frame)
        yield b"--frame\r\nContent-Type:image/jpeg\r\n\r\n"+buf.tobytes()+b"\r\n"

# ================= ROUTES =================

@app.route('/')
def home():
    return render_template("home.html")

# ================= HR LOGIN FLOW =================

@app.route('/hr_list')
def hr_list():
    """Show list of HR users to select from"""
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id, username FROM employees WHERE role='hr'")
    hr_users = cur.fetchall()
    db.close()
    return render_template("hr_list.html", users=hr_users)

@app.route('/hr_login', methods=['GET', 'POST'])
def hr_login():
    """Password page for selected HR user"""
    if request.method == "POST":
        username = request.form.get('username')
        password = request.form.get('password')
        
        db = get_db()
        cur = db.cursor(dictionary=True)
        cur.execute(
            "SELECT * FROM employees WHERE username=%s AND password=%s AND role='hr'",
            (username, password)
        )
        user = cur.fetchone()
        db.close()

        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect('/hr_loading')
        
        # Invalid credentials
        return render_template("hr_login.html", username=username, error="Invalid password. Please try again.")

    username = request.args.get('username', '')
    return render_template("hr_login.html", username=username)

@app.route('/hr_loading')
def hr_loading():
    """Loading screen before HR dashboard"""
    if 'username' not in session:
        return redirect('/hr_list')
    return render_template("hr_loading.html", username=session['username'])

# ================= EMPLOYEE LOGIN FLOW =================

@app.route('/emp_list')
def emp_list():
    """Show list of employees to select from"""
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id, username FROM employees WHERE role='employee'")
    emp_users = cur.fetchall()
    db.close()
    return render_template("emp_list.html", users=emp_users)

@app.route('/emp_login', methods=['GET', 'POST'])
def emp_login():
    """Password page for selected employee"""
    if request.method == "POST":
        username = request.form.get('username')
        password = request.form.get('password')
        
        db = get_db()
        cur = db.cursor(dictionary=True)
        cur.execute(
            "SELECT * FROM employees WHERE username=%s AND password=%s AND role='employee'",
            (username, password)
        )
        user = cur.fetchone()
        db.close()

        if user:
            session['user_id'] = user['id']
            session['username'] = user['username']
            return redirect('/emp_loading')
        
        # Invalid credentials
        return render_template("emp_login.html", username=username, error="Invalid password. Please try again.")

    username = request.args.get('username', '')
    return render_template("emp_login.html", username=username)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/emp_loading')
def emp_loading():
    """Loading screen before employee dashboard"""
    if 'username' not in session:
        return redirect('/emp_list')
    return render_template("emp_loading.html", username=session['username'])

# ================= OLD ROUTES (for backward compatibility) =================

@app.route('/employee_login_old', methods=['GET', 'POST'])
def employee_login_old():
    if request.method == "POST":
        db = get_db()
        cur = db.cursor(dictionary=True)
        cur.execute(
            "SELECT * FROM employees WHERE username=%s AND password=%s AND role='employee'",
            (request.form['username'], request.form['password'])
        )
        user = cur.fetchone()
        db.close()

        if user:
            session['user_id'] = user['id']
            return redirect('/employee_dashboard')
        return "Invalid Employee Login"

    return render_template("employee_login.html")

@app.route('/hr_login_old', methods=['GET', 'POST'])
def hr_login_old():
    if request.method == "POST":
        db = get_db()
        cur = db.cursor(dictionary=True)
        cur.execute(
            "SELECT * FROM employees WHERE username=%s AND password=%s AND role='hr'",
            (request.form['username'], request.form['password'])
        )
        user = cur.fetchone()
        db.close()

        if user:
            session['user_id'] = user['id']
            return redirect('/hr_dashboard')
        return "Invalid HR Login"

    return render_template("hr_login.html")

@app.route('/employee_dashboard')
def employee_dashboard():
    global start_time
    # Always reset timer when dashboard loads (fresh start)
    start_time = time.time()
    return render_template("employee_dashboard.html")

@app.route('/video')
def video():
    return Response(gen_frames(),mimetype="multipart/x-mixed-replace; boundary=frame")

@app.route('/chatbot')
def chatbot():
    return render_template("chatbot.html")

# ================= LIVE DATA + SAVE =================

@app.route('/data')
def data():

    if live_data["blink_count"] < 10:
        stress="Low"
    elif live_data["blink_count"] < 20:
        stress="Medium"
    else:
        stress="High"

    avg=(live_data["eye_redness"]+live_data["sclera_darkness"])/2

    if avg < 25:
        strain="Low"
    elif avg < 55:
        strain="Medium"
    else:
        strain="High"

    live_data["stress_level"]=stress
    live_data["strain_level"]=strain


    return jsonify(live_data)

@app.route('/save_minute', methods=['POST'])
def save_minute():
    global start_time, blink

    # Calculate stress
    if live_data["blink_count"] < 10:
        stress="Low"
    elif live_data["blink_count"] < 20:
        stress="Medium"
    else:
        stress="High"

    avg = (live_data["eye_redness"] + live_data["sclera_darkness"]) / 2

    if avg < 25:
        strain="Low"
    elif avg < 55:
        strain="Medium"
    else:
        strain="High"

    # SAVE ONCE PER 60 SECONDS
    db = get_db()
    cur = db.cursor()
    cur.execute("""
        INSERT INTO eye_logs(employee_id, blink, duration, stress, redness, darkness, strain)
        VALUES(%s,%s,%s,%s,%s,%s,%s)
    """,(
        session['user_id'],
        live_data["blink_count"],
        60,
        stress,
        live_data["eye_redness"],
        live_data["sclera_darkness"],
        strain
    ))
    db.commit()
    db.close()

    # RESET TIMER & BLINKS - IMMEDIATELY AND CLEANLY
    start_time = time.time()  # Reset to current time (fresh start)
    blink = 0
    live_data["time_sec"] = 0
    live_data["blink_count"] = 0

    return jsonify({"status": "saved", "reset_time": start_time})

@app.route("/employee_history/<int:id>")
def employee_history(id):
    db = get_db()
    cur = db.cursor(dictionary=True)

    # employee info
    cur.execute("SELECT username FROM employees WHERE id=%s", (id,))
    employee = cur.fetchone()

    # break records
    cur.execute("""
        SELECT 
            break_date AS date,
            TIME(start_time) AS start,
            TIME(end_time) AS end,
            total_minutes AS total
        FROM breaks
        WHERE employee_id=%s
        ORDER BY start_time DESC
    """, (id,))
    breaks = cur.fetchall()

    db.close()

    return render_template(
        "employee_break_history.html",
        employee=employee,
        breaks=breaks
    )

# ================= HR =================

@app.route("/break_start", methods=["POST"])
def break_start():
    db = get_db()
    cur = db.cursor()
    cur.execute("""
        INSERT INTO breaks(employee_id, start_time, break_date)
        VALUES(%s, %s, %s)
    """, (
        session['user_id'],
        datetime.now(),
        date.today()
    ))
    db.commit()
    db.close()
    return "started"


@app.route("/break_end", methods=["POST"])
def break_end():
    db = get_db()
    cur = db.cursor(dictionary=True)

    # get last open break
    cur.execute("""
        SELECT * FROM breaks
        WHERE employee_id=%s AND end_time IS NULL
        ORDER BY id DESC LIMIT 1
    """, (session['user_id'],))
    b = cur.fetchone()

    if b:
        end = datetime.now()
        total = int((end - b['start_time']).total_seconds() / 60)

        cur2 = db.cursor()
        cur2.execute("""
            UPDATE breaks
            SET end_time=%s, total_minutes=%s
            WHERE id=%s
        """, (end, total, b['id']))
        db.commit()

    db.close()
    return "ended"

# ================= EMPLOYEE ACTIVITY TRACKING FOR HR =================

@app.route('/activity_tracking')
def activity_tracking():
    """HR view for employee activity tracking"""
    if 'username' not in session:
        return redirect('/hr_list')
    
    db = get_db()
    cur = db.cursor(dictionary=True)
    
    # Fetch all employees
    try:
        cur.execute("SELECT id, name, username FROM employees WHERE role='employee' ORDER BY name")
    except:
        cur.execute("SELECT id, username FROM employees WHERE role='employee' ORDER BY username")
    
    employees = cur.fetchall()
    db.close()
    
    return render_template("activity_tracking.html", employees=employees)

@app.route('/api/employee_activities', methods=['GET'])
def get_employee_activities():
    """API endpoint to fetch employee activities"""
    from datetime import timedelta
    
    employee_id = request.args.get('employee_id')
    from_date = request.args.get('from_date', (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d'))
    to_date = request.args.get('to_date', datetime.now().strftime('%Y-%m-%d'))
    
    if not employee_id:
        return jsonify({'error': 'employee_id required'}), 400
    
    db = get_db()
    cur = db.cursor(dictionary=True)
    
    # Get employee info
    cur.execute("SELECT id, username, name FROM employees WHERE id=%s", (employee_id,))
    employee = cur.fetchone()
    
    if not employee:
        db.close()
        return jsonify({'error': 'Employee not found'}), 404
    
    # Get break records for the date range
    cur.execute("""
        SELECT 
            break_date AS date,
            TIME(start_time) AS start_time,
            TIME(end_time) AS end_time,
            total_minutes AS duration,
            'Break' AS activity_type
        FROM breaks
        WHERE employee_id=%s AND break_date BETWEEN %s AND %s
        ORDER BY start_time DESC
    """, (employee_id, from_date, to_date))
    
    activities = cur.fetchall()
    
    # Get eye logs for the date range
    cur.execute("""
        SELECT 
            DATE(created_at) AS date,
            COUNT(*) AS log_count,
            AVG(stress) AS avg_stress,
            AVG(redness) AS avg_redness,
            AVG(strain) AS strain_level,
            SUM(duration) AS total_duration
        FROM eye_logs
        WHERE employee_id=%s AND DATE(created_at) BETWEEN %s AND %s
        GROUP BY DATE(created_at)
        ORDER BY date DESC
    """, (employee_id, from_date, to_date))
    
    eye_data = cur.fetchall()
    
    db.close()
    
    return jsonify({
        'employee': {
            'id': employee['id'],
            'name': employee.get('name') or employee['username'],
            'username': employee['username']
        },
        'activities': activities,
        'eye_metrics': eye_data,
        'date_range': {
            'from': from_date,
            'to': to_date
        }
    })

@app.route('/api/all_employees_summary', methods=['GET'])
def get_all_employees_summary():
    """API endpoint to fetch all employees with their activity summary"""
    from datetime import timedelta
    
    from_date = request.args.get('from_date', (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d'))
    to_date = request.args.get('to_date', datetime.now().strftime('%Y-%m-%d'))
    
    db = get_db()
    cur = db.cursor(dictionary=True)
    
    # Get all employees with their activity summary
    cur.execute("""
        SELECT 
            e.id,
            e.username,
            e.name,
            COUNT(DISTINCT b.id) AS break_count,
            SUM(b.total_minutes) AS total_break_time,
            COUNT(DISTINCT el.id) AS log_count,
            AVG(el.stress) AS avg_stress,
            AVG(el.redness) AS avg_redness
        FROM employees e
        LEFT JOIN breaks b ON e.id = b.employee_id AND b.break_date BETWEEN %s AND %s
        LEFT JOIN eye_logs el ON e.id = el.employee_id AND DATE(el.created_at) BETWEEN %s AND %s
        WHERE e.role='employee'
        GROUP BY e.id, e.username, e.name
        ORDER BY e.name
    """, (from_date, to_date, from_date, to_date))
    
    employees = cur.fetchall()
    db.close()
    
    return jsonify({
        'employees': employees,
        'date_range': {
            'from': from_date,
            'to': to_date
        }
    })

@app.route('/hr_dashboard')
def hr_dashboard():
    db=get_db()
    cur=db.cursor(dictionary=True)
    try:
        # Try fetching with name column first (newer schema)
        cur.execute("SELECT id, name, username FROM employees WHERE role='employee'")
    except Exception as e:
        # If name column doesn't exist, fetch without it
        if 'name' in str(e):
            cur.execute("SELECT id, username FROM employees WHERE role='employee'")
        else:
            raise e
    
    employees=cur.fetchall()
    db.close()
    return render_template("hr_dashboard.html",employees=employees)

# ================= ADD EMPLOYEE FEATURE =================

@app.route('/check_username', methods=['POST'])
def check_username():
    """Check if username is unique"""
    data = request.get_json()
    username = data.get('username', '').strip()
    
    if not username:
        return jsonify({'exists': False})
    
    db = get_db()
    cur = db.cursor(dictionary=True)
    cur.execute("SELECT id FROM employees WHERE username=%s", (username,))
    user = cur.fetchone()
    db.close()
    
    return jsonify({'exists': bool(user)})

@app.route('/add_employee', methods=['POST'])
def add_employee():
    """Create a new employee"""
    try:
        data = request.get_json()
        name = data.get('name', '').strip()
        username = data.get('username', '').strip()
        password = data.get('password', '').strip()
        
        # Validation
        if not name or len(name) < 2:
            return jsonify({'status': 'error', 'message': 'Name must be at least 2 characters'}), 400
        
        if not username or len(username) < 3:
            return jsonify({'status': 'error', 'message': 'Username must be at least 3 characters'}), 400
        
        if not password or len(password) < 6:
            return jsonify({'status': 'error', 'message': 'Password must be at least 6 characters'}), 400
        
        # Check if username already exists
        db = get_db()
        cur = db.cursor(dictionary=True)
        cur.execute("SELECT id FROM employees WHERE username=%s", (username,))
        existing = cur.fetchone()
        
        if existing:
            db.close()
            return jsonify({'status': 'error', 'message': 'Username already exists. Choose a different one.'}), 409
        
        # Insert new employee - handle with or without name column
        cur = db.cursor()
        try:
            # Try inserting with name column (newer schema)
            cur.execute("""
                INSERT INTO employees (name, username, password, role)
                VALUES (%s, %s, %s, %s)
            """, (name, username, password, 'employee'))
        except Exception as col_error:
            # If name column doesn't exist, insert without it
            if 'name' in str(col_error):
                cur.execute("""
                    INSERT INTO employees (username, password, role)
                    VALUES (%s, %s, %s)
                """, (username, password, 'employee'))
            else:
                raise col_error
        
        db.commit()
        employee_id = cur.lastrowid
        db.close()
        
        print(f"✅ New employee created: {username} (ID: {employee_id})")
        return jsonify({
            'status': 'ok',
            'message': f'Employee {name} created successfully',
            'employee_id': employee_id,
            'username': username,
            'name': name
        })
        
    except Exception as e:
        print(f"Error creating employee: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'status': 'error',
            'message': 'Error creating employee. Please try again.'
        }), 500

@app.route('/employee_data/<int:eid>')
def employee_data(eid):
    db=get_db()
    cur=db.cursor(dictionary=True)
    
    try:
        # Get employee info - try with name, fallback to without
        try:
            cur.execute("SELECT id, username FROM employees WHERE id=%s", (eid,))
            employee = cur.fetchone()
        except:
            # If name column doesn't exist, fetch without it
            cur.execute("SELECT id, username FROM employees WHERE id=%s", (eid,))
            employee = cur.fetchone()
        
        # Get all eye logs for this employee - try both column names
        try:
            cur.execute("SELECT * FROM eye_logs WHERE employee_id=%s ORDER BY created_at DESC LIMIT 10000", (eid,))
            logs=cur.fetchall()
        except:
            # Fallback to log_time column if created_at doesn't exist
            cur.execute("SELECT * FROM eye_logs WHERE employee_id=%s ORDER BY log_time DESC LIMIT 10000", (eid,))
            logs=cur.fetchall()
        
        # Get activity summary - try created_at, fallback to log_time
        try:
            cur.execute("""
                SELECT 
                    COUNT(DISTINCT DATE(created_at)) as activity_days,
                    COUNT(*) as total_logs,
                    AVG(blink) as avg_blink,
                    AVG(CAST(redness AS DECIMAL)) as avg_redness,
                    MAX(created_at) as last_activity
                FROM eye_logs
                WHERE employee_id=%s
                GROUP BY employee_id
            """, (eid,))
        except:
            cur.execute("""
                SELECT 
                    COUNT(DISTINCT DATE(log_time)) as activity_days,
                    COUNT(*) as total_logs,
                    AVG(blink) as avg_blink,
                    AVG(CAST(redness AS DECIMAL)) as avg_redness,
                    MAX(log_time) as last_activity
                FROM eye_logs
                WHERE employee_id=%s
                GROUP BY employee_id
            """, (eid,))
        
        activity_stats = cur.fetchone()
        
        # Handle null activity_stats
        if not activity_stats:
            activity_stats = {
                'activity_days': 0,
                'total_logs': 0,
                'avg_blink': 0,
                'avg_redness': 0,
                'last_activity': None
            }
        
        # Get break records for activity history
        cur.execute("""
            SELECT COUNT(*) as total_breaks, SUM(total_minutes) as total_break_time
            FROM breaks
            WHERE employee_id=%s
        """, (eid,))
        break_stats = cur.fetchone()
        
        # Handle null break_stats
        if not break_stats:
            break_stats = {
                'total_breaks': 0,
                'total_break_time': 0
            }
        
    finally:
        db.close()
    
    return render_template("employee_data.html", logs=logs or [], employee=employee, activity_stats=activity_stats, break_stats=break_stats)

# ================= STRESS DETECTION SYSTEM =================

# Store stress status temporarily (username -> {stress: bool, level: str})
stress_storage = {}

@app.route('/update_stress', methods=['POST'])
def update_stress():
    """Update stress status for an employee"""
    data = request.get_json()
    username = data.get('username')
    stress = data.get('stress')  # True/False
    stress_level = data.get('stress_level', 'Unknown')
    
    if username:
        stress_storage[username] = {
            'stress': stress,
            'stress_level': stress_level,
            'timestamp': datetime.now().isoformat()
        }
        
        # ✅ INTEGRATION: Send push notification if stress is detected
        if stress and WEB_PUSH_AVAILABLE:
            try:
                # Call notify_stress_internal to send push
                if username in push_subscriptions:
                    webpush_result = notify_stress_internal(username, stress_level)
                    print(f"Push notification result: {webpush_result}")
            except Exception as e:
                print(f"Warning: Could not send push notification: {e}")
        
        return jsonify({'status': 'ok', 'message': 'Stress status updated'})
    
    return jsonify({'status': 'error', 'message': 'Username required'}), 400

@app.route('/check_stress/<username>', methods=['GET'])
def check_stress(username):
    """Check stress status for an employee"""
    if username in stress_storage:
        data = stress_storage[username]
        return jsonify({
            'has_stress': data['stress'],
            'stress_level': data['stress_level'],
            'timestamp': data['timestamp']
        })
    
    return jsonify({
        'has_stress': False,
        'stress_level': 'None',
        'timestamp': None
    })

@app.route('/clear_stress/<username>', methods=['POST'])
def clear_stress(username):
    """Clear/acknowledge stress notification"""
    if username in stress_storage:
        del stress_storage[username]
        return jsonify({'status': 'ok'})
    return jsonify({'status': 'ok'})

# ================= WEB PUSH NOTIFICATION ENDPOINTS =================

def notify_stress_internal(username, stress_level):
    """Internal function to send Web Push notification for stress detection
    Called from update_stress when stress is detected"""
    if not WEB_PUSH_AVAILABLE or not VAPID_KEYS:
        return {'status': 'web_push_not_available'}
    
    if username not in push_subscriptions:
        return {'status': 'user_not_subscribed', 'username': username}
    
    try:
        subscription = push_subscriptions[username]['subscription']
        
        # Create push notification payload
        push_message = {
            'title': f'🚨 {stress_level} Stress Detected!',
            'body': {
                'High': 'Your stress levels are high. Please take a break.',
                'Medium': 'You are experiencing moderate stress. Consider relaxing.',
                'Low': 'Your stress levels are normal. Keep it up!'
            }.get(stress_level, 'Stress detected. Please check your status.'),
            'icon': '/static/favicon.ico',
            'badge': '/static/favicon.ico',
            'tag': 'stress-notification',
            'requireInteraction': stress_level == 'High',
            'data': {
                'url': '/employee_dashboard',
                'stress_level': stress_level
            }
        }
        
        # Send Web Push notification
        webpush(
            subscription_info=subscription,
            data=json.dumps(push_message),
            vapid_private_key=VAPID_KEYS['private_key'],
            vapid_claims={
                'sub': 'mailto:your-email@example.com',
                'exp': int(time.time()) + 12 * 60 * 60
            }
        )
        print(f"✅ Web Push notification sent to {username} for {stress_level} stress")
        return {'status': 'sent', 'username': username, 'stress_level': stress_level}
        
    except WebPushException as e:
        print(f"WebPush error for {username}: {e}")
        # If subscription is invalid, remove it
        if hasattr(e, 'response') and e.response and e.response.status_code in [404, 410]:
            del push_subscriptions[username]
            print(f"Removed invalid subscription for {username}")
        return {'status': 'error', 'error': str(e)}
    
    except Exception as e:
        print(f"Error in notify_stress_internal: {e}")
        return {'status': 'error', 'error': str(e)}

@app.route('/push/vapid-public-key', methods=['GET'])
def get_vapid_public_key():
    """Get VAPID public key for client-side subscription"""
    if not WEB_PUSH_AVAILABLE or not VAPID_KEYS:
        return jsonify({'error': 'Web Push not configured'}), 503
    
    # Extract the public key in the format browsers need (URL-safe base64)
    public_key_b64 = extract_public_key_for_browser(VAPID_KEYS['private_key'])
    
    if not public_key_b64:
        return jsonify({'error': 'Failed to extract public key'}), 500
    
    return jsonify({'public_key': public_key_b64})

@app.route('/push/subscribe', methods=['POST'])
def subscribe_to_push():
    """Subscribe user to push notifications"""
    if not WEB_PUSH_AVAILABLE:
        return jsonify({'error': 'Web Push not available'}), 503
    
    try:
        data = request.get_json()
        username = data.get('username')
        subscription = data.get('subscription')
        
        if not username or not subscription:
            return jsonify({'error': 'Username and subscription required'}), 400
        
        # Store subscription
        push_subscriptions[username] = {
            'subscription': subscription,
            'timestamp': datetime.now().isoformat()
        }
        
        print(f"✅ User '{username}' subscribed to push notifications")
        return jsonify({'status': 'ok', 'message': 'Subscribed to push notifications'})
    except Exception as e:
        print(f"Error in subscribe_to_push: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/push/unsubscribe', methods=['POST'])
def unsubscribe_from_push():
    """Unsubscribe user from push notifications"""
    try:
        data = request.get_json()
        username = data.get('username')
        
        if username and username in push_subscriptions:
            del push_subscriptions[username]
            print(f"✅ User '{username}' unsubscribed from push notifications")
        
        return jsonify({'status': 'ok', 'message': 'Unsubscribed from push notifications'})
    except Exception as e:
        print(f"Error in unsubscribe_from_push: {e}")
        return jsonify({'error': str(e)}), 500
    

@app.route('/push/notify-stress', methods=['POST'])
def notify_stress():
    """Send push notification for detected stress (called from update_stress)"""
    if not WEB_PUSH_AVAILABLE or not VAPID_KEYS:
        return jsonify({'warning': 'Web Push not configured, but stress stored'}), 200
    
    try:
        data = request.get_json()
        username = data.get('username')
        stress_level = data.get('stress_level', 'Unknown')
        
        if not username or username not in push_subscriptions:
            return jsonify({'status': 'ok', 'message': 'User not subscribed'}), 200
        
        subscription = push_subscriptions[username]['subscription']
        
        # Create push notification payload
        push_message = {
            'title': f'🚨 {stress_level} Stress Detected!',
            'body': {
                'High': 'Your stress levels are high. Please take a break.',
                'Medium': 'You are experiencing moderate stress. Consider relaxing.',
                'Low': 'Your stress levels are normal. Keep it up!'
            }.get(stress_level, 'Stress detected. Please check your status.'),
            'icon': '/static/favicon.ico',
            'badge': '/static/favicon.ico',
            'tag': 'stress-notification',
            'requireInteraction': stress_level == 'High',
            'data': {
                'url': '/employee_dashboard',
                'stress_level': stress_level
            }
        }
        
        # Send push notification
        try:
            webpush(
                subscription_info=subscription,
                data=json.dumps(push_message),
                vapid_private_key=VAPID_KEYS['private_key'],
                vapid_claims={
                    'sub': 'mailto:your-email@example.com',
                    'exp': int(time.time()) + 12 * 60 * 60  # Valid for 12 hours
                }
            )
            print(f"✅ Push notification sent to {username} for {stress_level} stress")
            return jsonify({'status': 'ok', 'message': 'Push notification sent'})
        except WebPushException as e:
            print(f"WebPush error for {username}: {e}")
            # If subscription is invalid, remove it
            if e.response.status_code == 404 or e.response.status_code == 410:
                del push_subscriptions[username]
                print(f"Removed invalid subscription for {username}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    except Exception as e:
        print(f"Error in notify_stress: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/push/test', methods=['POST'])
def test_push_notification():
    """Test push notification (for development)"""
    if not WEB_PUSH_AVAILABLE or not VAPID_KEYS:
        return jsonify({'error': 'Web Push not configured'}), 503
    
    try:
        data = request.get_json()
        username = data.get('username')
        
        if not username or username not in push_subscriptions:
            return jsonify({'error': 'User not subscribed to push'}), 400
        
        subscription = push_subscriptions[username]['subscription']
        
        push_message = {
            'title': '🧪 Test Notification',
            'body': 'This is a test notification from your Eye Strain Monitoring System!',
            'icon': '/static/favicon.ico',
            'badge': '/static/favicon.ico',
            'tag': 'test-notification',
            'data': {
                'url': '/employee_dashboard'
            }
        }
        
        try:
            webpush(
                subscription_info=subscription,
                data=json.dumps(push_message),
                vapid_private_key=VAPID_KEYS['private_key'],
                vapid_claims={
                    'sub': 'mailto:your-email@example.com',
                    'exp': int(time.time()) + 12 * 60 * 60
                }
            )
            return jsonify({'status': 'ok', 'message': 'Test notification sent'})
        except WebPushException as e:
            if e.response.status_code == 404 or e.response.status_code == 410:
                del push_subscriptions[username]
            return jsonify({'status': 'error', 'message': str(e)}), 500
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# ================= RUN =================

if __name__=="__main__":
    app.run(debug=True, use_reloader=False)
