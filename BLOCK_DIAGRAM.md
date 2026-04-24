# Eye Health Monitor System Architecture - Block Diagram

## System Overview

```mermaid
graph TB
    subgraph Client["Client Layer"]
        Browser["Web Browser<br/>HTML/CSS/JavaScript"]
        Camera["Webcam<br/>Video Input"]
    end

    subgraph Processing["Processing Layer"]
        Flask["Flask Server<br/>Python Backend"]
        OpenCV["OpenCV<br/>Video Capture"]
        MediaPipe["MediaPipe<br/>Face Landmarks"]
        Metrics["Eye Metrics<br/>Calculator"]
    end

    subgraph Storage["Data Layer"]
        MySQL["MySQL Database<br/>eye_strain"]
    end

    subgraph External["External Services"]
        WebPush["Web Push API<br/>VAPID Keys"]
        Notifications["Browser<br/>Notifications"]
    end

    Camera -->|Video Stream| OpenCV
    Browser -->|HTTP Requests| Flask
    Flask -->|Process Frames| OpenCV
    OpenCV -->|Raw Frames| MediaPipe
    MediaPipe -->|Facial Landmarks| Metrics
    Metrics -->|Eye Data<br/>Blink Count, Redness,<br/>Darkness, Stress Level| Flask
    Flask -->|Store/Retrieve Data| MySQL
    Flask -->|Send Alerts| WebPush
    WebPush -->|Push Notifications| Notifications
    Notifications -->|Display| Browser
    Flask -->|JSON Response<br/>Live Data| Browser
    
    style Client fill:#e1f5ff
    style Processing fill:#fff3e0
    style Storage fill:#f3e5f5
    style External fill:#e8f5e9
```

## Components Description

### Client Layer
- **Web Browser**: Renders HTML/CSS/JavaScript interface for users to view eye health data
- **Webcam**: Captures live video feed for eye detection and analysis

### Processing Layer
- **Flask Server**: Core Python backend that handles HTTP requests and orchestrates the entire processing pipeline
- **OpenCV**: Captures and processes video frames from the webcam
- **MediaPipe**: Detects facial landmarks to identify eye positions and movements
- **Eye Metrics Calculator**: Computes key metrics including:
  - Blink count
  - Eye redness percentage
  - Sclera darkness percentage
  - Stress level
  - Strain level

### Data Layer
- **MySQL Database**: Stores user data, employee records, and health metrics in the `eye_strain` database

### External Services
- **Web Push API**: Sends real-time push notifications using VAPID keys for security
- **Browser Notifications**: Displays alerts when stress or strain is detected

## Data Flow

1. Webcam captures video → OpenCV processes frames
2. MediaPipe detects eye landmarks from frames
3. Eye Metrics Calculator computes health indicators
4. Flask stores data in MySQL and sends to browser
5. Real-time alerts sent via Web Push API to browser notifications
