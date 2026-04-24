# Browser Notifications - Quick Reference & Integration

## 📦 What's Implemented

✅ **notification.html** (Enhanced)
- `BrowserNotificationManager` class
- `StressMonitor` integration
- Permission request UI
- Auto-initialization

---

## 🎯 Quick Start (2 Steps)

### Step 1: Already in All Templates
Your templates already include browser notifications:
```html
{% include 'notification.html' %}
```

If a template is missing it, add this at the end before `</body>`:
```html
{% include 'notification.html' %}
```

### Step 2: Test It
```bash
# 1. Start Flask
python app.py

# 2. Login and grant notification permission
# (Permission banner will appear)

# 3. In another terminal, trigger stress
curl -X POST http://localhost:5000/update_stress \
  -H "Content-Type: application/json" \
  -d '{"username":"emp1","stress":true,"stress_level":"High"}'

# 4. Watch for system notification
# (Even if browser minimized)
```

---

## 🎨 How It Looks

### Permission Banner
```
┌─────────────────────────────────────────┐
│  🔔 Enable Notifications               ✕ │
│  Get alerts about stress levels even   │
│  when minimized                    Allow  │
└─────────────────────────────────────────┘
```
(Appears bottom-right corner)

### Browser Notification (High Stress)
```
┌─────────────────────────────┐
│ 🚨 High Stress Detected!   │
├─────────────────────────────┤
│ Your stress levels are      │
│ high. Please take a break   │
│ and relax.                  │
│                             │
│            [Click]          │
└─────────────────────────────┘
```
(System notification, appears as OS alert)

### Browser Notification (Medium Stress)
```
┌─────────────────────────────┐
│ ⚠️  Medium Stress Detected │
├─────────────────────────────┤
│ Your stress levels are      │
│ moderate. Consider taking   │
│ a short break.              │
└─────────────────────────────┘
```

---

## 📡 API Endpoints Reference

### Trigger Stress
**Endpoint:** `POST /update_stress`
```bash
curl -X POST http://localhost:5000/update_stress \
  -H "Content-Type: application/json" \
  -d '{
    "username": "john_doe",
    "stress": true,
    "stress_level": "High"
  }'
```

**Response:**
```json
{
  "status": "ok",
  "message": "Stress status updated"
}
```

**Result:**
- ✅ In-app popup appears (top-right)
- ✅ Browser notification appears (system-level)
- ✅ Both show stress level and message

---

### Check Stress
**Endpoint:** `GET /check_stress/<username>`
```bash
curl http://localhost:5000/check_stress/john_doe
```

**Response:**
```json
{
  "has_stress": true,
  "stress_level": "High",
  "timestamp": "2026-04-02T10:30:45.123000"
}
```

**Used by:**
- Frontend polls every 3 seconds
- Determines if notification should display
- Tracks state to avoid duplicates

---

### Clear Stress
**Endpoint:** `POST /clear_stress/<username>`
```bash
curl -X POST http://localhost:5000/clear_stress/john_doe
```

**Response:**
```json
{
  "status": "ok"
}
```

**Result:**
- ✅ In-app notification disappears
- ✅ Browser notification dismisses
- ✅ Next stress detection will trigger new notifications

---

## 🔧 Integration Patterns

### Pattern 1: From Stress Calculation (Recommended)
```python
# In your /save_minute or /data endpoint
@app.route('/save_minute', methods=['POST'])
def save_minute():
    # ... your calculation ...
    
    if stress == "High":
        # Trigger notification
        username = session.get('username')
        requests.post('http://localhost:5000/update_stress', json={
            'username': username,
            'stress': True,
            'stress_level': 'High'
        })
    
    # ... rest of code ...
```

### Pattern 2: From Break Detection
```python
@app.route("/break_start", methods=["POST"])
def break_start():
    username = session.get('username')
    
    # ... insert break record ...
    
    # Notify that user is taking break due to stress
    requests.post('http://localhost:5000/update_stress', json={
        'username': username,
        'stress': True,
        'stress_level': 'High'
    })
    
    return "started"
```

### Pattern 3: From External Script
```python
import requests

def notify_stress(username, stress_level):
    """Notify stress detection from any script"""
    requests.post(
        'http://localhost:5000/update_stress',
        json={
            'username': username,
            'stress': True,
            'stress_level': stress_level
        }
    )

# Usage
notify_stress('john_doe', 'High')
```

### Pattern 4: From Another Service
```python
# In a monitoring service
import requests

response = requests.post(
    'http://localhost:5000/update_stress',
    json={
        'username': 'emp1',
        'stress': True,
        'stress_level': 'Medium'
    }
)

if response.status_code == 200:
    print("✅ Notification triggered")
```

---

## 🎛️ Control Notifications from Console

Test in browser DevTools Console:

```javascript
// Show manual notification
BrowserNotificationManager.show('High');

// Close current notification
BrowserNotificationManager.close();

// Check permission status
console.log(Notification.permission);
// Output: 'granted' | 'denied' | 'default'

// Check monitoring status
console.log(StressMonitor.isMonitoring);

// Get current stress state
console.log(StressMonitor.lastStressState);

// Check browser notification state
console.log(BrowserNotificationManager.currentBrowserNotification);
```

---

## 🔄 Complete User Flow

```
User Opens App
│
├─ 1. Permission Banner Appears
│     ├─ User clicks "Allow"
│     └─ Browser asks for permission
│
├─ 2. User Grants Permission
│     └─ StressMonitor starts polling
│
├─ 3. Stress Detected (Backend)
│     └─ POST /update_stress called
│
├─ 4. Frontend Polls (Every 3 seconds)
│     └─ GET /check_stress/<username>
│
├─ 5. Stress Detected in Check
│     ├─ Show in-app popup (top-right)
│     └─ Show browser notification (system)
│
├─ 6. User Sees Notification
│     └─ Even if minimized!
│
└─ 7. User Clicks Notification
    ├─ Browser window opens/focuses
    └─ Dashboard displayed
```

---

## 🎯 Testing Scenarios

### Scenario 1: Normal Usage
```
1. User opens dashboard
2. Permission banner shows
3. User clicks "Allow"
4. User continues working
5. Stress detected → notification appears
6. User can see it even if window minimized
```

### Scenario 2: Multiple Stress Events
```
1. First stress: High → notification shows (🚨)
2. Clear stress: POST /clear_stress
3. New stress: Medium → notification shows (⚠️)
4. Clear stress: POST /clear_stress
5. New stress: Low → notification shows (✅)
```

### Scenario 3: Sustained Stress
```
1. Stress detected: High
2. Notification shows
3. Wait 5 seconds
4. Check stress again
5. ✅ NO DUPLICATE (state tracked)
6. Stress cleared, then detected again
7. ✅ NEW notification (state reset)
```

### Scenario 4: Background Usage
```
1. User logs in, grants permission
2. User minimizes browser completely
3. Stress detected
4. Notification appears on taskbar/screen
5. User clicks notification
6. Browser opens and focuses
```

---

## 🚀 Advanced: Custom Notifications

### Trigger Specific Stress Level
```python
# Python backend
requests.post('http://localhost:5000/update_stress', json={
    'username': 'emp1',
    'stress': True,
    'stress_level': 'Medium'  # Can be High, Medium, or Low
})
```

### Customize Notification Messages (in notification.html)
```javascript
// Find this in the BrowserNotificationManager:
const messages = {
    'High': {
        title: '🚨 Your Custom Title!',
        body: 'Your custom message for high stress'
    },
    'Medium': {
        title: '⚠️ Custom Medium Stress',
        body: 'Your custom message for medium stress'
    },
    'Low': {
        title: '✅ Custom Low Stress',
        body: 'Your custom message for low stress'
    }
};
```

### Customize Notification Behavior
```javascript
// In BrowserNotificationManager.show():
this.currentBrowserNotification = new Notification(title, {
    body: body,
    icon: '/your/icon.png',
    tag: 'stress-notification',
    requireInteraction: stressLevel === 'High',  // Change this
    silent: false  // Change to true to mute sound
});
```

---

## 📊 Notification State Diagram

```
                    ┌─────────────────┐
                    │ Stress Detected │
                    └────────┬────────┘
                             │
                             ▼
                    ┌─────────────────────────┐
                    │ Is state same as before?│
                    └────┬──────────────┬─────┘
                         │              │
                      YES│              │NO
                    (Skip)│              │(Show)
                         │              ▼
                         │      ┌──────────────────┐
                         │      │ Show In-App Popup│
                         │      └────────┬─────────┘
                         │              │
                         │              ▼
                         │      ┌──────────────────────┐
                         │      │ Show Browser Notif.  │
                         │      └────────┬─────────────┘
                         │              │
                         │              ▼
                         │      ┌──────────────────────┐
                         │      │ Update Notification  │
                         │      │ State (High/Med/Low) │
                         │      └────────┬─────────────┘
                         │              │
                         └──────┬───────┘
                                 │
                                 ▼
                    ┌──────────────────────────┐
                    │ Wait for Stress to Clear │
                    └────────┬─────────────────┘
                             │
                             ▼
                    ┌──────────────────────┐
                    │ Stress Cleared       │
                    │ Clear Notifications  │
                    └──────────────────────┘
```

---

## 🐛 Debugging Tips

### Enable Verbose Logging
Add to notification.html inside `<script>` tag:
```javascript
// Will log everything to console
const DEBUG = true;

if (DEBUG) {
    console.log('Email debug enabled');
    // Already has console.log() calls
}
```

### Check Notification Permission
```javascript
// In browser console
Notification.permission
// Shows: 'granted', 'denied', or 'default'
```

### Force Re-request Permission
```javascript
BrowserNotificationManager.requestPermission();
```

### Manually Trigger Notification
```javascript
BrowserNotificationManager.show('High');
```

### View Notification Queue
```javascript
console.log(BrowserNotificationManager.currentBrowserNotification);
```

---

## 📋 Feature Checklist

System includes:
- [x] Notification API integration
- [x] Permission request/handling
- [x] Permission banner UI
- [x] Multiple stress levels (High/Medium/Low)
- [x] Duplicate prevention
- [x] State tracking
- [x] Click handler (open dashboard)
- [x] Auto-close/dismiss
- [x] Styling per stress level
- [x] Browser compatibility detection
- [x] Initialization on page load
- [x] Cleanup on page unload
- [x] localStorage tracking
- [x] Console logging
- [x] Mobile responsive UI
- [x] Error handling
- [x] Fallback for unsupported browsers

---

## 📞 Support Resources

**Files Modified:**
- `templates/notification.html` - Core implementation

**Documentation:**
- `BROWSER_NOTIFICATIONS_GUIDE.md` - Full documentation
- `BROWSER_NOTIFICATIONS_QUICK_REF.md` - This file

**Related Features:**
- Stress detection system (existing `/check_stress/<username>`)
- In-app notifications (existing popup system)
- Break management (existing `/break_start` and `/break_end`)

---

## ✨ What's Next

1. **Test thoroughly** using the testing scenarios above
2. **Customize** notification messages to your liking
3. **Monitor** console logs to ensure proper operation
4. **Integrate** with your stress calculation logic
5. **Deploy** to production with confidence

Your browser notification system is **ready to use!** 🎉
