# Web Push API Reference & Quick Integration

## 🚀 Quick Start (5 Minutes)

### 1. Install Dependencies
```bash
pip install pywebpush py-vapid
```

### 2. Restart Flask App
```bash
python app.py
```

### 3. Test in Browser
```javascript
// Open DevTools Console, then:
fetch('/push/test', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ username: 'your_username' })
}).then(r => r.json()).then(d => console.log(d));
```

### 4. You'll See
- ✅ OS notification appears (even if app minimized!)
- ✅ Check Console for: "✅ Test notification sent"

---

## 📡 API Reference

### 1. Get VAPID Public Key
```http
GET /push/vapid-public-key

Response:
{
    "public_key": "BCx...xyz"  ← 88 char base64 string
}
```

**Used by:** Frontend to subscribe to push notifications

**Example:**
```javascript
fetch('/push/vapid-public-key')
    .then(r => r.json())
    .then(data => console.log('Public key:', data.public_key))
```

---

### 2. Subscribe User to Push
```http
POST /push/subscribe

Request Body:
{
    "username": "john",
    "subscription": {
        "endpoint": "https://fcm.googleapis.com/...",
        "keys": {
            "p256dh": "...",
            "auth": "..."
        }
    }
}

Response:
{
    "status": "ok",
    "message": "Subscribed to push notifications"
}
```

**Used by:** Frontend after user grants notification permission

**Example:**
```javascript
const subscription = await swRegistration.pushManager.subscribe({
    userVisibleOnly: true,
    applicationServerKey: vapidPublicKey
});

fetch('/push/subscribe', {
    method: 'POST',
    body: JSON.stringify({
        username: 'john',
        subscription: subscription.toJSON()
    })
}).then(r => r.json()).then(d => console.log(d));
```

---

### 3. UnSubscribe User from Push
```http
POST /push/unsubscribe

Request Body:
{
    "username": "john"
}

Response:
{
    "status": "ok",
    "message": "Unsubscribed from push notifications"
}
```

**Example:**
```javascript
fetch('/push/unsubscribe', {
    method: 'POST',
    body: JSON.stringify({ username: 'john' })
}).then(r => r.json()).then(d => console.log(d));
```

---

### 4. Send Push Notification (For Stress Detection)
```http
POST /push/notify-stress

Request Body:
{
    "username": "john",
    "stress_level": "High"
}

Response:
{
    "status": "ok",
    "message": "Push notification sent"
}

Error Responses:
{
    "error": "User not subscribed to push",  ← User hasn't enabled notifications
    "status": "error"
}
```

**Used by:** Backend when stress is detected

**Example:**
```python
import requests

response = requests.post(
    'http://localhost:5000/push/notify-stress',
    json={
        'username': 'john',
        'stress_level': 'High'
    }
)
print(response.json())
```

**Automatic Integration:**
```python
# Already integrated in app.py
@app.route('/update_stress', methods=['POST'])
def update_stress():
    # ... store stress ...
    notify_stress()  # ← Automatically sends push
```

---

### 5. Send Test Notification
```http
POST /push/test

Request Body:
{
    "username": "john"
}

Response:
{
    "status": "ok",
    "message": "Test notification sent"
}

Error Response:
{
    "error": "User not subscribed to push"
}
```

**Used for:** Testing without triggering actual stress detection

**Example:**
```javascript
fetch('/push/test', {
    method: 'POST',
    body: JSON.stringify({ username: 'john' })
}).then(r => r.json()).then(d => console.log(d));
```

---

## 🔗 Integration Points

### Frontend → Backend Flow

```javascript
// notification.html
document.addEventListener('DOMContentLoaded', async () => {
    // 1. Register service worker
    await navigator.serviceWorker.register('/static/service-worker.js');
    
    // 2. Get VAPID public key
    const vapidRes = await fetch('/push/vapid-public-key');
    const { public_key } = await vapidRes.json();
    
    // 3. Subscribe to push
    const subscription = await swRegistration.pushManager.subscribe({
        userVisibleOnly: true,
        applicationServerKey: urlBase64ToUint8Array(public_key)
    });
    
    // 4. Send subscription to server
    await fetch('/push/subscribe', {
        method: 'POST',
        body: JSON.stringify({
            username: 'john',
            subscription: subscription.toJSON()
        })
    });
    
    // 5. Ready to receive push notifications!
});
```

### Backend → Browser Push Service Flow

```python
# app.py
@app.route('/update_stress', methods=['POST'])
def update_stress():
    data = request.get_json()
    username = data['username']
    stress_level = data['stress_level']
    
    # Store in memory/database
    stress_storage[username] = {
        'stress': True,
        'stress_level': stress_level
    }
    
    # Send push notification
    notify_stress(username, stress_level)
    
    return jsonify({'status': 'ok'})

def notify_stress(username, stress_level):
    # Get stored subscription
    if username not in push_subscriptions:
        return  # User not subscribed
    
    subscription = push_subscriptions[username]['subscription']
    
    # Create payload
    payload = {
        'title': f'🚨 {stress_level} Stress!',
        'body': 'Take a break...',
        'icon': '/static/favicon.ico',
        'data': { 'url': '/employee_dashboard' }
    }
    
    # Send to browser push service
    webpush(
        subscription_info=subscription,
        data=json.dumps(payload),
        vapid_private_key=VAPID_KEYS['private_key'],
        vapid_claims={...}
    )
```

### Service Worker → User Notification

```javascript
// service-worker.js
self.addEventListener('push', (event) => {
    // Message arrives from push service
    const data = event.data.json();
    
    // Show OS-level notification
    event.waitUntil(
        self.registration.showNotification(data.title, {
            body: data.body,
            icon: data.icon,
            requireInteraction: true
        })
    );
});

self.addEventListener('notificationclick', (event) => {
    // User clicked notification
    event.notification.close();
    
    // Open dashboard in new window
    clients.openWindow('/employee_dashboard');
});
```

---

## 📊 Data Models

### Subscription Object (Stored Server-Side)

```python
push_subscriptions = {
    'john': {
        'subscription': {
            'endpoint': 'https://fcm.googleapis.com/...',
            'expirationTime': None,
            'keys': {
                'p256dh': 'BCx...xyz...',  ← Used for encryption
                'auth': 'xyz...abc...'     ← Used for authentication
            }
        },
        'timestamp': '2026-04-02T10:30:45.123456'
    },
    'jane': { ... }
}
```

### Push Message Payload

```python
push_message = {
    'title': '🚨 High Stress Detected!',
    'body': 'Your stress levels are high. Please take a break.',
    'icon': '/static/favicon.ico',
    'badge': '/static/favicon.ico',
    'tag': 'stress-notification',           # ID to replace previous
    'requireInteraction': True,               # User must dismiss
    'data': {
        'url': '/employee_dashboard',         # Click destination
        'stress_level': 'High',               # Custom data
        'timestamp': '2026-04-02T10:30:45'
    }
}
```

### VAPID Keys Format

```python
VAPID_KEYS = {
    'public_key': 'BCx3...xyz=' ,  ← 88 char, sent to frontend
    'private_key': 'abc...xyz='    ← Secret, never share!
}
```

---

## 🔄 Complete Example: Stress Detection → Push

### Scenario: Eye strain detected, push should appear

#### Step 1: Backend Detects Stress
```python
# Somewhere in app.py
@app.route('/detect-strain')
def detect_eye_strain():
    # Computer vision detected strain
    update_stress(
        username='john',
        stress=True,
        stress_level='High'
    )
```

#### Step 2: Backend Stores Stress
```python
@app.route('/update_stress', methods=['POST'])
def update_stress():
    stress_storage['john'] = {
        'stress': True,
        'stress_level': 'High'
    }
    
    # Trigger push
    notify_stress('john', 'High')
```

#### Step 3: Backend Sends Push

```python
def notify_stress(username, stress_level):
    # Get subscription
    sub = push_subscriptions['john']
    
    # Message
    msg = {
        'title': '🚨 High Stress!',
        'body': 'Take a break',
        'data': { 'url': '/employee_dashboard' }
    }
    
    # Send via Web Push API
    webpush(
        subscription_info=sub['subscription'],
        data=json.dumps(msg),
        vapid_private_key=VAPID_KEYS['private_key'],
        ...
    )
```

#### Step 4: Browser Push Service Delivers

```
[Push Service] → Encrypts message → Sends to browser cache
                (Even if app closed or minimized!)
```

#### Step 5: Service Worker Receives

```javascript
// service-worker.js
self.addEventListener('push', (event) => {
    const msg = event.data.json()
    
    // Show OS notification
    self.registration.showNotification(msg.title, {
        body: msg.body,
        data: msg.data
    })
})
```

#### Step 6: User Sees Notification

```
╔════════════════════════────────────╗
║  🚨 High Stress!                   ║
║  Take a break                      ║
║                                    ║
║  [View] [Dismiss]                  ║
╚════════════════════════────────────╝
    (Shows even if app minimized!)
```

#### Step 7: User Clicks Notification

```javascript
self.addEventListener('notificationclick', (event) => {
    // Open dashboard
    clients.openWindow('/employee_dashboard')
})
```

---

## 🧪 Testing Scenarios

### 1. Test Subscription Flow

```bash
# 1. Open browser, login
# 2. Press F12 → Console
# 3. Run:

navigator.serviceWorker.ready.then(sw => {
    return sw.pushManager.getSubscription();
}).then(sub => {
    if (sub) {
        console.log('✅ Subscribed');
        console.log('Endpoint:', sub.endpoint.substring(0, 50) + '...');
    } else {
        console.log('❌ Not subscribed');
    }
});
```

### 2. Test Service Worker Registration

```javascript
navigator.serviceWorker.getRegistrations().then(regs => {
    console.log('Service Workers:', regs.length);
    regs.forEach(reg => {
        console.log('Scope:', reg.scope);
        console.log('Active:', reg.active ? '✅' : '❌');
        console.log('Updates:', reg.updates);
    });
});
```

### 3. Test Push Via API

```bash
# Using Python
python3 << EOF
import requests
import json

response = requests.post('http://localhost:5000/push/test', json={
    'username': 'john'
})
print(response.json())
EOF
```

### 4. Test With Real Stress

```bash
# Trigger stress via curl
curl -X POST http://localhost:5000/update_stress \
  -H "Content-Type: application/json" \
  -d '{"username":"john","stress":true,"stress_level":"High"}'

# Watch for notification
# Even if tab minimized!
```

---

## 🔧 Common Code Patterns

### Pattern 1: Subscribe on Load
```javascript
document.addEventListener('DOMContentLoaded', async () => {
    if ('serviceWorker' in navigator) {
        const reg = await navigator.serviceWorker.register('/service-worker.js');
        const sub = await reg.pushManager.getSubscription();
        if (!sub) {
            // Subscribe
            const newSub = await reg.pushManager.subscribe({...});
            // Save to server
        }
    }
});
```

### Pattern 2: Check Subscription Status
```javascript
async function isSubscribed() {
    const reg = await navigator.serviceWorker.ready;
    const sub = await reg.pushManager.getSubscription();
    return Boolean(sub);
}
```

### Pattern 3: Send Notification from Server
```python
def notify_user(username, title, body, data=None):
    if username not in push_subscriptions:
        return False
    
    payload = {
        'title': title,
        'body': body,
        'data': data or {}
    }
    
    try:
        webpush(
            subscription_info=push_subscriptions[username]['subscription'],
            data=json.dumps(payload),
            vapid_private_key=VAPID_KEYS['private_key'],
            vapid_claims={'sub': 'mailto:admin@example.com', 'exp': ...}
        )
        return True
    except Exception as e:
        print(f'Error: {e}')
        return False
```

### Pattern 4: Handle Unsubscribe
```javascript
async function unsubscribeFromPush() {
    const reg = await navigator.serviceWorker.ready;
    const sub = await reg.pushManager.getSubscription();
    if (sub) {
        await sub.unsubscribe();
        // Tell server
        await fetch('/push/unsubscribe', {method: 'POST'});
    }
}
```

---

## 📱 Browser Compatibility

| Feature | Chrome | Firefox | Safari | Edge |
|---------|--------|---------|--------|------|
| Service Worker | 40+ | 44+ | 11.1+ | 15+ |
| Push Events | 50+ | 48+ | 15.1+ | 17+ |
| Notifications | 22+ | 22+ | 7+ | 14+ |
| VAPID Support | 50+ | 48+ | 15.1+ | 17+ |

**Best support: Chrome, Firefox, Edge**  
**Good support: Safari 11.1+**  
**Not supported: IE (all versions)**

---

## 🚨 Error Codes & Solutions

| Error | Cause | Solution |
|-------|-------|----------|
| `"User not subscribed"` | User hasn't enabled notifications | Ask permission again |
| `WebPushException 404` | Invalid subscription | Remove & re-subscribe |
| `WebPushException 410` | Subscription expired | Remove & re-subscribe |
| `Service Worker not ready` | SW registration failing | Check browser console |
| `VAPID key not found` | Keys not generated | Restart Flask |
| `HTTPS required in production` | Security policy | Use HTTPS |

---

## 📚 Related Endpoints

These endpoints also handle stress notifications:

- `POST /update_stress` → Triggers push via `notify_stress()`
- `GET /check_stress/<username>` → Returns current stress status
- `POST /clear_stress/<username>` → Clears notification state
- `POST /break_start` → Starts break session
- `POST /break_end` → Ends break session

---

**All systems operational!** Notifications will appear for your users even when they minimize the browser. 🎉
