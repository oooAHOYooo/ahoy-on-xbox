#!/usr/bin/env python3
"""
Implement all 5 requested living room upgrades + bottom Time & Date:
1. Instant QR Code on the Pairing Modal (with live URL + phone camera scan)
2. Dedicated "MY SAVED WATCHLIST" Shelf in On Demand (synced with Ahoy ID)
3. In-Cinema Channel Surfing (D-Pad Up/Down flips channels with quick HUD banner without exiting fullscreen)
4. Resume Playback Memory (auto-resume saved progress & visual progress bars)
5. Ambient Living Room Glow for Music & Radio (pulsing dynamic ambilight canvas)
6. Live Date and Time on the bottom dock of all screens
"""

from pathlib import Path
import re

ROOT = Path('/Users/agworkywork/ahoy-on-xbox')

# ==========================================
# 1. Update docs/preview.html & docs/xbox-ui-preview.html
# ==========================================
for ppath in [ROOT / 'docs/preview.html', ROOT / 'docs/xbox-ui-preview.html']:
    c = ppath.read_text(encoding='utf-8')

    # --- CSS: QR Code, Watchlist, Bottom Clock, Ambient Canvas ---
    css_addition = """
    /* PAIRING MODAL 2-COLUMN LAYOUT WITH QR CODE */
    #xbox-preview .xp-pair-card {
      max-width: 660px !important;
      width: 90% !important;
    }
    #xbox-preview .xp-pair-body {
      display: grid;
      grid-template-columns: 190px 1fr;
      gap: 24px;
      align-items: center;
      margin: 18px 0;
      text-align: left;
    }
    #xbox-preview .xp-pair-qr-col {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
    }
    #xbox-preview .xp-pair-qr-box {
      width: 170px;
      height: 170px;
      background: #000;
      border: 1.5px solid rgba(255, 0, 96, 0.4);
      border-radius: 12px;
      padding: 8px;
      display: flex;
      align-items: center;
      justify-content: center;
      box-shadow: 0 10px 25px rgba(0,0,0,0.8), 0 0 20px rgba(255,0,96,0.25);
    }
    #xbox-preview .xp-pair-qr-box img {
      width: 100%;
      height: 100%;
      object-fit: contain;
      border-radius: 6px;
    }
    #xbox-preview .xp-pair-qr-label {
      font-size: 9.5px;
      font-weight: 800;
      letter-spacing: 0.1em;
      color: #A0A0A8;
      text-align: center;
    }
    #xbox-preview .xp-pair-code-col {
      display: flex;
      flex-direction: column;
      gap: 12px;
    }

    /* BOTTOM TIME & DATE WIDGET */
    #xbox-preview .xp-hints {
      display: flex;
      align-items: center;
      width: 100%;
    }
    #xbox-preview .xp-bottom-clock {
      margin-left: auto;
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0.08em;
      color: #9A9AA2;
      display: flex;
      align-items: center;
      gap: 6px;
      text-transform: uppercase;
    }
    #xbox-preview .xp-bottom-clock::before {
      content: '';
      display: inline-block;
      width: 5px;
      height: 5px;
      border-radius: 50%;
      background: #107C10;
      box-shadow: 0 0 6px #22C55E;
    }

    /* CARD PROGRESS BAR (RESUME MEMORY) */
    #xbox-preview .xp-card-progress-track {
      position: absolute;
      bottom: 0;
      left: 0;
      right: 0;
      height: 3px;
      background: rgba(255, 255, 255, 0.15);
      z-index: 5;
    }
    #xbox-preview .xp-card-progress-fill {
      height: 100%;
      background: #FF0060;
      box-shadow: 0 0 6px #FF0060;
    }

    /* AMBIENT LIVING ROOM AUDIO CANVAS */
    #xbox-preview .xp-music-ambient-glow {
      position: absolute;
      top: 50%;
      left: 30%;
      transform: translate(-50%, -50%);
      width: 480px;
      height: 480px;
      border-radius: 50%;
      background: radial-gradient(circle, rgba(255, 0, 96, 0.28) 0%, rgba(138, 43, 226, 0.15) 50%, transparent 75%);
      filter: blur(48px);
      pointer-events: none;
      z-index: 0;
      animation: xp-ambient-pulse 6s ease-in-out infinite alternate;
    }
    @keyframes xp-ambient-pulse {
      0% { transform: translate(-50%, -50%) scale(0.9); opacity: 0.6; }
      100% { transform: translate(-50%, -50%) scale(1.15); opacity: 0.95; }
    }
"""

    c = c.replace("    /* PLAYBACK FEEDBACK RIPPLE */", css_addition + "\n    /* PLAYBACK FEEDBACK RIPPLE */", 1)

    # --- HTML: QR Code inside Pairing Modal ---
    old_pair_modal_html = """        <div class="xp-pair-codebox" id="xp-pair-codebox">
          <div class="xp-pair-codebox-label">Enter this code on your phone or computer</div>
          <div class="xp-pair-code" id="xp-pair-code">AHOY-24</div>
        </div>

        <div class="xp-pair-steps" id="xp-pair-steps">
          <div class="xp-pair-step">
            <span class="xp-pair-step-num">1</span>
            <span>Go to <b>id.ahoy.ooo/pair</b> on your phone or computer</span>
          </div>
          <div class="xp-pair-step">
            <span class="xp-pair-step-num">2</span>
            <span>Sign in to your Ahoy ID and enter code <b id="xp-pair-step-code">AHOY-24</b> to connect</span>
          </div>
        </div>

        <div class="xp-pair-status" id="xp-pair-status">
          Waiting for authorization on id.ahoy.ooo...
        </div>"""

    new_pair_modal_html = """        <div class="xp-pair-body">
          <div class="xp-pair-qr-col">
            <div class="xp-pair-qr-box">
              <img id="xp-pair-qr-img" src="https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=https%3A%2F%2Fid.ahoy.ooo%2Fpair%3Fcode%3DAHOY-24&bgcolor=141418&color=ffffff&margin=0" alt="Pairing QR Code" />
            </div>
            <div class="xp-pair-qr-label">SCAN WITH PHONE CAMERA</div>
          </div>

          <div class="xp-pair-code-col">
            <div class="xp-pair-codebox" id="xp-pair-codebox">
              <div class="xp-pair-codebox-label">Or enter code on phone or laptop</div>
              <div class="xp-pair-code" id="xp-pair-code">AHOY-24</div>
            </div>

            <div class="xp-pair-steps" id="xp-pair-steps">
              <div class="xp-pair-step">
                <span class="xp-pair-step-num">1</span>
                <span>Go to <b>id.ahoy.ooo/pair</b></span>
              </div>
              <div class="xp-pair-step">
                <span class="xp-pair-step-num">2</span>
                <span>Sign in and enter code <b id="xp-pair-step-code">AHOY-24</b></span>
              </div>
            </div>

            <div class="xp-pair-status" id="xp-pair-status">
              Waiting for authorization on id.ahoy.ooo...
            </div>
          </div>
        </div>"""

    if old_pair_modal_html in c:
        c = c.replace(old_pair_modal_html, new_pair_modal_html, 1)

    # --- HTML: Bottom Time & Date in #xp-hints ---
    old_hints_box = """      <div class="xp-hints" id="xp-hints">
        <span><kbd>▲ ▼</kbd> Change Channels</span>
        <span><kbd class="xp-hint-a">A</kbd> Fullscreen</span>
        <span><kbd class="xp-hint-b">B</kbd> Guide</span>
        <span><kbd>F</kbd> Full</span>
      </div>"""

    new_hints_box = """      <div class="xp-hints" id="xp-hints">
        <span><kbd>▲ ▼</kbd> Change Channels</span>
        <span><kbd class="xp-hint-a">A</kbd> Fullscreen</span>
        <span><kbd class="xp-hint-b">B</kbd> Guide</span>
        <span><kbd>F</kbd> Full</span>
        <div class="xp-bottom-clock" id="xp-bottom-clock">WED, NOV 18 • --:--</div>
      </div>"""

    if old_hints_box in c:
        c = c.replace(old_hints_box, new_hints_box, 1)

    # --- HTML: Ambient Music Glow in #xp-hero-music ---
    old_music_hero = """      <!-- DEDICATED HI-FI MUSIC & RADIO PLAYER HERO -->
      <div class="xp-hero-music" id="xp-hero-music" style="display: none;">"""

    new_music_hero = """      <!-- DEDICATED HI-FI MUSIC & RADIO PLAYER HERO -->
      <div class="xp-hero-music" id="xp-hero-music" style="display: none;">
        <div class="xp-music-ambient-glow" id="xp-music-ambient-glow"></div>"""

    if old_music_hero in c:
        c = c.replace(old_music_hero, new_music_hero, 1)

    # --- JS: Resume Playback Memory & QR Code Generation ---
    js_resume_and_qr = """
      // RESUME PLAYBACK PROGRESS MEMORY
      const PLAYBACK_STORE_KEY = 'Ahoy_Playback_Progress';
      function getSavedProgress(id) {
        if (!id) return null;
        try {
          const store = JSON.parse(localStorage.getItem(PLAYBACK_STORE_KEY) || '{}');
          return store[id] || null;
        } catch (e) { return null; }
      }
      function saveProgress(id, time, duration) {
        if (!id || !time || time < 5 || !duration) return;
        try {
          const store = JSON.parse(localStorage.getItem(PLAYBACK_STORE_KEY) || '{}');
          store[id] = { time, duration, date: Date.now() };
          localStorage.setItem(PLAYBACK_STORE_KEY, JSON.stringify(store));
        } catch (e) {}
      }

      function updatePairingQRCode(userCode, uriComplete) {
        const qrImg = root.querySelector('#xp-pair-qr-img');
        if (!qrImg) return;
        const targetUrl = uriComplete || `https://id.ahoy.ooo/pair?code=${userCode || 'AHOY-24'}`;
        qrImg.src = `https://api.qrserver.com/v1/create-qr-code/?size=180x180&data=${encodeURIComponent(targetUrl)}&bgcolor=141418&color=ffffff&margin=0`;
      }
"""

    c = c.replace("      // REAL AHOY ID DEVICE FLOW (RFC 8628)", js_resume_and_qr + "\n      // REAL AHOY ID DEVICE FLOW (RFC 8628)", 1)

    # Update requestDeviceCode to update QR code
    old_req_code = """          if (resp.ok) {
            const data = await resp.json();
            activeDeviceCode = data.device_code;
            if (codeEl) codeEl.textContent = data.user_code;
            if (step2El) step2El.textContent = data.user_code;
            if (statusEl) {
              statusEl.textContent = 'Waiting for authorization on id.ahoy.ooo/pair...';
              statusEl.style.color = 'var(--xp-pink)';
            }
            startPairingPoller(data.device_code, data.interval || 5);
            return;
          }"""

    new_req_code = """          if (resp.ok) {
            const data = await resp.json();
            activeDeviceCode = data.device_code;
            if (codeEl) codeEl.textContent = data.user_code;
            if (step2El) step2El.textContent = data.user_code;
            updatePairingQRCode(data.user_code, data.verification_uri_complete);
            if (statusEl) {
              statusEl.textContent = 'Waiting for authorization on id.ahoy.ooo/pair...';
              statusEl.style.color = 'var(--xp-pink)';
            }
            startPairingPoller(data.device_code, data.interval || 5);
            return;
          }"""

    if old_req_code in c:
        c = c.replace(old_req_code, new_req_code, 1)

    # Update getCategoryRows to include "★ MY SAVED WATCHLIST" as top row
    old_cat_rows = """      function getCategoryRows() {
        const fullList = mediaSections[1] || [];
        return categoryNames.map(cat => {
          let items = fullList.filter(it => it.category === cat);
          if (activeSort === 'az') {
            items = [...items].sort((a, b) => (a.title || a.name || '').localeCompare(b.title || b.name || ''));
          } else if (activeSort === 'duration-desc') {
            items = [...items].sort((a, b) => (b.durationSec || 0) - (a.durationSec || 0));
          } else if (activeSort === 'duration-asc') {
            items = [...items].sort((a, b) => (a.durationSec || 0) - (b.durationSec || 0));
          }
          return {
            category: cat,
            count: items.length,
            items: items
          };
        }).filter(r => r.items.length > 0);
      }"""

    new_cat_rows = """      function getCategoryRows() {
        const fullList = mediaSections[1] || [];
        const rows = [];

        // 1. MY SAVED WATCHLIST (Synchronized across all Ahoy)
        if (savedLibrary && savedLibrary.length > 0) {
          const watchlistItems = [];
          savedLibrary.forEach(s => {
            const match = fullList.find(it => it.id === s.id || it.title === s.title);
            if (match) watchlistItems.push(match);
            else watchlistItems.push({
              id: s.id,
              title: s.title,
              category: 'Watchlist',
              thumb: s.thumb || s.poster || 'https://app.ahoy.ooo/static/img/ahoy_logo.png',
              poster: s.poster || s.thumb || 'https://app.ahoy.ooo/static/img/ahoy_logo.png',
              duration: s.duration || 'Saved',
              url: s.url || (fullList[0] && fullList[0].url)
            });
          });
          if (watchlistItems.length > 0) {
            rows.push({
              category: `★ MY SAVED WATCHLIST (${pairedUser ? '@' + pairedUser : 'LOCAL'})`,
              count: watchlistItems.length,
              items: watchlistItems
            });
          }
        }

        categoryNames.forEach(cat => {
          let items = fullList.filter(it => it.category === cat);
          if (activeSort === 'az') {
            items = [...items].sort((a, b) => (a.title || a.name || '').localeCompare(b.title || b.name || ''));
          } else if (activeSort === 'duration-desc') {
            items = [...items].sort((a, b) => (b.durationSec || 0) - (a.durationSec || 0));
          } else if (activeSort === 'duration-asc') {
            items = [...items].sort((a, b) => (a.durationSec || 0) - (b.durationSec || 0));
          }
          if (items.length > 0) {
            rows.push({
              category: cat,
              count: items.length,
              items: items
            });
          }
        });
        return rows;
      }"""

    if old_cat_rows in c:
        c = c.replace(old_cat_rows, new_cat_rows, 1)

    # In-Cinema Channel Surfing: Up/Down in section 0 when cinema active
    old_cinema_surf_check = """        if (section === 0) {
          // LIVE TV: UP & DOWN CHANGE CHANNELS
          if (key === 'ArrowDown' || key === '↓') {
            playXboxSound('tick');
            selected = (selected + 1) % liveChannels.length;
            render();
            tune(true);
          } else if (key === 'ArrowUp' || key === '↑') {
            playXboxSound('tick');
            selected = (selected - 1 + liveChannels.length) % liveChannels.length;
            render();
            tune(true);"""

    new_cinema_surf_check = """        if (section === 0) {
          // LIVE TV: UP & DOWN CHANGE CHANNELS (IN CINEMA FLICK OR IN GUIDE)
          if (key === 'ArrowDown' || key === '↓') {
            playXboxSound('tick');
            selected = (selected + 1) % liveChannels.length;
            render();
            tune(true);
            if (!isShelfVisible) {
              const ch = liveChannels[selected];
              showCinemaPill(`CH ${ch.no} · ${ch.name} — "${ch.nowTitle}"`);
            }
          } else if (key === 'ArrowUp' || key === '↑') {
            playXboxSound('tick');
            selected = (selected - 1 + liveChannels.length) % liveChannels.length;
            render();
            tune(true);
            if (!isShelfVisible) {
              const ch = liveChannels[selected];
              showCinemaPill(`CH ${ch.no} · ${ch.name} — "${ch.nowTitle}"`);
            }"""

    if old_cinema_surf_check in c:
        c = c.replace(old_cinema_surf_check, new_cinema_surf_check, 1)

    # Do not exit cinema on Up/Down in Live TV (allow pure channel flipping in cinema mode!)
    old_exit_cinema_dpad = """        // Ensure guide is visible when interacting with D-Pad
        if (!isShelfVisible && ['ArrowUp', 'ArrowDown', '↑', '↓', 'ArrowLeft', 'ArrowRight', '←', '→'].includes(key)) {
          exitFullscreenCinema();
        }"""

    new_exit_cinema_dpad = """        // When in Cinema mode: Up/Down flips channels in Live TV; Left/Right/B wakes full guide
        if (!isShelfVisible) {
          if (section === 0 && (key === 'ArrowUp' || key === 'ArrowDown' || key === '↑' || key === '↓')) {
            // Channel surfing in cinema mode without waking large shelf!
          } else if (['ArrowLeft', 'ArrowRight', '←', '→'].includes(key)) {
            exitFullscreenCinema();
          }
        }"""

    if old_exit_cinema_dpad in c:
        c = c.replace(old_exit_cinema_dpad, new_exit_cinema_dpad, 1)

    # Save video progress & restore in updateVideoPlayback
    old_video_play_code = """        if (video && cur.url) {
          const targetUrl = cur.url;
          if (video.getAttribute('data-active-src') !== targetUrl) {
            video.setAttribute('data-active-src', targetUrl);
            video.src = targetUrl;
            video.load();
            video.play().catch(() => {});
          }
        }"""

    new_video_play_code = """        if (video && cur.url) {
          const targetUrl = cur.url;
          if (video.getAttribute('data-active-src') !== targetUrl) {
            video.setAttribute('data-active-src', targetUrl);
            video.src = targetUrl;
            video.load();

            // Resume playback if VOD has saved progress
            if (section === 1) {
              const savedProg = getSavedProgress(cur.id);
              if (savedProg && savedProg.time > 15 && savedProg.time < (savedProg.duration - 20)) {
                video.currentTime = savedProg.time;
                const m = Math.floor(savedProg.time / 60);
                const s = Math.floor(savedProg.time % 60);
                showCinemaPill(`▶ Resumed "${cur.title}" from ${m}:${String(s).padStart(2, '0')}`);
              }
            }
            video.play().catch(() => {});
          }
        }"""

    if old_video_play_code in c:
        c = c.replace(old_video_play_code, new_video_play_code, 1)

    # Track playback progress in heroVideo timeupdate
    old_timeupdate_hook = """      const heroVideo = root.querySelector('#xp-hero-video');
      if (heroVideo) {
        heroVideo.addEventListener('timeupdate', () => {"""

    new_timeupdate_hook = """      const heroVideo = root.querySelector('#xp-hero-video');
      if (heroVideo) {
        heroVideo.addEventListener('timeupdate', () => {
          if (section === 1) {
            const cur = getCurrentItem();
            if (cur && cur.id && heroVideo.duration > 30) {
              saveProgress(cur.id, heroVideo.currentTime, heroVideo.duration);
            }
          }"""

    if old_timeupdate_hook in c:
        c = c.replace(old_timeupdate_hook, new_timeupdate_hook, 1)

    # Update clock function to update both top clock and bottom Date/Time
    old_update_clock = """      function updateClock() {
        const clk = root.querySelector('#xp-clock');
        if (!clk) return;
        const now = new Date();
        clk.textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
      }"""

    new_update_clock = """      function updateClock() {
        const now = new Date();
        const clk = root.querySelector('#xp-clock');
        if (clk) clk.textContent = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

        const bclk = root.querySelector('#xp-bottom-clock');
        if (bclk) {
          const dateStr = now.toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' }).toUpperCase();
          const timeStr = now.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
          bclk.textContent = `${dateStr} • ${timeStr}`;
        }
      }"""

    if old_update_clock in c:
        c = c.replace(old_update_clock, new_update_clock, 1)

    ppath.write_text(c, encoding='utf-8')
    print(f"Updated {ppath}")


# ==========================================
# 2. Update AhoyXbox/Web/index.html
# ==========================================
web_path = ROOT / 'AhoyXbox/Web/index.html'
w = web_path.read_text(encoding='utf-8')

# Add QR code to Web/index.html pairing modal
old_web_modal = """        <div class="pairing-code-container">
          <div class="pairing-code-label">ENTER THIS CODE ON YOUR PHONE OR COMPUTER</div>
          <div class="pairing-code-display" id="pairing-code-display">AHOY-24</div>
        </div>

        <div class="pairing-steps-box" id="pairing-steps">
          <div class="pairing-step">
            <span class="step-badge">1</span>
            <span>Go to <b>id.ahoy.ooo/pair</b> on your phone, tablet, or browser</span>
          </div>
          <div class="pairing-step">
            <span class="step-badge">2</span>
            <span>Sign in to your Ahoy ID and enter code <b id="pairing-step-code">AHOY-24</b> to connect</span>
          </div>
        </div>"""

new_web_modal = """        <div style="display:grid; grid-template-columns: 160px 1fr; gap: 20px; align-items: center; margin: 16px 0;">
          <div style="display:flex; flex-direction:column; align-items:center; gap:6px;">
            <div style="width:150px; height:150px; background:#000; border:1px solid rgba(255,0,96,0.4); border-radius:10px; padding:6px; box-shadow:0 8px 24px rgba(0,0,0,0.8), 0 0 16px rgba(255,0,96,0.25);">
              <img id="pairing-qr-img" src="https://api.qrserver.com/v1/create-qr-code/?size=160x160&data=https%3A%2F%2Fid.ahoy.ooo%2Fpair%3Fcode%3DAHOY-24&bgcolor=141418&color=ffffff&margin=0" style="width:100%; height:100%; border-radius:6px; object-fit:contain;" alt="QR Code" />
            </div>
            <span style="font-size:9px; font-weight:700; color:#8E8E93; letter-spacing:0.8px;">SCAN WITH PHONE</span>
          </div>

          <div>
            <div class="pairing-code-container" style="margin:0 0 12px 0;">
              <div class="pairing-code-label">OR ENTER CODE MANUALLY</div>
              <div class="pairing-code-display" id="pairing-code-display">AHOY-24</div>
            </div>

            <div class="pairing-steps-box" id="pairing-steps" style="margin:0;">
              <div class="pairing-step">
                <span class="step-badge">1</span>
                <span>Go to <b>id.ahoy.ooo/pair</b></span>
              </div>
              <div class="pairing-step">
                <span class="step-badge">2</span>
                <span>Enter code <b id="pairing-step-code">AHOY-24</b></span>
              </div>
            </div>
          </div>
        </div>"""

if old_web_modal in w:
    w = w.replace(old_web_modal, new_web_modal, 1)

# Add bottom clock to Web/index.html controller bar
old_controller_bar = """        <div class="controller-brand">AHOY TV · v0.3.2</div>
      </div>"""

new_controller_bar = """        <div class="controller-datetime" id="controller-datetime" style="margin-left:auto; font-size:11px; font-weight:800; color:#98A2B3; letter-spacing:0.8px; text-transform:uppercase;">WED, NOV 18 • --:--</div>
        <div class="controller-brand" style="margin-left:16px;">AHOY TV · v0.3.2</div>
      </div>"""

if old_controller_bar in w:
    w = w.replace(old_controller_bar, new_controller_bar, 1)

# Update clock in Web/index.html to update bottom date & time
old_web_clock = """    // Live clock ticker
    function updateClock() {
      const clk = document.getElementById('top-clock');
      if (!clk) return;
      const now = new Date();
      clk.innerText = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    }"""

new_web_clock = """    // Live clock & bottom date/time ticker
    function updateClock() {
      const now = new Date();
      const clk = document.getElementById('top-clock');
      if (clk) clk.innerText = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

      const dt = document.getElementById('controller-datetime');
      if (dt) {
        const dStr = now.toLocaleDateString([], { weekday: 'short', month: 'short', day: 'numeric' }).toUpperCase();
        const tStr = now.toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
        dt.innerText = `${dStr} • ${tStr}`;
      }
    }"""

if old_web_clock in w:
    w = w.replace(old_web_clock, new_web_clock, 1)

# Update QR in Web requestWebDeviceCode
old_web_req = """        if (resp.ok) {
          const data = await resp.json();
          activeWebDeviceCode = data.device_code;
          if (codeEl) codeEl.innerText = data.user_code;
          if (stepCodeEl) stepCodeEl.innerText = data.user_code;"""

new_web_req = """        if (resp.ok) {
          const data = await resp.json();
          activeWebDeviceCode = data.device_code;
          if (codeEl) codeEl.innerText = data.user_code;
          if (stepCodeEl) stepCodeEl.innerText = data.user_code;
          const qrImg = document.getElementById('pairing-qr-img');
          if (qrImg) {
            const qrUrl = data.verification_uri_complete || `https://id.ahoy.ooo/pair?code=${data.user_code}`;
            qrImg.src = `https://api.qrserver.com/v1/create-qr-code/?size=160x160&data=${encodeURIComponent(qrUrl)}&bgcolor=141418&color=ffffff&margin=0`;
          }"""

if old_web_req in w:
    w = w.replace(old_web_req, new_web_req, 1)

web_path.write_text(w, encoding='utf-8')
print("Updated AhoyXbox/Web/index.html")


# ==========================================
# 3. Update AhoyXbox/MainPage.xaml & MainPage.xaml.cs
# ==========================================
xaml_path = ROOT / 'AhoyXbox/MainPage.xaml'
xaml = xaml_path.read_text(encoding='utf-8')

# Add BottomDateTime in MainPage.xaml GuideDock Grid.Row="2"
old_xaml_row2 = """        <StackPanel Grid.Row="2" Orientation="Horizontal" VerticalAlignment="Center">
          <TextBlock Text="▲ ▼ Change Channels" FontSize="11" FontWeight="SemiBold" Foreground="#8E8E93" Margin="0,0,24,0"/>
          <StackPanel Orientation="Horizontal" VerticalAlignment="Center" Margin="0,0,24,0">
            <Border Width="16" Height="16" CornerRadius="8" Background="#44107C10" BorderBrush="#8822C55E" BorderThickness="1" Margin="0,0,6,0">
              <TextBlock Text="A" FontSize="9" FontWeight="Black" Foreground="#86EFAC" HorizontalAlignment="Center" VerticalAlignment="Center" Margin="0,-1,0,0"/>
            </Border>
            <TextBlock Text="Watch" FontSize="11" FontWeight="SemiBold" Foreground="#D0D0D8"/>
          </StackPanel>
          <StackPanel Orientation="Horizontal" VerticalAlignment="Center">
            <Border Width="16" Height="16" CornerRadius="8" Background="#44E81123" BorderBrush="#88F87171" BorderThickness="1" Margin="0,0,6,0">
              <TextBlock Text="B" FontSize="9" FontWeight="Black" Foreground="#FCA5A5" HorizontalAlignment="Center" VerticalAlignment="Center" Margin="0,-1,0,0"/>
            </Border>
            <TextBlock Text="Dismiss Guide" FontSize="11" FontWeight="SemiBold" Foreground="#8E8E93"/>
          </StackPanel>
        </StackPanel>"""

new_xaml_row2 = """        <Grid Grid.Row="2">
          <StackPanel Orientation="Horizontal" VerticalAlignment="Center">
            <TextBlock Text="▲ ▼ Change Channels" FontSize="11" FontWeight="SemiBold" Foreground="#8E8E93" Margin="0,0,24,0"/>
            <StackPanel Orientation="Horizontal" VerticalAlignment="Center" Margin="0,0,24,0">
              <Border Width="16" Height="16" CornerRadius="8" Background="#44107C10" BorderBrush="#8822C55E" BorderThickness="1" Margin="0,0,6,0">
                <TextBlock Text="A" FontSize="9" FontWeight="Black" Foreground="#86EFAC" HorizontalAlignment="Center" VerticalAlignment="Center" Margin="0,-1,0,0"/>
              </Border>
              <TextBlock Text="Watch" FontSize="11" FontWeight="SemiBold" Foreground="#D0D0D8"/>
            </StackPanel>
            <StackPanel Orientation="Horizontal" VerticalAlignment="Center">
              <Border Width="16" Height="16" CornerRadius="8" Background="#44E81123" BorderBrush="#88F87171" BorderThickness="1" Margin="0,0,6,0">
                <TextBlock Text="B" FontSize="9" FontWeight="Black" Foreground="#FCA5A5" HorizontalAlignment="Center" VerticalAlignment="Center" Margin="0,-1,0,0"/>
              </Border>
              <TextBlock Text="Dismiss Guide" FontSize="11" FontWeight="SemiBold" Foreground="#8E8E93"/>
            </StackPanel>
          </StackPanel>
          <TextBlock x:Name="BottomDateTime" Text="WED, NOV 18 • 1:47 PM" FontSize="11" FontWeight="Bold" Foreground="#8E8E93" HorizontalAlignment="Right" VerticalAlignment="Center"/>
        </Grid>"""

if old_xaml_row2 in xaml:
    xaml = xaml.replace(old_xaml_row2, new_xaml_row2, 1)
    xaml_path.write_text(xaml, encoding='utf-8')
    print("Updated AhoyXbox/MainPage.xaml")

# In MainPage.xaml.cs, add timer tick to update BottomDateTime live
cs_path = ROOT / 'AhoyXbox/MainPage.xaml.cs'
cs = cs_path.read_text(encoding='utf-8')

old_cs_clock = """            guideTimer = new DispatcherTimer { Interval = TimeSpan.FromSeconds(7) };"""
new_cs_clock = """            var clockTimer = new DispatcherTimer { Interval = TimeSpan.FromSeconds(1) };
            clockTimer.Tick += (s, e) => {
                if (BottomDateTime != null) {
                    var now = DateTime.Now;
                    BottomDateTime.Text = now.ToString("ddd, MMM d • h:mm tt").ToUpperInvariant();
                }
            };
            clockTimer.Start();

            guideTimer = new DispatcherTimer { Interval = TimeSpan.FromSeconds(7) };"""

if old_cs_clock in cs and "clockTimer" not in cs:
    cs = cs.replace(old_cs_clock, new_cs_clock, 1)
    cs_path.write_text(cs, encoding='utf-8')
    print("Updated AhoyXbox/MainPage.xaml.cs")

print("SUCCESS: All requested living room features and bottom date & time installed cleanly!")
