"""
INTEGRATION EXAMPLE: Connecting Stress Detection to Your Existing Code

This file shows how to integrate the real-time stress notifications
with your existing stress calculation logic in app.py
"""

# ============================================================================
# OPTION 1: Integrate with /save_minute endpoint
# ============================================================================

@app.route('/save_minute', methods=['POST'])
def save_minute():
    global start_time, blink

    # Calculate stress (your existing logic)
    if live_data["blink_count"] < 10:
        stress = "Low"
    elif live_data["blink_count"] < 20:
        stress = "Medium"
    else:
        stress = "High"

    avg = (live_data["eye_redness"] + live_data["sclera_darkness"]) / 2

    if avg < 25:
        strain = "Low"
    elif avg < 55:
        strain = "Medium"
    else:
        strain = "High"

    # ==================== NEW: UPDATE STRESS NOTIFICATION ====================
    username = session.get('username')
    if username:
        # Update stress status in real-time
        stress_storage[username] = {
            'stress': stress == "High",  # Show notification only for High stress
            'stress_level': stress,
            'timestamp': datetime.now().isoformat()
        }
    # =========================================================================

    # Save to database (your existing logic)
    db = get_db()
    cur = db.cursor()
    cur.execute("""
        INSERT INTO eye_logs(employee_id, blink, duration, stress, redness, darkness, strain)
        VALUES(%s,%s,%s,%s,%s,%s,%s)
    """, (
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

    # Reset counters
    start_time = time.time()
    blink = 0
    live_data["time_sec"] = 0
    live_data["blink_count"] = 0

    return "saved"


# ============================================================================
# OPTION 2: Integrate with /data endpoint for real-time monitoring
# ============================================================================

@app.route('/data')
def data():
    if live_data["blink_count"] < 10:
        stress = "Low"
    elif live_data["blink_count"] < 20:
        stress = "Medium"
    else:
        stress = "High"

    avg = (live_data["eye_redness"] + live_data["sclera_darkness"]) / 2

    if avg < 25:
        strain = "Low"
    elif avg < 55:
        strain = "Medium"
    else:
        strain = "High"

    live_data["stress_level"] = stress
    live_data["strain_level"] = strain

    # ==================== NEW: UPDATE STRESS NOTIFICATION ====================
    username = session.get('username')
    if username:
        # Update stress notification in real-time as metrics change
        stress_storage[username] = {
            'stress': stress == "High",
            'stress_level': stress,
            'timestamp': datetime.now().isoformat()
        }
    # =========================================================================

    return jsonify(live_data)


# ============================================================================
# OPTION 3: Manual Frontend Trigger (No Backend Changes)
# ============================================================================

# Add this to your HTML template's JavaScript:
"""
// When employee clicks "Take Break", trigger stress detection endpoint
async function triggerStressDetection() {
    const username = "{{ session.get('username', '') }}";
    
    const response = await fetch('/update_stress', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({
            username: username,
            stress: true,
            stress_level: 'High'
        })
    });
    
    return await response.json();
}

// Example: Call this function when needed
// triggerStressDetection();
"""


# ============================================================================
# OPTION 4: Integrate with Employee Break Detection
# ============================================================================

@app.route("/break_start", methods=["POST"])
def break_start():
    """When employee takes a break, we can trigger a stress notification"""
    
    username = session.get('username')
    
    # Insert break record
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
    
    # ==================== NEW: TRIGGER STRESS DETECTION ====================
    if username:
        # Mark that stress was detected, which is why user is taking a break
        stress_storage[username] = {
            'stress': True,
            'stress_level': 'High',  # User detected high stress
            'timestamp': datetime.now().isoformat()
        }
    # ======================================================================

    return "started"


@app.route("/break_end", methods=["POST"])
def break_end():
    """When employee ends break, clear stress notification"""
    
    username = session.get('username')
    
    db = get_db()
    cur = db.cursor(dictionary=True)

    # Get last open break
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
    
    # ==================== NEW: CLEAR STRESS NOTIFICATION ====================
    if username and username in stress_storage:
        del stress_storage[username]  # User took a break, stress relieved
    # =====================================================================

    return "ended"


# ============================================================================
# ADVANCED: Stress Thresholds Configuration
# ============================================================================

STRESS_THRESHOLDS = {
    'low_blink': 10,      # < 10 blinks = Low stress
    'medium_blink': 20,   # 10-20 blinks = Medium stress, >20 = High
    'low_strain': 25,     # < 25 average redness/darkness = Low strain
    'medium_strain': 55,  # 25-55 = Medium strain, >55 = High
}

def calculate_stress_and_update_notification(blink_count, redness, darkness):
    """Helper function to calculate stress and update notification"""
    
    username = session.get('username')
    
    # Calculate stress level
    if blink_count < STRESS_THRESHOLDS['low_blink']:
        stress = "Low"
    elif blink_count < STRESS_THRESHOLDS['medium_blink']:
        stress = "Medium"
    else:
        stress = "High"
    
    # Update notification
    if username:
        stress_storage[username] = {
            'stress': stress == "High",
            'stress_level': stress,
            'timestamp': datetime.now().isoformat()
        }
    
    return stress


# ============================================================================
# TESTING: Print Current Stress Status
# ============================================================================

@app.route('/debug/stress_status')
def debug_stress_status():
    """Debug endpoint to see current stress storage"""
    return jsonify(stress_storage)


# ============================================================================
# DOCUMENTATION
# ============================================================================

"""
IMPLEMENTATION CHECKLIST:

1. Choose your integration option (1-4 above)

2. Add the code to your app.py

3. Test the integration:
   - Navigate to employee dashboard
   - Trigger stress detection via API call
   - Verify notification appears

4. Customize thresholds:
   - Adjust STRESS_THRESHOLDS to fit your needs
   - Different values can trigger different alert levels

5. Monitor (optional):
   - Use /debug/stress_status endpoint to see current state
   - Can be disabled in production

EXAMPLE USAGE:

    # In Python shell or another script
    import requests
    
    # Trigger notification
    r = requests.post('http://localhost:5000/update_stress', json={
        'username': 'john_doe',
        'stress': True,
        'stress_level': 'High'
    })
    print(r.json())  # {'status': 'ok', 'message': 'Stress status updated'}
    
    # Check status
    r = requests.get('http://localhost:5000/check_stress/john_doe')
    print(r.json())  # {'has_stress': True, 'stress_level': 'High', 'timestamp': '...'}
    
    # Clear notification
    r = requests.post('http://localhost:5000/clear_stress/john_doe')
    print(r.json())  # {'status': 'ok'}
"""
