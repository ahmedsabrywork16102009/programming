// modifiers.js — Shared modifier tracking (Left/Right Alt, AltGr, Shift),
// typing-context detection (including Shadow DOM), and open-video state.

let altRightHeld = false;
let localHasVideo = false;
let tabHasVideo = false;
let listenersAttached = false;

const NON_TEXT_INPUT_TYPES = new Set([
    'button', 'checkbox', 'color', 'file', 'hidden',
    'image', 'radio', 'range', 'reset', 'submit'
]);

const EDITABLE_ROLES = new Set(['textbox', 'searchbox', 'combobox']);

/** Attach global tracking for Right Alt / AltGraph state once. */
export function initModifierTracking() {
    if (listenersAttached) return;
    listenersAttached = true;

    window.addEventListener('keydown', (e) => {
        if (e.code === 'AltRight' || e.key === 'AltGraph') {
            altRightHeld = true;
        } else if (
            altRightHeld &&
            !e.altKey &&
            !(typeof e.getModifierState === 'function' && e.getModifierState('AltGraph')) &&
            e.code !== 'ControlLeft' &&
            e.code !== 'ControlRight'
        ) {
            // Failsafe if AltRight keyup was missed outside window
            altRightHeld = false;
        }
    }, true);

    window.addEventListener('keyup', (e) => {
        if (e.code === 'AltRight' || e.key === 'AltGraph') {
            altRightHeld = false;
        }
    }, true);

    window.addEventListener('blur', () => {
        altRightHeld = false;
    });
}

/** Normalize modifiers so Right Alt (AltGr on Windows) acts identically to Left Alt. */
export function getModifiers(e) {
    const modAltGraph = typeof e.getModifierState === 'function' && e.getModifierState('AltGraph');
    const isAltGraph  = modAltGraph || altRightHeld;

    return {
        alt:   Boolean(e.altKey || isAltGraph),
        // Windows synthesizes ctrlKey=true for AltGraph; ignore synthetic Ctrl when AltGraph is active
        ctrl:  Boolean(e.ctrlKey && !isAltGraph),
        shift: Boolean(e.shiftKey),
        meta:  Boolean(e.metaKey),
    };
}

function isEditableElement(el) {
    if (!el || typeof el !== 'object' || el.nodeType !== 1) return false;

    if (el.isContentEditable) return true;

    const ce = el.getAttribute?.('contenteditable');
    if (ce === '' || ce === 'true' || ce === 'plaintext-only') return true;

    const tag = el.tagName?.toLowerCase();
    if (tag === 'textarea') return !el.readOnly && !el.disabled;
    if (tag === 'select')   return !el.disabled;
    if (tag === 'input') {
        const type = (el.type || 'text').toLowerCase();
        if (NON_TEXT_INPUT_TYPES.has(type)) return false;
        return !el.readOnly && !el.disabled;
    }

    const role = el.getAttribute?.('role')?.toLowerCase();
    if (role && EDITABLE_ROLES.has(role)) return true;

    return false;
}

function getDeepActiveElement() {
    let active = document.activeElement;
    while (active?.shadowRoot?.activeElement) {
        active = active.shadowRoot.activeElement;
    }
    return active;
}

/** Returns true if the user is currently focused/typing in a text input, editor, or select. */
export function isTypingEvent(e) {
    if (typeof e?.composedPath === 'function') {
        for (const node of e.composedPath()) {
            if (isEditableElement(node)) return true;
        }
    } else if (isEditableElement(e?.target)) {
        return true;
    }

    return isEditableElement(getDeepActiveElement());
}

export function setLocalHasVideo(val) {
    localHasVideo = Boolean(val);
}

export function setTabHasVideo(val) {
    tabHasVideo = Boolean(val);
}

/** True when a video or embedded player is open in this frame or another frame of the tab. */
export function hasOpenVideo() {
    if (tabHasVideo || localHasVideo) return true;
    try {
        return Boolean(document.querySelector('video, vdocipher-player'));
    } catch {
        return false;
    }
}
