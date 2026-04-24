# Module Description - Eye Health Monitor System

## Table of Contents
1. [Backend Modules (app.py)](#backend-modules)
2. [Frontend Templates](#frontend-templates)
3. [Static Assets](#static-assets)

---

## Backend Modules (app.py)

### 1. Web Push Notifications Module
**Location:** `app.py` (Lines 9-112)

**Purpose:** Manages browser push notifications for real-time alerts

**Key Functions:**
- `generate_vapid_keys()` - Generates VAPID (Voluntary Application Server Identification) keys for secure push notifications
- `load_or_create_vapid_keys()` - Loads existing keys or creates new ones
- `extract_public_key_for_browser()` - Extracts browser-compatible public key from private VAPID key

**Dependencies:**
- `pywebpush` - Web push library
- `py_vapid` - VAPID key management
- `cryptography` - Cryptographic operations

**Outputs:**
- `vapid_keys.json` - Stores public/private key pairs

---

### 2. MySQL Database Module
**Location:** `app.py` (Lines 113-122)

**Purpose:** Manages database connections to MySQL

**Database Details:**
- **Host:** localhost
- **User:** root
- **Database:** eye_strain
- **Connection Method:** mysql.connector

**Key Functions:**
- `get_db()` - Returns MySQL database connection

**Data Stored:**
- Employee records
- Eye health metrics (blink count, redness, darkness)
- User sessions and authentication
- Stress/strain level history

---

### 3. Camera & Video Capture Module
**Location:** `app.py` (Lines 123-142)

**Purpose:** Manages webcam hardware and video stream initialization

**Global Variables:**
- `camera` - OpenCV VideoCapture object
- `blink` - Blink counter
- `closed` - Eye state flag
- `start_time` - Session timer
- `live_data` - Real-time metrics storage

**Eye Region Indices:**
- `LEFT_EYE` - [33, 160, 158, 133, 153, 144]
- `RIGHT_EYE` - [362, 385, 387, 263, 373, 380]

---

### 4. Eye Metrics Calculator Module
**Location:** `app.py` (Lines 143-169)

**Purpose:** Analyzes eye health indicators from video frames

**Key Functions:**
- `calculate_eye_metrics(frame, f)` - Main function analyzing eye condition
  - `crop(ids)` - Extracts eye region from frame
  - `redness(c)` - Detects red color in eye sclera (HSV color space)
  - `darkness(c)` - Detects darkness/fatigue in eye area

**Metrics Calculated:**
- Eye redness percentage (0-100%)
- Sclera darkness percentage (0-100%)
- Indicates strain and fatigue levels

**Algorithm:**
- Uses HSV color space for red detection
- Red range: (0,80,50) to (10,255,255) and (160,80,50) to (180,255,255)
- Darkness detects pixels with gray value < 80

---

### 5. MediaPipe Face Landmark Module
**Location:** `app.py` (Lines 170-189)

**Purpose:** Detects facial features and eye landmarks using AI model

**Key Components:**
- `FaceLandmarker` - MediaPipe vision task for face detection
- `BaseOptions` - Configuration for model loading
- `RunningMode.VIDEO` - Optimized for video stream processing

**Key Functions:**
- `dist(a, b)` - Calculates Euclidean distance between two points
- `ear(e)` - Calculates Eye Aspect Ratio (detects blinks)

**Model:**
- `face_landmarker.task` - Pre-trained MediaPipe model
- Detects 468 facial landmarks
- Identifies 6 landmarks per eye for blink detection

**Eye Aspect Ratio (EAR) Formula:**
```
EAR = (||p2 - p6|| + ||p3 - p5||) / (2 * ||p1 - p4||)
```
- EAR < 0.2 = Eye closed
- EAR > 0.2 = Eye open

---

### 6. Video Frame Generation Module
**Location:** `app.py` (Lines 190-227)

**Purpose:** Continuously captures and processes video frames

**Key Functions:**
- `gen_frames()` - Generator function that:
  - Captures frames from camera
  - Converts BGR to RGB color space
  - Detects face landmarks using MediaPipe
  - Calculates eye metrics (redness, darkness, blink)
  - Measures stress and strain levels
  - Updates `live_data` dictionary
  - Streams processed frames to frontend

**Processing Pipeline:**
1. Read frame from camera
2. Convert color space (BGR → RGB)
3. Detect facial landmarks
4. Calculate metrics and track blinks
5. Encode frame as JPEG
6. Send to frontend via HTTP response stream

---

### 7. Flask Routes Module
**Location:** `app.py` (Lines 229+)

**Purpose:** Handles HTTP routing and request/response handling

**Main Route Categories:**

#### 7.1 Home & General Routes
- `GET /` - Renders home page

#### 7.2 HR Module Routes
- `GET/POST /hr/login` - HR staff authentication
- `GET /hr/dashboard` - HR dashboard with employee metrics
- `GET /hr/list` - List of employees
- `GET /hr/employee/<id>` - Individual employee details

#### 7.3 Employee Module Routes
- `GET/POST /employee/login` - Employee authentication
- `GET /employee/dashboard` - Personal eye health dashboard
- `GET /employee/data` - Personal health data history
- `GET /employee/break_history` - Break time analytics

#### 7.4 Video & Data Streaming Routes
- `GET /video_feed` - Streams live video with overlays (uses `gen_frames()`)
- `GET /api/live_data` - Returns JSON with real-time metrics
- `POST /api/save_metrics` - Saves metrics to database

#### 7.5 Notification Routes
- `POST /api/subscribe` - Registers user for push notifications
- `POST /api/send_notification` - Sends push alerts

---

## Frontend Templates

### Location: `templates/` directory

#### 1. **base.html**
- Base template for all pages
- Includes CSS and JavaScript links
- Notification system integration

#### 2. **index.html**
- Landing/main page

#### 3. **home.html**
- Home dashboard

#### 4. **hr_login.html**
- HR staff login page

#### 5. **hr_dashboard.html**
- HR dashboard - monitors all employees
- Displays metrics overview
- Stress/strain alerts

#### 6. **hr_list.html**
- List of all employees under HR supervision

#### 7. **employee_login.html**
- Employee login page

#### 8. **employee_dashboard.html**
- Personal eye health dashboard
- Real-time metrics display
- Video feed from webcam

#### 9. **employee_data.html**
- Historical health data
- Charts and analytics

#### 10. **employee_break_history.html**
- Break sessions history
- Recommendations for rest

#### 11. **notification.html**
- Push notification UI component
- Alert display system

#### 12. **emp_login.html** / **emp_list.html** / **emp_loading.html** / **emp_data.html**
- Additional employee management pages

#### 13. **chatbot.html**
- Chatbot interface for health advice
- Recommendations based on eye strain

---

## Static Assets

### Location: `static/` directory

#### 1. **styles.css**
- Global stylesheet
- UI styling for all templates
- Responsive design

#### 2. **service-worker.js**
- Service worker for PWA functionality
- Enables offline capability
- Manages push notifications
- Caches resources

#### 3. **timerWorker.js** (in `static/music/`)
- Web Worker for timer functionality
- Background count-down timer
- Non-blocking timer operations

#### 4. **Music Files** (in `static/music/`)
- `feel good.mpeg` - Relaxation audio
- `Kathala Kannala.mpeg` - Background music
- `kuttuma kuttu.mpeg` - Focus music
- `Nature's love.mpeg` - Ambient sound
- `Rain.mpeg` - Rain sounds
- `Thendral.mp3.mpeg` - Meditation music

**Purpose:** Plays soothing music during eye exercises and breaks

---

## Module Interaction Flow

```
User Browser
    ↓
Templates (Jinja2)
    ↓
Flask Routes (app.py)
    ↓
    ├─ Webcam Module → MediaPipe → Eye Metrics
    ├─ Video Generation → JPEG Stream
    ├─ Database Module (MySQL)
    └─ Push Notifications (WebPush)
    ↓
JSON Response / Video Stream
    ↓
Frontend JavaScript
    ↓
Display Results & Alerts
```

---

## Configuration Files

### **vapid_keys.json**
- Stores VAPID public/private keys
- Generated automatically on first run
- Required for web push functionality

### **face_landmarker.task**
- Pre-trained MediaPipe face landmark model
- Used for facial feature detection
- Size: Pre-compiled binary model file

---

## Database (MySQL)

### Database Name: `eye_strain`

**Main Tables (typical):**
- `users` - Employee/HR accounts
- `metrics` - Eye health measurements
- `sessions` - User login sessions
- `breaks` - Break history
- `notifications` - Push notification logs

---

## Summary Table

| Module | Purpose | Key Tech | Input | Output |
|--------|---------|----------|-------|--------|
| Web Push | Real-time alerts | pywebpush, VAPID | Event triggers | Browser notifications |
| MySQL | Data persistence | mysql.connector | Metrics, user data | Database records |
| Camera | Video input | OpenCV (cv2) | Webcam stream | RGB frames |
| Eye Metrics | Health analysis | HSV, image processing | Eye frames | Redness %, Darkness % |
| MediaPipe | Landmark detection | AI model | Frames | 468 facial landmarks |
| Video Generation | Stream processing | OpenCV | Raw frames | JPEG stream |
| Flask Routes | Request handling | Flask | HTTP requests | HTML/JSON responses |
| Templates | UI rendering | Jinja2, HTML/CSS | Data from routes | Rendered pages |
| Service Worker | PWA features | JavaScript | Browser events | Offline support, notifications |

