# Real-Time Stress Detection Notification System

## ✅ Implementation Complete

A complete real-time stress detection notification system has been implemented for your Flask app with the following components:

---

## 📋 What Was Implemented

### 1. **Backend Endpoints** (app.py)
Three new REST API endpoints added for stress management:

```python
POST /update_stress
- Update stress status for an employee
- Body: {
    "username": "employee_username",
    "stress": true/false,
    "stress_level": "High|Medium|Low"
  }

GET /check_stress/<username>
- Check current stress status
- Response: {
    "has_stress": true/false,
    "stress_level": "High|Medium|Low",
    "timestamp": "2026-04-01T..."
  }

POST /clear_stress/<username>
- Acknowledge and clear stress notification
```

### 2. **Stress Storage**
- Uses in-memory dictionary (`stress_storage`) on backend
- Persists temporarily during the session
- Can be easily replaced with database storage

### 3. **Frontend Notification System** (notification.html)
- **Global Alert System**: Works on any page without blocking
- **Auto-detection**: JavaScript polls every 3 seconds
- **Styled Popup**: Modern gradient design with multiple stress levels
- **Smart Dismiss**: Auto-hides after 10 seconds or manual close

### 4. **Updated Templates**
The following templates now include the notification system:
- ✅ `employee_dashboard.html`
- ✅ `hr_dashboard.html`
- ✅ `home.html`
- ✅ `emp_login.html`
- ✅ `hr_login.html`

---

## 🎨 Notification Features

### Visual Design
- **High Stress**: Red gradient with pulsing effect
- **Medium Stress**: Orange gradient
- **Low Stress**: Subtle appearance
- Responsive design (works on mobile/desktop)

### User Interactions
- **Take Break**: Starts a break session
- **Dismiss**: Closes the notification
- **Auto-hide**: Disappears after 10 seconds

### Notification Display
```
┌──────────────────────────────┐
│ ⚠️ Stress Alert          ✕ │
├──────────────────────────────┤
│ High stress levels            │
│ detected. Please take a break.│
│ 🏷️ HIGH                       │
├──────────────────────────────┤
│ [Take Break] [Dismiss]       │
└──────────────────────────────┘
```

---

## 🚀 How to Use

### 1. Trigger Stress Detection (Backend)

```python
# Example: From your stress detection logic
import requests
import json

def detect_high_stress(username, stress_level):
    payload = {
        'username': username,
        'stress': True,
        'stress_level': stress_level  # 'High', 'Medium', or 'Low'
    }
    
    requests.post(
        'http://localhost:5000/update_stress',
        json=payload
    )
```

### 2. Example Integration with Existing Code

```python
# In your /data route or save_minute function:

@app.route('/save_minute', methods=['POST'])
def save_minute():
    global start_time, blink
    
    # ... your existing code ...
    
    # Check stress levels
    if stress == "High":
        # Trigger notification
        stress_storage[session['username']] = {
            'stress': True,
            'stress_level': 'High',
            'timestamp': datetime.now().isoformat()
        }
    else:
        # Clear notification if no stress
        if session['username'] in stress_storage:
            del stress_storage[session['username']]
    
    # ... rest of your code ...
```

### 3. Monitor Stress Via API

```bash
# Check stress status
curl http://localhost:5000/check_stress/employee_username

# Update stress
curl -X POST http://localhost:5000/update_stress \
  -H "Content-Type: application/json" \
  -d '{
    "username": "employee_username",
    "stress": true,
    "stress_level": "High"
  }'

# Clear notification
curl -X POST http://localhost:5000/clear_stress/employee_username
```

---

## 📊 Test the System

### Manual Testing Steps

1. **Start Flask App**
   ```bash
   python app.py
   ```

2. **Login as Employee**
   - Go to http://localhost:5000/emp_list
   - Select an employee and login

3. **Trigger Stress (In Python Shell)**
   ```python
   import requests
   
   requests.post(
       'http://localhost:5000/update_stress',
       json={
           'username': 'your_username',
           'stress': True,
           'stress_level': 'High'
       }
   )
   ```

4. **Observe Notification**
   - A red popup will appear in the top-right corner
   - It will have a pulsing effect for "High" stress
   - You can click "Take Break" or "Dismiss"

5. **Clear Stress**
   ```python
   requests.post(
       'http://localhost:5000/clear_stress/your_username'
   )
   ```
   - Notification will fade out

---

## 🔧 Customization

### Change Polling Interval
In `notification.html`, modify the `StressMonitor` object:

```javascript
const StressMonitor = {
    username: "{{ session.get('username', '') }}",
    checkInterval: 3000, // Change 3000 to your desired milliseconds
    // ...
};
```

### Modify Notification Messages
In `notification.html`, update the `messages` object:

```javascript
const messages = {
    'High': 'Your custom high stress message here',
    'Medium': 'Your medium stress message',
    'Low': 'Your low stress message'
};
```

### Customize Colors and Styling
Edit the CSS in `notification.html`:

```css
.notification-card.high {
    background: linear-gradient(135deg, #YOUR_COLOR1 0%, #YOUR_COLOR2 100%);
    /* ... */
}
```

### Auto-hide Duration
Change the timeout in `showNotification()`:

```javascript
this.autoHideTimeout = setTimeout(() => {
    if (notif.style.display === 'block') {
        this.hideNotification();
    }
}, 10000); // Change 10000 to desired milliseconds
```

---

## 🔌 Adding to Other Templates

To add stress notifications to other HTML templates:

```html
<!-- At the end of your template, before closing </body> -->
{% include 'notification.html' %}
```

That's it! The system will automatically work if the template is served in the Flask app context.

---

## 💾 Database Integration (Optional)

To store stress history permanently instead of in-memory:

```python
@app.route('/update_stress', methods=['POST'])
def update_stress():
    data = request.get_json()
    username = data.get('username')
    stress = data.get('stress')
    stress_level = data.get('stress_level')
    
    db = get_db()
    cur = db.cursor()
    
    # Get user ID
    cur.execute("SELECT id FROM employees WHERE username=%s", (username,))
    user = cur.fetchone()
    
    if user:
        # Save to database (add columns if needed)
        cur.execute("""
            INSERT INTO stress_events (employee_id, stress_detected, level, timestamp)
            VALUES (%s, %s, %s, NOW())
        """, (user[0], stress, stress_level))
        db.commit()
    
    db.close()
    
    # Keep in-memory cache for fast polling
    stress_storage[username] = {
        'stress': stress,
        'stress_level': stress_level,
        'timestamp': datetime.now().isoformat()
    }
    
    return jsonify({'status': 'ok'})
```

---

## 🧪 Testing Checklist

- [ ] Notification appears when stress = True
- [ ] Notification disappears when stress = False
- [ ] "Take Break" button starts a break session
- [ ] "Dismiss" button closes the notification
- [ ] Auto-hide works after 10 seconds
- [ ] Works on employee_dashboard
- [ ] Works on hr_dashboard
- [ ] Color changes based on stress level
- [ ] Pulsing effect shows for "High" stress
- [ ] Polling happens every 3 seconds
- [ ] Mobile responsive (test on small screen)

---

## 📝 Notes

- The system requires `session['username']` to be set (automatic for logged-in users)
- Notifications only show when the user is logged in
- The system is non-blocking and won't interrupt other page functionality
- Browser notifications can be requested separately if needed

---

## 🚨 Troubleshooting

**Notification not appearing:**
- Check browser console for errors
- Verify username is in session: Navigate to page and check dev tools
- Ensure `/check_stress/<username>` returns `has_stress: true`

**Styling issues:**
- Clear browser cache (Ctrl+Shift+Delete)
- Check that styles.css variables are loaded

**Polling not working:**
- Check Network tab in DevTools for `/check_stress/<username>` requests
- Verify Flask server is running

---

## 📞 API Reference

### POST /update_stress
**Description**: Update stress status for an employee

**Request Body**:
```json
{
    "username": "john_doe",
    "stress": true,
    "stress_level": "High"
}
```

**Response**:
```json
{
    "status": "ok",
    "message": "Stress status updated"
}
```

---

### GET /check_stress/<username>
**Description**: Check current stress status

**URL**: `/check_stress/john_doe`

**Response**:
```json
{
    "has_stress": true,
    "stress_level": "High",
    "timestamp": "2026-04-01T12:34:56.789000"
}
```

---

### POST /clear_stress/<username>
**Description**: Clear/acknowledge stress notification

**URL**: `/clear_stress/john_doe`

**Response**:
```json
{
    "status": "ok"
}
```

---

## ✨ Features Summary

✅ Real-time polling (every 3 seconds)
✅ Global alert system (works on all pages)
✅ Styled popup (no ugly alert boxes)
✅ Multiple stress levels (High, Medium, Low)
✅ Interactive buttons (Take Break, Dismiss)
✅ Auto-hide functionality
✅ Mobile responsive
✅ Session-aware
✅ Lightweight and fast
✅ Easy to customize

---

**Implementation Date**: April 1, 2026
**Status**: ✅ Complete and Ready to Use
