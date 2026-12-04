// tracker.js — Track media elements (video + audio) and enforce desired playback speed.

import { state }                     from './state.js';
import { isYouTube, nativeSet, nativeGet } from './anti-cheat.js';
import { isAdPlaying }               from './ad-detect.js';
import { showHUD }                   from './hud.js';

let lastReportedVideo = null;

/** Recursively deep-scan a node and all open/closed shadow roots for media */
export function getAllMediaElements(root = document) {
    const results = new Set();

    function traverse(node) {
        if (!node) return;

        if (node instanceof HTMLMediaElement || node.tagName === 'VIDEO' || node.tagName === 'AUDIO') {
            results.add(node);
        }

        if (node.shadowRoot) {
            traverse(node.shadowRoot);
        }

        const children = node.children || node.childNodes;
        if (children) {
            for (let i = 0; i < children.length; i++) {
                traverse(children[i]);
            }
        }
    }

    try { traverse(root); } catch {}

    // Check tracked shadow roots (including closed shadow roots)
    if (state.shadowRoots) {
        for (const sr of state.shadowRoots) {
            try { traverse(sr); } catch {}
        }
    }

    return Array.from(results);
}

/** Notify isolated world if a connected video or custom video player exists in this frame. */
export function reportVideoPresence() {
    let hasVideo = false;
    for (const m of state.trackedMedia) {
        if (m.isConnected && (m instanceof HTMLVideoElement || m.tagName === 'VIDEO')) {
            hasVideo = true;
            break;
        }
    }
    if (!hasVideo) {
        try {
            hasVideo = Boolean(document.querySelector('video, vdocipher-player'));
        } catch {}
    }

    if (hasVideo !== lastReportedVideo) {
        lastReportedVideo = hasVideo;
        window.postMessage({ type: 'WATCHSMART_MEDIA_PRESENCE', hasVideo }, '*');
    }
}

export function enforceOnMedia(media) {
    if (!media || !state.enabled) return;
    try {
        const adDetected = isAdPlaying(media);
        const target = adDetected ? (state.settings.adSpeed || 16.0) : state.desiredSpeed;
        
        // 1. Enforce Speed
        const actual = isYouTube ? media.playbackRate : (nativeGet ? nativeGet.call(media) : media.playbackRate);
        if (Math.abs(actual - target) > 0.001) {
            if (isYouTube) {
                media.playbackRate = target;
            } else {
                nativeSet?.call(media, target);
            }
        }

        // 2. Smart Mute (Tab-local, only affects this media element)
        if (adDetected) {
            if (!media.muted) {
                media._wsMutedByAd = true;
                media.muted = true;
            }
        } else {
            if (media._wsMutedByAd) {
                media.muted = false;
                delete media._wsMutedByAd;
            }
        }
    } catch {}
}

export function captureMedia(media) {
    if (!media || state.trackedMedia.has(media)) return;
    state.trackedMedia.add(media);
    enforceOnMedia(media);
    reportVideoPresence();

    const onActive = () => {
        enforceOnMedia(media);
        reportVideoPresence();
        if (state.settings.showHud !== false) showHUD(state.desiredSpeed);
    };
    media.addEventListener('play',       onActive, true);
    media.addEventListener('playing',    onActive, true);
    media.addEventListener('loadeddata', onActive, true);
}

export { enforceOnMedia as enforceOnVideo, captureMedia as captureVideo };
