#!/usr/bin/env python3
"""
Polish UX/UI:
1. Make clicking any media/video immediately enter fullscreen cinema mode (hides shelf and hero).
2. Wire up PLAY FULLSCREEN [A] button and [A]/Enter keys to enter fullscreen cinema mode.
3. Add sleek center play/pause ripple animation on video click.
4. Add discreet Apple TV-style cinema HUD pill ("Press [B] or move cursor for Guide").
5. Add top-right Fullscreen toggle button (⛶ FULL) and F key shortcut for browser fullscreen.
6. Provide seamless wake-on-mouse/key and D-pad restore.
7. Sync docs/preview.html, docs/xbox-ui-preview.html, AhoyXbox/Web/index.html, and AhoyXbox/MainPage.xaml.cs.
"""

from pathlib import Path
import re

ROOT = Path('/Users/agworkywork/ahoy-on-xbox')
preview_path = ROOT / 'docs/preview.html'
xbox_preview_path = ROOT / 'docs/xbox-ui-preview.html'

content = preview_path.read_text(encoding='utf-8')

# --- 1. CSS ENHANCEMENTS ---

# Replace #xbox-preview .xp-hero transition and add .hidden
old_hero_css = """    #xbox-preview .xp-hero {
      position: absolute;
      left: 4%;
      top: 13%;
      bottom: auto;
      max-height: 48%;
      width: min(92%, 1180px);
      text-shadow: 0 2px 18px #000;
      z-index: 5;
      transition: opacity 0.25s ease;
      display: flex;
      flex-direction: column;
      justify-content: flex-start;
      pointer-events: auto;
    }"""

new_hero_css = """    #xbox-preview .xp-hero {
      position: absolute;
      left: 4%;
      top: 13%;
      bottom: auto;
      max-height: 48%;
      width: min(92%, 1180px);
      text-shadow: 0 2px 18px #000;
      z-index: 5;
      transition: opacity 0.3s cubic-bezier(0.16, 1, 0.3, 1), transform 0.3s cubic-bezier(0.16, 1, 0.3, 1);
      display: flex;
      flex-direction: column;
      justify-content: flex-start;
      pointer-events: auto;
    }
    #xbox-preview .xp-hero.hidden {
      opacity: 0 !important;
      transform: translateY(-24px) !important;
      pointer-events: none !important;
    }"""

assert old_hero_css in content, "old_hero_css not found"
content = content.replace(old_hero_css, new_hero_css, 1)

# Add .hidden to #xbox-preview .xp-top
old_top_css = """    #xbox-preview .xp-top {
      position: absolute;
      inset: 0 0 auto;
      height: 72px;
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      align-items: center;
      padding: 0 34px;
      background: linear-gradient(180deg, rgba(6,7,10,0.94) 0%, rgba(6,7,10,0.7) 65%, transparent 100%);
      border-bottom: 1px solid rgba(255,255,255,0.05);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      z-index: 10;
      gap: 16px;
      transition: opacity 0.35s ease;
    }"""

new_top_css = """    #xbox-preview .xp-top {
      position: absolute;
      inset: 0 0 auto;
      height: 72px;
      display: grid;
      grid-template-columns: 1fr auto 1fr;
      align-items: center;
      padding: 0 34px;
      background: linear-gradient(180deg, rgba(6,7,10,0.94) 0%, rgba(6,7,10,0.7) 65%, transparent 100%);
      border-bottom: 1px solid rgba(255,255,255,0.05);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      z-index: 10;
      gap: 16px;
      transition: opacity 0.35s cubic-bezier(0.16, 1, 0.3, 1), transform 0.35s cubic-bezier(0.16, 1, 0.3, 1);
    }
    #xbox-preview .xp-top.hidden {
      opacity: 0 !important;
      transform: translateY(-100%) !important;
      pointer-events: none !important;
    }"""

assert old_top_css in content, "old_top_css not found"
content = content.replace(old_top_css, new_top_css, 1)

# Enhance #xbox-preview .xp-shelf.hidden transition and specificity
old_shelf_css = """    #xbox-preview .xp-shelf.hidden {
      transform: translateY(105%);
      opacity: 0;
      pointer-events: none;
    }"""

new_shelf_css = """    #xbox-preview .xp-shelf {
      position: absolute;
      inset: auto 0 0;
      padding: 10px 3% 12px;
      background: linear-gradient(180deg, transparent, rgba(6,7,10,0.95) 18%, #050609 100%);
      border-top: 1px solid rgba(255,255,255,0.08);
      backdrop-filter: blur(24px);
      -webkit-backdrop-filter: blur(24px);
      z-index: 6;
      transition: transform 0.35s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.3s ease;
    }
    #xbox-preview .xp-shelf.hidden {
      transform: translateY(105%) !important;
      opacity: 0 !important;
      pointer-events: none !important;
    }

    /* FULLSCREEN SCREEN ADAPTATION */
    #xbox-preview .xp-screen:fullscreen,
    #xbox-preview .xp-screen:-webkit-full-screen,
    #xbox-preview .xp-screen.is-fullscreen {
      width: 100vw !important;
      height: 100vh !important;
      max-width: none !important;
      border-radius: 0 !important;
      border: none !important;
      aspect-ratio: auto !important;
      box-shadow: none !important;
    }

    /* CENTER PLAYBACK RIPPLE FEEDBACK */
    #xbox-preview .xp-playback-ripple {
      position: absolute;
      top: 50%;
      left: 50%;
      transform: translate(-50%, -50%) scale(0.6);
      width: 88px;
      height: 88px;
      border-radius: 50%;
      background: rgba(12, 14, 18, 0.78);
      border: 1.5px solid rgba(255, 255, 255, 0.35);
      backdrop-filter: blur(16px);
      -webkit-backdrop-filter: blur(16px);
      color: #FFFFFF;
      font-size: 32px;
      display: flex;
      align-items: center;
      justify-content: center;
      pointer-events: none;
      z-index: 25;
      opacity: 0;
      box-shadow: 0 16px 40px rgba(0, 0, 0, 0.8), 0 0 24px rgba(255, 0, 96, 0.45);
      transition: transform 0.4s cubic-bezier(0.16, 1, 0.3, 1), opacity 0.4s ease;
    }
    #xbox-preview .xp-playback-ripple.animate {
      opacity: 1;
      transform: translate(-50%, -50%) scale(1.08);
    }

    /* IMMERSIVE CINEMA TOAST / TRANSPORT HUD */
    #xbox-preview .xp-cinema-pill {
      position: absolute;
      bottom: 28px;
      left: 50%;
      transform: translateX(-50%) translateY(14px);
      background: rgba(12, 14, 18, 0.9);
      border: 1px solid rgba(255, 255, 255, 0.16);
      border-radius: 28px;
      padding: 9px 20px;
      display: flex;
      align-items: center;
      gap: 10px;
      font-size: 12px;
      font-weight: 700;
      letter-spacing: 0.04em;
      color: #FFFFFF;
      box-shadow: 0 14px 36px rgba(0, 0, 0, 0.8), 0 0 24px rgba(255, 0, 96, 0.3);
      backdrop-filter: blur(20px);
      -webkit-backdrop-filter: blur(20px);
      z-index: 30;
      pointer-events: auto;
      cursor: pointer;
      opacity: 0;
      transition: opacity 0.35s ease, transform 0.35s cubic-bezier(0.16, 1, 0.3, 1), border-color 0.2s ease, background 0.2s ease;
    }
    #xbox-preview .xp-cinema-pill.show {
      opacity: 1;
      transform: translateX(-50%) translateY(0);
    }
    #xbox-preview .xp-cinema-pill:hover {
      border-color: rgba(255, 0, 96, 0.7);
      background: rgba(22, 24, 30, 0.95);
    }
    #xbox-preview .xp-cinema-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      background: #FF0060;
      box-shadow: 0 0 8px #FF0060;
      animation: xp-pulse-dot 1.8s infinite;
    }
    @keyframes xp-pulse-dot {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.4; transform: scale(0.85); }
    }

    /* POLISHED CARD HOVER & ACTIVE LIFT */
    #xbox-preview .xp-card {
      transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1), box-shadow 0.22s ease, border-color 0.22s ease !important;
      position: relative;
    }
    #xbox-preview .xp-card:hover {
      transform: translateY(-5px) scale(1.025) !important;
      box-shadow: 0 16px 36px rgba(0, 0, 0, 0.7), 0 0 20px rgba(255, 0, 96, 0.35) !important;
      border-color: rgba(255, 0, 96, 0.65) !important;
      z-index: 4 !important;
    }
    #xbox-preview .xp-card[aria-current="true"] {
      border-color: #FF0060 !important;
      box-shadow: 0 0 24px rgba(255, 0, 96, 0.5), inset 0 0 12px rgba(255, 0, 96, 0.15) !important;
    }
    #xbox-preview .xp-guide-row {
      transition: background 0.2s ease, border-color 0.2s ease, transform 0.2s ease !important;
    }
    #xbox-preview .xp-guide-row:hover {
      border-color: rgba(255, 0, 96, 0.5) !important;
      background: rgba(255, 255, 255, 0.05) !important;
      transform: translateY(-2px);
    }
    #xbox-preview #xp-fullscreen-btn:hover {
      border-color: rgba(255, 0, 96, 0.6);
      background: rgba(255, 255, 255, 0.1);
      color: #FFFFFF;
    }"""

# Note: old_shelf_css is preceded by #xbox-preview .xp-shelf { ... }
old_shelf_block = """    #xbox-preview .xp-shelf {
      position: absolute;
      inset: auto 0 0;
      padding: 10px 3% 12px;
      background: linear-gradient(180deg, transparent, rgba(6,7,10,0.95) 18%, #050609 100%);
      border-top: 1px solid rgba(255,255,255,0.08);
      backdrop-filter: blur(24px);
      -webkit-backdrop-filter: blur(24px);
      z-index: 6;
      transition: transform 0.25s ease, opacity 0.25s ease;
    }
    #xbox-preview .xp-shelf.hidden {
      transform: translateY(105%);
      opacity: 0;
      pointer-events: none;
    }"""

assert old_shelf_block in content, "old_shelf_block not found"
content = content.replace(old_shelf_block, new_shelf_css, 1)

# --- 2. HTML ENHANCEMENTS ---

# Add center playback ripple inside #xp-picture
old_picture_html = """    <div class="xp-picture" id="xp-picture">
      <div class="xp-video-backdrop" id="xp-video-backdrop"></div>
      <video class="xp-hero-video" id="xp-hero-video" playsinline autoplay loop muted></video>
      <div class="xp-hero-vignette"></div>
    </div>"""

new_picture_html = """    <div class="xp-picture" id="xp-picture">
      <div class="xp-video-backdrop" id="xp-video-backdrop"></div>
      <video class="xp-hero-video" id="xp-hero-video" playsinline autoplay loop muted></video>
      <div class="xp-hero-vignette"></div>
      <div class="xp-playback-ripple" id="xp-playback-ripple">▶</div>
    </div>"""

assert old_picture_html in content, "old_picture_html not found"
content = content.replace(old_picture_html, new_picture_html, 1)

# Add Fullscreen button to #xbox-preview .xp-status
old_status_html = """      <!-- CRISP STATUS & CONTROLLER PILLS -->
      <div class="xp-status">
        <span class="xp-clock" id="xp-clock">--:--</span>

        <button class="xp-keycap-pill" id="xp-save" onclick="act('X')">
          <span class="xp-keycap xp-keycap-x">X</span>
          <span id="xp-save-text">SAVE</span>
        </button>
        <button class="xp-keycap-pill ahoy-id" id="xp-account" onclick="act('Y')">
          <span class="xp-keycap xp-keycap-y" id="xp-keycap-account">Y</span>
          <span id="xp-account-text">AHOY ID</span>
        </button>
      </div>"""

new_status_html = """      <!-- CRISP STATUS & CONTROLLER PILLS -->
      <div class="xp-status">
        <span class="xp-clock" id="xp-clock">--:--</span>

        <button class="xp-keycap-pill" id="xp-fullscreen-btn" title="Toggle Fullscreen (F)">
          <span class="xp-keycap" style="background: rgba(255,255,255,0.08); border: 1px solid rgba(255,255,255,0.18); color: #fff;">⛶</span>
          <span id="xp-fullscreen-text">FULL</span>
        </button>

        <button class="xp-keycap-pill" id="xp-save" onclick="act('X')">
          <span class="xp-keycap xp-keycap-x">X</span>
          <span id="xp-save-text">SAVE</span>
        </button>
        <button class="xp-keycap-pill ahoy-id" id="xp-account" onclick="act('Y')">
          <span class="xp-keycap xp-keycap-y" id="xp-keycap-account">Y</span>
          <span id="xp-account-text">AHOY ID</span>
        </button>
      </div>"""

assert old_status_html in content, "old_status_html not found"
content = content.replace(old_status_html, new_status_html, 1)

# Add Cinema Pill HUD inside .xp-screen before </section>
old_hints_html = """      <div class="xp-hints" id="xp-hints">
        <span><kbd>▲ ▼</kbd> Change Channels</span>
        <span><kbd class="xp-hint-a">A</kbd> Watch</span>
        <span><kbd class="xp-hint-b">B</kbd> Close Guide</span>
      </div>
    </section>"""

new_hints_html = """      <div class="xp-hints" id="xp-hints">
        <span><kbd>▲ ▼</kbd> Change Channels</span>
        <span><kbd class="xp-hint-a">A</kbd> Fullscreen</span>
        <span><kbd class="xp-hint-b">B</kbd> Guide</span>
        <span><kbd>F</kbd> Full</span>
      </div>

      <!-- IMMERSIVE CINEMA TOAST / TRANSPORT HUD -->
      <div class="xp-cinema-pill" id="xp-cinema-pill" title="Click to show TV Guide">
        <span class="xp-cinema-dot"></span>
        <span id="xp-cinema-pill-text">▶ Playing Fullscreen · Press [B] or move mouse for Guide</span>
      </div>
    </section>"""

assert old_hints_html in content, "old_hints_html not found"
content = content.replace(old_hints_html, new_hints_html, 1)

# --- 3. JAVASCRIPT LOGIC ---

# Add helper functions: enterFullscreenCinema, exitFullscreenCinema, showCinemaPill, showPlayPauseRipple, toggleVideoPlayPause, toggleBrowserFullscreen
js_helpers = """
      // FULLSCREEN CINEMA & MEDIA PLAYBACK ENGINE
      let cinemaPillTimer = null;
      let rippleTimer = null;

      function showCinemaPill(msg) {
        const pill = root.querySelector('#xp-cinema-pill');
        const text = root.querySelector('#xp-cinema-pill-text');
        if (!pill) return;
        if (text && msg) text.textContent = msg;
        pill.classList.add('show');
        clearTimeout(cinemaPillTimer);
        cinemaPillTimer = setTimeout(() => {
          pill.classList.remove('show');
        }, 3200);
      }

      function showPlayPauseRipple(isPlaying) {
        const ripple = root.querySelector('#xp-playback-ripple');
        if (!ripple) return;
        ripple.textContent = isPlaying ? '▶' : '❚❚';
        ripple.classList.remove('animate');
        void ripple.offsetWidth;
        ripple.classList.add('animate');
        clearTimeout(rippleTimer);
        rippleTimer = setTimeout(() => {
          ripple.classList.remove('animate');
        }, 450);
      }

      function enterFullscreenCinema(play = true) {
        if (section === 2) {
          // Music mode keeps hero visualizer active
          return;
        }
        isShelfVisible = false;
        const shelf = root.querySelector('#xp-shelf');
        const hero = root.querySelector('#xp-hero');
        const top = root.querySelector('.xp-top');
        if (shelf) shelf.classList.add('hidden');
        if (hero) hero.classList.add('hidden');
        if (top) top.classList.add('hidden');

        const video = root.querySelector('#xp-hero-video');
        if (video && play) {
          video.play().catch(() => {});
        }
        showCinemaPill('▶ Playing Fullscreen · Press [B] or move mouse for Guide');
      }

      function exitFullscreenCinema() {
        isShelfVisible = true;
        const shelf = root.querySelector('#xp-shelf');
        const hero = root.querySelector('#xp-hero');
        const top = root.querySelector('.xp-top');
        if (shelf) shelf.classList.remove('hidden');
        if (hero) hero.classList.remove('hidden');
        if (top) top.classList.remove('hidden');
        wakeCinemaMode();
      }

      function toggleVideoPlayPause() {
        const video = root.querySelector('#xp-hero-video');
        if (!video) return;
        if (video.paused) {
          video.play().catch(() => {});
          showPlayPauseRipple(true);
          say('Playback Resumed');
        } else {
          video.pause();
          showPlayPauseRipple(false);
          say('Playback Paused');
        }
        render();
      }

      function toggleBrowserFullscreen() {
        const screenEl = root.querySelector('.xp-screen') || root;
        if (!document.fullscreenElement && !document.webkitFullscreenElement) {
          if (screenEl.requestFullscreen) {
            screenEl.requestFullscreen().catch(() => {});
          } else if (screenEl.webkitRequestFullscreen) {
            screenEl.webkitRequestFullscreen();
          }
          screenEl.classList.add('is-fullscreen');
          const fullText = root.querySelector('#xp-fullscreen-text');
          if (fullText) fullText.textContent = 'EXIT';
          say('Entered Fullscreen Display');
        } else {
          if (document.exitFullscreen) {
            document.exitFullscreen().catch(() => {});
          } else if (document.webkitExitFullscreen) {
            document.webkitExitFullscreen();
          }
          screenEl.classList.remove('is-fullscreen');
          const fullText = root.querySelector('#xp-fullscreen-text');
          if (fullText) fullText.textContent = 'FULL';
          say('Exited Fullscreen Display');
        }
      }
"""

# Insert js_helpers right before `function updateVideoPlayback()`
content = content.replace("      function updateVideoPlayback() {", js_helpers + "\n      function updateVideoPlayback() {", 1)

# Update Live TV row click:
old_livetv_click = """            row.addEventListener('click', () => {
              selected = i;
              render();
              tune(true);
            });"""

new_livetv_click = """            row.addEventListener('click', () => {
              selected = i;
              render();
              tune(true);
              enterFullscreenCinema(true);
            });"""

assert old_livetv_click in content, "old_livetv_click not found"
content = content.replace(old_livetv_click, new_livetv_click, 1)

# Update On Demand Netflix rows card click:
old_ondemand_row_click = """                  b.addEventListener('click', () => {
                    activeRow = rIdx;
                    activeCols[rIdx] = cIdx;
                    render();
                    tune(false);
                  });"""

new_ondemand_row_click = """                  b.addEventListener('click', () => {
                    activeRow = rIdx;
                    activeCols[rIdx] = cIdx;
                    render();
                    tune(false);
                    enterFullscreenCinema(true);
                  });"""

assert old_ondemand_row_click in content, "old_ondemand_row_click not found"
content = content.replace(old_ondemand_row_click, new_ondemand_row_click, 1)

# Update On Demand grid card click:
old_grid_click = """                b.addEventListener('click', () => {
                  selected = i;
                  render();
                  tune(false);
                });"""

new_grid_click = """                b.addEventListener('click', () => {
                  selected = i;
                  render();
                  tune(false);
                  enterFullscreenCinema(true);
                });"""

assert old_grid_click in content, "old_grid_click not found"
content = content.replace(old_grid_click, new_grid_click, 1)

# Update On Demand single shelf card click:
old_shelf_card_click = """                b.addEventListener('click', () => {
                  selected = i;
                  render();
                  tune(false);
                });"""

new_shelf_card_click = """                b.addEventListener('click', () => {
                  selected = i;
                  render();
                  tune(false);
                  enterFullscreenCinema(true);
                });"""

assert old_shelf_card_click in content, "old_shelf_card_click not found"
content = content.replace(old_shelf_card_click, new_shelf_card_click, 1)

# Update act() function:
# 1. D-pad arrow keys restore guide if hidden
old_dpad_check = """        // Ensure guide is visible when interacting with D-Pad
        if (!isShelfVisible && ['ArrowUp', 'ArrowDown', '↑', '↓', 'ArrowLeft', 'ArrowRight', '←', '→'].includes(key)) {
          isShelfVisible = true;
          root.querySelector('#xp-shelf').classList.remove('hidden');
        }"""

new_dpad_check = """        // Ensure guide is visible when interacting with D-Pad
        if (!isShelfVisible && ['ArrowUp', 'ArrowDown', '↑', '↓', 'ArrowLeft', 'ArrowRight', '←', '→'].includes(key)) {
          exitFullscreenCinema();
        }"""

assert old_dpad_check in content, "old_dpad_check not found"
content = content.replace(old_dpad_check, new_dpad_check, 1)

# 2. Enter / 'A' key launches fullscreen cinema
old_a_key = """          } else {
            tune(false);
            say(`Playing Fullscreen [A]`);
          }"""

new_a_key = """          } else {
            tune(false);
            enterFullscreenCinema(true);
            say(`Playing Fullscreen [A]`);
          }"""

assert old_a_key in content, "old_a_key not found"
content = content.replace(old_a_key, new_a_key, 1)

# 3. 'B' key toggles guide / cinema mode
old_b_key = """            // TOGGLE GUIDE VISIBILITY FOR UNINTERRUPTED CINEMA WATCHING
            isShelfVisible = !isShelfVisible;
            root.querySelector('#xp-shelf').classList.toggle('hidden', !isShelfVisible);
            say(isShelfVisible ? 'TV Guide restored' : 'Cinema Mode: TV Guide hidden. Press any D-pad key to restore.');"""

new_b_key = """            // TOGGLE GUIDE VISIBILITY FOR UNINTERRUPTED CINEMA WATCHING
            if (!isShelfVisible) {
              exitFullscreenCinema();
              say('TV Guide restored');
            } else {
              enterFullscreenCinema(false);
              say('Cinema Mode: TV Guide hidden. Press any D-pad key to restore.');
            }"""

assert old_b_key in content, "old_b_key not found"
content = content.replace(old_b_key, new_b_key, 1)

# 4. Update keydown listener to support 'f' / 'F' and Spacebar
old_keydown = """      root.addEventListener('keydown', (e) => {
        if (['ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown', 'Enter', ' ', 'Escape'].includes(e.key)) {
          e.preventDefault();
          act(e.key);
        } else if ('xyabXYAB1234mMvV'.includes(e.key)) {
          if ('1234'.includes(e.key)) {
            section = parseInt(e.key, 10) - 1;
            selected = 0;
            render();
            tune(section === 0);
          } else {
            act(e.key);
          }
        }
      });"""

new_keydown = """      root.addEventListener('keydown', (e) => {
        if (e.key === 'f' || e.key === 'F') {
          e.preventDefault();
          toggleBrowserFullscreen();
          return;
        }
        if (e.key === ' ') {
          e.preventDefault();
          toggleVideoPlayPause();
          return;
        }
        if (['ArrowRight', 'ArrowLeft', 'ArrowUp', 'ArrowDown', 'Enter', 'Escape'].includes(e.key)) {
          e.preventDefault();
          act(e.key);
        } else if ('xyabXYAB1234mMvV'.includes(e.key)) {
          if ('1234'.includes(e.key)) {
            section = parseInt(e.key, 10) - 1;
            selected = 0;
            exitFullscreenCinema();
            render();
            tune(section === 0);
          } else {
            act(e.key);
          }
        }
      });"""

assert old_keydown in content, "old_keydown not found"
content = content.replace(old_keydown, new_keydown, 1)

# 5. Update tabs click to exit cinema mode when switching tabs
old_tabs_click = """      tabs.forEach((t, i) => t.addEventListener('click', () => {
        wakeCinemaMode();
        playXboxSound('bumper');
        section = i;
        selected = 0;
        render();
        tune(section === 0);
      }));"""

new_tabs_click = """      tabs.forEach((t, i) => t.addEventListener('click', () => {
        wakeCinemaMode();
        playXboxSound('bumper');
        exitFullscreenCinema();
        section = i;
        selected = 0;
        render();
        tune(section === 0);
      }));"""

assert old_tabs_click in content, "old_tabs_click not found"
content = content.replace(old_tabs_click, new_tabs_click, 1)

# 6. Update #xp-play button click listener
old_play_click = """      root.querySelector('#xp-play').addEventListener('click', () => {
        wakeCinemaMode();
        playXboxSound('select');
        if (section === 3) {
          const video = root.querySelector('#xp-hero-video');
          if (video) {
            if (video.paused) {
              video.play().catch(() => {});
              say('Radio Station Playing [A]');
            } else {
              video.pause();
              say('Radio Stream Paused [A]');
            }
            render();
          }
        } else {
          tune(false);
        }
      });"""

new_play_click = """      root.querySelector('#xp-play').addEventListener('click', () => {
        wakeCinemaMode();
        playXboxSound('select');
        if (section === 3) {
          const video = root.querySelector('#xp-hero-video');
          if (video) {
            if (video.paused) {
              video.play().catch(() => {});
              say('Radio Station Playing [A]');
            } else {
              video.pause();
              say('Radio Stream Paused [A]');
            }
            render();
          }
        } else if (section === 2) {
          toggleVideoPlayPause();
        } else {
          tune(false);
          enterFullscreenCinema(true);
        }
      });"""

assert old_play_click in content, "old_play_click not found"
content = content.replace(old_play_click, new_play_click, 1)

# 7. Wire up #xp-fullscreen-btn, #xp-cinema-pill, and video/picture click
old_end_wiring = """      root.addEventListener('pointermove', wakeCinemaMode);"""

new_end_wiring = """      root.addEventListener('pointermove', wakeCinemaMode);

      // MOUSE PROXIMITY GUIDE REVEAL IN CINEMA MODE
      root.addEventListener('mousemove', (e) => {
        wakeCinemaMode();
        if (!isShelfVisible) {
          const screenEl = root.querySelector('.xp-screen') || root;
          const rect = screenEl.getBoundingClientRect();
          const relY = e.clientY - rect.top;
          if (relY > rect.height * 0.85) {
            exitFullscreenCinema();
          } else {
            showCinemaPill('▶ Fullscreen · Press [B] or move down for Guide');
          }
        }
      });

      // CLICK ON BACKGROUND VIDEO / PICTURE STAGE
      const heroVideoEl = root.querySelector('#xp-hero-video');
      const pictureEl = root.querySelector('#xp-picture');
      if (pictureEl) {
        pictureEl.addEventListener('click', (e) => {
          if (e.target.closest('#xp-hero') || e.target.closest('.xp-top') || e.target.closest('#xp-shelf') || e.target.closest('.xp-modal-backdrop')) {
            return;
          }
          if (isShelfVisible) {
            enterFullscreenCinema(false);
          } else {
            toggleVideoPlayPause();
          }
        });
        pictureEl.addEventListener('dblclick', (e) => {
          e.preventDefault();
          toggleBrowserFullscreen();
        });
      }

      // FULLSCREEN PILL & STATUS BUTTON LISTENERS
      const fullscreenBtn = root.querySelector('#xp-fullscreen-btn');
      if (fullscreenBtn) {
        fullscreenBtn.addEventListener('click', (e) => {
          e.stopPropagation();
          playXboxSound('action');
          toggleBrowserFullscreen();
        });
      }

      const cinemaPillEl = root.querySelector('#xp-cinema-pill');
      if (cinemaPillEl) {
        cinemaPillEl.addEventListener('click', () => {
          playXboxSound('tick');
          exitFullscreenCinema();
        });
      }

      document.addEventListener('fullscreenchange', () => {
        const isFull = Boolean(document.fullscreenElement || document.webkitFullscreenElement);
        const screenEl = root.querySelector('.xp-screen');
        const fullText = root.querySelector('#xp-fullscreen-text');
        if (screenEl) screenEl.classList.toggle('is-fullscreen', isFull);
        if (fullText) fullText.textContent = isFull ? 'EXIT' : 'FULL';
      });"""

assert old_end_wiring in content, "old_end_wiring not found"
content = content.replace(old_end_wiring, new_end_wiring, 1)

# Write to preview.html and xbox-ui-preview.html
preview_path.write_text(content, encoding='utf-8')
xbox_preview_path.write_text(content, encoding='utf-8')

print("SUCCESS: Updated docs/preview.html and docs/xbox-ui-preview.html with click-to-fullscreen & full UI polish!")
