// anti-cheat.js — Override playbackRate on non-YouTube sites to hide true speed,
// and preserve native getters/setters for safe playback & seeking.

import { state } from './state.js';

export const isYouTube = location.hostname.includes('youtube.com');

const speedDesc = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'playbackRate');
export const nativeSet = speedDesc?.set ?? null;
export const nativeGet = speedDesc?.get ?? null;

const timeDesc = Object.getOwnPropertyDescriptor(HTMLMediaElement.prototype, 'currentTime');
export const nativeTimeSet = timeDesc?.set ?? null;
export const nativeTimeGet = timeDesc?.get ?? null;

/** Install the anti-cheat property override (skipped on YouTube). */
export function applyAntiCheat() {
    if (isYouTube || !nativeSet || !nativeGet) return;
    Object.defineProperty(HTMLMediaElement.prototype, 'playbackRate', {
        get: function ()  { return 1.0; },
        set: function ()  { try { nativeSet.call(this, state.desiredSpeed); } catch (e) {} },
        configurable: true,
    });
}
