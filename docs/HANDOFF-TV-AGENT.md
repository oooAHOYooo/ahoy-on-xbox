# Ahoy TV — Engineering Handoff & Implementation Specification
**For:** Amazon Fire TV (Kotlin/Media3) & Roku (BrightScript/SceneGraph)  
**Date:** November 10, 2026  
**Target Repository:** `/Users/agworkywork/Documents/ChatGPT/ahoy-on-tv-apps`  
**Git Remote:** `https://github.com/oooAHOYooo/ahoy-on-tv.git`  
**Design Reference:** `ahoy-on-xbox` (`docs/TV-UI-CONTRACT.md` and `AhoyXbox/MainPage.xaml`)

---

## 1. Objective
Bring **Amazon Fire TV** and **Roku** to complete visual, behavioral, and API parity with the **Xbox TV app**, adhering strictly to the shared **Ahoy 10-foot TV UI contract**. The apps must share the live media API endpoints, design tokens, focus navigation semantics, and queue playback models.

---

## 2. API & Data Architecture (Shared Across Platforms)

All Ahoy clients (Xbox, Fire TV, Roku) must consume the same centralized live API infrastructure:

* **Production API Base:** `https://app.ahoy.ooo`
* **Feeds Ingested at Startup:**
  1. `https://app.ahoy.ooo/api/tv` (Live channel queues: 101 Live Shows, 102 Music Videos, 103 Films, 104 Misc)
  2. `https://app.ahoy.ooo/api/videos` (VOD catalog)
  3. `https://app.ahoy.ooo/api/music` (Audio queues)
  4. `https://app.ahoy.ooo/api/podcasts` (Audio/video podcasts; MP4s in `audio_url` are classified as video podcasts)
* **Fallback & Cache:** If network fails or times out, fallback to local cached JSON schema (`shared/sample-catalog.json`).
* **Catalog Schema:** Strictly validated against `shared/catalog.schema.json`.

---

## 3. Visual & UI Parity (The Xbox Contract)

The screen composition must match `ahoy-on-xbox` exactly:

### 3.1 Design Tokens
* **Background:** `#000000` (Pitch black stage)
* **Accent & Focus Outline:** `#FF0060` (Ahoy Hot Pink — 3dp / 3px solid border on active/focused item)
* **Surfaces & Cards:** `#141418` (shelf background) and `#1C1C22` (unfocused card surface)
* **Primary Text:** `#FFFFFF` (High contrast bold titles)
* **Secondary Text:** `#8E8E93` (Muted metadata, channel numbers, host names)
* **Card Corner Radius:** 18dp (Fire TV) / ~18px (Roku)
* **Card Dimensions:** 250px / 250dp width × 154px / 154dp height (16:9 thumbnail ratio)

### 3.2 Screen Layout Composition (Top to Bottom)
1. **Background Stage:** Full-screen video playback or high-resolution hero artwork backdrop covering 100% of the screen.
2. **Top Header Bar:**
   * Left: White Ahoy wordmark logo.
   * Center: 4 Section Navigation Tabs in exact order:
     `LIVE TV` | `ON DEMAND` | `MUSIC` | `PODCASTS` (or `RADIO`)
   * Right: Status indicator (`LIVE` pill with red/pink dot, or connection status).
3. **Hero / Program Info Block (Lower-Left Overlay):**
   * Channel Number & Badge (e.g., `CH 101 • LIVE SHOWS`).
   * Main Title (Bold, 32sp+).
   * Host / Artist / Subtitle.
   * Description snippet (2 lines maximum with truncation).
   * Primary Action Button (Solid `#FF0060` background: "Play Channel", "Resume", or "Fullscreen").
4. **Bottom Channel Shelf (Horizontal Scrolling Carousel):**
   * Displays 4 visible cards at a time with smooth horizontal scrolling.
   * Unfocused cards: Dimmed (opacity 0.7) with dark `#1C1C22` base.
   * Focused card: Scaled 1.05x, 100% opacity, crisp `#FF0060` 3px border outline.

---

## 4. Interaction & Remote Control Semantics

* **Focus vs. Select (Critical Separation):**
  * Moving focus to a card **previews** the metadata and hero backdrop in the lower-left info block **WITHOUT** interrupting current video playback.
  * Pressing `Select` / `OK` tunes the channel or initiates full playback of the new stream.
* **Directional Navigation:**
  * `D-pad Left / Right`: Scrolls through the bottom shelf cards.
  * `D-pad Up`: Moves focus from the shelf to the Hero Action button, then up to the Section Header tabs.
  * `D-pad Down`: Drops focus back down to the shelf.
* **Back Handling:**
  * Pressing `Back` while in playback reveals the UI guide overlay.
  * Pressing `Back` while browsing returns to the previous section or defaults to Channel 101. Never exit the app on a single accidental back press.
* **Playback Controls:**
  * `Play / Pause` button on remote toggles playback instantly with a non-intrusive on-screen HUD indicator.

---

## 5. Implementation Status & Code Map (`ahoy-on-tv`)

### 5.1 Fire TV (`firetv/`)
* **Framework:** Kotlin, Android TV, Media3 ExoPlayer (`MediaSessionService`).
* **Uncommitted Work Ready to Review:**
  * `firetv/app/src/main/java/ooo/ahoy/tv/MainActivity.kt`: Layout binding and focus handling.
  * `firetv/app/src/main/java/ooo/ahoy/tv/BrowseState.kt`: Encapsulates section indexing, shelf sliding windows (`shelfStart(slots = 4)`), and selection wrapping.
  * `firetv/app/src/main/res/layout/tv_home.xml`: Full-screen hero + bottom shelf constraint layout.
  * `firetv/app/src/main/res/drawable/card_outline.xml`: Pink `#FF0060` stroke for focus state.
* **Build Command:**
  ```sh
  cd firetv
  ./gradlew :app:assembleDebug :app:testDebugUnitTest
  ```
* **Release Signing:** Keystore is located at `/Users/agworkywork/ahoy-release-key.keystore`.

### 5.2 Roku (`roku/`)
* **Framework:** Roku SceneGraph XML + BrightScript (`roku/components/`).
* **Components:**
  * `MainScene.xml` & `MainScene.brs`: Root scene managing video node, hero metadata, and section state.
  * `XboxChannelRow.xml` & `XboxChannelRow.brs`: SceneGraph `MarkupGrid` / custom item row matching Xbox card layout and `#FF0060` focus ring.
  * Direct-to-play deep linking (`movie`, `episode`, `livefeed`).
* **Packaging & Validation:**
  ```sh
  python3 scripts/package_roku.py
  # Generates dist/ahoy-roku.zip ready for sideloading
  ```

---

## 6. Verification & Definition of Done
1. **Visual Parity:** Side-by-side screenshot review against Xbox layout shows matching typography hierarchy, 250x154 card proportions, `#FF0060` outlines, and 4-slot shelf layout.
2. **Focus Test:** D-pad navigation moves cleanly between tabs, hero actions, and shelf cards without focus traps.
3. **Playback Test:** Tuning channel 101–104 plays HLS/MP4 streams with automatic advancement and loop.
4. **Offline Resilience:** App gracefully falls back to cached catalog if Wi-Fi is temporarily disconnected.
