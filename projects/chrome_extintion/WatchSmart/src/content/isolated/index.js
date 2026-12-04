// index.js — Isolated world entry point. Boots all modules.

import { applyGlobalSpeed, isContextValid } from './core.js';
import { initStorage }                      from './storage.js';
import { initKeyboard }                     from './keyboard.js';
import { initWheel }                        from './wheel.js';
import { initModifierTracking, setLocalHasVideo, setTabHasVideo } from './modifiers.js';

// Bridge: receive speed updates & media presence from MAIN world
window.addEventListener('message', (event) => {
    const data = event.data;
    if (!data) return;

    if (data.type === 'WATCHSMART_MAIN_UPDATE') {
        const speed = parseFloat(data.speed);
        if (!isNaN(speed)) applyGlobalSpeed(speed);
    } else if (data.type === 'WATCHSMART_MEDIA_PRESENCE') {
        const hasVideo = Boolean(data.hasVideo);
        setLocalHasVideo(hasVideo);
        if (isContextValid()) {
            try {
                chrome.runtime.sendMessage({ type: 'WATCHSMART_MEDIA_PRESENCE', hasVideo }).catch?.(() => {});
            } catch {}
        }
    }
});

// Bridge: receive broadcast commands & tab video state from background service worker
if (isContextValid() && chrome.runtime?.onMessage) {
    chrome.runtime.onMessage.addListener((message) => {
        if (message?.type === 'WATCHSMART_FRAME_CMD') {
            window.postMessage({
                type: 'WATCHSMART_VIDEO_CMD',
                id: message.id,
                command: message.command,
                value: message.value,
                fromRelay: true
            }, '*');
        } else if (message?.type === 'WATCHSMART_TAB_HAS_VIDEO') {
            setTabHasVideo(Boolean(message.hasVideo));
        }
    });

    // Query initial tab video state in case an iframe already reported a video
    try {
        chrome.runtime.sendMessage({ type: 'WATCHSMART_QUERY_TAB_VIDEO' }, (res) => {
            if (chrome.runtime.lastError) return;
            if (res?.hasVideo) setTabHasVideo(true);
        });
    } catch {}
}

// Clear frame video presence if this frame unloads
window.addEventListener('pagehide', () => {
    setLocalHasVideo(false);
    if (isContextValid()) {
        try {
            chrome.runtime.sendMessage({ type: 'WATCHSMART_MEDIA_PRESENCE', hasVideo: false }).catch?.(() => {});
        } catch {}
    }
});

initModifierTracking();
initStorage();
initKeyboard();
initWheel();
