# 🚀 WatchSmart: Documentation & Technical Overview

WatchSmart is a professional-grade video speed controller for Chrome, specifically engineered to bypass anti-cheat mechanisms and provide a seamless, high-performance experience across all video platforms (YouTube, Netflix, Coursera, etc.).

---

## 🛠 Core Features

### 1. High-Performance Speed Control
- **Range**: From **0.1x** to **16.0x**.
- **Precision**: Steps as small as **0.01x**.
- **60FPS Enforcement**: Unlike other extensions that "lag" or drop frames when speeding up, WatchSmart uses a **Quantum Loop** system to enforce the desired speed every frame (approx. 16.6ms).

### 2. Anti-Cheat & Site Bypass
- **World Switching**: Uses the Chrome `MAIN` world to inject logic before site scripts can detect or block speed changes.
- **Native Interception**: Overrides the native `HTMLVideoElement.prototype.playbackRate` to prevent sites from resetting your preferred speed.
- **Dynamic Detection**: Automatically detects and applies speed to new video elements added dynamically (React/Vue/Angular).

### 3. Smart Ad Handling
- **Ad Detection**: Identifies when an advertisement is playing.
- **Max Ad Speed**: Automatically boosts ads to **16x** (or your preferred setting) and can optionally mute them, returning to your normal speed once the video resumes.

### 4. Professional UX & HUD
- **On-Screen HUD**: A sleek, non-intrusive number appears on the video when speed changes.
- **Exclusive Settings**: Modern accordion-style settings menu that keeps your workspace clean.
- **Responsive Controls**:
    - **Keyboard**: Arrow Up/Down for fine steps, 'R' for reset.
    - **Mouse**: Wheel control over the video or the popup.
    - **Scrubbing**: Click and drag the speed display for fast adjustments.

---

## ⌨️ Shortcuts & Controls

> **Modifier: `Alt` (Left or Right) or `Shift`** → Playback, Speed & Seek &nbsp;|&nbsp; **`Alt+Shift`** → Settings
> While typing in a text field, `Shift` and bare `Space` type normally — use `Alt` to control the video while typing.

### Video Playback

| Action | Control |
| :--- | :--- |
| **Toggle Play / Pause** | `Space` *(when video is open & not typing)* &nbsp;or&nbsp; `Alt/Shift + Space` &nbsp;or&nbsp; `Alt/Shift + K` |

### Speed & Seek — `Alt` or `Shift` + ...

| Action | Control |
| :--- | :--- |
| **Increase Speed** | `Alt/Shift` + `↑` |
| **Decrease Speed** | `Alt/Shift` + `↓` |
| **Reset to Default Speed** | `Alt/Shift` + `R` |
| **Jump to Max Ad Speed** | `Alt/Shift` + `M` |
| **Seek Forward** | `Alt/Shift` + `.` |
| **Seek Backward** | `Alt/Shift` + `,` |
| **Scroll Wheel** | `Alt/Shift` + Scroll Up / Down |

### Seek Step Presets — `Alt` or `Shift` + key

| Key | Seek Step |
| :--- | :--- |
| `Alt/Shift + A` &nbsp;or&nbsp; `1` | 3s |
| `Alt/Shift + S` &nbsp;or&nbsp; `2` | 5s *(default)* |
| `Alt/Shift + D` &nbsp;or&nbsp; `3` | 10s |
| `Alt/Shift + F` &nbsp;or&nbsp; `4` | 15s |
| `Alt/Shift + 5` | 20s |
| `Alt/Shift + 6` | 30s |
| `Alt/Shift + 7` | 45s |
| `Alt/Shift + 8` | 60s (1 min) |

### Settings — `Alt+Shift` + ...

| Action | Control | Behavior |
| :--- | :--- | :--- |
| **Toggle HUD** | `Alt+Shift` + `H` | ON ↔ OFF |
| **Default Speed ↑** | `Alt+Shift` + `↑` | +0.25 each press |
| **Default Speed ↓** | `Alt+Shift` + `↓` | −0.25 each press |
| **Max Ad Speed** | `Alt+Shift` + `M` | Cycle: 8→10→12→16→24→32 |
| **Min Speed** | `Alt+Shift` + `N` | Cycle: 0.1→0.25→0.5 |
| **Speed Step →** | `Alt+Shift` + `.` | Cycle: 0.05→0.1→0.25→0.5 |
| **Speed Step ←** | `Alt+Shift` + `,` | Cycle: 0.5→0.25→0.1→0.05 |
| **Seek Small** | `Alt+Shift` + `1` | Cycle: 3→5→7→10 s |
| **Seek Medium** | `Alt+Shift` + `2` | Cycle: 5→10→15→20 s |
| **Seek Large** | `Alt+Shift` + `3` | Cycle: 20→30→45→60 s |
| **Seek Extra** | `Alt+Shift` + `4` | Cycle: 30→60→90→120 s |

> [!NOTE]
> Setting changes are saved automatically and shown in the HUD. The popup reflects the new values in real time.

---

## 📁 Project Structure (Cleaned)

```text
WatchSmart/
├── dist/               # Built extension (Load this into Chrome)
├── src/
│   ├── background/     # Extension background logic
│   ├── content/
│   │   ├── isolated/   # Keyboard/Wheel/Storage logic
│   │   └── main/       # Anti-cheat/Speed enforcement logic
│   └── popup/
│       ├── css/        # Styling (Modern Dark Theme)
│       └── js/         # Popup interaction logic
├── manifest.json       # Extension configuration
└── build.js            # esbuild-based build system
```

---

## 🚀 Installation for Developers
1. Run `npm install` to install dependencies (esbuild).
2. Run `npm run build` to generate the `dist` folder.
3. Open `chrome://extensions`, enable **Developer Mode**, and click **Load Unpacked**.
4. Select the `dist` folder.

---

> [!NOTE]
> This extension is optimized for **English** and follows a minimalist design philosophy, removing all unnecessary cloud/storage bloat to ensure maximum performance.
