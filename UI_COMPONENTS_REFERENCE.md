# UI/UX Components - Visual Reference Guide

## 🎨 Color System

### Status Colors
```
✅ Healthy   → Green (#10B981)   - Normal, good health
🟡 Caution   → Amber (#F59E0B)   - Monitor, needs attention  
🔴 Alert     → Red (#EF4444)     - Critical, take action
```

### Theme Colors
```
Primary    → Deep Blue (#1E3A8A)  - Trust, professionalism
Secondary  → Teal (#06B6D4)       - Eye-health, calmness
Background → Very Dark (#0F172A)  - Easy on eyes
```

---

## 📊 Circular Stress Gauge

### Visual Design
```
        ┌─────────────────┐
        │      GAUGE      │
        │  ╭─────────────╮ │
        │ ╱   GREEN→RED   ╲ │
        │ ⚫ Gradient Ring  ⚫ │
        │ ╲  0% → 100%   ╱ │
        │  ╰─────────────╯ │
        │   75%            │
        │   Stress Level   │
        │  🔴 High Stress  │
        │  Take a break!   │
        └─────────────────┘

Gradient: Green (0-30%) → Yellow (30-60%) → Red (60-100%)
Animation: Subtle scale pulse effect
```

### States
```
0-30%   ✅ Relaxed      Green ring    ✅ You're in a relaxed state
30-60%  🟡 Moderate     Yellow ring   🟡 Moderate stress - Stay on track
60-100% 🔴 High Stress  Red ring      🔴 High stress detected - Take break!
```

---

## 🎯 Enhanced Metric Cards

### Card Structure
```
┌─────────────────────────────────┐
│ ∿ Shimmer gradient bar ∿∿∿∿∿   │ ← Animation
├─────────────────────────────────┤
│         👁️                       │
│         15                       │    Icon
│    BLINKS/MIN                    │    Value
│  ✅ Normal                       │    Label
│  <status dot> <status text>      │    Status Badge
│ Regular blink rate indicates...  │    Interpretation
│                                   │
└─────────────────────────────────┘

Hover: Slight elevation + glow
```

### Status Badge States
```
Healthy:  [● Healthy]      Green badge, solid dot
Caution:  [● Monitor]      Amber badge, pulsing dot
Alert:    [● Alert]        Red badge, rapid pulse
```

---

## 🔔 Toast Notifications

### Position & Animation
```
                    Slide In →
                   ┌──────────────┐
                   │ NOTIFICATION │
                   └──────────────┘
                         ↓
              Bottom-Right Corner
                Fixed Position
```

### Notification Structure
```
┌─────────────────────────────────────┐
│ ┃ 🔴 High Stress Alert           ✕ │ ← Border accent
│ ├─────────────────────────────────┤
│ │ ⚠️ Your stress level has         │
│ │    exceeded safe thresholds.     │
│ │                                  │
│ │ [🟡 Status: HIGH]               │
│ │                                  │
│ │ 💡 Recommendation:               │
│ │ Take a 5-minute break now        │
│ │                                  │
│ │ [Take Break] [Dismiss]           │
│ └─────────────────────────────────┘
│
└─ Colored gradient + shadow
   Glassmorphism effect
```

### Notification Types
```
Type       Color      Icon    Animation
─────────────────────────────────────
High       Red 🔴    ⚠️      Pulsing (2s)
Caution    Amber 🟡  ⚡      Steady
Healthy    Green 🟢  ✅      Normal
```

---

## 📱 Dashboard Layout

### Desktop View (1024px+)
```
┌────────────────────────────────────────┐
│ Circular Stress Gauge (200x200px)      │
├────────────────────────────────────────┤
│ [LIVE] Video Feed                      │
├────────────────────────────────────────┤
│ [Card] [Card] [Card]                   │
│ Blink  Redness  Darkness               │
├────────────────────────────────────────┤
│ [Card] [Card]                          │
│ Strain Time                            │
├────────────────────────────────────────┤
│ [Eye] [Eye] Animation                  │
├────────────────────────────────────────┤
│ [Take Break Button]                    │
└────────────────────────────────────────┘
```

### Responsive Grids
```
Desktop:  3 columns (300px each)
Tablet:   2 columns (300px each)
Mobile:   1 column (full width - 16px padding)
```

---

## ✨ Animations

### Gauge Animation
```
@keyframes gaugeRotate
  0%:   scale(1)
  50%:  scale(1.05)      ← Subtle pulse
  100%: scale(1)
  Duration: 4s
```

### Card Shimmer
```
@keyframes shimmer
  0%:   gradient at 0%
  50%:  gradient at 100%   ← Traveling light effect
  100%: gradient at 0%
  Duration: 2s infinite
```

### Notification Slide
```
@keyframes slideInRight
  from: translateX(500px), opacity(0)
  to:   translateX(0),     opacity(1)
  Duration: 0.3s
```

### Status Pulse
```
@keyframes pulse
  0%, 100%: opacity(1)
  50%:      opacity(0.7)   ← Caution: 2s, Alert: 1.5s
```

---

## 🎯 Interactive States

### Card Hover
```
Border:  Default color → Secondary color
Shadow:  Small → Large glow
Transform: Normal → translateY(-4px)
Transition: 0.3s smooth
```

### Button Hover
```
Transform: Normal → translateY(-2px)
Shadow:    Small shadow → Medium shadow
Effect:    Appears to lift
```

### Badge Animation
```
Caution: Pulse 2s infinite
Alert:   Pulse 1.5s infinite (faster)
Healthy: No animation (steady)
```

---

## 🔍 Visual Hierarchy

### Font Sizes
```
Stress Value:     32px (Largest - Focus)
Metric Values:    24px (Secondary focus)
Labels:           14-16px (Supporting)
Status text:      12px (Detail)
Interpretation:   13px (Additional info)
```

### Spacing
```
Card padding:      24px
Between cards:     16px
Section gap:       24-32px
Icon to label:     12px
Status to text:    4px
```

### Shadow & Depth
```
Card normal:   0 2px 8px rgba(0,0,0,0.2)
Card hover:    0 4px 16px rgba(0,0,0,0.3)
Card active:   0 8px 32px rgba(0,0,0,0.4)
Gauge:         0 0 30px rgba(30,58,138,0.3)
Notification:  0 20px 50px rgba(0,0,0,0.3)
```

---

## 🎓 Design Principles Applied

1. **Gestalt Principles**
   - Proximity: Cards grouped by metric type
   - Similarity: Same style cards = same meaning
   - Continuity: Animations smooth flow

2. **Color Psychology**
   - Green: Safety, health, good
   - Yellow/Amber: Caution, warning
   - Red: Danger, alert, action needed

3. **Accessibility**
   - High contrast ratios (4.5:1+)
   - Color + shape differentiation
   - Readable font sizes (14px+)
   - Clear visual feedback

4. **Usability**
   - Information hierarchy
   - Scannable layout
   - Status at a glance
   - Clear call-to-action

---

## 💡 Usage Tips for Presentation

### For Screenshots:
1. Use desktop layout (1024px+)
2. Trigger different stress levels to show color changes
3. Capture notification alerts
4. Highlight gauge animation (use GIF/video if possible)

### For Demo Video:
1. Show gauge responding to stress changes
2. Demonstrate notification pop-ups
3. Show responsive behavior on mobile
4. Highlight smooth animations

### For Documentation:
Include screenshots of:
- ✅ Healthy state (all green)
- 🟡 Caution state (amber elements)
- 🔴 Alert state (red, pulsing)
- Notifications appearing
- Mobile responsive view

---

## 🔧 CSS Custom Properties (Variables)

```css
--primary: #1E3A8A          (Deep Blue)
--secondary: #06B6D4        (Teal)
--success: #10B981          (Green)
--warning: #F59E0B          (Amber)
--danger: #EF4444           (Red)
--bg-primary: #0F172A       (Dark background)
--bg-secondary: #1E293B     (Card background)
--text-primary: #FFFFFF     (Main text)
--text-secondary: #CBD5E1   (Secondary text)
--border-radius: 12px       (Standard corners)
--spacing-lg: 16px          (Standard padding)
```

---

## 📊 Component Inventory

### Status Badges
- `.badge-healthy` - Green background
- `.badge-caution` - Amber background
- `.badge-alert` - Red background

### Status Dots
- `.status-dot-healthy` - Steady green
- `.status-dot-caution` - Pulsing amber
- `.status-dot-alert` - Rapid pulsing red

### Cards
- `.metric-card-enhanced` - Enhanced style
- `.card-enhanced` - Hover effects
- `.stress-gauge-container` - Gauge wrapper

### Notifications
- `.toast` - Toast notification
- `.alert-banner` - Alert banner
- `.notification-card` - Notification styles

---

## 🚀 Performance

- CSS animations use hardware acceleration
- No JavaScript animation overhead
- Smooth 60fps transitions
- Minimal repaints/reflows
- Responsive images
- Optimized shadow effects

