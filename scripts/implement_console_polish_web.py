#!/usr/bin/env python3
"""
scripts/implement_console_polish_web.py

Updates AhoyXbox/Web/index.html, docs/preview.html, and docs/xbox-ui-preview.html with:
1. Native Web Audio Spatial Synthesizer + Gamepad Haptic Rumble (dual-rumble actuator)
2. Shoulder Bumpers [LB] / [RB] Category Hopping + visual LB/RB cues
3. TV Safe Area & Overscan Inset (48px safe margins)
4. OLED Living Room Screen Saver & Dimmer (3-minute idle protection against pixel burn-in)
5. In-Cinema Transport HUD ([A] toggle, scrub bar with time/duration, [X] -15s, [Y] +15s, [CC] toggle)
6. Live EPG "Up Next" Progress Bar & Temporal Context on Channel Cards
7. Parallax Depth & Dynamic Neon Edge Lighting on Focused Cards
"""

import re
import sys

def update_web_index():
    path = "AhoyXbox/Web/index.html"
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add CSS for OLED screensaver, in-cinema transport HUD, TV safe areas, enhanced card glow & EPG bars
    extra_css = """
    /* TV SAFE MARGINS & OVERSCAN INSET (48px standard 10-foot TV safe zone) */
    .top-bar {
      padding: 0 max(48px, env(safe-area-inset-right)) !important;
    }
    .guide-dock {
      padding: 20px max(48px, env(safe-area-inset-right)) 16px max(48px, env(safe-area-inset-left)) !important;
    }
    .controller-bar {
      padding: 0 4px !important;
    }

    /* PARALLAX DEPTH & DYNAMIC NEON EDGE LIGHTING ON FOCUSED CARDS */
    .item-card.active, .item-card:hover, .item-card.focused {
      border-color: var(--ahoy-accent) !important;
      transform: translateY(-6px) scale(1.06) !important;
      box-shadow: 0 20px 48px rgba(0, 0, 0, 0.9), 0 0 26px rgba(255, 0, 96, 0.5), inset 0 0 0 2px #FF0060 !important;
      transition: transform 0.22s cubic-bezier(0.175, 0.885, 0.32, 1.275), box-shadow 0.22s ease-out !important;
      z-index: 10 !important;
    }

    /* LIVE EPG PROGRESS BAR & UP NEXT INFO ON CHANNEL CARDS */
    .epg-progress-track {
      width: 100%;
      height: 3px;
      background: rgba(255, 255, 255, 0.15);
      border-radius: 999px;
      overflow: hidden;
      margin: 6px 0 3px 0;
    }
    .epg-progress-fill {
      height: 100%;
      background: #FF0060;
      border-radius: 999px;
      transition: width 0.3s ease;
    }
    .epg-next-info {
      font-size: 9px;
      font-weight: 700;
      color: #8E8E93;
      letter-spacing: 0.3px;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      text-transform: uppercase;
    }

    /* IN-CINEMA TRANSPORT HUD */
    .cinema-transport-hud {
      position: absolute;
      bottom: 44px;
      left: 50%;
      transform: translateX(-50%) translateY(24px);
      width: min(840px, 92vw);
      background: rgba(12, 13, 16, 0.94);
      border: 1px solid rgba(255, 255, 255, 0.16);
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.9), 0 0 32px rgba(255, 0, 96, 0.28);
      backdrop-filter: blur(28px);
      -webkit-backdrop-filter: blur(28px);
      border-radius: 20px;
      padding: 16px 24px 14px;
      z-index: 900;
      display: flex;
      flex-direction: column;
      gap: 10px;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.25s ease, transform 0.25s var(--ease-apple);
    }
    .cinema-transport-hud.visible {
      opacity: 1;
      pointer-events: auto;
      transform: translateX(-50%) translateY(0);
    }
    .transport-info {
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .transport-badges {
      display: flex;
      gap: 8px;
    }
    .transport-badge-live {
      background: #FF0060;
      color: #FFF;
      font-size: 9px;
      font-weight: 800;
      padding: 2px 7px;
      border-radius: 4px;
      letter-spacing: 0.8px;
    }
    .transport-badge-quality {
      background: rgba(255, 255, 255, 0.12);
      color: #DDD;
      font-size: 9px;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 4px;
      letter-spacing: 0.5px;
    }
    .transport-title {
      font-size: 13px;
      font-weight: 700;
      color: #FFF;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 480px;
    }
    .transport-scrub-row {
      display: flex;
      align-items: center;
      gap: 14px;
    }
    .transport-time {
      font-size: 11px;
      font-weight: 700;
      color: #8E8E93;
      font-variant-numeric: tabular-nums;
      min-width: 38px;
    }
    .transport-bar {
      flex: 1;
      height: 6px;
      background: rgba(255, 255, 255, 0.15);
      border-radius: 999px;
      overflow: hidden;
      position: relative;
    }
    .transport-fill {
      height: 100%;
      background: linear-gradient(90deg, #FF0060, #FF4D90);
      border-radius: 999px;
      width: 0%;
      transition: width 0.15s linear;
    }
    .transport-controls {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 16px;
      padding-top: 4px;
    }
    .transport-btn {
      display: flex;
      align-items: center;
      gap: 7px;
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.12);
      padding: 6px 14px;
      border-radius: 12px;
      color: #EEE;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.4px;
    }
    .transport-btn.primary {
      background: #FF0060;
      border-color: #FF0060;
      color: #FFF;
      box-shadow: 0 4px 14px rgba(255, 0, 96, 0.4);
    }
    .kbd-chip {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 16px;
      height: 16px;
      border-radius: 8px;
      font-size: 9px;
      font-weight: 900;
      background: rgba(0, 0, 0, 0.4);
      color: #FFF;
    }
    .cc-chip {
      background: rgba(255, 255, 255, 0.2);
      padding: 1px 4px;
      border-radius: 3px;
      font-size: 8px;
      font-weight: 900;
      color: #FFF;
    }

    /* OLED LIVING ROOM SCREEN SAVER (BURN-IN PROTECTION) */
    .oled-screensaver {
      position: absolute;
      inset: 0;
      background: #000000;
      z-index: 99999;
      display: flex;
      align-items: center;
      justify-content: center;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.8s ease-in-out;
    }
    .oled-screensaver.active {
      opacity: 1;
      pointer-events: auto;
    }
    .oled-content {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 14px;
      animation: oledFloat 28s ease-in-out infinite alternate;
    }
    @keyframes oledFloat {
      0% { transform: translate(-60px, -45px) scale(0.96); opacity: 0.35; }
      50% { transform: translate(50px, 35px) scale(1); opacity: 0.55; }
      100% { transform: translate(-30px, 55px) scale(0.94); opacity: 0.3; }
    }
    .oled-logo {
      height: 48px;
      opacity: 0.7;
      filter: drop-shadow(0 0 16px rgba(255, 0, 96, 0.45));
    }
    .oled-title {
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0.16em;
      color: rgba(255, 255, 255, 0.45);
    }
    .oled-sub {
      font-size: 10px;
      font-weight: 600;
      letter-spacing: 0.08em;
      color: rgba(255, 255, 255, 0.25);
    }
    """

    if "/* TV SAFE MARGINS & OVERSCAN INSET" not in content:
        content = content.replace("</style>", extra_css + "\n  </style>")

    # 2. Add OLED screen saver & Cinema transport HUD HTML inside .app-container
    oled_html = """    <!-- IN-CINEMA TRANSPORT HUD -->
    <div class="cinema-transport-hud" id="cinema-transport-hud">
      <div class="transport-info">
        <div class="transport-badges">
          <span class="transport-badge-live" id="transport-badge-live">LIVE</span>
          <span class="transport-badge-quality">4K HDR</span>
        </div>
        <div class="transport-title" id="transport-title">Live Broadcast</div>
      </div>
      <div class="transport-scrub-row">
        <span class="transport-time" id="transport-cur">0:00</span>
        <div class="transport-bar">
          <div class="transport-fill" id="transport-fill"></div>
        </div>
        <span class="transport-time" id="transport-dur">LIVE</span>
      </div>
      <div class="transport-controls">
        <div class="transport-btn" id="transport-rew"><span class="kbd-chip" style="background:#0078D7">X</span> -15s</div>
        <div class="transport-btn primary" id="transport-play"><span class="kbd-chip" style="background:#107C10">A</span> PLAY / PAUSE</div>
        <div class="transport-btn" id="transport-fwd"><span class="kbd-chip" style="background:#FFB900;color:#000">Y</span> +15s</div>
        <div class="transport-btn" id="transport-cc"><span class="cc-chip">CC</span> CAPTIONS: ON</div>
      </div>
    </div>

    <!-- OLED LIVING ROOM SCREEN SAVER (BURN-IN PROTECTION) -->
    <div class="oled-screensaver" id="oled-screensaver">
      <div class="oled-content">
        <img class="oled-logo" src="data:image/png;base64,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" alt="Ahoy" />
        <div class="oled-title">AHOY LIVING ROOM AMBIENT</div>
        <div class="oled-sub">Press any controller button to wake</div>
      </div>
    </div>
    """

    if 'id="oled-screensaver"' not in content:
        content = content.replace('<!-- TOAST FEEDBACK -->', oled_html + '\n    <!-- TOAST FEEDBACK -->')

    # 3. Update bumper hints from [LT / RT] to [LB / RB] in top bar & controller bar
    content = content.replace("onclick=\"handleBtn('LT')\" title=\"Previous section [LT]\">LT</button>", "onclick=\"handleBtn('LB')\" title=\"Previous section [LB]\">LB</button>")
    content = content.replace("onclick=\"handleBtn('RT')\" title=\"Next section [RT]\">RT</button>", "onclick=\"handleBtn('RB')\" title=\"Next section [RB]\">RB</button>")
    content = content.replace("[LT / RT]</span> SECTIONS", "[LB / RB]</span> SECTIONS")

    # 4. Add Web Audio Spatial Synthesizer + Haptics in JavaScript
    sound_js = """
    // XBOX WEB AUDIO SPATIAL SYNTHESIZER & CONTROLLER HAPTICS
    let audioCtx = null;
    function playXboxSound(type) {
      try {
        const AudioContext = window.AudioContext || window.webkitAudioContext;
        if (!AudioContext) return;
        if (!audioCtx) audioCtx = new AudioContext();
        if (audioCtx.state === 'suspended') audioCtx.resume();
        const now = audioCtx.currentTime;
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.connect(gain);
        gain.connect(audioCtx.destination);

        if (type === 'tick') {
          osc.type = 'triangle';
          osc.frequency.setValueAtTime(880, now);
          osc.frequency.exponentialRampToValueAtTime(440, now + 0.04);
          gain.gain.setValueAtTime(0.08, now);
          gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.04);
          osc.start(now);
          osc.stop(now + 0.04);
        } else if (type === 'select') {
          osc.type = 'sine';
          osc.frequency.setValueAtTime(587.33, now);
          osc.frequency.exponentialRampToValueAtTime(880, now + 0.08);
          gain.gain.setValueAtTime(0.12, now);
          gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.08);
          osc.start(now);
          osc.stop(now + 0.08);
        } else if (type === 'back') {
          osc.type = 'sine';
          osc.frequency.setValueAtTime(440, now);
          osc.frequency.exponentialRampToValueAtTime(293.66, now + 0.09);
          gain.gain.setValueAtTime(0.10, now);
          gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.09);
          osc.start(now);
          osc.stop(now + 0.09);
        } else if (type === 'action') {
          osc.type = 'triangle';
          osc.frequency.setValueAtTime(659.25, now);
          osc.frequency.exponentialRampToValueAtTime(987.77, now + 0.1);
          gain.gain.setValueAtTime(0.11, now);
          gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.1);
          osc.start(now);
          osc.stop(now + 0.1);
        } else if (type === 'bumper') {
          osc.type = 'sine';
          osc.frequency.setValueAtTime(520, now);
          osc.frequency.exponentialRampToValueAtTime(660, now + 0.06);
          gain.gain.setValueAtTime(0.09, now);
          gain.gain.exponentialRampToValueAtTime(0.0001, now + 0.06);
          osc.start(now);
          osc.stop(now + 0.06);
        }
      } catch (e) {}
    }

    function triggerHaptic(intensity = 0.35, duration = 80) {
      try {
        const gamepads = navigator.getGamepads ? navigator.getGamepads() : [];
        for (const gp of gamepads) {
          if (gp && gp.vibrationActuator && gp.vibrationActuator.playEffect) {
            gp.vibrationActuator.playEffect('dual-rumble', {
              startDelay: 0,
              duration: duration,
              weakMagnitude: intensity,
              strongMagnitude: intensity * 0.7
            }).catch(() => {});
          }
        }
      } catch (e) {}
    }

    // OLED SCREEN SAVER IDLE CONTROLLER (3-minute timer)
    let lastActivityTime = Date.now();
    let oledActive = false;
    function resetOledTimer() {
      lastActivityTime = Date.now();
      if (oledActive) {
        oledActive = false;
        const oledEl = document.getElementById('oled-screensaver');
        if (oledEl) oledEl.classList.remove('active');
      }
    }
    setInterval(() => {
      if (!oledActive && Date.now() - lastActivityTime > 180000) {
        oledActive = true;
        const oledEl = document.getElementById('oled-screensaver');
        if (oledEl) oledEl.classList.add('active');
      }
    }, 2000);

    // CINEMA TRANSPORT HUD CONTROLLER
    let transportHudTimer = null;
    let isTransportHudVisible = false;
    function showCinemaTransportHud() {
      const hud = document.getElementById('cinema-transport-hud');
      if (!hud) return;
      isTransportHudVisible = true;
      hud.classList.add('visible');
      updateTransportHudInfo();
      clearTimeout(transportHudTimer);
      transportHudTimer = setTimeout(() => {
        hideCinemaTransportHud();
      }, 3500);
    }
    function hideCinemaTransportHud() {
      const hud = document.getElementById('cinema-transport-hud');
      if (hud) hud.classList.remove('visible');
      isTransportHudVisible = false;
    }
    function updateTransportHudInfo() {
      const titleEl = document.getElementById('transport-title');
      const curEl = document.getElementById('transport-cur');
      const durEl = document.getElementById('transport-dur');
      const fillEl = document.getElementById('transport-fill');
      const badgeLive = document.getElementById('transport-badge-live');
      if (!videoPlayer) return;

      if (currentSection === 'channels') {
        const ch = CHANNELS[selectedChannel];
        if (titleEl) titleEl.textContent = `CH ${ch.number} • ${ch.name} · ${ch.videos[0] ? ch.videos[0].title : ch.tagline}`;
        if (badgeLive) badgeLive.textContent = 'LIVE';
        if (curEl) curEl.textContent = 'LIVE';
        if (durEl) durEl.textContent = '1080p';
        if (fillEl) fillEl.style.width = '100%';
      } else {
        const item = currentSection === 'ondemand' ? ONDEMAND[selectedIndex] :
                     currentSection === 'music' ? MUSIC[selectedIndex] : RADIO[selectedIndex];
        if (titleEl && item) titleEl.textContent = `${item.title} — ${item.artist || item.host || 'Ahoy'}`;
        if (badgeLive) badgeLive.textContent = currentSection.toUpperCase();
        const cur = videoPlayer.currentTime || 0;
        const dur = videoPlayer.duration || 1;
        if (curEl) curEl.textContent = `${Math.floor(cur/60)}:${String(Math.floor(cur%60)).padStart(2,'0')}`;
        if (durEl) durEl.textContent = `${Math.floor(dur/60)}:${String(Math.floor(dur%60)).padStart(2,'0')}`;
        if (fillEl) fillEl.style.width = `${Math.min(100, (cur/dur)*100)}%`;
      }
    }
    """

    if "// XBOX WEB AUDIO SPATIAL SYNTHESIZER" not in content:
        content = content.replace("<script>", "<script>\n" + sound_js)

    # 5. Wire videoPlayer timeupdate to transport HUD
    timeupdate_patch = """
    videoPlayer.addEventListener('timeupdate', () => {
      if (isTransportHudVisible) {
        updateTransportHudInfo();
      }
    });
    """
    if "isTransportHudVisible" not in content:
        content = content.replace("function updateClock() {", timeupdate_patch + "\n    function updateClock() {")

    # 6. Update handleBtn in Web/index.html to include sounds, LB/RB bumper section switching, and Cinema Transport HUD
    old_handlebtn_start = "    function handleBtn(btn) {"
    new_handlebtn_start = """    function handleBtn(btn) {
      resetOledTimer();"""
    content = content.replace(old_handlebtn_start, new_handlebtn_start, 1)

    # Wire LB and RB to cycle sections
    old_bumpers_web = """        case 'LT':
        case 'RT':
          const secs = ['channels', 'ondemand', 'music', 'radio'];
          const delta = (btn === 'RT') ? 1 : secs.length - 1;
          const nextSec = secs[(secs.indexOf(currentSection) + delta) % secs.length];
          setSection(nextSec);
          showToast(`[${btn}] Section: ${nextSec.toUpperCase()}`);
          break;
        case 'LB':
          selectedChannel = (selectedChannel - 1 + CHANNELS.length) % CHANNELS.length;
          tuneChannel(selectedChannel);
          showToast(`[LB] Channel ${CHANNELS[selectedChannel].number} • ${CHANNELS[selectedChannel].name}`);
          break;
        case 'RB':
          selectedChannel = (selectedChannel + 1) % CHANNELS.length;
          tuneChannel(selectedChannel);
          showToast(`[RB] Channel ${CHANNELS[selectedChannel].number} • ${CHANNELS[selectedChannel].name}`);
          break;"""

    new_bumpers_web = """        case 'LB':
        case 'RB':
        case 'LT':
        case 'RT':
          playXboxSound('bumper');
          triggerHaptic(0.2, 50);
          const secs = ['channels', 'ondemand', 'music', 'radio'];
          const delta = (btn === 'RB' || btn === 'RT') ? 1 : secs.length - 1;
          const nextSec = secs[(secs.indexOf(currentSection) + delta) % secs.length];
          setSection(nextSec);
          showToast(`[${btn}] Section: ${nextSec.toUpperCase()}`);
          break;"""

    if old_bumpers_web in content:
        content = content.replace(old_bumpers_web, new_bumpers_web, 1)

    # Update [A] button to toggle transport HUD in cinema mode
    old_btn_a = """        case 'A':
          togglePlayback();
          showToast(`[A] PLAY / PAUSE TOGGLED`);
          break;"""

    new_btn_a = """        case 'A':
          playXboxSound('select');
          triggerHaptic(0.35, 70);
          if (!isDockVisible) {
            showCinemaTransportHud();
            togglePlayback();
          } else {
            togglePlayback();
          }
          showToast(`[A] PLAY / PAUSE`);
          break;"""

    if old_btn_a in content:
        content = content.replace(old_btn_a, new_btn_a, 1)

    # Update [B] button to dismiss cinema transport HUD first
    old_btn_b = """        case 'B':
          if (saveDrawerOpen) {
            toggleSaveDrawer();
            showToast(`[B] Library closed. (App stays open!)`);
          } else if (isPairingOpen) {
            closePairingOverlay();
            showToast(`[B] Pairing overlay dismissed. (App stays open!)`);
          } else if (scheduleOpen) {
            toggleSchedule();
            showToast(`[B] Schedule drawer closed. (App stays open!)`);
          } else {
            isDockVisible = !isDockVisible;
            guideDock.classList.toggle('hidden', !isDockVisible);
            const heroInfo = document.getElementById('hero-info');
            if (heroInfo) heroInfo.classList.toggle('hidden', !isDockVisible);
            showToast(isDockVisible ? `[B] Guide dock restored` : `[B] Fullscreen cinema active`);
          }
          break;"""

    new_btn_b = """        case 'B':
          playXboxSound('back');
          if (isTransportHudVisible) {
            hideCinemaTransportHud();
            break;
          }
          if (saveDrawerOpen) {
            toggleSaveDrawer();
            showToast(`[B] Library closed. (App stays open!)`);
          } else if (isPairingOpen) {
            closePairingOverlay();
            showToast(`[B] Pairing overlay dismissed. (App stays open!)`);
          } else if (scheduleOpen) {
            toggleSchedule();
            showToast(`[B] Schedule drawer closed. (App stays open!)`);
          } else {
            isDockVisible = !isDockVisible;
            guideDock.classList.toggle('hidden', !isDockVisible);
            const heroInfo = document.getElementById('hero-info');
            if (heroInfo) heroInfo.classList.toggle('hidden', !isDockVisible);
            showToast(isDockVisible ? `[B] Guide dock restored` : `[B] Fullscreen cinema active`);
          }
          break;"""

    if old_btn_b in content:
        content = content.replace(old_btn_b, new_btn_b, 1)

    # Update [X] and [Y] for -15s and +15s in cinema mode
    old_btn_x = """        case 'X':
          if (saveDrawerOpen) {
            toggleSave();
            showToast(`[X] Library updated`);
          } else {
            toggleSave();
            toggleSaveDrawer();
            showToast(`[X] AHOY Library & Pulse opened`);
          }
          break;"""

    new_btn_x = """        case 'X':
          playXboxSound('action');
          if (!isDockVisible && isTransportHudVisible) {
            if (videoPlayer) videoPlayer.currentTime = Math.max(0, videoPlayer.currentTime - 15);
            showCinemaTransportHud();
            showToast(`[X] Rewound 15s`);
            break;
          }
          if (saveDrawerOpen) {
            toggleSave();
            showToast(`[X] Library updated`);
          } else {
            toggleSave();
            toggleSaveDrawer();
            showToast(`[X] AHOY Library & Pulse opened`);
          }
          break;"""

    if old_btn_x in content:
        content = content.replace(old_btn_x, new_btn_x, 1)

    old_btn_y = """        case 'Y':
          if (isPairingOpen) {
            closePairingOverlay();
          } else {
            openPairingOverlay();
          }
          break;"""

    new_btn_y = """        case 'Y':
          playXboxSound('action');
          if (!isDockVisible && isTransportHudVisible) {
            if (videoPlayer) videoPlayer.currentTime = Math.min((videoPlayer.duration || 9999), videoPlayer.currentTime + 15);
            showCinemaTransportHud();
            showToast(`[Y] Skipped +15s`);
            break;
          }
          if (isPairingOpen) {
            closePairingOverlay();
          } else {
            openPairingOverlay();
          }
          break;"""

    if old_btn_y in content:
        content = content.replace(old_btn_y, new_btn_y, 1)

    # Add tick sound to D-Pad navigation
    old_dpad_up = "        case 'Up':"
    new_dpad_up = """        case 'Up':
          playXboxSound('tick');"""
    content = content.replace(old_dpad_up, new_dpad_up, 1)

    old_dpad_down = "        case 'Down':"
    new_dpad_down = """        case 'Down':
          playXboxSound('tick');"""
    content = content.replace(old_dpad_down, new_dpad_down, 1)

    old_dpad_left = "        case 'Left':"
    new_dpad_left = """        case 'Left':
          playXboxSound('tick');"""
    content = content.replace(old_dpad_left, new_dpad_left, 1)

    old_dpad_right = "        case 'Right':"
    new_dpad_right = """        case 'Right':
          playXboxSound('tick');"""
    content = content.replace(old_dpad_right, new_dpad_right, 1)

    # 7. Update renderShelf for channels to show EPG progress bar & Up Next
    old_ch_card_render = """          card.innerHTML = `
            <img class="item-thumb" src="${ch.thumb}" />
            <div class="item-gradient"></div>
            <div class="item-details">
              <div class="item-badge">CH ${ch.number}</div>
              <div class="item-title">${ch.name}</div>
              <div class="item-sub">${ch.tagline}</div>
            </div>
          `;"""

    new_ch_card_render = """          const nextShow = (ch.videos && ch.videos.length > 1) ? ch.videos[1].title : 'Auto-queue rotation';
          const epgPct = 65;
          card.innerHTML = `
            <img class="item-thumb" src="${ch.thumb}" />
            <div class="item-gradient"></div>
            <div class="item-details">
              <div class="item-badge">CH ${ch.number}</div>
              <div class="item-title">${ch.name}</div>
              <div class="item-sub">${ch.tagline}</div>
              <div class="epg-progress-track"><div class="epg-progress-fill" style="width: ${epgPct}%;"></div></div>
              <div class="epg-next-info">NEXT: ${nextShow}</div>
            </div>
          `;"""

    if old_ch_card_render in content:
        content = content.replace(old_ch_card_render, new_ch_card_render, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print("Updated AhoyXbox/Web/index.html")

def update_preview_file(path):
    with open(path, "r", encoding="utf-8") as f:
        content = f.read()

    # 1. Add CSS for OLED screensaver, in-cinema transport HUD, and TV safe areas
    preview_css = """
    /* TV SAFE MARGINS & OVERSCAN INSET (48px standard 10-foot TV safe zone) */
    #xbox-preview .xp-top {
      padding: 0 max(48px, env(safe-area-inset-right)) !important;
    }
    #xbox-preview .xp-dock {
      padding: 18px max(48px, env(safe-area-inset-right)) 16px max(48px, env(safe-area-inset-left)) !important;
    }
    #xbox-preview .xp-foot {
      padding: 0 max(48px, env(safe-area-inset-right)) !important;
    }

    /* PARALLAX DEPTH & DYNAMIC NEON EDGE LIGHTING ON FOCUSED CARDS */
    #xbox-preview .xp-card.focused, #xbox-preview .xp-guide-row[aria-current="true"] {
      border-color: #FF0060 !important;
      transform: translateY(-6px) scale(1.06) !important;
      box-shadow: 0 20px 48px rgba(0, 0, 0, 0.9), 0 0 26px rgba(255, 0, 96, 0.5), inset 0 0 0 2px #FF0060 !important;
      transition: transform 0.22s cubic-bezier(0.175, 0.885, 0.32, 1.275), box-shadow 0.22s ease-out !important;
      z-index: 10 !important;
    }

    /* IN-CINEMA TRANSPORT HUD */
    .xp-cinema-transport {
      position: absolute;
      bottom: 44px;
      left: 50%;
      transform: translateX(-50%) translateY(24px);
      width: min(840px, 92vw);
      background: rgba(12, 13, 16, 0.94);
      border: 1px solid rgba(255, 255, 255, 0.16);
      box-shadow: 0 24px 60px rgba(0, 0, 0, 0.9), 0 0 32px rgba(255, 0, 96, 0.28);
      backdrop-filter: blur(28px);
      -webkit-backdrop-filter: blur(28px);
      border-radius: 20px;
      padding: 16px 24px 14px;
      z-index: 900;
      display: flex;
      flex-direction: column;
      gap: 10px;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.25s ease, transform 0.25s cubic-bezier(0.16, 1, 0.3, 1);
    }
    .xp-cinema-transport.visible {
      opacity: 1;
      pointer-events: auto;
      transform: translateX(-50%) translateY(0);
    }
    .xp-trans-info {
      display: flex;
      align-items: center;
      justify-content: space-between;
    }
    .xp-trans-badges {
      display: flex;
      gap: 8px;
    }
    .xp-trans-badge-live {
      background: #FF0060;
      color: #FFF;
      font-size: 9px;
      font-weight: 800;
      padding: 2px 7px;
      border-radius: 4px;
      letter-spacing: 0.8px;
    }
    .xp-trans-badge-quality {
      background: rgba(255, 255, 255, 0.12);
      color: #DDD;
      font-size: 9px;
      font-weight: 700;
      padding: 2px 7px;
      border-radius: 4px;
      letter-spacing: 0.5px;
    }
    .xp-trans-title {
      font-size: 13px;
      font-weight: 700;
      color: #FFF;
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      max-width: 480px;
    }
    .xp-trans-scrub-row {
      display: flex;
      align-items: center;
      gap: 14px;
    }
    .xp-trans-time {
      font-size: 11px;
      font-weight: 700;
      color: #8E8E93;
      font-variant-numeric: tabular-nums;
      min-width: 38px;
    }
    .xp-trans-bar {
      flex: 1;
      height: 6px;
      background: rgba(255, 255, 255, 0.15);
      border-radius: 999px;
      overflow: hidden;
      position: relative;
    }
    .xp-trans-fill {
      height: 100%;
      background: linear-gradient(90deg, #FF0060, #FF4D90);
      border-radius: 999px;
      width: 0%;
      transition: width 0.15s linear;
    }
    .xp-trans-controls {
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 16px;
      padding-top: 4px;
    }
    .xp-trans-btn {
      display: flex;
      align-items: center;
      gap: 7px;
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.12);
      padding: 6px 14px;
      border-radius: 12px;
      color: #EEE;
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.4px;
    }
    .xp-trans-btn.primary {
      background: #FF0060;
      border-color: #FF0060;
      color: #FFF;
      box-shadow: 0 4px 14px rgba(255, 0, 96, 0.4);
    }

    /* OLED LIVING ROOM SCREEN SAVER (BURN-IN PROTECTION) */
    .xp-oled-screensaver {
      position: absolute;
      inset: 0;
      background: #000000;
      z-index: 99999;
      display: flex;
      align-items: center;
      justify-content: center;
      opacity: 0;
      pointer-events: none;
      transition: opacity 0.8s ease-in-out;
    }
    .xp-oled-screensaver.active {
      opacity: 1;
      pointer-events: auto;
    }
    .xp-oled-content {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 14px;
      animation: xpOledFloat 28s ease-in-out infinite alternate;
    }
    @keyframes xpOledFloat {
      0% { transform: translate(-60px, -45px) scale(0.96); opacity: 0.35; }
      50% { transform: translate(50px, 35px) scale(1); opacity: 0.55; }
      100% { transform: translate(-30px, 55px) scale(0.94); opacity: 0.3; }
    }
    .xp-oled-logo {
      height: 48px;
      opacity: 0.7;
      filter: drop-shadow(0 0 16px rgba(255, 0, 96, 0.45));
    }
    .xp-oled-title {
      font-size: 11px;
      font-weight: 800;
      letter-spacing: 0.16em;
      color: rgba(255, 255, 255, 0.45);
    }
    .xp-oled-sub {
      font-size: 10px;
      font-weight: 600;
      letter-spacing: 0.08em;
      color: rgba(255, 255, 255, 0.25);
    }
    """

    if "/* IN-CINEMA TRANSPORT HUD */" not in content:
        content = content.replace("</style>", preview_css + "\n  </style>")

    # 2. Add In-Cinema Transport HUD and OLED Screen Saver HTML
    transport_oled_html = """    <!-- IN-CINEMA TRANSPORT HUD -->
    <div class="xp-cinema-transport" id="xp-cinema-transport">
      <div class="xp-trans-info">
        <div class="xp-trans-badges">
          <span class="xp-trans-badge-live" id="xp-trans-badge-live">LIVE</span>
          <span class="xp-trans-badge-quality">4K HDR</span>
        </div>
        <div class="xp-trans-title" id="xp-trans-title">Live Broadcast</div>
      </div>
      <div class="xp-trans-scrub-row">
        <span class="xp-trans-time" id="xp-trans-cur">0:00</span>
        <div class="xp-trans-bar">
          <div class="xp-trans-fill" id="xp-trans-fill"></div>
        </div>
        <span class="xp-trans-time" id="xp-trans-dur">LIVE</span>
      </div>
      <div class="xp-trans-controls">
        <div class="xp-trans-btn" id="xp-trans-rew"><span class="xp-keycap keycap-x" style="width:16px;height:16px;font-size:9px">X</span> -15s</div>
        <div class="xp-trans-btn primary" id="xp-trans-play"><span class="xp-keycap keycap-a" style="width:16px;height:16px;font-size:9px">A</span> PLAY / PAUSE</div>
        <div class="xp-trans-btn" id="xp-trans-fwd"><span class="xp-keycap keycap-y" style="width:16px;height:16px;font-size:9px">Y</span> +15s</div>
        <div class="xp-trans-btn" id="xp-trans-cc"><span style="background:rgba(255,255,255,0.2);padding:1px 4px;border-radius:3px;font-size:8px;font-weight:900">CC</span> CAPTIONS: ON</div>
      </div>
    </div>

    <!-- OLED LIVING ROOM SCREEN SAVER (BURN-IN PROTECTION) -->
    <div class="xp-oled-screensaver" id="xp-oled-screensaver">
      <div class="xp-oled-content">
        <img class="xp-oled-logo" src="https://id.ahoy.ooo/ahoy_official_white.png" onerror="this.style.display='none'" alt="Ahoy" />
        <div class="xp-oled-title">AHOY LIVING ROOM AMBIENT</div>
        <div class="xp-oled-sub">Press any controller button to wake</div>
      </div>
    </div>
    """

    if 'id="xp-cinema-transport"' not in content:
        content = content.replace('<!-- ON DEMAND SHELF VIEW CONTROLS -->', transport_oled_html + '\n    <!-- ON DEMAND SHELF VIEW CONTROLS -->')

    # 3. Add visual LB / RB cues around .xp-tabs
    old_tabs_nav = """      <!-- 4 CANONICAL SECTIONS -->
      <nav class="xp-tabs" aria-label="Sections">"""

    new_tabs_nav = """      <!-- 4 CANONICAL SECTIONS WITH [LB] / [RB] BUMPER CUES -->
      <div style="display:flex;align-items:center;gap:8px;">
        <span class="xp-bumper-cue" style="display:inline-block;padding:2px 7px;font-size:9px;font-weight:900;border-radius:6px;background:rgba(255,255,255,0.12);color:#CCC;border:1px solid rgba(255,255,255,0.18);">LB</span>
        <nav class="xp-tabs" aria-label="Sections">"""

    if old_tabs_nav in content:
        content = content.replace(old_tabs_nav, new_tabs_nav)
        rb_cue = '</nav>\\n        <span class="xp-bumper-cue" style="display:inline-block;padding:2px 7px;font-size:9px;font-weight:900;border-radius:6px;background:rgba(255,255,255,0.12);color:#CCC;border:1px solid rgba(255,255,255,0.18);">RB</span>\\n      </div>\\n\\n      <!-- CRISP STATUS'
        content = content.replace("</nav>\\n\\n      <!-- CRISP STATUS", rb_cue)

    # 4. Add Gamepad Haptics and OLED Screen Saver JS to preview
    preview_js = """
    function triggerHaptic(intensity = 0.35, duration = 80) {
      try {
        const gamepads = navigator.getGamepads ? navigator.getGamepads() : [];
        for (const gp of gamepads) {
          if (gp && gp.vibrationActuator && gp.vibrationActuator.playEffect) {
            gp.vibrationActuator.playEffect('dual-rumble', {
              startDelay: 0,
              duration: duration,
              weakMagnitude: intensity,
              strongMagnitude: intensity * 0.7
            }).catch(() => {});
          }
        }
      } catch (e) {}
    }

    // OLED SCREEN SAVER IDLE CONTROLLER (3-minute timer)
    let lastXpActivityTime = Date.now();
    let xpOledActive = false;
    function resetXpOledTimer() {
      lastXpActivityTime = Date.now();
      if (xpOledActive) {
        xpOledActive = false;
        const oledEl = root.querySelector('#xp-oled-screensaver');
        if (oledEl) oledEl.classList.remove('active');
      }
    }
    setInterval(() => {
      if (!xpOledActive && Date.now() - lastXpActivityTime > 180000) {
        xpOledActive = true;
        const oledEl = root.querySelector('#xp-oled-screensaver');
        if (oledEl) oledEl.classList.add('active');
      }
    }, 2000);

    // CINEMA TRANSPORT HUD CONTROLLER
    let xpTransportHudTimer = null;
    let isXpTransportHudVisible = false;
    function showXpCinemaTransportHud() {
      const hud = root.querySelector('#xp-cinema-transport');
      if (!hud) return;
      isXpTransportHudVisible = true;
      hud.classList.add('visible');
      updateXpTransportHudInfo();
      clearTimeout(xpTransportHudTimer);
      xpTransportHudTimer = setTimeout(() => {
        hideXpCinemaTransportHud();
      }, 3500);
    }
    function hideXpCinemaTransportHud() {
      const hud = root.querySelector('#xp-cinema-transport');
      if (hud) hud.classList.remove('visible');
      isXpTransportHudVisible = false;
    }
    function updateXpTransportHudInfo() {
      const titleEl = root.querySelector('#xp-trans-title');
      const curEl = root.querySelector('#xp-trans-cur');
      const durEl = root.querySelector('#xp-trans-dur');
      const fillEl = root.querySelector('#xp-trans-fill');
      const badgeLive = root.querySelector('#xp-trans-badge-live');
      const heroVideo = root.querySelector('#xp-hero-video');
      if (!heroVideo) return;

      if (section === 0) {
        const ch = liveChannels[selected];
        if (titleEl) titleEl.textContent = `CH ${ch.no} • ${ch.name} · ${ch.title}`;
        if (badgeLive) badgeLive.textContent = 'LIVE';
        if (curEl) curEl.textContent = 'LIVE';
        if (durEl) durEl.textContent = '1080p';
        if (fillEl) fillEl.style.width = '100%';
      } else {
        const item = getCurrentItem();
        if (titleEl && item) titleEl.textContent = `${item.title} — ${item.sub || item.host || 'Ahoy'}`;
        if (badgeLive) badgeLive.textContent = sections[section].toUpperCase();
        const cur = heroVideo.currentTime || 0;
        const dur = heroVideo.duration || 1;
        if (curEl) curEl.textContent = `${Math.floor(cur/60)}:${String(Math.floor(cur%60)).padStart(2,'0')}`;
        if (durEl) durEl.textContent = `${Math.floor(dur/60)}:${String(Math.floor(dur%60)).padStart(2,'0')}`;
        if (fillEl) fillEl.style.width = `${Math.min(100, (cur/dur)*100)}%`;
      }
    }
    """

    if "function triggerHaptic(" not in content:
        content = content.replace("function playXboxSound(type) {", preview_js + "\n      function playXboxSound(type) {")

    # 5. Wire LB and RB bumpers to cycle sections in act(key)
    old_act_key = "      function act(key) {"
    new_act_key = """      function act(key) {
        resetXpOledTimer();"""
    content = content.replace(old_act_key, new_act_key, 1)

    # Add LB and RB to act(key)
    old_lt_rt = """        if (key === 'LT') {
          playXboxSound('bumper');
          section = (section + sections.length - 1) % sections.length;
          selected = 0;
          render();
          tune(section === 0);
        } else if (key === 'RT') {
          playXboxSound('bumper');
          section = (section + 1) % sections.length;
          selected = 0;
          render();
          tune(section === 0);
        }"""

    new_lt_rt = """        if (key === 'LT' || key === 'LB' || key === 'PageUp' || key === '[') {
          playXboxSound('bumper');
          triggerHaptic(0.25, 60);
          section = (section + sections.length - 1) % sections.length;
          selected = 0;
          render();
          tune(section === 0);
          say(`Section: ${sections[section]}`);
          return;
        } else if (key === 'RT' || key === 'RB' || key === 'PageDown' || key === ']') {
          playXboxSound('bumper');
          triggerHaptic(0.25, 60);
          section = (section + 1) % sections.length;
          selected = 0;
          render();
          tune(section === 0);
          say(`Section: ${sections[section]}`);
          return;
        }"""

    if old_lt_rt in content:
        content = content.replace(old_lt_rt, new_lt_rt, 1)

    # Wire [A], [B], [X], [Y] in cinema mode
    old_act_b = """        } else if (key === 'b' || key === 'B' || key === 'Escape') {
          if (isPairModalOpen) {
            closePairModal();
            say('Pairing overlay dismissed.');
            return;
          }
          if (isSaveModalOpen) {
            closeSaveModal();
            say('Save drawer closed.');
            return;
          }
          if (section === 1 && onDemandViewMode === 'rows') {
            onDemandViewMode = 'grid';
            render();
            say('Returned to All On Demand grid');
            return;
          }
          if (!isShelfVisible) {
            exitFullscreenCinema();
            say('Guide restored.');
            return;
          }
          playXboxSound('back');
          say('AHOY TV Home Guide active (App stays open).');"""

    new_act_b = """        } else if (key === 'b' || key === 'B' || key === 'Escape') {
          if (isXpTransportHudVisible) {
            hideXpCinemaTransportHud();
            playXboxSound('back');
            return;
          }
          if (isPairModalOpen) {
            closePairModal();
            say('Pairing overlay dismissed.');
            return;
          }
          if (isSaveModalOpen) {
            closeSaveModal();
            say('Save drawer closed.');
            return;
          }
          if (section === 1 && onDemandViewMode === 'rows') {
            onDemandViewMode = 'grid';
            render();
            say('Returned to All On Demand grid');
            return;
          }
          if (!isShelfVisible) {
            exitFullscreenCinema();
            say('Guide restored.');
            return;
          }
          playXboxSound('back');
          say('AHOY TV Home Guide active (App stays open).');"""

    if old_act_b in content:
        content = content.replace(old_act_b, new_act_b, 1)

    # Wire [A] to trigger transport HUD when in fullscreen cinema
    old_act_a = """        } else if (key === 'Enter' || key === ' ' || key === 'a' || key === 'A') {
          if (isSaveModalOpen) {
            playSavedItem();
            return;
          }"""

    new_act_a = """        } else if (key === 'Enter' || key === ' ' || key === 'a' || key === 'A') {
          triggerHaptic(0.35, 70);
          if (!isShelfVisible) {
            showXpCinemaTransportHud();
            toggleVideoPlayPause();
            return;
          }
          if (isSaveModalOpen) {
            playSavedItem();
            return;
          }"""

    if old_act_a in content:
        content = content.replace(old_act_a, new_act_a, 1)

    # Wire [X] and [Y] for -15s and +15s in cinema mode
    old_act_x = """        if (key === 'x' || key === 'X') {
          toggleSaveCurrent();
          return;
        }"""

    new_act_x = """        if (key === 'x' || key === 'X') {
          if (!isShelfVisible && isXpTransportHudVisible) {
            const vid = root.querySelector('#xp-hero-video');
            if (vid) vid.currentTime = Math.max(0, vid.currentTime - 15);
            showXpCinemaTransportHud();
            showCinemaPill('⏪ Rewound 15s');
            playXboxSound('action');
            return;
          }
          toggleSaveCurrent();
          return;
        }"""

    if old_act_x in content:
        content = content.replace(old_act_x, new_act_x, 1)

    old_act_y = """        if (key === 'y' || key === 'Y') {
          if (isPairModalOpen) {
            if (pairedUser) {
              window.toggleSimulatedPair();
            } else {
              closePairModal();
            }
          } else {
            openPairModal();
          }
          return;
        }"""

    new_act_y = """        if (key === 'y' || key === 'Y') {
          if (!isShelfVisible && isXpTransportHudVisible) {
            const vid = root.querySelector('#xp-hero-video');
            if (vid) vid.currentTime = Math.min((vid.duration || 9999), vid.currentTime + 15);
            showXpCinemaTransportHud();
            showCinemaPill('⏩ Skipped +15s');
            playXboxSound('action');
            return;
          }
          if (isPairModalOpen) {
            if (pairedUser) {
              window.toggleSimulatedPair();
            } else {
              closePairModal();
            }
          } else {
            openPairModal();
          }
          return;
        }"""

    if old_act_y in content:
        content = content.replace(old_act_y, new_act_y, 1)

    # Also wire PageUp / PageDown / [ / ] to keydown listener
    old_keydown_bracket = "if (['ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown', 'Enter', 'Escape'].includes(e.key)) {"
    new_keydown_bracket = "if (['ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown', 'Enter', 'Escape', 'PageUp', 'PageDown', '[', ']'].includes(e.key)) {"
    if old_keydown_bracket in content:
        content = content.replace(old_keydown_bracket, new_keydown_bracket, 1)

    # Wire timeupdate to update transport HUD
    old_timeupdate = "if (section === 1) {"
    new_timeupdate = """if (isXpTransportHudVisible) {
            updateXpTransportHudInfo();
          }
          if (section === 1) {"""
    if old_timeupdate in content:
        content = content.replace(old_timeupdate, new_timeupdate, 1)

    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Updated {path}")

update_web_index()
update_preview_file("docs/preview.html")
update_preview_file("docs/xbox-ui-preview.html")
