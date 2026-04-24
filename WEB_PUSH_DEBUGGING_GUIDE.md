# Web Push Notifications - Issue Diagnosis & Testing Guide

## ❌ The Problem: Why Notifications Weren't Working

You were experiencing notifications not showing up like WhatsApp because of a **key format issue**.

### Root Cause

The VAPID public key endpoint was being cached and returning the **PEM format** instead of the **URL-safe base64 format** that browsers need for Web Push subscription.

**What was wrong:**
- Endpoint returned: `-----BEGIN PUBLIC KEY-----\nMFkwEwYHKo...`
- Should have returned: `BBrh5OQXNCD3zgZE3JQpPD0F5hQvaYP_PXQ...`

### Why This Breaks Notifications

When the browser receives the PEM format:
1. ❌ Browser cannot subscribe to push (invalid key format)
2. ❌ WebPushManager.subscribe() fails silently
3. ❌ No subscription is stored on the server
4. ❌ When stress is detected, `/push/notify-stress` finds no subscription
5. ❌ No notifications sent

---

## ✅ The Fix

**Updated:** `extract_public_key_for_browser()` function now properly:
1. ✅ Loads the private key from PEM
2. ✅ Extracts the public key
3. ✅ Converts to raw EC point format (65 bytes)
4. ✅ Encodes as URL-safe base64 without padding
5. ✅ Returns format like: `BBrh5OQXNCD3zgZE3JQpPD0F5hQvaYP_...`

**Test it:**
```python
import requests

# Should return base64, NOT PEM
response = requests.get('http://localhost:5000/push/vapid-public-key')
pk = response.json()['public_key']

assert pk.startswith('B') or pk.startswith('A'), "Should start with B or A (base64)"
assert '-----BEGIN' not in pk, "Should NOT contain PEM markers"
print(f"✅ Correct format: {pk[:30]}...")
```

---

## 🧪 Complete Testing Checklist

Follow these steps in order to verify everything is working:

### Step 1: Verify Endpoints Are Responding

```python
import requests
import json

BASE_URL = "http://localhost:5000"

print("Step 1: Testing Basic Endpoints")
print("=" * 60)

# Test 1a: VAPID Public Key
print("\n1a) VAPID Public Key Endpoint")
r = requests.get(f"{BASE_URL}/push/vapid-public-key")
assert r.status_code == 200, f"Expected 200, got {r.status_code}"
pk = r.json()['public_key']
assert not pk.startswith('-----'), "Public key should be base64, not PEM"
print(f"    [OK] Returns base64: {pk[:40]}...")

# Test 1b: Homepage
print("1b) Homepage")
r = requests.get(f"{BASE_URL}/")
assert r.status_code == 200, "Homepage should load"
print(f"    [OK] Homepage loads ({len(r.text)} bytes)")

print("\n✅ All endpoints responsive")
```

### Step 2: Manual Browser Testing

**1. Open your app:**
```
http://localhost:5000
```

**2. Check DevTools (F12):**

**Application tab:**
- Service Workers → Should see registered with scope "/"
- Application → Manifest → Should exist
- Storage → Cookies → Should have session

**Console tab:**
- Should see: "[OK] WebPushManager initializing..."
- No errors about script failures

**3. Grant notification permission:**
- Blue banner should appear at bottom right: "🔔 Enable Notifications"
- Click "Allow" button
- Permission granted banner should appear

**4. Check subscription:**

In Console, run:
```javascript
navigator.serviceWorker.ready.then(sw => {
    return sw.pushManager.getSubscription();
}).then(sub => {
    console.log('Subscribed:', !!sub);
    if (sub) {
        console.log('Endpoint:', sub.endpoint.substring(0, 50) + '...');
        console.log('Subscription:', JSON.stringify(sub.toJSON(), null, 2));
    }
});
```

**Expected output:**
```
Subscribed: true
Endpoint: https://fcm.googleapis.com/fcm/send/...
```

If `Subscribed: false`, then subscription failed (likely due to bad public key format).

### Step 3: Test Push Notification

**In browser console:**

```javascript
// Test 1: Send test notification
fetch('/push/test', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: 'your_username' })
}).then(r => r.json()).then(d => {
    console.log('Test push response:', d);
    if (d.status === 'ok') {
        console.log('✅ Notification should appear!');
    } else {
        console.log('❌ Error:', d.error);
    }
});
```

**Expected:**
- ✅ OS-level notification appears (might not appear if browser window focused)
- Minimize browser → Notification should still be visible
- Click notification → Opens dashboard

**If notification doesn't appear:**
1. Check that you have notification permission granted
2. Check that subscription was created (see Step 2)
3. Check browser console for errors
4. Try in a different browser
5. Check if browser notifications are globally disabled

### Step 4: Test Stress Detection Push

**Option A: Via Python**

```python
import requests

username = 'your_username'

# Step 1: Update stress status
r = requests.post('http://localhost:5000/update_stress', json={
    'username': username,
    'stress': True,
    'stress_level': 'High'
})
print("Update stress:", r.json())

# Step 2: Check push was sent
# (If user is subscribed, push should have been sent automatically)

# Step 3: Check stress status
r = requests.get(f'http://localhost:5000/check_stress/{username}')
print("Current stress:", r.json())
```

**Option B: In browser console**

```javascript
// Trigger stress detection
fetch('/update_stress', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
        username: 'your_username',
        stress: true,
        stress_level: 'High'
    })
}).then(r => r.json()).then(d => {
    console.log('Stress update response:', d);
    console.log('Check for push notification in 1 second...');
});
```

**Expected:**
- ✅ Push notification appears with "🚨 High Stress Detected!"
- ✅ Message says "Your stress levels are high. Please take a break."
- ✅ Notification persists (requires interaction) 
- ✅ Clicking opens dashboard

### Step 5: Test All Three Stress Levels

```python
import requests

username = 'test_user'

for stress_level in ['High', 'Medium', 'Low']:
    print(f"\nTesting {stress_level} stress...")
    
    # Update stress
    requests.post('http://localhost:5000/update_stress', json={
        'username': username,
        'stress': True,
        'stress_level': stress_level
    })
    
    # Send push
    r = requests.post('http://localhost:5000/push/notify-stress', json={
        'username': username,
        'stress_level': stress_level
    })
    
    print(f"  Status: {r.status_code}")
    print(f"  Response: {r.json()}")
    print(f"  Check for {stress_level} notification...")
    
    input("Press Enter after seeing notification...")
```

---

## 🔍 Troubleshooting

### Issue: "User not subscribed to push"

**Cause:** User hasn't subscribed yet

**Solution:**
1. Check if notification permission was granted (see Step 2)
2. Try unsubscribing and resubscribing:

```javascript
// Unsubscribe
navigator.serviceWorker.ready.then(sw => {
    return sw.pushManager.getSubscription();
}).then(sub => {
    if (sub) return sub.unsubscribe();
}).then(() => location.reload());
```

### Issue: "Service Worker not registered"

**Cause:** Service Worker file not found or registration failed

**Solution:**
1. Check `/static/service-worker.js` exists
2. Try manual registration:

```javascript
navigator.serviceWorker.register('/static/service-worker.js', { scope: '/' })
    .then(reg => console.log('Registered:', reg))
    .catch(err => console.error('Failed:', err));
```

### Issue: Notification permission stuck on "default"

**Cause:** Browser waiting for user response, or notification permission blocked

**Solution:**
```javascript
// Reset permission (manual browser action):
// 1. Click lock icon in address bar
// 2. Click "Notifications"
// 3. Change from "Block" to "Allow"
// 4. Reload page
```

### Issue: Notification appears then disappears immediately

**Cause:** `requireInteraction: false` for non-High stress

**Solution:**
- This is expected behavior
- For High stress, notifications persist until clicked
- For Medium/Low, they auto-dismiss after a few seconds

### Issue: Wrong format error "Cannot convert public key"

**Cause:** Browser receiving PEM instead of base64

**Solution:**
1. Verify endpoint returns base64 (not PEM):
```python
r = requests.get('http://localhost:5000/push/vapid-public-key')
pk = r.json()['public_key']
assert pk.startswith('B'), f"Bad format: {pk[:30]}"
```

2. Restart browser and try again:
```javascript
location.reload();
```

---

## 📊 Quick Diagnostic Script

Run this to get a complete status report:

```python
import requests
import json

BASE_URL = "http://localhost:5000"

print("WEB PUSH NOTIFICATION DIAGNOSTIC REPORT")
print("=" * 70)

# 1. Check VAPID endpoint
print("\n1. VAPID PUBLIC KEY")
try:
    r = requests.get(f"{BASE_URL}/push/vapid-public-key", timeout=5)
    if r.status_code == 200:
        pk = r.json()['public_key']
        if pk.startswith('-----'):
            print("   [ERROR] PEM format (should be base64)")
        elif len(pk) == 87:
            print("   [OK] Base64 format (87 chars)")
        else:
            print(f"   [WARN] Unexpected length ({len(pk)} chars)")
        print(f"   Preview: {pk[:40]}...")
    else:
        print(f"   [ERROR] Status {r.status_code}")
except Exception as e:
    print(f"   [ERROR] {e}")

# 2. Check if can subscribe
print("\n2. PUSH SUBSCRIPTION CAPABILITY")
try:
    r = requests.get(f"{BASE_URL}/push/vapid-public-key", timeout=5)
    if r.status_code == 200:
        pk = r.json()['public_key']
        if not pk.startswith('-----'):
            print("   [OK] Public key in correct format for browser subscription")
        else:
            print("   [ERROR] Public key format will fail browser subscription")
    else:
        print(f"   [ERROR] Cannot get public key")
except Exception as e:
    print(f"   [ERROR] {e}")

# 3. Check VAPID keys file
print("\n3. VAPID KEYS FILE")
try:
    with open('vapid_keys.json', 'r') as f:
        keys = json.load(f)
    print("   [OK] vapid_keys.json exists")
    print(f"   - Public key format: {keys['public_key'][:30]}...")
    print(f"   - Private key format: {keys['private_key'][:30]}...")
except FileNotFoundError:
    print("   [ERROR] vapid_keys.json not found - will be generated on next runprint("   [WARN] Keys will be regenerated on Flask restart")
except Exception as e:
    print(f"   [ERROR] {e}")

# 4. Check endpoints
print("\n4. API ENDPOINTS")
endpoints = [
    '/push/vapid-public-key',
    '/push/subscribe',
    '/push/unsubscribe',
    '/push/notify-stress',
    '/push/test'
]

for endpoint in endpoints:
    try:
        r = requests.get(f"{BASE_URL}{endpoint}", timeout=2)
        status = "[OK]" if r.status_code in [200, 405] else "[ERROR]"
        print(f"   {status} {endpoint}")
    except:
        print(f"   [ERROR] {endpoint} unreachable")

# 5. Check service worker file
print("\n5. SERVICE WORKER FILE")
try:
    r = requests.get(f"{BASE_URL}/static/service-worker.js", timeout=5)
    if r.status_code == 200:
        print(f"   [OK] File exists ({len(r.text)} bytes)")
    else:
        print(f"   [ERROR] Status {r.status_code}")
except Exception as e:
    print(f"   [ERROR] {e}")

print("\n" + "=" * 70)
print("RECOMMENDATION:")
print("If all checks pass, notifications should work.")
print("If public key format is wrong, restart Flask and clear browser cache.")
```

---

## ✅ Success Criteria

You'll know everything is working when:

1. ✅ `GET /push/vapid-public-key` returns 88-char base64 string (not PEM)
2. ✅ Service Worker registers in DevTools
3. ✅ Notification permission can be granted
4. ✅ WebPushManager.isSubscribed == true
5. ✅ `/push/test` sends OS notification
6. ✅ `/update_stress` triggers push automatically
7. ✅ Notifications appear **even when app is minimized**
8. ✅ Clicking notification opens dashboard

---

**Your system is now fixed and ready for WhatsApp-like notifications!** 🎉
