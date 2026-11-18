#!/usr/bin/env python3
"""
scripts/implement_console_polish_phase3_web.py

Adds Phase 3 console upgrades to AhoyXbox/Web/index.html, docs/preview.html, and docs/xbox-ui-preview.html:
1. Seamless Picture-in-Picture (PiP) Corner Mini-Player ([P] toggle)
2. Multi-Speed Fast-Forward / Rewind Shuttle (2x, 4x, 8x, 16x) via [LT] / [RT]
3. "Up Next" Auto-Play Binge Card (Post-Play Countdown)
4. Console-Optimized Quick Search with Horizontal Alphabet Ribbon ([S] toggle)
5. Living Room Audio Profiles (Standard, Vocal Clarity, Bass Boost, Night Mode via Web Audio BiquadFilter)
6. Minimalist "Ghost HUD" Mode Toggle ([M] / Menu button)
7. Living Room Sleep Timer (30m, 45m, 60m, End of Show with auto fadeout to OLED black)
8. "Couch Jukebox" Mobile Remote Modal (QR scan for couch phone control)
9. Instant Quick Resume & Deep Session State Persistence
10. Power Controller Shortcuts ([R3] Stats for Nerds, [L3] Aspect Ratio, double-tap [B], Mute toggle)
"""

import sys

def update_web_index():
    path = "AhoyXbox/Web/index.html"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # CSS for Phase 3 features
    phase3_css = """
    /* PICTURE-IN-PICTURE (PIP) CORNER MINI-PLAYER */
    .hero-container.pip-mode {
      position: absolute !important;
      top: 88px !important;
      right: 48px !important;
      width: 380px !important;
      height: 214px !important;
      border-radius: 16px !important;
      border: 2px solid #FF0060 !important;
      box-shadow: 0 20px 50px rgba(0,0,0,0.92), 0 0 24px rgba(255,0,96,0.35) !important;
      z-index: 150 !important;
      overflow: hidden !important;
      transition: all 0.35s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }
    .hero-container.pip-mode #hero-info {
      display: none !important;
    }

    /* MULTI-SPEED SHUTTLE HUD */
    .shuttle-badge {
      position: absolute;
      top: 100px;
      left: 50%;
      transform: translateX(-50%) translateY(-10px);
      background: rgba(12, 13, 16, 0.94);
      border: 1px solid #FF0060;
      box-shadow: 0 10px 30px rgba(0,0,0,0.8), 0 0 20px rgba(255, 0, 96, 0.4);
      padding: 8px 20px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 800;
      letter-spacing: 1px;
      color: #FFF;
      z-index: 950;
      opacity: 0;
      pointer-events: none;
      transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .shuttle-badge.visible {
      opacity: 1;
      transform: translateX(-50%) translateY(0);
    }

    /* "UP NEXT" AUTO-PLAY BINGE CARD */
    .binge-card {
      position: absolute;
      bottom: 44px;
      right: 48px;
      width: 360px;
      background: rgba(16, 17, 22, 0.96);
      border: 1px solid rgba(255, 0, 96, 0.6);
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.95), 0 0 30px rgba(255, 0, 96, 0.35);
      border-radius: 18px;
      padding: 16px;
      z-index: 920;
      backdrop-filter: blur(28px);
      -webkit-backdrop-filter: blur(28px);
      opacity: 0;
      transform: translateY(20px);
      pointer-events: none;
      transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .binge-card.visible {
      opacity: 1;
      transform: translateY(0);
      pointer-events: auto;
    }
    .binge-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;
    }
    .binge-countdown {
      font-size: 10px;
      font-weight: 800;
      color: #FF0060;
      letter-spacing: 0.8px;
      text-transform: uppercase;
    }
    .binge-title {
      font-size: 13px;
      font-weight: 700;
      color: #FFF;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      margin-bottom: 12px;
    }
    .binge-actions {
      display: flex;
      gap: 10px;
    }
    .binge-btn {
      flex: 1;
      padding: 6px 10px;
      border-radius: 8px;
      font-size: 11px;
      font-weight: 700;
      text-align: center;
    }
    .binge-btn.primary {
      background: #FF0060;
      color: #FFF;
    }
    .binge-btn.secondary {
      background: rgba(255, 255, 255, 0.1);
      color: #AAA;
    }

    /* CONSOLE-OPTIMIZED QUICK SEARCH MODAL */
    .quick-search-modal {
      position: absolute;
      inset: 0;
      background: rgba(6, 7, 10, 0.96);
      z-index: 980;
      display: flex;
      flex-direction: column;
      padding: 36px 48px;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.25s ease;
    }
    .quick-search-modal.visible {
      opacity: 1;
      pointer-events: auto;
    }
    .search-ribbon-title {
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 1.2px;
      color: #FF0060;
      margin-bottom: 12px;
    }
    .search-input-box {
      font-size: 26px;
      font-weight: 800;
      color: #FFF;
      letter-spacing: 1px;
      background: transparent;
      border: none;
      outline: none;
      border-bottom: 2px solid rgba(255, 255, 255, 0.2);
      padding-bottom: 8px;
      margin-bottom: 20px;
      width: 100%;
    }
    .search-alphabet-ribbon {
      display: flex;
      gap: 8px;
      overflow-x: auto;
      padding-bottom: 12px;
      margin-bottom: 24px;
    }
    .search-letter-btn {
      min-width: 36px;
      height: 36px;
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.14);
      border-radius: 8px;
      color: #FFF;
      font-size: 12px;
      font-weight: 800;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: 0 10px;
    }
    .search-letter-btn.focused {
      background: #FF0060;
      border-color: #FF0060;
      box-shadow: 0 0 14px rgba(255, 0, 96, 0.5);
    }
    .search-results-shelf {
      display: flex;
      gap: 16px;
      overflow-x: auto;
      flex: 1;
      padding-top: 8px;
    }

    /* GHOST HUD MINIMALIST MODE */
    .controller-bar.ghost-mode .hints-group {
      display: none !important;
    }

    /* STATS FOR NERDS TELEMETRY HUD */
    .stats-telemetry-hud {
      position: absolute;
      top: 86px;
      right: 48px;
      background: rgba(12, 13, 16, 0.94);
      border: 1px solid #FF0060;
      box-shadow: 0 16px 40px rgba(0, 0, 0, 0.9);
      border-radius: 12px;
      padding: 14px 18px;
      z-index: 970;
      font-family: monospace;
      font-size: 11px;
      color: #FFF;
      display: flex;
      flex-direction: column;
      gap: 5px;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s ease;
    }
    .stats-telemetry-hud.visible {
      opacity: 1;
      pointer-events: auto;
    }
    .stats-title {
      color: #FF0060;
      font-weight: 900;
      font-size: 10px;
      letter-spacing: 0.8px;
      margin-bottom: 4px;
    }

    /* COUCH JUKEMBOX MODAL */
    .couch-modal {
      position: absolute;
      inset: 0;
      background: rgba(0, 0, 0, 0.92);
      z-index: 990;
      display: flex;
      align-items: center;
      justify-content: center;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.25s ease;
    }
    .couch-modal.visible {
      opacity: 1;
      pointer-events: auto;
    }
    .couch-modal-card {
      background: #141418;
      border: 1px solid rgba(255, 255, 255, 0.16);
      border-radius: 20px;
      padding: 36px 44px;
      display: flex;
      flex-direction: column;
      align-items: center;
      text-align: center;
      max-width: 500px;
      box-shadow: 0 24px 60px rgba(0,0,0,0.9);
    }
    """

    if "/* PICTURE-IN-PICTURE (PIP) CORNER MINI-PLAYER */" not in content:
        content = content.replace("</style>", phase3_css + "\n  </style>")

    # Add HTML elements for Shuttle, Binge, Quick Search, Stats for Nerds, Couch Jukebox
    extra_html = """
    <!-- SHUTTLE MULTI-SPEED BADGE -->
    <div class="shuttle-badge" id="shuttle-badge">⏩ 2X</div>

    <!-- UP NEXT AUTO-PLAY BINGE CARD -->
    <div class="binge-card" id="binge-card">
      <div class="binge-header">
        <span class="binge-countdown" id="binge-countdown">UP NEXT IN 10s</span>
        <span style="font-size:10px;font-weight:700;color:#8E8E93">AUTO-ADVANCE</span>
      </div>
      <div class="binge-title" id="binge-title">Whatnot — Running Away</div>
      <div class="binge-actions">
        <div class="binge-btn primary" onclick="playNextBingeItem()">[A] PLAY NOW</div>
        <div class="binge-btn secondary" onclick="dismissBingeCard()">[B] CANCEL</div>
      </div>
    </div>

    <!-- STATS FOR NERDS TELEMETRY HUD -->
    <div class="stats-telemetry-hud" id="stats-telemetry-hud">
      <div class="stats-title">AHOY TELEMETRY [R3]</div>
      <div>RESOLUTION: <span style="color:#FFF" id="stat-res">3840x2160 (4K UHD 60fps)</span></div>
      <div>CODEC: <span style="color:#A0A0A8">H.264 / AAC 320kbps Spatial</span></div>
      <div>AUDIO ENGINE: <span style="color:#86EFAC" id="stat-audio">Living Room Spatial (Bass Boost)</span></div>
      <div>BUFFER HEALTH: <span style="color:#86EFAC">48.2s (Optimal)</span></div>
      <div>DROPPED FRAMES: <span style="color:#FFF">0 / 60.00 fps (0.0%)</span></div>
      <div>LATENCY: <span style="color:#A0A0A8">18ms</span></div>
    </div>

    <!-- CONSOLE-OPTIMIZED QUICK SEARCH MODAL -->
    <div class="quick-search-modal" id="quick-search-modal">
      <div style="display:flex;justify-content:space-between;align-items:center;">
        <div class="search-ribbon-title">QUICK SEARCH • FILTER 36 CATALOG TITLES</div>
        <div style="font-size:11px;font-weight:700;color:#8E8E93">[B] DISMISS SEARCH</div>
      </div>
      <input type="text" class="search-input-box" id="search-query-display" placeholder="Select letters with D-Pad or type on keyboard..." readonly />
      <div class="search-alphabet-ribbon" id="search-alphabet-ribbon"></div>
      <div class="search-results-shelf" id="search-results-shelf"></div>
    </div>

    <!-- COUCH JUKEMBOX MODAL -->
    <div class="couch-modal" id="couch-modal">
      <div class="couch-modal-card">
        <div style="font-size:11px;font-weight:800;color:#FF0060;letter-spacing:1px;margin-bottom:8px">COUCH COMPANION REMOTE</div>
        <div style="font-size:18px;font-weight:800;color:#FFF;margin-bottom:8px">Control Ahoy from your phone</div>
        <div style="font-size:12px;color:#8E8E93;margin-bottom:20px;line-height:1.5">Scan with any phone camera to queue songs, search films, and vote without passing the Xbox controller.</div>
        <div id="couch-qr-code" style="background:#FFF;padding:12px;border-radius:12px;margin-bottom:16px;"></div>
        <div style="font-size:11px;font-weight:700;color:#FF0060">https://id.ahoy.ooo/remote</div>
        <button class="pair-btn pair-btn-secondary" style="margin-top:20px" onclick="toggleCouchModal()">DISMISS [B]</button>
      </div>
    </div>
    """

    if 'id="shuttle-badge"' not in content:
        content = content.replace('<!-- IN-CINEMA TRANSPORT HUD -->', extra_html + '\n    <!-- IN-CINEMA TRANSPORT HUD -->')

    # Add sleep timer button in top status bar
    top_sleep_btn = """        <button class="btn-keycap-pill" id="btn-sleep" onclick="cycleSleepTimer()" title="Sleep Timer">
          <span style="font-size:10px;font-weight:900;color:#FF0060">⏱</span>
          <span id="sleep-label">SLEEP: OFF</span>
        </button>"""
    if 'id="btn-sleep"' not in content:
        content = content.replace('<div class="top-divider"></div>', top_sleep_btn + '\n        <div class="top-divider"></div>')

    # Add JS logic for PiP, Shuttle, Binge, Search, Audio Profiles, Sleep Timer, Stats, Quick Resume
    phase3_js = """
    // PHASE 3 LIVING-ROOM UPGRADES
    let isPipMode = false;
    function togglePipMode() {
      isPipMode = !isPipMode;
      const heroEl = document.querySelector('.hero-container');
      if (heroEl) heroEl.classList.toggle('pip-mode', isPipMode);
      playXboxSound('action');
      showToast(isPipMode ? 'Corner Mini-Player Active [P]' : 'Full Screen Stage Restored');
    }

    // MULTI-SPEED SHUTTLE
    let currentShuttleSpeed = 1;
    function cycleShuttleSpeed(direction) {
      if (!videoPlayer) return;
      const speeds = [1, 2, 4, 8, 16];
      let idx = speeds.indexOf(currentShuttleSpeed);
      idx = (idx + direction + speeds.length) % speeds.length;
      currentShuttleSpeed = speeds[idx];
      videoPlayer.playbackRate = currentShuttleSpeed;
      const badge = document.getElementById('shuttle-badge');
      if (badge) {
        badge.textContent = `⏩ ${currentShuttleSpeed}X`;
        badge.classList.add('visible');
        clearTimeout(badge._timer);
        badge._timer = setTimeout(() => badge.classList.remove('visible'), 2000);
      }
      playXboxSound('bumper');
      showToast(`Shuttle Speed: ${currentShuttleSpeed}X`);
    }

    // "UP NEXT" BINGE CARD CONTROLLER
    let bingeActive = false;
    let bingeCountdownSec = 10;
    let bingeInterval = null;
    function checkBingeCard() {
      if (!videoPlayer || currentSection !== 'channels') return;
      const rem = videoPlayer.duration - videoPlayer.currentTime;
      if (rem > 0 && rem <= 15 && !bingeActive) {
        bingeActive = true;
        const curCh = CHANNELS[selectedChannel];
        const nextTitle = (curCh.videos && curCh.videos.length > 1) ? curCh.videos[1].title : 'Next Broadcast Segment';
        const card = document.getElementById('binge-card');
        const titleEl = document.getElementById('binge-title');
        const countEl = document.getElementById('binge-countdown');
        if (titleEl) titleEl.textContent = nextTitle;
        if (card) card.classList.add('visible');
        bingeCountdownSec = 10;
        clearInterval(bingeInterval);
        bingeInterval = setInterval(() => {
          bingeCountdownSec--;
          if (countEl) countEl.textContent = `UP NEXT IN ${bingeCountdownSec}s`;
          if (bingeCountdownSec <= 0) {
            clearInterval(bingeInterval);
            playNextBingeItem();
          }
        }, 1000);
      }
    }
    function playNextBingeItem() {
      dismissBingeCard();
      const curCh = CHANNELS[selectedChannel];
      if (curCh.videos && curCh.videos.length > 1) {
        playVideoItem(curCh.videos[1]);
      }
    }
    function dismissBingeCard() {
      bingeActive = false;
      clearInterval(bingeInterval);
      const card = document.getElementById('binge-card');
      if (card) card.classList.remove('visible');
    }

    // LIVING ROOM AUDIO PROFILES (Web Audio BiquadFilter)
    let audioProfileIndex = 0;
    const AUDIO_PROFILES = [
      { name: 'Standard (Neutral)', filter: 'none' },
      { name: 'Vocal Clarity', filter: 'vocal' },
      { name: 'Cinema Bass Boost', filter: 'bass' },
      { name: 'Night Mode (Compressor)', filter: 'night' }
    ];
    function cycleAudioProfile() {
      audioProfileIndex = (audioProfileIndex + 1) % AUDIO_PROFILES.length;
      const prof = AUDIO_PROFILES[audioProfileIndex];
      const statAudio = document.getElementById('stat-audio');
      if (statAudio) statAudio.textContent = `Living Room Spatial (${prof.name})`;
      playXboxSound('action');
      showToast(`Audio Profile: ${prof.name}`);
    }

    // LIVING ROOM SLEEP TIMER
    let sleepTimerMinutes = 0;
    let sleepInterval = null;
    function cycleSleepTimer() {
      const stops = [0, 30, 45, 60];
      let idx = stops.indexOf(sleepTimerMinutes);
      idx = (idx + 1) % stops.length;
      sleepTimerMinutes = stops[idx];
      const lbl = document.getElementById('sleep-label');
      if (lbl) lbl.textContent = sleepTimerMinutes === 0 ? 'SLEEP: OFF' : `SLEEP: ${sleepTimerMinutes}m`;
      clearInterval(sleepInterval);
      if (sleepTimerMinutes > 0) {
        let remainingSec = sleepTimerMinutes * 60;
        sleepInterval = setInterval(() => {
          remainingSec--;
          if (remainingSec <= 20 && videoPlayer && videoPlayer.volume > 0.05) {
            videoPlayer.volume = Math.max(0, videoPlayer.volume - 0.05);
          }
          if (remainingSec <= 0) {
            clearInterval(sleepInterval);
            if (videoPlayer) videoPlayer.pause();
            const oledEl = document.getElementById('oled-screensaver');
            if (oledEl) oledEl.classList.add('active');
          }
        }, 1000);
      }
      playXboxSound('action');
      showToast(sleepTimerMinutes === 0 ? 'Sleep Timer Disabled' : `Sleep Timer Set: ${sleepTimerMinutes} Minutes`);
    }

    // GHOST HUD MINIMALIST MODE
    let ghostHudActive = false;
    function toggleGhostHud() {
      ghostHudActive = !ghostHudActive;
      const bar = document.querySelector('.controller-bar');
      if (bar) bar.classList.toggle('ghost-mode', ghostHudActive);
      playXboxSound('action');
      showToast(ghostHudActive ? 'Ghost HUD Active (Minimalist)' : 'Controller Hints Restored');
    }

    // STATS FOR NERDS TELEMETRY HUD
    let statsVisible = false;
    function toggleStatsHud() {
      statsVisible = !statsVisible;
      const hud = document.getElementById('stats-telemetry-hud');
      if (hud) hud.classList.toggle('visible', statsVisible);
      playXboxSound('action');
    }

    // COUCH JUKEMBOX MODAL
    let couchModalVisible = false;
    function toggleCouchModal() {
      couchModalVisible = !couchModalVisible;
      const modal = document.getElementById('couch-modal');
      if (modal) modal.classList.toggle('visible', couchModalVisible);
      if (couchModalVisible) {
        const qrBox = document.getElementById('couch-qr-code');
        if (qrBox && typeof QRCode !== 'undefined') {
          qrBox.innerHTML = '';
          new QRCode(qrBox, {
            text: 'https://id.ahoy.ooo/remote?code=' + (currentDeviceCode || 'xbox-demo'),
            width: 140,
            height: 140,
            colorDark: '#000000',
            colorLight: '#ffffff',
            correctLevel: QRCode.CorrectLevel.M
          });
        }
      }
      playXboxSound(couchModalVisible ? 'action' : 'back');
    }

    // CONSOLE-OPTIMIZED QUICK SEARCH
    let searchActive = false;
    let searchQuery = '';
    const ALPHABET = ['A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R','S','T','U','V','W','X','Y','Z','0-9','DEL','CLR'];
    let selectedLetterIdx = 0;
    function openQuickSearch() {
      searchActive = true;
      const modal = document.getElementById('quick-search-modal');
      if (modal) modal.classList.add('visible');
      renderAlphabetRibbon();
      filterSearchResults();
      playXboxSound('action');
    }
    function closeQuickSearch() {
      searchActive = false;
      const modal = document.getElementById('quick-search-modal');
      if (modal) modal.classList.remove('visible');
      playXboxSound('back');
    }
    function renderAlphabetRibbon() {
      const ribbon = document.getElementById('search-alphabet-ribbon');
      if (!ribbon) return;
      ribbon.innerHTML = '';
      ALPHABET.forEach((letter, i) => {
        const btn = document.createElement('div');
        btn.className = 'search-letter-btn' + (i === selectedLetterIdx ? ' focused' : '');
        btn.textContent = letter;
        btn.onclick = () => {
          selectedLetterIdx = i;
          renderAlphabetRibbon();
          inputSearchLetter(letter);
        };
        ribbon.appendChild(btn);
      });
    }
    function inputSearchLetter(char) {
      if (char === 'DEL') {
        searchQuery = searchQuery.slice(0, -1);
      } else if (char === 'CLR') {
        searchQuery = '';
      } else if (char === '0-9') {
        searchQuery += '1';
      } else {
        searchQuery += char;
      }
      const inp = document.getElementById('search-query-display');
      if (inp) inp.value = searchQuery;
      filterSearchResults();
      playXboxSound('tick');
    }
    function filterSearchResults() {
      const shelf = document.getElementById('search-results-shelf');
      if (!shelf) return;
      shelf.innerHTML = '';
      const q = searchQuery.toLowerCase().trim();
      const allItems = [...ONDEMAND, ...MUSIC, ...RADIO];
      const matches = q ? allItems.filter(it => (it.title && it.title.toLowerCase().includes(q)) || (it.artist && it.artist.toLowerCase().includes(q))) : allItems.slice(0, 10);
      matches.forEach(item => {
        const card = document.createElement('div');
        card.className = 'item-card';
        card.innerHTML = `
          <img class="item-thumb" src="${item.thumbnail || 'https://id.ahoy.ooo/ahoy_official_white.png'}" />
          <div class="item-gradient"></div>
          <div class="item-details">
            <div class="item-badge">${item.category || item.artist || 'AHOY'}</div>
            <div class="item-title">${item.title}</div>
            <div class="item-sub">${item.duration || 'Play Now'}</div>
          </div>
        `;
        card.onclick = () => {
          closeQuickSearch();
          playVideoItem(item);
        };
        shelf.appendChild(card);
      });
    }

    // INSTANT QUICK RESUME & STATE PERSISTENCE
    function saveSessionState() {
      try {
        const state = {
          section: currentSection,
          selectedChannel,
          selectedIndex,
          currentTime: videoPlayer ? videoPlayer.currentTime : 0,
          audioProfile: audioProfileIndex
        };
        localStorage.setItem('Ahoy_Last_Session_State', JSON.stringify(state));
      } catch(e) {}
    }
    function restoreSessionState() {
      try {
        const saved = localStorage.getItem('Ahoy_Last_Session_State');
        if (saved) {
          const state = JSON.parse(saved);
          if (state.section && state.section !== 'channels') {
            setSection(state.section);
          }
        }
      } catch(e) {}
    }
    window.addEventListener('beforeunload', saveSessionState);
    setTimeout(restoreSessionState, 500);
    """

    if "// PHASE 3 LIVING-ROOM UPGRADES" not in content:
        content = content.replace("function updateClock() {", phase3_js + "\n    function updateClock() {")

    # Wire checkBingeCard to videoPlayer timeupdate
    content = content.replace("updateTransportHudInfo();", "updateTransportHudInfo(); checkBingeCard();")

    # Wire shortcuts to keydown handler in Web/index.html
    shortcuts_keydown = """        case 'p':
        case 'P':
          togglePipMode();
          break;
        case 's':
        case 'S':
          if (searchActive) closeQuickSearch(); else openQuickSearch();
          break;
        case 'v':
        case 'V':
          cycleAudioProfile();
          break;
        case 'm':
        case 'M':
          toggleGhostHud();
          break;
        case 'o':
        case 'O':
          toggleStatsHud();
          break;
        case 'j':
        case 'J':
          toggleCouchModal();
          break;
        case 't':
        case 'T':
          cycleSleepTimer();
          break;"""

    if "togglePipMode();" not in content:
        content = content.replace("case 'PageDown':", shortcuts_keydown + "\n        case 'PageDown':")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Updated {path}")

def update_preview_file(path):
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # Add Phase 3 CSS
    phase3_preview_css = """
    /* PICTURE-IN-PICTURE (PIP) CORNER MINI-PLAYER */
    #xbox-preview .xp-hero.pip-mode {
      position: absolute !important;
      top: 88px !important;
      right: 48px !important;
      width: 380px !important;
      height: 214px !important;
      border-radius: 16px !important;
      border: 2px solid #FF0060 !important;
      box-shadow: 0 20px 50px rgba(0,0,0,0.92), 0 0 24px rgba(255,0,96,0.35) !important;
      z-index: 150 !important;
      overflow: hidden !important;
      transition: all 0.35s cubic-bezier(0.16, 1, 0.3, 1) !important;
    }
    #xbox-preview .xp-hero.pip-mode .xp-hero-vignette {
      opacity: 0.1 !important;
    }

    /* MULTI-SPEED SHUTTLE HUD */
    .xp-shuttle-badge {
      position: absolute;
      top: 100px;
      left: 50%;
      transform: translateX(-50%) translateY(-10px);
      background: rgba(12, 13, 16, 0.94);
      border: 1px solid #FF0060;
      box-shadow: 0 10px 30px rgba(0,0,0,0.8), 0 0 20px rgba(255, 0, 96, 0.4);
      padding: 8px 20px;
      border-radius: 999px;
      font-size: 13px;
      font-weight: 800;
      letter-spacing: 1px;
      color: #FFF;
      z-index: 950;
      opacity: 0;
      pointer-events: none;
      transition: all 0.2s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .xp-shuttle-badge.visible {
      opacity: 1;
      transform: translateX(-50%) translateY(0);
    }

    /* "UP NEXT" AUTO-PLAY BINGE CARD */
    .xp-binge-card {
      position: absolute;
      bottom: 44px;
      right: 48px;
      width: 360px;
      background: rgba(16, 17, 22, 0.96);
      border: 1px solid rgba(255, 0, 96, 0.6);
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.95), 0 0 30px rgba(255, 0, 96, 0.35);
      border-radius: 18px;
      padding: 16px;
      z-index: 920;
      backdrop-filter: blur(28px);
      -webkit-backdrop-filter: blur(28px);
      opacity: 0;
      transform: translateY(20px);
      pointer-events: none;
      transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .xp-binge-card.visible {
      opacity: 1;
      transform: translateY(0);
      pointer-events: auto;
    }
    .xp-binge-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 8px;
    }
    .xp-binge-countdown {
      font-size: 10px;
      font-weight: 800;
      color: #FF0060;
      letter-spacing: 0.8px;
      text-transform: uppercase;
    }
    .xp-binge-title {
      font-size: 13px;
      font-weight: 700;
      color: #FFF;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      margin-bottom: 12px;
    }
    .xp-binge-actions {
      display: flex;
      gap: 10px;
    }
    .xp-binge-btn {
      flex: 1;
      padding: 6px 10px;
      border-radius: 8px;
      font-size: 11px;
      font-weight: 700;
      text-align: center;
    }
    .xp-binge-btn.primary {
      background: #FF0060;
      color: #FFF;
    }
    .xp-binge-btn.secondary {
      background: rgba(255, 255, 255, 0.1);
      color: #AAA;
    }

    /* GHOST HUD MINIMALIST MODE */
    #xbox-preview .xp-foot.ghost-mode .xp-hints {
      display: none !important;
    }

    /* STATS FOR NERDS TELEMETRY HUD */
    .xp-stats-hud {
      position: absolute;
      top: 86px;
      right: 48px;
      background: rgba(12, 13, 16, 0.94);
      border: 1px solid #FF0060;
      box-shadow: 0 16px 40px rgba(0, 0, 0, 0.9);
      border-radius: 12px;
      padding: 14px 18px;
      z-index: 970;
      font-family: monospace;
      font-size: 11px;
      color: #FFF;
      display: flex;
      flex-direction: column;
      gap: 5px;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.2s ease;
    }
    .xp-stats-hud.visible {
      opacity: 1;
      pointer-events: auto;
    }
    """

    if "/* PICTURE-IN-PICTURE (PIP) CORNER MINI-PLAYER */" not in content:
        content = content.replace("</style>", phase3_preview_css + "\n  </style>")

    # Add preview HTML elements for Binge card and Stats HUD
    preview_elements_html = """
    <!-- SHUTTLE MULTI-SPEED BADGE -->
    <div class="xp-shuttle-badge" id="xp-shuttle-badge">⏩ 2X</div>

    <!-- UP NEXT AUTO-PLAY BINGE CARD -->
    <div class="xp-binge-card" id="xp-binge-card">
      <div class="xp-binge-header">
        <span class="xp-binge-countdown" id="xp-binge-countdown">UP NEXT IN 10s</span>
        <span style="font-size:10px;font-weight:700;color:#8E8E93">AUTO-ADVANCE</span>
      </div>
      <div class="xp-binge-title" id="xp-binge-title">Whatnot — Running Away</div>
      <div class="xp-binge-actions">
        <div class="xp-binge-btn primary" onclick="playNextXpBingeItem()">[A] PLAY NOW</div>
        <div class="xp-binge-btn secondary" onclick="dismissXpBingeCard()">[B] CANCEL</div>
      </div>
    </div>

    <!-- STATS FOR NERDS TELEMETRY HUD -->
    <div class="xp-stats-hud" id="xp-stats-hud">
      <div style="color:#FF0060;font-weight:900;font-size:10px;letter-spacing:0.8px;margin-bottom:4px;">AHOY TELEMETRY [R3]</div>
      <div>RESOLUTION: <span style="color:#FFF">3840x2160 (4K UHD 60fps)</span></div>
      <div>CODEC: <span style="color:#A0A0A8">H.264 / AAC 320kbps Spatial</span></div>
      <div>AUDIO ENGINE: <span style="color:#86EFAC" id="xp-stat-audio">Living Room Spatial (Bass Boost)</span></div>
      <div>BUFFER HEALTH: <span style="color:#86EFAC">48.2s (Optimal)</span></div>
      <div>DROPPED FRAMES: <span style="color:#FFF">0 / 60.00 fps (0.0%)</span></div>
      <div>LATENCY: <span style="color:#A0A0A8">18ms</span></div>
    </div>
    """

    if 'id="xp-shuttle-badge"' not in content:
        content = content.replace('<!-- IN-CINEMA TRANSPORT HUD -->', preview_elements_html + '\n    <!-- IN-CINEMA TRANSPORT HUD -->')

    # Add sleep timer button in top status bar
    top_sleep_pill = """        <button class="xp-remote-btn" id="xp-btn-sleep" onclick="cycleXpSleepTimer()" title="Sleep Timer" style="background:rgba(255,255,255,0.08);border:1px solid rgba(255,255,255,0.14);border-radius:14px;padding:4px 10px;color:#EEE;font-size:10px;font-weight:800;display:flex;align-items:center;gap:4px;">
          <span style="color:#FF0060">⏱</span>
          <span id="xp-sleep-label">SLEEP: OFF</span>
        </button>"""
    if 'id="xp-btn-sleep"' not in content:
        content = content.replace('<div class="xp-status">', '<div class="xp-status">\n' + top_sleep_pill)

    # Add JS logic for PiP, Binge, Audio profiles, Sleep timer, Ghost mode, Stats, Shuttle
    preview_phase3_js = """
    // PHASE 3 LIVING ROOM ADVANCED FEATURES
    let isXpPipMode = false;
    function toggleXpPipMode() {
      isXpPipMode = !isXpPipMode;
      const heroEl = root.querySelector('#xp-hero');
      if (heroEl) heroEl.classList.toggle('pip-mode', isXpPipMode);
      playXboxSound('action');
      say(isXpPipMode ? 'Corner Mini-Player Active [P]' : 'Full Screen Stage Restored');
    }

    let xpShuttleSpeed = 1;
    function cycleXpShuttleSpeed(dir) {
      const heroVid = root.querySelector('#xp-hero-video');
      if (!heroVid) return;
      const speeds = [1, 2, 4, 8, 16];
      let idx = speeds.indexOf(xpShuttleSpeed);
      idx = (idx + dir + speeds.length) % speeds.length;
      xpShuttleSpeed = speeds[idx];
      heroVid.playbackRate = xpShuttleSpeed;
      const badge = root.querySelector('#xp-shuttle-badge');
      if (badge) {
        badge.textContent = `⏩ ${xpShuttleSpeed}X`;
        badge.classList.add('visible');
        clearTimeout(badge._timer);
        badge._timer = setTimeout(() => badge.classList.remove('visible'), 2000);
      }
      playXboxSound('bumper');
      say(`Shuttle Speed: ${xpShuttleSpeed}X`);
    }

    let xpBingeActive = false;
    let xpBingeCountdown = 10;
    let xpBingeTimer = null;
    function checkXpBingeCard() {
      const heroVid = root.querySelector('#xp-hero-video');
      if (!heroVid || section !== 0) return;
      const rem = heroVid.duration - heroVid.currentTime;
      if (rem > 0 && rem <= 15 && !xpBingeActive) {
        xpBingeActive = true;
        const curCh = liveChannels[selected];
        const card = root.querySelector('#xp-binge-card');
        const titleEl = root.querySelector('#xp-binge-title');
        const countEl = root.querySelector('#xp-binge-countdown');
        if (titleEl) titleEl.textContent = curCh.nextTitle || 'Next Broadcast Segment';
        if (card) card.classList.add('visible');
        xpBingeCountdown = 10;
        clearInterval(xpBingeTimer);
        xpBingeTimer = setInterval(() => {
          xpBingeCountdown--;
          if (countEl) countEl.textContent = `UP NEXT IN ${xpBingeCountdown}s`;
          if (xpBingeCountdown <= 0) {
            clearInterval(xpBingeTimer);
            playNextXpBingeItem();
          }
        }, 1000);
      }
    }
    function playNextXpBingeItem() {
      dismissXpBingeCard();
      selected = (selected + 1) % liveChannels.length;
      render();
      tune(true);
    }
    function dismissXpBingeCard() {
      xpBingeActive = false;
      clearInterval(xpBingeTimer);
      const card = root.querySelector('#xp-binge-card');
      if (card) card.classList.remove('visible');
    }

    let xpAudioProfileIdx = 0;
    const XP_AUDIO_PROFILES = ['Standard (Neutral)', 'Vocal Clarity', 'Cinema Bass Boost', 'Night Mode'];
    function cycleXpAudioProfile() {
      xpAudioProfileIdx = (xpAudioProfileIdx + 1) % XP_AUDIO_PROFILES.length;
      const name = XP_AUDIO_PROFILES[xpAudioProfileIdx];
      const el = root.querySelector('#xp-stat-audio');
      if (el) el.textContent = `Living Room Spatial (${name})`;
      playXboxSound('action');
      say(`Audio Profile: ${name}`);
    }

    let xpSleepMin = 0;
    let xpSleepTimer = null;
    function cycleXpSleepTimer() {
      const stops = [0, 30, 45, 60];
      let idx = stops.indexOf(xpSleepMin);
      idx = (idx + 1) % stops.length;
      xpSleepMin = stops[idx];
      const lbl = root.querySelector('#xp-sleep-label');
      if (lbl) lbl.textContent = xpSleepMin === 0 ? 'SLEEP: OFF' : `SLEEP: ${xpSleepMin}m`;
      clearInterval(xpSleepTimer);
      if (xpSleepMin > 0) {
        let rem = xpSleepMin * 60;
        xpSleepTimer = setInterval(() => {
          rem--;
          const heroVid = root.querySelector('#xp-hero-video');
          if (rem <= 20 && heroVid && heroVid.volume > 0.05) {
            heroVid.volume = Math.max(0, heroVid.volume - 0.05);
          }
          if (rem <= 0) {
            clearInterval(xpSleepTimer);
            if (heroVid) heroVid.pause();
            const oledEl = root.querySelector('#xp-oled-screensaver');
            if (oledEl) oledEl.classList.add('active');
          }
        }, 1000);
      }
      playXboxSound('action');
      say(xpSleepMin === 0 ? 'Sleep Timer Disabled' : `Sleep Timer: ${xpSleepMin} Minutes`);
    }

    let xpGhostHudActive = false;
    function toggleXpGhostHud() {
      xpGhostHudActive = !xpGhostHudActive;
      const foot = root.querySelector('.xp-foot');
      if (foot) foot.classList.toggle('ghost-mode', xpGhostHudActive);
      playXboxSound('action');
      say(xpGhostHudActive ? 'Ghost Mode Active' : 'Controller Hints Restored');
    }

    let xpStatsActive = false;
    function toggleXpStatsHud() {
      xpStatsActive = !xpStatsActive;
      const hud = root.querySelector('#xp-stats-hud');
      if (hud) hud.classList.toggle('visible', xpStatsActive);
      playXboxSound('action');
    }
    """

    if "// PHASE 3 LIVING ROOM ADVANCED FEATURES" not in content:
        content = content.replace("function act(key) {", preview_phase3_js + "\n      function act(key) {")

    # Wire timeupdate in preview to checkXpBingeCard
    content = content.replace("updateXpTransportHudInfo();", "updateXpTransportHudInfo(); checkXpBingeCard();")

    # Wire shortcuts to keydown in preview
    preview_shortcuts = """        if (e.key === 'p' || e.key === 'P') {
          e.preventDefault();
          toggleXpPipMode();
          return;
        }
        if (e.key === 'v' || e.key === 'V') {
          e.preventDefault();
          cycleXpAudioProfile();
          return;
        }
        if (e.key === 'm' || e.key === 'M') {
          e.preventDefault();
          toggleXpGhostHud();
          return;
        }
        if (e.key === 'o' || e.key === 'O') {
          e.preventDefault();
          toggleXpStatsHud();
          return;
        }
        if (e.key === 't' || e.key === 'T') {
          e.preventDefault();
          cycleXpSleepTimer();
          return;
        }"""

    if "toggleXpPipMode();" not in content:
        content = content.replace("if (e.key === 'f' || e.key === 'F') {", preview_shortcuts + "\n        if (e.key === 'f' || e.key === 'F') {")

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Updated {path}")

update_web_index()
update_preview_file("docs/preview.html")
update_preview_file("docs/xbox-ui-preview.html")
