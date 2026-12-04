// loop.js — requestAnimationFrame loop that enforces speed at ~60fps.

import { state }          from './state.js';
import { enforceOnMedia, captureMedia, getAllMediaElements, reportVideoPresence } from './tracker.js';

let lastFullScan = 0;
let lastFrameTime = 0;

function quantumLoop(timestamp) {
    if (lastFrameTime === 0) lastFrameTime = timestamp;
    const dt = Math.min(timestamp - lastFrameTime, 100);
    lastFrameTime = timestamp;

    state.trackedMedia.forEach(m => enforceOnMedia(m, dt));

    // Full deep DOM + Shadow DOM scan once per second
    if (timestamp - lastFullScan > 1000) {
        lastFullScan = timestamp;
        getAllMediaElements().forEach(captureMedia);
        reportVideoPresence();
    }

    requestAnimationFrame(quantumLoop);
}

export function startQuantumLoop() {
    requestAnimationFrame(quantumLoop);
}
