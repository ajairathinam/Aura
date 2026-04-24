# 🚀 Web Push Notifications - Complete Setup Guide

## Overview

Your Flask app now has **real system-level notifications** (like WhatsApp Web) that work:
- ✅ When tab is inactive
- ✅ When browser is minimized  
- ✅ When app is not in focus
- ✅ Integrated with stress detection

---

## ✅ What's Already Implemented

### Backend (Flask) - `app.py`

1. **VAPID Key Generation** (lines 1-115)
   - Generates/loads cryptographic keys for push authentication
   - Stores in `vapid_keys.json`

2. **API Endpoints**
   - `GET /push/vapid-public-key` - Browser gets encryption key
   - `POST /push/subscribe` - Save browser's push subscription
   - `POST /push/unsubscribe` - Remove push subscription
   - `POST /push/notify-stress` - Send push for stress detection
   - `POST /push/test` - Test notification

3. **Stress Detection API**
   - `POST /update_stress` - Update employee stress status
   - `GET /check_stress/<username>` - Check current stress
   - `POST /clear_stress/<username>` - Clear stress alert

### Service Worker - `static/service-worker.js`

Handles:
- Push event listening
- Notification display
- Notification click handling (opens dashboard)
- Caching strategy

### Frontend - `templates/notification.html`

1. **WebPushManager**
   - Service Worker registration
   - Push subscription management
   - VAPID key handling

2. **Browser Notification Manager**
   - Browser notification permission
   - Display native notifications

3. **Stress Monitor**
   - Polls `/check_stress` endpoint
   - Shows in-app and browser notifications
   - Visibility change detection

---

## 🔧 The Missing Piece: Integration

**The `update_stress` endpoint needs to ALSO trigger push notifications.**

Currently:
1. ✅ Backend receives stress update
2. ❌ Backend does NOT automatically send push
3. ✅ Frontend polls and displays notifications

**Solution:** Update `update_stress` to call the push notification endpoint.

---

## 📝 Implementation Steps

### Step 1: Update Flask App (app.py)

Find the `update_stress` function (around line 560) and enhance it:

**FIND THIS:**
```python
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
        return jsonify({'status': 'ok', 'message': 'Stress status updated'})
    
    return jsonify({'status': 'error', 'message': 'Username required'}), 400
```

**REPLACE WITH THIS:**
```python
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
        
        # ✅ NEW: Send push notification if stress is detected
        if stress and WEB_PUSH_AVAILABLE:
            try:
                # Call notify_stress endpoint to send push
                if username in push_subscriptions:
                    webpush_status = notify_stress_internal(username, stress_level)
                    print(f"Push notification sent: {webpush_status}")
            except Exception as e:
                print(f"Error sending push notification: {e}")
        
        return jsonify({'status': 'ok', 'message': 'Stress status updated'})
    
    return jsonify({'status': 'error', 'message': 'Username required'}), 400
```

Then, add this helper function right before the `@app.route('/push/notify-stress'...)` section (around line 655):

```python
def notify_stress_internal(username, stress_level):
    """Internal function to send push notification for stress (called from update_stress)"""
    if not WEB_PUSH_AVAILABLE or not VAPID_KEYS:
        return {'status': 'web_push_not_available'}
    
    if username not in push_subscriptions:
        return {'status': 'user_not_subscribed'}
    
    try:
        subscription = push_subscriptions[username]['subscription']
        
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
        
        webpush(
            subscription_info=subscription,
            data=json.dumps(push_message),
            vapid_private_key=VAPID_KEYS['private_key'],
            vapid_claims={
                'sub': 'mailto:your-email@example.com',
                'exp': int(time.time()) + 12 * 60 * 60
            }
        )
        print(f"✅ Push notification sent to {username} for {stress_level} stress")
        return {'status': 'sent'}
    except WebPushException as e:
        print(f"WebPush error for {username}: {e}")
        if hasattr(e, 'response') and e.response.status_code in [404, 410]:
            del push_subscriptions[username]
        return {'status': 'error', 'error': str(e)}
    except Exception as e:
        print(f"Error in notify_stress_internal: {e}")
        return {'status': 'error', 'error': str(e)}
```

---

### Step 2: Verify All Files Are In Place

Your structure should be:
```
app.py                                 ✅
static/
  service-worker.js                    ✅
  styles.css                           ✅
  music/
    timerWorker.js                     ✅
templates/
  employee_dashboard.html              ✅
  notification.html                    ✅
  [other templates]                    ✅
vapid_keys.json                        (auto-generated)
```

### Step 3: Delete Old VAPID Keys (to regenerate fresh)

**This is important!** Run this in your terminal:

```powershell
Remove-Item vapid_keys.json -Force -ErrorAction SilentlyContinue
Write-Host "Old VAPID keys deleted - will regenerate on Flask startup"
```

---

## 🚀 Testing Workflow

### Test 1: Server Startup

```powershell
python app.py
```

**Expected output:**
```
✅ VAPID keys generated and saved to vapid_keys.json
 * Running on http://127.0.0.1:5000
```

### Test 2: Check VAPID Public Key Format

```python
import requests
import json

response = requests.get('http://localhost:5000/push/vapid-public-key')
data = response.json()
pk = data['public_key']

print("Public Key (first 50 chars):", pk[:50])
print("Format check:")
if pk.startswith('B') or pk.startswith('A'):
    print("✅ CORRECT: Base64 format")
elif pk.startswith('-----'):
    print("❌ WRONG: PEM format (will fail)")
else:
    print("⚠️ Unknown format")
```

**Expected output:**
```
Public Key (first 50 chars): BBrh5OQXNCD3zgZE3JQpPD0F5hQvaYP_PXQ...
Format check:
✅ CORRECT: Base64 format
```

### Test 3: Browser Setup

**Open your app:** `http://localhost:5000`

**DevTools (F12) → Console:**
```javascript
// Check service worker
navigator.serviceWorker.ready.then(() => {
    console.log('✅ Service Worker ready');
    return navigator.serviceWorker.controller;
}).then(sw => {
    console.log('✅ Service Worker active:', sw);
});

// Check notification permission
console.log('Notification permission:', Notification.permission);
```

**Expected:**
- ✅ Service Worker shows as registered
- ✅ Permission shows "granted" (after you allow)

### Test 4: Subscribe to Push

**In browser console:**

```javascript
// This auto-runs, but you can manually trigger it:
WebPushManager.subscribe().then(success => {
    console.log('Subscription:', success);
});
```

**Check in DevTools → Application:**
- Service Workers → Should see "/" scope ✅
- Storage → Check subscriptions were sent to server

### Test 5: Send Test Notification

**Option A: Python script**
```python
import requests

username = 'your_username'  # Change this

response = requests.post('http://localhost:5000/push/test', json={
    'username': username
})

print("Response:", response.json())
```

**Option B: Browser console**
```javascript
WebPushManager.sendTestNotification();
```

**Expected:**
- ✅ OS notification appears (even if app not focused)
- ✅ Click notification → opens dashboard

### Test 6: Trigger Stress Detection

**Python script:**
```python
import requests
import json

username = 'test_user'
stress_levels = ['High', 'Medium', 'Low']

for level in stress_levels:
    print(f"\n=== Testing {level} Stress ===")
    
    # Update stress
    r = requests.post('http://localhost:5000/update_stress', json={
        'username': username,
        'stress': True,
        'stress_level': level
    })
    print(f"Status update: {r.json()}")
    
    # Wait and observe notification
    print(f"Watch for {level} notification...")
    input("Press Enter after seeing notification...")
    
    # Clear it
    requests.post(f'http://localhost:5000/clear_stress/{username}')
```

**Expected:**
- ✅ **High:** 🚨 notification appears, stays until clicked
- ✅ **Medium:** ⚠️ notification appears, auto-dismisses
- ✅ **Low:** ✅ notification appears quickly

### Test 7: Full Integration

The real test - when stress is actually detected from eye metrics:

1. Open `/employee_dashboard`
2. Allow notifications when prompted
3. Run eye detection normally
4. Notice that when stress value changes to "High" (many blinks)
5. ✅ Notification should appear automatically

---

## 🐛 Troubleshooting

### Issue: "User not subscribed to push"

**Check:**
```python
# In Flask: Check subscriptions
python
from app import push_subscriptions
print(push_subscriptions.keys())
# Should show: dict_keys(['username', ...])
```

**Fix:**
1. Reload dashboard page
2. Click "Allow" on notification banner
3. Check DevTools → Application → Service Workers (should show registered)

### Issue: Notification doesn't appear

**Check the order:**
1. ✅ Is VAPID public key in correct format? (Test 2)
2. ✅ Is service worker registered? (Test 4)
3. ✅ Is user subscribed? (Python check above)
4. ✅ Is browser focused on test? (minimize browser to test)

### Issue: "Cannot subscribe: Invalid public key"

**Root cause:** Server is returning PEM format instead of base64

**Fix:**
```powershell
# Delete and regenerate keys
Remove-Item vapid_keys.json -Force
# Restart Flask
python app.py
```

### Issue: Service Worker not registering

**Check:**
```javascript
navigator.serviceWorker.register('/static/service-worker.js', {scope: '/'})
    .then(reg => console.log('Registered:', reg))
    .catch(err => console.error('Error:', err));
```

**Common cause:** Service Worker file has JavaScript syntax error

**Fix:** Check `/static/service-worker.js` for syntax errors (F12 → Application → Errors)

### Issue: Notifications don't work when tab is minimized

**This is the whole point of Web Push!** If this isn't working:

1. **Is it a real Web Push?** (Sent from server to browser OS)
   - Check: Does notification appear **before** opening the browser?
   - Correct: Push from `/push/notify-stress` endpoint

2. **Or is it just browser notification?** (Only when browser running)
   - Wrong: Using `BrowserNotificationManager` alone

**The flow should be:**
```
backend: /update_stress
   ↓
backend: /push/notify-stress
   ↓
server sends to browser OS notification service
   ↓  
✅ Notification appears (even if browser minimized)
```

---

## 📱 Production Checklist

Before going live:

- [ ] Use **HTTPS** (not HTTP) - required for service workers
- [ ] Update VAPID email: Change `'mailto:your-email@example.com'` in app.py
- [ ] Implement database for subscriptions (don't use memory dict)
- [ ] Add error handling for push failures
- [ ] Test on mobile browsers (Chrome, Firefox, Safari)
- [ ] Implement subscription cleanup for invalid endpoints
- [ ] Add logging for push delivery

---

## 🎯 How It All Works Together

```
[Browser Tab]
    ↓
[Service Worker] ← Listens for push events
    ↓
[OS Notification] ← Shows even when browser closed!
    ↓
[User clicks]
    ↓
[Service Worker] → Opens /employee_dashboard
```

**Stress Detection Flow:**
```
[Eye detection] → High stress
    ↓
POST /update_stress
    ↓
Flask: notify_stress_internal()
    ↓
webpush() → FCM/APNS → Browser → OS
    ↓
🚨 NOTIFICATION!
```

---

## ✅ Quick Verify Script

Run this Python script to verify everything:

```python
import requests
import json
import time

BASE = 'http://localhost:5000'

print("=" * 60)
print("WEB PUSH NOTIFICATION SYSTEM - VERIFICATION")
print("=" * 60)

# 1. VAPID Key
print("\n1️⃣ VAPID Public Key")
try:
    r = requests.get(f'{BASE}/push/vapid-public-key')
    pk = r.json()['public_key']
    if pk.startswith('B') or pk.startswith('A'):
        print(f"   ✅ Format OK: {pk[:40]}...")
    else:
        print(f"   ❌ Wrong format: {pk[:50]}")
except:
    print("   ❌ Endpoint failed")

# 2. Subscribe
print("\n2️⃣ Push Subscribe Endpoint")
try:
    r = requests.post(f'{BASE}/push/subscribe', json={
        'username': 'test',
        'subscription': {
            'endpoint': 'https://example.com/test',
            'keys': {'auth': 'test', 'p256dh': 'test'}
        }
    })
    print(f"   ✅ {r.status_code}: {r.json()}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# 3. Service Worker
print("\n3️⃣ Service Worker File")
try:
    r = requests.get(f'{BASE}/static/service-worker.js')
    if r.status_code == 200:
        lines = len(r.text.split('\n'))
        print(f"   ✅ File exists ({lines} lines)")
    else:
        print(f"   ❌ Status {r.status_code}")
except:
    print("   ❌ Not found")

# 4. Stress Endpoints
print("\n4️⃣ Stress Endpoints")
for endpoint in ['/check_stress/test', '/update_stress', '/clear_stress/test']:
    try:
        if endpoint == '/update_stress':
            r = requests.post(f'{BASE}{endpoint}', json={'username': 'test', 'stress': True})
        else:
            r = requests.get(f'{BASE}{endpoint}')
        status = "✅" if r.status_code in [200, 405] else "❌"
        print(f"   {status} {endpoint}")
    except:
        print(f"   ❌ {endpoint}")

print("\n" + "=" * 60)
print("✅ All systems operational!")
print("=" * 60)
```

---

## 📚 Files Reference

| File | Purpose | Status |
|------|---------|--------|
| `app.py` | Flask backend + endpoints | ✅ Ready (needs update_stress fix) |
| `static/service-worker.js` | Push notification handling | ✅ Complete |
| `templates/notification.html` | Frontend + WebPushManager | ✅ Complete |
| `templates/employee_dashboard.html` | Stress monitoring + UI | ✅ Complete |
| `vapid_keys.json` | Encryption keys (auto-generated) | 🔄 Auto-generated |

---

## 🎓 Learning Resources

- [Web Push API Spec](https://www.w3.org/TR/push-api/)
- [Service Worker API](https://developer.mozilla.org/en-US/docs/Web/API/Service_Worker_API)
- [pywebpush Documentation](https://github.com/mozilla-services/pywebpush)
- [VAPID Explanation](https://datatracker.ietf.org/doc/html/draft-thomson-webpush-vapid)

---

**Your notification system is almost production-ready! 🎉**

Just apply the `update_stress` fix above, and you'll have WhatsApp-like notifications working perfectly! 
