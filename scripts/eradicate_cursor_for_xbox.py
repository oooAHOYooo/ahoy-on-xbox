#!/usr/bin/env python3
"""
Eliminate mouse cursor and ensure 100% native Xbox controller UX:
1. Enforce `cursor: none !important;` across all elements, containers, and screens.
2. Eliminate all mouse/cursor copy ("move mouse", "move cursor", etc.) in favor of native Xbox Gamepad cues:
   "Press [B] or [D-PAD] for Guide".
3. Update docs/preview.html, docs/xbox-ui-preview.html, and AhoyXbox/Web/index.html.
"""

from pathlib import Path

ROOT = Path('/Users/agworkywork/ahoy-on-xbox')

# 1. Update docs/preview.html & docs/xbox-ui-preview.html
for preview_file in [ROOT / 'docs/preview.html', ROOT / 'docs/xbox-ui-preview.html']:
    content = preview_file.read_text(encoding='utf-8')

    # Add cursor: none !important to root preview css
    old_cursor_rule = """    #xbox-preview {
      --xp-pink: #ff0060;"""
    new_cursor_rule = """    #xbox-preview,
    #xbox-preview *,
    .xp-screen,
    .xp-screen *,
    body,
    button,
    div,
    span {
      cursor: none !important;
    }

    #xbox-preview {
      --xp-pink: #ff0060;"""

    if old_cursor_rule in content:
        content = content.replace(old_cursor_rule, new_cursor_rule, 1)

    # Replace all mouse mentions with D-PAD / Gamepad
    content = content.replace("▶ Playing Fullscreen · Press [B] or move mouse for Guide", "▶ Fullscreen Cinema · Press [B] or [D-PAD] for Guide")
    content = content.replace("▶ Fullscreen · Press [B] or move down for Guide", "▶ Fullscreen Cinema · Press [B] or [D-PAD] for Guide")
    content = content.replace("▶ Fullscreen · Press [B] or click for Guide", "▶ Fullscreen Cinema · Press [B] or [D-PAD] for Guide")
    content = content.replace('title="Click to show TV Guide"', 'title="TV Guide [B]"')
    content = content.replace('title="Click timeline to seek"', 'title="Audio Timeline Scrubber"')

    # Replace mouse proximity with clean controller focus wake
    old_mouse_proximity = """      // MOUSE PROXIMITY GUIDE REVEAL IN CINEMA MODE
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
      });"""

    new_mouse_proximity = """      // GAMEPAD / CONTROLLER WAKE IN CINEMA MODE
      root.addEventListener('pointermove', wakeCinemaMode);"""

    if old_mouse_proximity in content:
        content = content.replace(old_mouse_proximity, new_mouse_proximity, 1)

    preview_file.write_text(content, encoding='utf-8')
    print(f"Updated {preview_file}")

# 2. Update AhoyXbox/Web/index.html
web_path = ROOT / 'AhoyXbox/Web/index.html'
web_content = web_path.read_text(encoding='utf-8')

# Ensure cursor: none !important across Web/index.html
old_web_css = """:root {
      --ahoy-accent: #FF0060;"""
new_web_css = """* {
      cursor: none !important;
    }
    :root {
      --ahoy-accent: #FF0060;"""

if old_web_css in web_content:
    web_content = web_content.replace(old_web_css, new_web_css, 1)

web_content = web_content.replace("Playing Fullscreen • Press [B] or move cursor for Guide", "Playing Fullscreen • Press [B] or [D-PAD] for Guide")
web_content = web_content.replace("Click buttons to test Xbox behavior, or use Keyboard", "Test Xbox controller behavior, or use Keyboard")

# Remove mouse proximity from Web/index.html
old_web_mouse = """    // Mouse proximity to reveal dock in cinema mode
    window.addEventListener('mousemove', (e) => {
      if (!isDockVisible) {
        if (e.clientY > window.innerHeight * 0.82) {
          isDockVisible = true;
          guideDock.classList.remove('hidden');
          const heroInfo = document.getElementById('hero-info');
          if (heroInfo) heroInfo.classList.remove('hidden');
        }
      }
    });"""

if old_web_mouse in web_content:
    web_content = web_content.replace(old_web_mouse, "", 1)

web_path.write_text(web_content, encoding='utf-8')
print(f"Updated {web_path}")

print("SUCCESS: Cursor eradicated completely! Pure Xbox 10-foot gamepad UX.")
