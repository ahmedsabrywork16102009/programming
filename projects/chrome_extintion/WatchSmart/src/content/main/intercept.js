// intercept.js — Intercept dynamic media creation to capture React/Vue elements and Shadow DOM.

import { captureMedia } from './tracker.js';
import { state }        from './state.js';

// ── Original references captured before any patching ─────────
const _createElement    = Document.prototype.createElement;
const _addEventListener = EventTarget.prototype.addEventListener;
const _attachShadow     = Element.prototype.attachShadow;

// ── Event types that signal a media element is worth tracking ─
const MEDIA_EVENTS = new Set([
    'play', 'playing', 'pause', 'ended',
    'loadeddata', 'loadedmetadata', 'canplay', 'canplaythrough',
    'timeupdate', 'ratechange', 'volumechange', 'emptied', 'waiting',
]);

const BLOCKED_EVENT_TYPES = new Set(['unload', 'beforeunload']);

export function applyIntercepts() {

    // ── 1. Intercept createElement to catch React/Vue/Angular media ──
    Document.prototype.createElement = function createElement(tag) {
        const el = _createElement.apply(this, arguments);
        if (typeof tag === 'string') {
            const t = tag.toLowerCase();
            if (t === 'video' || t === 'audio') captureMedia(el);
        }
        return el;
    };

    // ── 2. Intercept attachShadow to capture Web Component media (VdoCipher, etc.) ──
    if (_attachShadow) {
        Element.prototype.attachShadow = function attachShadow(init) {
            const shadow = _attachShadow.apply(this, arguments);
            try {
                state.shadowRoots.add(shadow);
                // Scan any media already inside the shadow or created subsequently
                shadow.querySelectorAll?.('video, audio').forEach(captureMedia);
                if (typeof MutationObserver !== 'undefined') {
                    const mo = new MutationObserver(() => {
                        shadow.querySelectorAll?.('video, audio').forEach(captureMedia);
                    });
                    mo.observe(shadow, { childList: true, subtree: true });
                }
            } catch {}
            return shadow;
        };
    }

    // ── 3. Intercept addEventListener ────────────────────────────────
    const wrappedAddEventListener = function addEventListener(type) {
        if (typeof type === 'string' && BLOCKED_EVENT_TYPES.has(type.toLowerCase())) {
            return undefined;
        }

        if (
            this instanceof HTMLMediaElement &&
            typeof type === 'string' &&
            MEDIA_EVENTS.has(type.toLowerCase())
        ) {
            captureMedia(this);
        }

        try {
            return _addEventListener.apply(this, arguments);
        } catch (e) {
            console.debug('WatchSmart: addEventListener failed', type, e);
        }
    };

    Object.defineProperty(wrappedAddEventListener, 'name', { value: 'addEventListener' });
    Object.defineProperty(wrappedAddEventListener, 'toString', {
        value: () => 'function addEventListener() { [native code] }',
        writable: true,
        configurable: true,
    });

    EventTarget.prototype.addEventListener = wrappedAddEventListener;
}
