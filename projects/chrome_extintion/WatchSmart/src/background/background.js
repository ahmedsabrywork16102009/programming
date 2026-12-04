// ============================================================
// WatchSmart v2.1 — Background Service Worker
//
// Responsibilities:
//   • Core service worker for the extension.
//   • Broadcast video commands to all frames in the tab
//     (vital for iframes like VdoCipher, YouTube embeds, Vimeo, etc.)
//   • Track which frames currently contain an active video element
//     so Spacebar play/pause works across cross-origin iframes.
// ============================================================

const tabVideoFrames = new Map(); // tabId -> Set<frameId>

chrome.runtime.onInstalled.addListener(() => {
    console.log('WatchSmart: Extension installed/updated.');
});

chrome.tabs.onRemoved.addListener((tabId) => {
    tabVideoFrames.delete(tabId);
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
    const tabId = sender.tab?.id;

    // Relay video commands (seek, toggle, etc.) to all frames in the tab
    if (message?.type === 'WATCHSMART_RELAY_CMD') {
        if (tabId != null) {
            chrome.tabs.sendMessage(tabId, {
                type: 'WATCHSMART_FRAME_CMD',
                id: message.id,
                command: message.command,
                value: message.value
            }).catch(() => {});
        }
        return;
    }

    // Track per-frame video presence and notify all frames in the tab on change
    if (message?.type === 'WATCHSMART_MEDIA_PRESENCE' && tabId != null) {
        const frameId = sender.frameId ?? 0;
        let frames = tabVideoFrames.get(tabId);
        if (!frames) {
            frames = new Set();
            tabVideoFrames.set(tabId, frames);
        }

        const prevAny = frames.size > 0;
        if (message.hasVideo) {
            frames.add(frameId);
        } else {
            frames.delete(frameId);
            if (frames.size === 0) tabVideoFrames.delete(tabId);
        }
        const nextAny = frames.size > 0;

        if (prevAny !== nextAny) {
            chrome.tabs.sendMessage(tabId, {
                type: 'WATCHSMART_TAB_HAS_VIDEO',
                hasVideo: nextAny
            }).catch(() => {});
        }
        return;
    }

    // Query current tab video state (used when a frame initializes)
    if (message?.type === 'WATCHSMART_QUERY_TAB_VIDEO' && tabId != null) {
        const frames = tabVideoFrames.get(tabId);
        sendResponse({ hasVideo: Boolean(frames && frames.size > 0) });
        return true;
    }
});
