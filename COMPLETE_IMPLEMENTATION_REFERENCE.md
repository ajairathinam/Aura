# 🎯 Web Push Notifications - Complete Implementation Reference

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                     FRONTEND (Browser)                        │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  employee_dashboard.html + notification.html         │    │
│  │  - WebPushManager: Handles subscriptions              │    │
│  │  - BrowserNotificationManager: Native notifications   │    │
│  │  - StressMonitor: Polls for stress changes            │    │
│  └──────────────────────────────────────────────────────┘    │
│                           ↓                                    │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  Service Worker (service-worker.js)                  │    │
│  │  - Listens for push events                            │    │
│  │  - Shows OS notifications (even when browser closed)  │    │
│  │  - Handles notification clicks                        │    │
│  └──────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
               ↕ (API calls)
┌─────────────────────────────────────────────────────────────┐
│                  BACKEND (Flask - app.py)                     │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  Endpoints:                                           │    │
│  │  - GET /push/vapid-public-key         [Public key]    │    │
│  │  - POST /push/subscribe               [Store sub]     │    │
│  │  - POST /push/unsubscribe             [Remove sub]    │    │
│  │  - POST /push/test                    [Test notif]    │    │
│  │  - POST /update_stress                [NEW LOGIC!]    │    │
│  │  - POST /push/notify-stress           [Send push]     │    │
│  │  - GET /check_stress/<user>           [Status]        │    │
│  └──────────────────────────────────────────────────────┘    │
│                           ↓                                    │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  Data:                                                │    │
│  │  - VAPID Keys: vapid_keys.json                         │    │
│  │  - Subscriptions: push_subscriptions {}               │    │
│  │  - Stress Status: stress_storage {}                   │    │
│  └──────────────────────────────────────────────────────┘    │
│                           ↓                                    │
│  ┌──────────────────────────────────────────────────────┐    │
│  │  External Service:                                    │    │
│  │  - FCM/APNS (Google/Apple push service)              │    │
│  │  - Delivers to OS notification service               │    │
│  └──────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

---

## 🔄 Data Flow: Stress Detection → Notification

### 1. Stress Detected (Eye Metrics)
```javascript
// frontend: employee_dashboard.html
/data endpoint returns: { stress_level: "High" }
→ Frontend updates UI with red badge
```

### 2. User Reviews Stress (Every 60 seconds in save_minute)
```python
# backend: app.py
if d.stress_level == "High":
    showAlert("⚠ High Stress Detected!")  # Old way (alert())
    
# Now we want Web Push too
```

### 3. NEW: Stress Update Triggered
```python
# When frontend detects sustained stress
POST /update_stress
{
    "username": "john_doe",
    "stress": true,
    "stress_level": "High"
}
```

### 4. Backend Processes
```python
# app.py: update_stress()
1. Store in stress_storage
2. IF stress AND user_subscribed:
       notify_stress_internal(username, stress_level)
3. notify_stress_internal() calls webpush()
```

### 5. Send Web Push
```python
webpush(
    subscription_info=subscription,
    data=json.dumps(push_message),
    vapid_private_key=VAPID_KEYS['private_key'],
    vapid_claims={'sub': 'mailto:...', 'exp': ...}
)
```

### 6. FCM/APNS Delivery
```
Backend → FCM → Browser OS Notification Service
                (Works even if browser closed!)
```

### 7. Service Worker Receives
```javascript
// service-worker.js
self.addEventListener('push', (event) => {
    event.waitUntil(
        self.registration.showNotification(...)
    )
})
```

### 8. Notification Appears
```
🚨 High Stress Detected!
Your stress levels are high. Please take a break.
[View Dashboard]  [Dismiss]
```

---

## 📝 Key Code Components

### A. Flask Backend Integration

#### 1. VAPID Key Setup (app.py, lines 1-115)
```python
def generate_vapid_keys():
    """Generate cryptographic keys"""
    vapid_obj = Vapid01()
    vapid_obj.generate_keys()
    return {
        'public_key': vapid_obj.public_pem().decode(),
        'private_key': vapid_obj.private_pem().decode()
    }

VAPID_KEYS = load_or_create_vapid_keys()
push_subscriptions = {}  # Store browser subscriptions
stress_storage = {}      # Store stress status
```

#### 2. Extract Public Key for Browser (app.py, lines 71-105)
```python
def extract_public_key_for_browser(private_pem_str):
    """Convert PEM private key → base64 public key for browser"""
    from cryptography.hazmat.primitives import serialization
    
    # Load private key
    private_key = serialization.load_pem_private_key(...)
    public_key = private_key.public_key()
    
    # Get raw format (65 bytes for NIST256)
    raw_public = public_key.public_bytes_raw()
    
    # Convert to URL-safe base64 WITHOUT padding
    public_b64 = base64.urlsafe_b64encode(raw_public).decode().rstrip('=')
    
    return public_b64  # e.g., "BBrh5OQXNCD3zgZE3JQpPD0F5hQvaYP_..."
```

#### 3. NEW: Integrated Stress Push (app.py, ~560)
```python
@app.route('/update_stress', methods=['POST'])
def update_stress():
    data = request.get_json()
    username = data.get('username')
    stress = data.get('stress')
    stress_level = data.get('stress_level', 'Unknown')
    
    # Store stress status
    stress_storage[username] = {
        'stress': stress,
        'stress_level': stress_level,
        'timestamp': datetime.now().isoformat()
    }
    
    # ✅ NEW: Send push if subscribed
    if stress and WEB_PUSH_AVAILABLE:
        if username in push_subscriptions:
            notify_stress_internal(username, stress_level)
    
    return jsonify({'status': 'ok'})
```

#### 4. NEW: Internal Push Notification Helper
```python
def notify_stress_internal(username, stress_level):
    """Send Web Push notification"""
    if username not in push_subscriptions:
        return {'status': 'user_not_subscribed'}
    
    try:
        subscription = push_subscriptions[username]['subscription']
        
        # Build notification payload
        push_message = {
            'title': f'🚨 {stress_level} Stress Detected!',
            'body': 'Your stress levels are high. Please take a break.',
            'icon': '/static/favicon.ico',
            'badge': '/static/favicon.ico',
            'tag': 'stress-notification',
            'requireInteraction': stress_level == 'High',
            'data': {'url': '/employee_dashboard'}
        }
        
        # Send using pywebpush
        webpush(
            subscription_info=subscription,
            data=json.dumps(push_message),
            vapid_private_key=VAPID_KEYS['private_key'],
            vapid_claims={
                'sub': 'mailto:your-email@example.com',
                'exp': int(time.time()) + 12 * 60 * 60
            }
        )
        
        print(f"✅ Push sent to {username}")
        return {'status': 'sent'}
        
    except WebPushException as e:
        if e.response.status_code in [404, 410]:
            del push_subscriptions[username]
        return {'status': 'error'}
```

#### 5. Get VAPID Public Key Endpoint
```python
@app.route('/push/vapid-public-key', methods=['GET'])
def get_vapid_public_key():
    """Browser calls this to get public key for subscription"""
    public_key_b64 = extract_public_key_for_browser(VAPID_KEYS['private_key'])
    return jsonify({'public_key': public_key_b64})
```

#### 6. Subscribe Endpoint
```python
@app.route('/push/subscribe', methods=['POST'])
def subscribe_to_push():
    """Browser sends subscription object"""
    data = request.get_json()
    username = data.get('username')
    subscription = data.get('subscription')
    
    # Store for later push notifications
    push_subscriptions[username] = {
        'subscription': subscription,
        'timestamp': datetime.now().isoformat()
    }
    
    print(f"✅ {username} subscribed to push")
    return jsonify({'status': 'ok'})
```

#### 7. Test Notification Endpoint
```python
@app.route('/push/test', methods=['POST'])
def test_push_notification():
    """Send test push notification"""
    data = request.get_json()
    username = data.get('username')
    
    if username not in push_subscriptions:
        return jsonify({'error': 'User not subscribed'}), 400
    
    webpush(
        subscription_info=push_subscriptions[username]['subscription'],
        data=json.dumps({
            'title': '🧪 Test Notification',
            'body': 'This is a test from Eye Strain System!',
            'icon': '/static/favicon.ico'
        }),
        vapid_private_key=VAPID_KEYS['private_key'],
        vapid_claims={...}
    )
    
    return jsonify({'status': 'ok'})
```

---

### B. Frontend: Service Worker (static/service-worker.js)

#### 1. Push Event Handler
```javascript
self.addEventListener('push', (event) => {
    console.log('📬 Push received');
    
    let notificationData = {...default data...};
    
    // Parse JSON from push event
    if (event.data) {
        try {
            const data = event.data.json();
            notificationData = {
                title: data.title,
                body: data.body,
                icon: data.icon,
                requireInteraction: data.requireInteraction || false,
                data: data.data
            };
        } catch (err) {
            notificationData.body = event.data.text();
        }
    }
    
    // Show OS notification
    event.waitUntil(
        self.registration.showNotification(
            notificationData.title, 
            {
                body: notificationData.body,
                icon: notificationData.icon,
                badge: notificationData.badge,
                tag: notificationData.tag,
                requireInteraction: notificationData.requireInteraction,
                data: notificationData.data
            }
        )
    );
});
```

#### 2. Notification Click Handler
```javascript
self.addEventListener('notificationclick', (event) => {
    event.notification.close();
    
    const url = event.notification.data.url || '/employee_dashboard';
    
    event.waitUntil(
        clients.matchAll({ type: 'window' }).then((clientList) => {
            // Try to focus existing window
            for (let client of clientList) {
                if (client.url === url && 'focus' in client) {
                    return client.focus();
                }
            }
            
            // Or open new window
            if (clients.openWindow) {
                return clients.openWindow(url);
            }
        })
    );
});
```

#### 3. Installation & Activation
```javascript
self.addEventListener('install', (event) => {
    // Cache important files
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => {
            return cache.addAll([
                '/',
                '/static/styles.css',
                '/static/favicon.ico'
            ]).catch((err) => {
                console.log('Some files could not be cached:', err);
            });
        })
    );
    
    self.skipWaiting();  // Activate immediately
});

self.addEventListener('activate', (event) => {
    // Clean up old cache versions
    event.waitUntil(
        caches.keys().then((cacheNames) => {
            return Promise.all(
                cacheNames.map((cacheName) => {
                    if (cacheName !== CACHE_NAME) {
                        return caches.delete(cacheName);
                    }
                })
            );
        })
    );
    
    return self.clients.claim();  // Take control immediately
});
```

---

### C. Frontend: WebPushManager (templates/notification.html)

#### 1. Initialization
```javascript
const WebPushManager = {
    isSupported: false,
    isSubscribed: false,
    swRegistration: null,
    username: "{{ session.get('username', '') }}",
    
    async init() {
        // Check browser support
        if (!('serviceWorker' in navigator) || !('PushManager' in window)) {
            this.isSupported = false;
            return;
        }
        
        this.isSupported = true;
        
        try {
            // Register service worker
            this.swRegistration = await navigator.serviceWorker.register(
                '/static/service-worker.js',
                { scope: '/' }
            );
            console.log('✅ Service Worker registered');
            
            // Check if already subscribed
            await this.checkSubscriptions();
            
            // Request notification permission if needed
            if (Notification.permission === 'default') {
                await Notification.requestPermission();
            }
            
        } catch (error) {
            console.error('Error initializing Web Push:', error);
        }
    }
};
```

#### 2. Check Subscription Status
```javascript
async checkSubscriptions() {
    if (!this.swRegistration) return;
    
    try {
        const subscription = await this.swRegistration.pushManager.getSubscription();
        this.isSubscribed = !!subscription;
        console.log(this.isSubscribed ? '✅ Subscribed' : '❌ Not subscribed');
    } catch (error) {
        console.error('Error checking subscriptions:', error);
    }
}
```

#### 3. Subscribe to Push
```javascript
async subscribe() {
    if (!this.swRegistration || !this.username) {
        console.error('Service Worker not ready');
        return;
    }
    
    try {
        // 1. Get VAPID public key from server
        const vapidResponse = await fetch('/push/vapid-public-key');
        const vapidData = await vapidResponse.json();
        
        // 2. Subscribe using PushManager
        const subscription = await this.swRegistration.pushManager.subscribe({
            userVisibleOnly: true,
            applicationServerKey: this.urlBase64ToUint8Array(vapidData.public_key)
        });
        
        // 3. Send subscription to server
        const response = await fetch('/push/subscribe', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                username: this.username,
                subscription: subscription.toJSON()
            })
        });
        
        if (response.ok) {
            this.isSubscribed = true;
            console.log('✅ Subscribed to push notifications');
            return true;
        }
    } catch (error) {
        console.error('Error subscribing:', error);
        return false;
    }
}
```

#### 4. Convert VAPID Key Format
```javascript
urlBase64ToUint8Array(base64String) {
    // Add padding if needed
    const padding = '='.repeat((4 - base64String.length % 4) % 4);
    const base64 = (base64String + padding)
        .replace(/\-/g, '+')
        .replace(/_/g, '/');
    
    // Decode base64 to bytes
    const rawData = window.atob(base64);
    const outputArray = new Uint8Array(rawData.length);
    
    for (let i = 0; i < rawData.length; ++i) {
        outputArray[i] = rawData.charCodeAt(i);
    }
    
    return outputArray;  // Uint8Array that browser can use
}
```

#### 5. Send Test Notification
```javascript
async sendTestNotification() {
    if (!this.username) return;
    
    try {
        const response = await fetch('/push/test', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username: this.username })
        });
        
        if (response.ok) {
            console.log('✅ Test notification sent');
        } else {
            console.error('Failed to send test notification');
        }
    } catch (error) {
        console.error('Error sending test notification:', error);
    }
}
```

---

### D. Frontend: Stress Monitoring (templates/notification.html)

#### 1. StressMonitor Initialization
```javascript
const StressMonitor = {
    username: "{{ session.get('username', '') }}",
    checkInterval: 3000,  // Check every 3 seconds
    isMonitoring: false,
    lastStressState: false,
    
    init() {
        if (!this.username) return;
        
        BrowserNotificationManager.init();
        this.setupVisibilityListener();
        this.startMonitoring();
    }
};
```

#### 2. Visibility Listener (Works Even When Tab Hidden)
```javascript
setupVisibilityListener() {
    document.addEventListener('visibilitychange', () => {
        if (document.hidden) {
            console.log('📱 Tab hidden - monitoring continues');
        } else {
            console.log('👁️ Tab visible - checking for missed stress events');
            this.performStressCheck(true);  // Immediate check
        }
    });
}
```

#### 3. Polling for Stress Changes
```javascript
check() {
    if (!this.isMonitoring) return;
    this.performStressCheck(false);
    
    // Schedule next check
    this.timeoutId = setTimeout(() => this.check(), this.checkInterval);
}

performStressCheck(isImmediateCheck = false) {
    if (!this.username) return;
    
    fetch(`/check_stress/${this.username}`)
        .then(res => res.json())
        .then(data => {
            // Stress changed to true
            if (data.has_stress && !this.lastStressState) {
                console.log('🚨 Stress detected:', data.stress_level);
                
                // Show in-app notification
                this.showNotification(data.stress_level);
                
                // Show browser notification
                BrowserNotificationManager.show(data.stress_level);
                
                this.lastStressState = true;
            }
            // Stress changed to false
            else if (!data.has_stress && this.lastStressState) {
                console.log('✅ Stress cleared');
                this.hideNotification();
                BrowserNotificationManager.close();
                this.lastStressState = false;
            }
        })
        .catch(err => console.error('Error checking stress:', err));
}
```

#### 4. Display In-App Notification
```javascript
showNotification(stressLevel) {
    const notif = document.getElementById('stress-notification');
    const messageDiv = document.getElementById('notification-message');
    const levelSpan = document.getElementById('notification-level');
    
    const messages = {
        'High': 'High stress levels detected! Please take a break.',
        'Medium': 'Medium stress detected. Consider taking a short break.',
        'Low': 'Low stress levels detected.'
    };
    
    messageDiv.textContent = messages[stressLevel];
    levelSpan.textContent = stressLevel.toUpperCase();
    
    // Update styling
    notif.classList.remove('medium', 'high');
    if (stressLevel === 'High') {
        notif.classList.add('high');
    } else if (stressLevel === 'Medium') {
        notif.classList.add('medium');
    }
    
    notif.style.display = 'block';
    notif.style.animation = 'slideIn 0.4s ease-out';
    
    // Auto-hide after 10 seconds
    setTimeout(() => {
        if (notif.style.display === 'block') {
            this.hideNotification();
        }
    }, 10000);
}
```

---

## 🔐 VAPID Key Format Explanation

### Why Format Matters

**Browser needs:** URL-safe base64 without padding (85 chars)
```
BBrh5OQXNCD3zgZE3JQpPD0F5hQvaYP_PXQdDEGLMl6KwkFzrh9B7hqGHqxFr3zAx-9W9
```

**NOT PEM format:**
```
-----BEGIN PUBLIC KEY-----
MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE...
-----END PUBLIC KEY-----
```

### Conversion Process

```
┌─────────────────────────────────────┐
│  Private Key (PEM format)           │
│  -----BEGIN EC PRIVATE KEY-----     │
│  MHcCAQEEIJYs2...                   │
│  -----END EC PRIVATE KEY-----       │
└─────────────────────────────────────┘
            ↓
┌─────────────────────────────────────┐
│  Extract public point (65 bytes)    │
│  04 + x_coord + y_coord             │
│  (04 prefix for uncompressed)       │
└─────────────────────────────────────┘
            ↓
┌─────────────────────────────────────┐
│  Encode as URL-safe base64          │
│  Replace +/= with -_                │
│  Remove padding (=)                 │
└─────────────────────────────────────┘
            ↓
┌─────────────────────────────────────┐
│  Result: Base64 string (85 chars)   │
│  BBrh5OQXNCD3zgZE3JQpPD0F5hQ...    │
└─────────────────────────────────────┘
```

---

## 📊 Subscription Object Structure

What's sent when browser subscribes:

```javascript
{
    "endpoint": "https://fcm.googleapis.com/fcm/send/eWUf_zW...",
    "expirationTime": null,
    "keys": {
        "p256dh": "BM4nH7pHyGcjL1w0e3fMklR8rCZr5BhQglrv1...",
        "auth": "K7E0pJk_jQQgFCm_12dLLw"
    }
}
```

This subscription object is stored on the server and used later to send push:

```python
webpush(
    subscription_info=subscription,  # ← This object
    data=json.dumps(push_message),
    vapid_private_key=VAPID_KEYS['private_key'],
    vapid_claims={...}
)
```

---

## ✅ Complete Test Flow Checklist

```
1. DELETE vapid_keys.json
   ✅ Triggers fresh key generation

2. START Flask
   ✅ Generates new VAPID keys
   ✅ Keys saved to vapid_keys.json

3. OPEN http://localhost:5000/employee_dashboard
   ✅ Registers Service Worker
   ✅ WebPushManager.init() runs

4. GRANT NOTIFICATION PERMISSION
   ✅ Browser permission granted
   ✅ BrowserNotificationManager ready

5. SUBSCRIBE TO PUSH
   ✅ Fetches /push/vapid-public-key
   ✅ Calls pushManager.subscribe()
   ✅ Sends subscription to /push/subscribe

6. SEND TEST NOTIFICATION
   ✅ POST /push/test
   ✅ Server calls webpush()
   ✅ FCM delivers to browser
   ✅ Service Worker shows notification
   ✅ Notification appears in OS

7. TRIGGER STRESS NOTIFICATION
   ✅ POST /update_stress
   ✅ notify_stress_internal() called
   ✅ webpush() sends push
   ✅ Service Worker displays
   ✅ Notification appears

8. CLICK NOTIFICATION
   ✅ notificationclick event fired
   ✅ Opens /employee_dashboard
   ✅ Brings browser to focus
```

---

## 🎓 Key Concepts

| Concept | What It Does | Why It Matters |
|---------|-------------|----------------|
| **VAPID Keys** | Authenticate server with push service | FCM/APNS verifies it's really your server |
| **Subscription** | Browser's address for push messages | Server knows where to send notifications |
| **Service Worker** | Always listening (even when browser closed) | Enables offline & background notifications |
| **Push Event** | Trigger in Service Worker when push arrives | Browser can act without user interacting |
| **FCM/APNS** | Google/Apple's push delivery service | Delivers from server to user's OS |
| **URL-Safe Base64** | Browser-friendly encoding format | Required by Web Push API |
| **requireInteraction** | Force user to click before dismissing | Good for important alerts (High stress) |

---

## 📚 Code Files Map

| File | Lines | Purpose |
|------|-------|---------|
| `app.py` | 1-115 | VAPID keys setup |
| `app.py` | 71-105 | Convert PEM → base64 |
| `app.py` | 560-590 | update_stress endpoint (NEW!) |
| `app.py` | 595-650 | notify_stress_internal (NEW!) |
| `app.py` | 600-615 | /push/vapid-public-key endpoint |
| `app.py` | 620-650 | /push/subscribe endpoint |
| `app.py` | 655-680 | /push/notify-stress endpoint |
| `app.py` | 700-750 | /push/test endpoint |
| `static/service-worker.js` | 60-110 | Push event handler |
| `static/service-worker.js` | 115-150 | Notification click handler |
| `static/service-worker.js` | 10-45 | Install & activate |
| `templates/notification.html` | 250-350 | WebPushManager |
| `templates/notification.html` | 420-550 | StressMonitor |
| `templates/notification.html` | 150-230 | BrowserNotificationManager |

---

This is the complete reference. Everything is now integrated! 🚀
