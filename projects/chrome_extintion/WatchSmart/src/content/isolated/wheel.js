// wheel.js — Global scroll wheel shortcut: Alt (Left/Right) + Scroll, or Shift + Scroll (when not typing).

import { applyGlobalSpeed, currentSpeed, settings } from './core.js';
import { getModifiers, isTypingEvent } from './modifiers.js';

export function initWheel() {
    document.addEventListener('wheel', (e) => {
        const { alt, ctrl, shift, meta } = getModifiers(e);
        if (ctrl || meta) return;

        const isAltOnly   = alt && !shift;
        const isShiftOnly = shift && !alt && !isTypingEvent(e);
        if (!isAltOnly && !isShiftOnly) return;

        e.preventDefault();
        applyGlobalSpeed(currentSpeed + (e.deltaY > 0 ? -settings.speedStep : settings.speedStep));
    }, { passive: false });
}
