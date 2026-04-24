// ============================================
// Service Worker for Web Push Notifications
// Eye Strain Monitoring System
// ============================================

const CACHE_VERSION = 'v1';
const CACHE_NAME = `eye-strain-cache-${CACHE_VERSION}`;

// Cache strategy - Cache first, falling back to network
const URLS_TO_CACHE = [
    '/',
    '/static/styles.css',
    '/static/favicon.ico'
];

// ================= INSTALLATION =================

self.addEventListener('install', (event) => {
    console.log('🔧 Service Worker installing...');
    
    event.waitUntil(
        caches.open(CACHE_NAME).then((cache) => {
            console.log('📦 Caching essential files');
            return cache.addAll(URLS_TO_CACHE).catch((err) => {
                console.log('Note: Some files could not be cached:', err);
            });
        })
    );
    
    // Force the waiting service worker to become the active service worker
    self.skipWaiting();
});

// ================= ACTIVATION =================

self.addEventListener('activate', (event) => {
    console.log('✅ Service Worker activated');
    
    event.waitUntil(
        caches.keys().then((cacheNames) => {
            return Promise.all(
                cacheNames.map((cacheName) => {
                    if (cacheName !== CACHE_NAME) {
                        console.log('🗑️  Deleting old cache:', cacheName);
                        return caches.delete(cacheName);
                    }
                })
            );
        })
    );
    
    // Take control of all pages immediately
    return self.clients.claim();
});

// ================= PUSH NOTIFICATION HANDLER =================

self.addEventListener('push', (event) => {
    console.log('📬 Push notification received');
    
    let notificationData = {
        title: '🚨 Eyes Strain Alert',
        body: 'You have a new notification from Eye Strain Monitoring',
        icon: '/static/favicon.ico',
        badge: '/static/favicon.ico',
        tag: 'stress-notification',
        requireInteraction: true,
        data: {
            url: '/employee_dashboard'
        }
    };
    
    // Parse push event data if available
    if (event.data) {
        try {
            const data = event.data.json();
            notificationData = {
                title: data.title || notificationData.title,
                body: data.body || notificationData.body,
                icon: data.icon || notificationData.icon,
                badge: data.badge || notificationData.badge,
                tag: data.tag || notificationData.tag,
                requireInteraction: data.requireInteraction || false,
                data: data.data || { url: '/employee_dashboard' }
            };
            console.log('✅ Notification data parsed:', notificationData);
        } catch (err) {
            console.error('Error parsing push data:', err);
            notificationData.body = event.data.text();
        }
    }
    
    // Show notification
    event.waitUntil(
        self.registration.showNotification(notificationData.title, {
            body: notificationData.body,
            icon: notificationData.icon,
            badge: notificationData.badge,
            tag: notificationData.tag,
            requireInteraction: notificationData.requireInteraction,
            data: notificationData.data,
            actions: [
                {
                    action: 'open-dashboard',
                    title: '📊 View Dashboard'
                },
                {
                    action: 'close',
                    title: 'Dismiss'
                }
            ]
        })
    );
});

// ================= NOTIFICATION CLICK HANDLER =================

self.addEventListener('notificationclick', (event) => {
    console.log('👆 Notification clicked:', event.action);
    
    event.notification.close();
    
    const url = event.notification.data.url || '/employee_dashboard';
    
    event.waitUntil(
        clients.matchAll({ type: 'window' }).then((clientList) => {
            // Check if dashboard is already open in a window
            for (let client of clientList) {
                if (client.url === url && 'focus' in client) {
                    console.log('📲 Focusing existing window');
                    return client.focus();
                }
            }
            
            // If not open, open new window
            if (clients.openWindow) {
                console.log('🆕 Opening new window to:', url);
                return clients.openWindow(url);
            }
        })
    );
});

// ================= NOTIFICATION CLOSE HANDLER =================

self.addEventListener('notificationclose', (event) => {
    console.log('❌ Notification closed');
});

// ================= FETCH HANDLER (Cache Strategy) =================

self.addEventListener('fetch', (event) => {
    // Only handle GET requests
    if (event.request.method !== 'GET') {
        return;
    }
    
    // Skip cross-origin requests
    if (!event.request.url.startsWith(self.location.origin)) {
        return;
    }
    
    // Skip API calls - they should always go to network
    if (event.request.url.includes('/api/') || 
        event.request.url.includes('/push/') ||
        event.request.url.includes('/check_stress') ||
        event.request.url.includes('/update_stress')) {
        event.respondWith(fetch(event.request));
        return;
    }
    
    // Cache first strategy
    event.respondWith(
        caches.match(event.request).then((response) => {
            if (response) {
                console.log('📦 Serving from cache:', event.request.url);
                return response;
            }
            
            return fetch(event.request).then((response) => {
                // Only cache successful responses
                if (!response || response.status !== 200) {
                    return response;
                }
                
                // Clone the response
                const responseToCache = response.clone();
                
                caches.open(CACHE_NAME).then((cache) => {
                    cache.put(event.request, responseToCache);
                });
                
                return response;
            }).catch((error) => {
                console.log('📡 Fetch failed, serving from cache:', error);
                // Return offline page or cached response
                return caches.match('/');
            });
        })
    );
});

// ================= BACKGROUND SYNC (Optional) =================

// For queuing failed push messages and retrying when online
self.addEventListener('sync', (event) => {
    if (event.tag === 'sync-stress-notifications') {
        event.waitUntil(
            // In a real app, you would:
            // 1. Get pending notifications from IndexedDB
            // 2. Retry sending them
            // 3. Remove from queue on success
            Promise.resolve()
        );
    }
});

// ================= MESSAGE HANDLER =================

self.addEventListener('message', (event) => {
    console.log('💬 Message from client:', event.data);
    
    if (event.data && event.data.type === 'SKIP_WAITING') {
        self.skipWaiting();
    }
});

console.log('✅ Service Worker script loaded');
