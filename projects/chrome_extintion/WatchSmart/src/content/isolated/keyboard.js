// keyboard.js — Global keyboard shortcuts.
//
// Modifiers:
//   Alt (Left or Right/AltGr) → Works everywhere (even while typing)
//   Shift (alone)             → Works everywhere EXCEPT while typing
//   Space (bare)              → Play/Pause when NOT typing and a video is open
//   Alt + Shift               → Settings controls (when not typing)
//
// ── Alt or Shift: Speed & Playback ─────────────────────
//   Mod + ↑              → Speed Up
//   Mod + ↓              → Speed Down
//   Mod + R              → Reset to default speed
//   Mod + M              → Max ad speed
//   Mod + K / Mod + Space / bare Space → Toggle Play / Pause
//
// ── Alt or Shift: Seek ─────────────────────────────────
//   Mod + .              → Seek forward  (by current seekStep)
//   Mod + ,              → Seek backward (by current seekStep)
//
// ── Alt or Shift: Seek Step Presets ────────────────────
//   Mod + A or 1 → 3s    Mod + 5 → 20s
//   Mod + S or 2 → 5s    Mod + 6 → 30s
//   Mod + D or 3 → 10s   Mod + 7 → 45s
//   Mod + F or 4 → 15s   Mod + 8 → 60s
//
// ── Alt + Shift: Settings ──────────────────────────────
//   Alt+Shift + H        → Toggle Show Speed HUD
//   Alt+Shift + ↑        → Default Speed  + 0.25
//   Alt+Shift + ↓        → Default Speed  - 0.25
//   Alt+Shift + M        → Max Ad Speed   cycle (8→10→12→16→24→32)
//   Alt+Shift + N        → Min Speed      cycle (0.1→0.25→0.5)
//   Alt+Shift + . / ,    → Speed Step     cycle (0.05→0.1→0.25→0.5) fwd/back
//   Alt+Shift + 1        → Seek Small     cycle (3→5→7→10)
//   Alt+Shift + 2        → Seek Medium    cycle (5→10→15→20)
//   Alt+Shift + 3        → Seek Large     cycle (20→30→45→60)
//   Alt+Shift + 4        → Seek Extra     cycle (30→60→90→120)

import { applyGlobalSpeed, currentSpeed, settings, setSeekStep, isContextValid } from './core.js';
import { getModifiers, isTypingEvent, hasOpenVideo } from './modifiers.js';

const SETTING_DEFAULTS = {
    speedStep: 0.05, adSpeed: 16.0, defaultSpeed: 1.0,
    minSpeed: 0.1, seekSmall: 5, seekMedium: 10,
    seekLarge: 30, seekExtra: 60, showHud: true
};

const SEEK_PRESETS = {
    Digit1: 3,  KeyA: 3,  Numpad1: 3,
    Digit2: 5,  KeyS: 5,  Numpad2: 5,
    Digit3: 10, KeyD: 10, Numpad3: 10,
    Digit4: 15, KeyF: 15, Numpad4: 15,
    Digit5: 20, Numpad5: 20,
    Digit6: 30, Numpad6: 30,
    Digit7: 45, Numpad7: 45,
    Digit8: 60, Numpad8: 60
};

function cycle(presets, current) {
    const idx = presets.findIndex(v => Math.abs(v - current) < 0.001);
    return presets[(idx + 1) % presets.length];
}

function cycleBack(presets, current) {
    const idx = presets.findIndex(v => Math.abs(v - current) < 0.001);
    return presets[(idx - 1 + presets.length) % presets.length];
}

function consumeEvent(e) {
    e.preventDefault();
    e.stopPropagation();
    e.stopImmediatePropagation?.();
}

export function initKeyboard() {
    let suppressNextSpaceKeyup = false;

    function sendVideoCommand(command, value) {
        const id = 'ws_' + Date.now() + '_' + Math.random().toString(36).slice(2, 7);

        // 1. Send locally to main world in current frame
        window.postMessage({ type: 'WATCHSMART_VIDEO_CMD', id, command, value }, '*');

        // 2. Direct postMessage to any local child iframes (synchronous)
        try {
            document.querySelectorAll('iframe').forEach(ifr => {
                ifr.contentWindow?.postMessage({ type: 'WATCHSMART_VIDEO_CMD', id, command, value }, '*');
            });
        } catch {}

        // 3. Relay through background service worker to ALL frames in tab
        if (isContextValid()) {
            try {
                chrome.runtime.sendMessage({
                    type: 'WATCHSMART_RELAY_CMD',
                    id,
                    command,
                    value
                }).catch?.(() => {});
            } catch {}
        }
    }

    function tweakSetting(mutate) {
        if (!isContextValid()) return;
        chrome.storage.local.get(['extensionSettings'], (res) => {
            if (!isContextValid() || chrome.runtime.lastError) return;
            const s = { ...SETTING_DEFAULTS, ...(res.extensionSettings || {}) };
            const hudText = mutate(s);
            chrome.storage.local.set({ extensionSettings: s });
            window.postMessage({ type: 'WATCHSMART_SETTINGS', settings: s }, '*');
            if (hudText) sendVideoCommand('hudSetting', hudText);
        });
    }

    // Prevent players/buttons from double-toggling on Space keyup
    document.addEventListener('keyup', (e) => {
        if (e.code === 'Space' && suppressNextSpaceKeyup) {
            suppressNextSpaceKeyup = false;
            consumeEvent(e);
        }
    }, true);

    window.addEventListener('blur', () => {
        suppressNextSpaceKeyup = false;
    });

    document.addEventListener('keydown', (e) => {
        if (e.isComposing) return;

        const { alt, ctrl, shift, meta } = getModifiers(e);
        if (ctrl || meta) return;

        const code   = e.code;
        const typing = isTypingEvent(e);

        // ── 1. Bare Space (no Alt, no Shift) ─────────────────────────────
        // Toggle Play/Pause when NOT typing and a video is open
        if (!alt && !shift && code === 'Space') {
            if (typing || !hasOpenVideo()) return;
            consumeEvent(e);
            suppressNextSpaceKeyup = true;
            if (!e.repeat) sendVideoCommand('togglePlayPause');
            return;
        }

        // ── 2. Alt + Shift (Settings) ────────────────────────────────────
        if (alt && shift) {
            if (typing) return;

            if (code === 'KeyH') {
                consumeEvent(e);
                tweakSetting(s => { s.showHud = !s.showHud; return `HUD ${s.showHud ? 'ON' : 'OFF'}`; });
                return;
            }
            if (code === 'ArrowUp') {
                consumeEvent(e);
                tweakSetting(s => {
                    s.defaultSpeed = parseFloat(Math.min(16, s.defaultSpeed + 0.25).toFixed(2));
                    return `Def ${s.defaultSpeed}x`;
                });
                return;
            }
            if (code === 'ArrowDown') {
                consumeEvent(e);
                tweakSetting(s => {
                    s.defaultSpeed = parseFloat(Math.max(0.1, s.defaultSpeed - 0.25).toFixed(2));
                    return `Def ${s.defaultSpeed}x`;
                });
                return;
            }
            if (code === 'KeyM') {
                consumeEvent(e);
                tweakSetting(s => {
                    s.adSpeed = cycle([8, 10, 12, 16, 24, 32], s.adSpeed);
                    return `Ad ${s.adSpeed}x`;
                });
                return;
            }
            if (code === 'KeyN') {
                consumeEvent(e);
                tweakSetting(s => {
                    s.minSpeed = cycle([0.1, 0.25, 0.5], s.minSpeed);
                    return `Min ${s.minSpeed}x`;
                });
                return;
            }
            if (code === 'Period') {
                consumeEvent(e);
                tweakSetting(s => {
                    s.speedStep = cycle([0.05, 0.1, 0.25, 0.5], s.speedStep);
                    return `Step ${s.speedStep}`;
                });
                return;
            }
            if (code === 'Comma') {
                consumeEvent(e);
                tweakSetting(s => {
                    s.speedStep = cycleBack([0.05, 0.1, 0.25, 0.5], s.speedStep);
                    return `Step ${s.speedStep}`;
                });
                return;
            }
            if (code === 'Digit1') {
                consumeEvent(e);
                tweakSetting(s => {
                    s.seekSmall = cycle([3, 5, 7, 10], s.seekSmall);
                    return `S.Jump ${s.seekSmall}s`;
                });
                return;
            }
            if (code === 'Digit2') {
                consumeEvent(e);
                tweakSetting(s => {
                    s.seekMedium = cycle([5, 10, 15, 20], s.seekMedium);
                    return `M.Jump ${s.seekMedium}s`;
                });
                return;
            }
            if (code === 'Digit3') {
                consumeEvent(e);
                tweakSetting(s => {
                    s.seekLarge = cycle([20, 30, 45, 60], s.seekLarge);
                    return `L.Jump ${s.seekLarge}s`;
                });
                return;
            }
            if (code === 'Digit4') {
                consumeEvent(e);
                tweakSetting(s => {
                    s.seekExtra = cycle([30, 60, 90, 120], s.seekExtra);
                    return `XL.Jump ${s.seekExtra}s`;
                });
                return;
            }
            return;
        }

        // ── 3. Alt (alone) OR Shift (alone) — Speed, Play/Pause & Seek ──
        // If typing in an input/editor: Shift must NOT control video; only Alt works.
        if (!alt && !shift) return;
        if (shift && !alt && typing) return;

        // Play / Pause: Mod + K  OR  Mod + Space
        if (code === 'KeyK' || code === 'Space') {
            consumeEvent(e);
            if (code === 'Space') suppressNextSpaceKeyup = true;
            if (!e.repeat) sendVideoCommand('togglePlayPause');
            return;
        }

        // Speed Up / Down
        if (code === 'ArrowUp') {
            consumeEvent(e);
            applyGlobalSpeed(parseFloat((currentSpeed + settings.speedStep).toFixed(2)));
            return;
        }
        if (code === 'ArrowDown') {
            consumeEvent(e);
            applyGlobalSpeed(parseFloat((currentSpeed - settings.speedStep).toFixed(2)));
            return;
        }

        // Reset Speed / Max Ad Speed
        if (code === 'KeyR') {
            consumeEvent(e);
            applyGlobalSpeed(settings.defaultSpeed || 1.0);
            return;
        }
        if (code === 'KeyM') {
            consumeEvent(e);
            applyGlobalSpeed(settings.adSpeed || 16.0);
            return;
        }

        // Seek Forward / Backward: Mod + . / ,
        if (code === 'Period') {
            consumeEvent(e);
            sendVideoCommand('seek', settings.seekStep || 5);
            return;
        }
        if (code === 'Comma') {
            consumeEvent(e);
            sendVideoCommand('seek', -(settings.seekStep || 5));
            return;
        }

        // Seek Step Presets: Mod + 1..8 or A/S/D/F
        if (SEEK_PRESETS[code] !== undefined) {
            consumeEvent(e);
            setSeekStep(SEEK_PRESETS[code]);
            sendVideoCommand('hudSeekStep', SEEK_PRESETS[code]);
            return;
        }
    }, true);
}
