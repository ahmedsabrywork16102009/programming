// hud.js — Speed badge clipped inside the media frame (never renders outside it).

import { state } from './state.js';

let hudTimer = null;
let overlayEl = null;

/** Returns the largest connected tracked media element or active video player container. */
function getActiveMedia() {
    let best = null, bestArea = 0;

    // Check tracked media
    for (const m of state.trackedMedia) {
        if (!m.isConnected) continue;
        const r = m.getBoundingClientRect();
        const area = r.width * r.height;
        if (area > bestArea) { bestArea = area; best = m; }
    }
    if (best && bestArea > 100) return best;

    // Fallback: check DOM for video, custom player, or iframe
    const fallback = document.querySelector('video') ||
                     document.querySelector('vdocipher-player') ||
                     document.querySelector('iframe.vdo-semi-fullscreen') ||
                     document.querySelector('iframe');
    if (fallback) {
        const r = fallback.getBoundingClientRect();
        if (r.width > 100 && r.height > 100) return fallback;
    }

    return null;
}

/** Create (once) the overlay + inner badge. */
function ensureOverlay(container) {
    if (overlayEl && overlayEl.isConnected) return overlayEl;

    overlayEl = document.createElement('div');
    overlayEl.id = 'watchsmart-overlay';
    Object.assign(overlayEl.style, {
        position:      'fixed',
        overflow:      'hidden',
        pointerEvents: 'none',
        zIndex:        '2147483647',
        opacity:       '0',
        transition:    'opacity 0.25s ease',
    });

    const badge = document.createElement('div');
    badge.id = 'watchsmart-hud';
    Object.assign(badge.style, {
        position:        'absolute',
        top:             '14px',
        right:           '14px',
        backgroundColor: 'rgba(15,23,42,0.92)',
        color:           '#818cf8',
        padding:         '6px 14px',
        borderRadius:    '10px',
        fontFamily:      '"Outfit",sans-serif',
        fontSize:        '18px',
        fontWeight:      '800',
        border:          '1px solid rgba(129,140,248,0.4)',
        boxShadow:       '0 4px 16px rgba(0,0,0,0.45)',
        transform:       'scale(0.85)',
        transition:      'transform 0.2s cubic-bezier(0.34,1.56,0.64,1)',
        display:         'flex',
        alignItems:      'baseline',
        userSelect:      'none',
    });

    const val  = document.createElement('span'); val.id = 'watchsmart-hud-val';
    const unit = document.createElement('span'); unit.id = 'watchsmart-hud-unit'; unit.textContent = 'x';
    Object.assign(unit.style, { fontSize: '14px', marginLeft: '2px', opacity: '0.75' });
    badge.append(val, unit);
    overlayEl.appendChild(badge);
    container.appendChild(overlayEl);
    return overlayEl;
}

export function showHUD(speed, seekStep, text) {
    const media = getActiveMedia();

    const container = document.body || document.documentElement;
    if (!container) { setTimeout(() => showHUD(speed, seekStep, text), 50); return; }

    const ov = ensureOverlay(container);

    if (media) {
        const r = media.getBoundingClientRect();
        Object.assign(ov.style, {
            top:    `${Math.max(0, r.top)}px`,
            left:   `${Math.max(0, r.left)}px`,
            width:  `${Math.max(100, r.width)}px`,
            height: `${Math.max(100, r.height)}px`,
        });
    } else {
        // Fallback to top-right of window if no media container found
        Object.assign(ov.style, {
            top:    '0px',
            left:   '0px',
            width:  '100vw',
            height: '100vh',
        });
    }

    const valEl  = ov.querySelector('#watchsmart-hud-val');
    const unitEl = ov.querySelector('#watchsmart-hud-unit');
    if (valEl) {
        if (text != null) {
            valEl.innerText = text;
            if (unitEl) unitEl.textContent = '';
        } else if (seekStep != null) {
            valEl.innerText = seekStep;
            if (unitEl) unitEl.textContent = 's';
        } else if (speed != null) {
            const p = Math.abs(speed * 10 - Math.round(speed * 10)) < 0.001 ? 1 : 2;
            valEl.innerText = speed.toFixed(p);
            if (unitEl) unitEl.textContent = 'x';
        }
    }

    const badge = ov.querySelector('#watchsmart-hud');
    clearTimeout(hudTimer);
    ov.style.opacity = '1';
    if (badge) badge.style.transform = 'scale(1)';

    hudTimer = setTimeout(() => {
        ov.style.opacity = '0';
        if (badge) badge.style.transform = 'scale(0.85)';
    }, 2500);
}
