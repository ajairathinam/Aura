# Real-Time Stress Detection - Quick Start

## 📦 What's Included

✅ **Updated app.py** - 3 new REST endpoints
✅ **notification.html** - Reusable notification component  
✅ **base.html** - Optional base template
✅ **Updated Templates** - 5 templates now support notifications
✅ **Documentation** - Complete guides and examples

---

## 🚀 Quick Start (5 Minutes)

### Step 1: Verify Installation
All files are in place. Your file structure should include:

```
app.py                                    (✅ UPDATED with endpoints)
templates/
  ├─ notification.html                   (✅ NEW)
  ├─ base.html                          (✅ NEW)
  ├─ employee_dashboard.html            (✅ UPDATED)
  ├─ hr_dashboard.html                  (✅ UPDATED)
  ├─ home.html                          (✅ UPDATED)
  ├─ emp_login.html                     (✅ UPDATED)
  ├─ hr_login.html                      (✅ UPDATED)
  └─ [other templates...]
STRESS_DETECTION_GUIDE.md                (✅ NEW - Full Documentation)
INTEGRATION_EXAMPLES.py                  (✅ NEW - Code Examples)
QUICKSTART.md                            (✅ NEW - This File)
```

### Step 2: Start Your Flask App
```bash
python app.py
```

### Step 3: Test It
Open Python shell or use `curl`:

```bash
# Trigger high stress notification
curl -X POST http://localhost:5000/update_stress \
  -H "Content-Type: application/json" \
  -d '{"username":"emp1","stress":true,"stress_level":"High"}'

# Check status
curl http://localhost:5000/check_stress/emp1

# Clear notification
curl -X POST http://localhost:5000/clear_stress/emp1
```

### Step 4: See It In Action
1. Login as an employee at `http://localhost:5000`
2. In another terminal, run the curl commands above
3. Watch the red notification popup appear on the dashboard
4. Click "Dismiss" or "Take Break"

---

## 🎯 How It Works

```
┌─── Backend (Flask) ────────────┐
│                                │
│  POST /update_stress           │
│  └─> Stores in memory          │
│       - username               │
│       - stress (true/false)    │
│       - stress_level           │
│                                │
│  GET /check_stress/<username>  │
│  └─> Returns current status    │
│                                │
└────────────────────────────────┘
           ▲
           │ (HTTP Request)
           │ (Every 3 seconds)
           │
┌─── Frontend (JavaScript) ──────┐
│                                │
│  StressMonitor.check()         │
│  └─> Polls /check_stress       │
│      └─> If has_stress=true    │
│         │                      │
│         └─> Show Notification  │
│             - Red popup        │
│             - Pulsing effect   │
│             - Auto-hide (10s)  │
│                                │
└────────────────────────────────┘
```

---

## 📋 API Endpoints

### UPDATE STRESS
```
POST /update_stress
Content-Type: application/json

{
  "username": "john_doe",
  "stress": true,
  "stress_level": "High|Medium|Low"
}

Response:
{
  "status": "ok",
  "message": "Stress status updated"
}
```

### CHECK STRESS
```
GET /check_stress/<username>

Response:
{
  "has_stress": true,
  "stress_level": "High",
  "timestamp": "2026-04-01T12:34:56.789000"
}
```

### CLEAR STRESS
```
POST /clear_stress/<username>

Response:
{
  "status": "ok"
}
```

---

## 🎨 Visual Example

### When Stress is Detected:

```
High Stress Notification:
┌─────────────────────────────────┐
│ ⚠️  Stress Alert            ✕   │  <- Red gradient, pulsing
├─────────────────────────────────┤
│ High stress levels detected!    │
│ Please take a break.            │
│ 🏷️  HIGH                         │
├─────────────────────────────────┤
│ [Take Break]  [Dismiss]        │
└─────────────────────────────────┘

Medium Stress Notification:
┌─────────────────────────────────┐
│ ⚠️  Stress Alert            ✕   │  <- Orange gradient
├─────────────────────────────────┤
│ Medium stress detected.         │
│ Consider taking a short break.  │
│ 🏷️  MEDIUM                       │
├─────────────────────────────────┤
│ [Take Break]  [Dismiss]        │
└─────────────────────────────────┘
```

---

## 💡 Integration Examples

### Option A: Automatic (From Your Stress Calculation)
```python
# Modify your /save_minute or /data endpoint

if stress == "High":
    stress_storage[username] = {
        'stress': True,
        'stress_level': 'High',
        'timestamp': datetime.now().isoformat()
    }
```

### Option B: Manual (When You Want)
```python
# Call the API from anywhere
requests.post('http://localhost:5000/update_stress', json={
    'username': 'john_doe',
    'stress': True,
    'stress_level': 'High'
})
```

### Option C: On Break
```python
# In /break_start endpoint
stress_storage[username] = {
    'stress': True,
    'stress_level': 'High',
    'timestamp': datetime.now().isoformat()
}
```

---

## 🔧 Key Features

| Feature | Status | Details |
|---------|--------|---------|
| Real-time Polling | ✅ | Every 3 seconds (customizable) |
| Global System | ✅ | Works on all pages |
| Styled Popup | ✅ | No ugly alert() boxes |
| Stress Levels | ✅ | High, Medium, Low |
| Interactive | ✅ | Take Break, Dismiss buttons |
| Auto-hide | ✅ | 10 seconds (customizable) |
| Mobile Ready | ✅ | Responsive design |
| Session-aware | ✅ | Tied to logged-in user |

---

## 🧪 Testing Checklist

After implementing, test these scenarios:

- [ ] **Notification appears**: Trigger stress, see popup in 3 seconds
- [ ] **Correct styling**: High stress is red, Medium is orange
- [ ] **Pulsing effect**: High stress notification pulses
- [ ] **Dismiss works**: Click Dismiss, notification closes
- [ ] **Take Break works**: Click Take Break, break session starts
- [ ] **Auto-hide**: Notification disappears after 10 seconds
- [ ] **Multiple pages**: Works on dashboard and login pages
- [ ] **Mobile responsive**: Test on small screens
- [ ] **Console clean**: No JavaScript errors

---

## ⚙️ Customization

### Change Polling Interval (notification.html)
```javascript
checkInterval: 3000,  // 3 seconds - change to your preference
```

### Change Auto-hide Duration (notification.html)
```javascript
setTimeout(() => {
    this.hideNotification();
}, 10000);  // 10 seconds - change to your preference
```

### Change Colors (notification.html)
```css
.notification-card.high {
    background: linear-gradient(135deg, #ff0000 0%, #cc0000 100%);
}
```

---

## 🐛 Troubleshooting

**Q: Notification not appearing**
- A: Check that `/check_stress/<username>` returns `has_stress: true`
- A: Open browser DevTools console, check for errors

**Q: Notification appears but doesn't go away**
- A: Manually dismiss or wait 10 seconds
- A: Check that `/clear_stress/<username>` works

**Q: Multiple notifications appearing**
- A: Only one notification per user should show
- A: Clear all stress with `/clear_stress/<username>`

**Q: Styling looks broken**
- A: Clear browser cache (Ctrl+Shift+Delete)
- A: Verify styles.css is loaded

---

## 📚 Full Documentation

For complete details, see:
- **STRESS_DETECTION_GUIDE.md** - Full feature list and API reference
- **INTEGRATION_EXAMPLES.py** - Code examples and integration patterns

---

## 🎓 Learning Resources

The notification system uses:
- **Fetch API** for HTTP requests
- **JavaScript Promises** for async operations
- **CSS Animations** for visual effects
- **Jinja2 Templates** for server-side rendering
- **Flask Routes** for REST endpoints

All code is well-commented and easy to modify.

---

## ✨ What's Next?

1. **Integration**: Connect to your stress detection logic
2. **Database**: Store stress events permanently (optional)
3. **Analytics**: Track when stress occurs and how long
4. **More Actions**: Add more buttons (e.g., "Call Supervisor")
5. **Sound Alerts**: Add audio notification (optional)

---

**Ready to go!** 🚀

The system is fully implemented and ready to use. Start your Flask app and test it out!
