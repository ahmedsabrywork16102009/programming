// bridge.js — Listen for speed updates & video commands from the ISOLATED world via postMessage.

import { state }                               from './state.js';
import { enforceOnMedia, getAllMediaElements } from './tracker.js';
import { showHUD }                             from './hud.js';
import { nativeTimeSet, nativeTimeGet }        from './anti-cheat.js';

// Cache to prevent duplicate execution of relayed commands
const processedCmds = new Set();

function markProcessed(id) {
    if (!id) return false;
    if (processedCmds.has(id)) return true;
    processedCmds.add(id);
    setTimeout(() => processedCmds.delete(id), 2000);
    return false;
}

function handleSpeedSync(data) {
    const newSpeed = parseFloat(data.speed) || 1.0;
    const isManual = !!data.isManual;

    if (Math.abs(newSpeed - state.desiredSpeed) > 0.001) {
        if (isManual && state.settings.showHud !== false) showHUD(newSpeed, null, null);
        state.desiredSpeed = newSpeed;
        state.trackedMedia.forEach(enforceOnMedia);
    }
}

function forwardToAllIframes(root, data) {
    const visited = new Set();

    function scan(node) {
        if (!node || visited.has(node)) return;
        visited.add(node);
        try {
            if (node.querySelectorAll) {
                node.querySelectorAll('iframe').forEach(ifr => {
                    try { ifr.contentWindow?.postMessage(data, '*'); } catch {}
                });
                node.querySelectorAll('*').forEach(el => {
                    if (el.shadowRoot) scan(el.shadowRoot);
                });
            }
        } catch {}
    }

    scan(root);
    if (state.shadowRoots) {
        for (const sr of state.shadowRoots) {
            scan(sr);
        }
    }
}

function seekElement(m, seconds) {
    try {
        const cur = (nativeTimeGet ? nativeTimeGet.call(m) : m.currentTime) || 0;
        const dur = (m.duration && !isNaN(m.duration) && m.duration > 0) ? m.duration : Infinity;
        const target = Math.max(0, Math.min(dur, cur + seconds));

        if (nativeTimeSet) {
            nativeTimeSet.call(m, target);
        } else {
            m.currentTime = target;
        }

        m.dispatchEvent(new Event('seeking'));
        m.dispatchEvent(new Event('timeupdate'));
        m.dispatchEvent(new Event('seeked'));
        return true;
    } catch (e) {
        console.debug('WatchSmart: seek failed', e);
        return false;
    }
}

function toggleElementPlayback(m) {
    try {
        if (m.paused) {
            m.play().catch(() => {});
        } else {
            m.pause();
        }
        return true;
    } catch (e) {
        console.debug('WatchSmart: togglePlayPause failed', e);
        return false;
    }
}

function getRankedActiveMedia() {
    const all = getAllMediaElements(document);
    for (const m of state.trackedMedia) {
        if (m && !all.includes(m)) all.push(m);
    }

    const active = all.filter(m =>
        m.isConnected && (m.readyState > 0 || m.currentSrc || m.srcObject)
    );

    active.sort((a, b) => {
        const aIsVid = a instanceof HTMLVideoElement || a.tagName === 'VIDEO';
        const bIsVid = b instanceof HTMLVideoElement || b.tagName === 'VIDEO';
        if (aIsVid !== bIsVid) return aIsVid ? -1 : 1;

        const aPlaying = !a.paused && a.currentTime > 0;
        const bPlaying = !b.paused && b.currentTime > 0;
        if (aPlaying !== bPlaying) return aPlaying ? -1 : 1;

        const aDur = isFinite(a.duration) && a.duration > 0 ? 1 : 0;
        const bDur = isFinite(b.duration) && b.duration > 0 ? 1 : 0;
        if (aDur !== bDur) return bDur - aDur;

        const ar = a.getBoundingClientRect();
        const br = b.getBoundingClientRect();
        return (br.width * br.height) - (ar.width * ar.height);
    });

    return active;
}

function handleVideoCommand(data) {
    const { id, command, value } = data;

    // Seek-step preset change — just show HUD
    if (command === 'hudSeekStep' && typeof value === 'number') {
        if (state.settings.showHud !== false) showHUD(null, value, null);
        return;
    }

    // Settings change feedback — always show HUD
    if (command === 'hudSetting' && typeof value === 'string') {
        showHUD(null, null, value);
        return;
    }

    // Deduplicate commands that were relayed across multiple channels
    if (id && markProcessed(id)) return;

    // 1. Forward directly to any child iframes in document or shadow roots
    forwardToAllIframes(document, data);

    // 2. Act on active media elements in this frame
    const mediaList = getRankedActiveMedia();
    const playingList = mediaList.filter(m => !m.paused);
    const targets = playingList.length > 0 ? playingList : (mediaList.length > 0 ? [mediaList[0]] : []);

    let handled = false;
    for (const m of targets) {
        if (command === 'seek' && typeof value === 'number') {
            if (seekElement(m, value)) handled = true;
        } else if (command === 'togglePlayPause') {
            if (toggleElementPlayback(m)) handled = true;
        }
    }

    // 3. Fallback: check custom elements like <vdocipher-player>
    if (!handled) {
        document.querySelectorAll('vdocipher-player').forEach(vp => {
            try {
                const v = vp.player?.video;
                if (!v) return;
                if (command === 'seek' && typeof value === 'number') {
                    const dur = v.duration || Infinity;
                    v.currentTime = Math.max(0, Math.min(dur, (v.currentTime || 0) + value));
                } else if (command === 'togglePlayPause') {
                    if (v.paused) v.play?.().catch?.(() => {});
                    else v.pause?.();
                }
            } catch {}
        });
    }
}

export function initBridge() {
    window.addEventListener('message', (event) => {
        const type = event.data?.type;
        if (type === 'WATCHSMART_SYNC') {
            handleSpeedSync(event.data);
        } else if (type === 'WATCHSMART_VIDEO_CMD') {
            handleVideoCommand(event.data);
        } else if (type === 'WATCHSMART_TOGGLE') {
            state.enabled = !!event.data.enabled;
        } else if (type === 'WATCHSMART_SETTINGS') {
            if (event.data.settings) {
                state.settings = { ...state.settings, ...event.data.settings };
            }
        }
    });
}
