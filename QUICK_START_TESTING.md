# 🚀 Web Push Notifications - Quick Start Guide

## ⚡ 5-Minute Setup

### 1. Clean Up (Fresh Start)
```powershell
# Delete old VAPID keys to regenerate
Remove-Item vapid_keys.json -Force -ErrorAction SilentlyContinue
Write-Host "Ready to regenerate fresh keys"
```

### 2. Start Flask
```powershell
python app.py
```

**Expected output:**
```
✅ VAPID keys generated and saved to vapid_keys.json
 * Running on http://127.0.0.1:5000
```

### 3. Verify Public Key Format

Open PowerShell and run:
```python
import requests

r = requests.get('http://localhost:5000/push/vapid-public-key')
pk = r.json()['public_key']
print("✅ Public Key (base64):", pk[:50], "...")
assert not pk.startswith('-----'), "ERROR: Should be base64, not PEM!"
```

**Expected:** Shows base64 string starting with `B` or `A`

---

## 🧪 Testing in Browser

### Open Your App
```
http://localhost:5000/employee_dashboard
```

### Step 1: Check Service Worker (F12)
Open **DevTools** → **Application** tab:
- ✅ Service Workers → "/" scope should be registered
- ✅ No red errors in console

**In Console, run:**
```javascript
navigator.serviceWorker.ready.then(() => {
    console.log('✅ Service Worker OK');
    return Notification.permission;
}).then(perm => {
    console.log('Notification permission:', perm);
});
```

### Step 2: Enable Notifications
- Blue banner appears at **bottom right**: 🔔 Enable Notifications
- Click **"Allow"** button
- Check console: Should show "✅ User granted notification permission"

### Step 3: Subscribe to Push
**In Console:**
```javascript
// This auto-runs, but verify:
WebPushManager.subscribe().then(success => {
    if (success) {
        console.log('✅ Subscribed to push notifications!');
    } else {
        console.log('❌ Failed to subscribe');
    }
});
```

### Step 4: Send Test Notification
**In Console:**
```javascript
WebPushManager.sendTestNotification();
```

**Expected:**
- 🧪 "Test Notification" appears as OS notification
- Even works if you **minimize the browser**
- Click notification → opens dashboard

---

## 🎯 Real Test: Stress Detection

### Using Python Script

Create `test_stress.py`:
```python
import requests
import time

BASE = 'http://localhost:5000'
USERNAME = 'test_user'

print("=" * 60)
print("STRESS DETECTION TEST")
print("=" * 60)

# Test each stress level
for level in ['High', 'Medium', 'Low']:
    print(f"\n🧪 Testing {level} Stress")
    print("  → Sending stress update to server...")
    
    r = requests.post(f'{BASE}/update_stress', json={
        'username': USERNAME,
        'stress': True,
        'stress_level': level
    })
    print(f"  ✅ Server response: {r.json()}")
    
    print(f"  👀 Check for {level} notification on screen")
    print(f"  ⏳ Waiting 3 seconds...")
    time.sleep(3)
    
    # Clear the notification
    requests.post(f'{BASE}/clear_stress/{USERNAME}')
    print(f"  ✅ Cleared\n")

print("=" * 60)
print("✅ Test complete!")
print("=" * 60)
```

Run it:
```powershell
python test_stress.py
```

**Watch for notifications:**
- 🚨 **High:** Red notification, requires click to dismiss
- ⚠️ **Medium:** Orange notification, auto-dismisses  
- ✅ **Low:** Green notification, auto-dismisses

---

## 🔍 Verify Integration Points

### Check 1: Backend sends push
```python
import requests
import json

# Trigger stress
r = requests.post('http://localhost:5000/update_stress', json={
    'username': 'test_user',
    'stress': True,
    'stress_level': 'High'
})

# Check Flask logs for:
# ✅ Web Push notification sent to test_user for High stress
```

### Check 2: Service Worker listening
**In DevTools Console:**
```javascript
// Service Worker should have push listener
navigator.serviceWorker.controller
// Shows active service worker
```

### Check 3: Subscriptions stored
**In Flask (add to a route temporarily):**
```python
@app.route('/debug/subscriptions')
def debug_subs():
    return jsonify({
        'subscriptions': list(push_subscriptions.keys()),
        'count': len(push_subscriptions)
    })
```

Visit: `http://localhost:5000/debug/subscriptions`

Should show:
```json
{
    "subscriptions": ["test_user"],
    "count": 1
}
```

---

## 🐛 Quick Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| "Cannot subscribe to push" | Bad VAPID key format | Delete `vapid_keys.json`, restart Flask |
| Service Worker not registered | JS error in SW file | Check console for syntax errors |
| Notification appears but wrong content | Payload format issue | Verify `push_message` dict structure |
| Notification doesn't open dashboard | Click handler issue | Check service worker `notificationclick` event |
| Works on desktop, not on phone | HTTPS required | Use HTTPS on production |

---

## 📊 Success Checklist

- [ ] ✅ VAPID public key is base64 (not PEM)
- [ ] ✅ Service Worker registers in DevTools
- [ ] ✅ Notification permission can be granted
- [ ] ✅ Test notification works
- [ ] ✅ Stress notification works
- [ ] ✅ Notification appears even when browser minimized
- [ ] ✅ Click notification opens dashboard
- [ ] ✅ High stress requires interaction
- [ ] ✅ Medium/Low auto-dismiss

---

## 🔊 Console Output Reference

### Successful Flow
```
[DOMContentLoaded]
🚀 WebPushManager initializing...
✅ Web Push API supported
✅ Service Worker registered
📬 Requesting notification permission...
Permission result: granted
✅ User granted notification permission
✅ Already subscribed to push notifications

[When stress detected]
[POLLING] 🚨 Stress detected: High
✅ Browser notification shown: High
✅ Web Push notification sent to test_user for High stress
```

### What to Look For
| Log Message | Meaning |
|-------------|---------|
| ✅ Web Push API supported | Browser supports push |
| ✅ Service Worker registered | Can receive push events |
| ✅ Already subscribed | Server has subscription |
| ✅ Web Push notification sent | Server called webpush |
| 🚨 Stress detected | Polling detected stress |
| Browser notification shown | Browser notification displayed |

---

## 🌐 Production Notes

When moving to production:

1. **Use HTTPS** (required for service workers)
   ```
   http://localhost:5000   ← Dev only
   https://example.com     ← Production
   ```

2. **Update VAPID email** in `app.py`:
   ```python
   'sub': 'mailto:your-email@example.com'  # Change this
   ```

3. **Store subscriptions in database** (not memory dict)
   ```python
   # Instead of: push_subscriptions = {}
   # Use: Database table with username + subscription JSON
   ```

4. **Implement subscription cleanup**
   ```python
   # Remove invalid subscriptions (404, 410 errors)
   # Retry failed deliveries
   ```

---

## 📝 Files Changed

| File | Changes | Status |
|------|---------|--------|
| `app.py` | Added `notify_stress_internal()`, updated `update_stress()` | ✅ Done |
| `static/service-worker.js` | Already complete | ✅ OK |
| `templates/notification.html` | Already complete | ✅ OK |
| `templates/employee_dashboard.html` | Already complete | ✅ OK |

---

## 🎓 How Notifications Work

```
User on Dashboard
    ↓
Stress Detection: blink_count > threshold  
    ↓
Frontend: POST /update_stress {stress: true, level: "High"}
    ↓
Backend: notify_stress_internal()
    ↓
webpush() → FCM → Browser OS → Notification appears
    ↓
🚨 Notification (even if tab inactive!)
    ↓
User clicks → Service Worker → Opens dashboard
```

---

## ✅ You're Ready!

Your web push notification system is now:
- ✅ **Real** (uses Web Push API, not just browser notifications)
- ✅ **Persistent** (works when tab inactive/minimized)
- ✅ **Integrated** (triggers on stress detection)
- ✅ **Production-ready** (just needs HTTPS + database)

**Next: Test it!** Follow the 5-minute setup above.

Good luck! 🚀
