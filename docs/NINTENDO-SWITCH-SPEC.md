# Ahoy TV — Nintendo Switch Technical & Release Specification

**Document Version:** 1.0  
**Target Platform:** Nintendo Switch (OLED, Standard, Lite)  
**Distribution Target:** Nintendo eShop  
**Source Baseline:** Ahoy TV Shared UI Contract (`docs/TV-UI-CONTRACT.md`)

---

## 1. Executive Summary & Timeline Reality Check

> [!WARNING] **Launch Feasibility Warning (1-Week eShop Target)**  
> Releasing an app to the public on the Nintendo eShop within **1 week (7 days)** is **impossible** under Nintendo's official publisher policies.
>
> 1. **Non-Game Media Policy:** Unlike Xbox or Android, Nintendo does not operate an open app store. Streaming media apps (such as YouTube, Crunchyroll, or Hulu) require bespoke **Nintendo Business Development (BizDev) approval** and special licensing agreements.
> 2. **Hardware & Devkit Lead Time:** Official Switch software cannot be deployed or tested on retail hardware. You must apply for the Nintendo Developer Program (NDP), sign NDAs, and purchase physical devkits (SDEV or EDEV), which typically takes **2 to 4 weeks** to ship and configure.
> 3. **Nintendo Lotcheck (QA Certification):** Official QA review ("Lotcheck") requires **2 to 4 weeks minimum** per submission cycle.

### What CAN Be Done in 7 Days (Target: Next Tuesday)
- **Day 1–3:** Implement a standalone Switch-compliant controller prototype in **Unity** (or native C++ / SDL2) implementing the Ahoy 10-foot UI contract.
- **Day 4–5:** Implement Joy-Con / Pro Controller input mappings, dynamic 720p/1080p scaling, and hardware video playback.
- **Day 6–7:** Package an internal proof-of-concept (deployable to a homebrew test Switch via Atmosphere/libnx or executable in Unity Switch simulation mode) and submit the official media application pitch to Nintendo Developer Relations.

---

## 2. Technical Architecture & Tech Stack

### 2.1 Why UWP / XAML Cannot Be Used
The current Xbox implementation uses C# and UWP (Universal Windows Platform / WinUI), which runs exclusively on Windows 10/11 and Xbox OS. Nintendo Switch runs **Horizon OS** (a proprietary microkernel). It does not support UWP, .NET Native, or general web runtime wrappers.

### 2.2 Recommended Engine: Unity (C#) with Nintendo Switch Build Support
| Component | Xbox Baseline (Current) | Nintendo Switch Recommendation |
| :--- | :--- | :--- |
| **Runtime / Engine** | UWP / WinUI (XAML + C#) | **Unity 2022.3 LTS / 6000 LTS** (with NintendoSDK IL2CPP) |
| **UI Framework** | XAML Controls / FocusManager | **Unity UI (uGUI) or UI Toolkit** with native directional navigation |
| **Video Engine** | `Windows.Media.Playback.MediaPlayer` | **AVPro Video** (RenderHeads) or Unity `VideoPlayer` (using Switch hardware NVDEC) |
| **Network / Catalog** | `HttpClient` (JSON) | `UnityWebRequest` / `HttpClient` (HTTPS) |
| **Input Handling** | `Windows.Gaming.Input` | **Unity Input System** + Nintendo Switch Joy-Con / Pro Controller integration |

*(Alternative for internal homebrew / modded testing only: C++20 using `libnx`, `deko3d` or SDL2, and `ffmpeg` / `mpv`.)*

---

## 3. Hardware & System Constraints

The Nintendo Switch is a hybrid console powered by an NVIDIA Tegra X1 SoC (4x ARM Cortex-A57 @ 1.02 GHz, Maxwell GPU).

### 3.1 Display Modes & Resolution Scaling
| Mode | Screen / Output | Resolution | Target Framerate |
| :--- | :--- | :--- | :--- |
| **Handheld / Tabletop** | Built-in 6.2" LCD / 7.0" OLED / 5.5" Lite | **1280 x 720 (720p)** | 60 FPS (UI), 30/60 FPS (Video) |
| **Docked (TV)** | External HDMI TV | **1920 x 1080 (1080p)** | 60 FPS (UI), 30/60 FPS (Video) |

- **Hot-Plugging (Docking / Undocking):** The app must handle dynamic display switching between 720p and 1080p seamlessly without dropping audio frames, restarting playback, or freezing the UI.
- **TV Safe Area:** Docked mode must respect a **5% overscan margin (safe zone)**, identical to the Xbox baseline.

### 3.2 Video & Audio Decoding Profile
- **Video Codec:** H.264 / AVC (Baseline, Main, High Profile up to Level 4.2) or H.265 / HEVC (Main Profile).
- **Video Bitrate:** Max 15–20 Mbps for 1080p60; recommended 4–8 Mbps for smooth Wi-Fi streaming.
- **Audio Codec:** AAC-LC (Stereo, up to 48 kHz, 192–320 kbps) or PCM.
- **Streaming Protocols:** HLS (HTTP Live Streaming) or progressive MP4 over HTTPS (TLS 1.2 / 1.3).
- **Hardware Acceleration:** Must utilize the Switch NVDEC hardware block to minimize battery drain in handheld mode.

---

## 4. Input & Control Mapping

The Switch must support multiple controller configurations and the built-in capacitive touchscreen.

### 4.1 Controller Mapping (Adhering to `TV-UI-CONTRACT.md`)

```
   [ L / ZL ] Prev Channel                        [ R / ZR ] Next Channel
      \                                                  /
    ( - ) Minus [Guide / Search]                ( + ) Plus [Fullscreen / Menu]
          \                                            /
       [ + Control Pad ]                         ( X ) Save / Favorite
        Navigate Grid                              /   \
                                       ( Y ) Pairing    ( A ) Select / Play
       ( L Stick ) Move Focus                      \   /
                                                  ( B ) Back
```

| Shared Action | Xbox Mapping | Nintendo Switch Mapping | Notes |
| :--- | :--- | :--- | :--- |
| **Navigate** | D-Pad / Left Stick | **+ Control Pad / Left Stick** | Moves focus between tabs and cards. |
| **Select / Tune** | A (Bottom) | **A Button (Right)** | *Note: Nintendo standard uses A (Right) for confirm.* |
| **Back / Guide** | B (Right) | **B Button (Bottom)** | *Note: Nintendo standard uses B (Bottom) for cancel/back.* |
| **Save / Favorite**| X (Left) | **X Button (Top)** | Toggles item bookmark/save. |
| **Account Pairing**| Y (Top) | **Y Button (Left)** | Opens Ahoy pairing overlay. |
| **Channel Prev/Next**| LB / RB | **L / R (or ZL / ZR)** | Cycles through Live channels 101–104. |
| **Fullscreen** | On-screen action | **+ Button (Plus) / Tap Video** | Expands to full screen video player. |
| **Touchscreen** | N/A | **Tap to focus/select, Drag to scroll** | Required for Handheld / Switch Lite mode. |

### 4.2 Supported Controller Styles
Under Nintendo Lotcheck Guidelines, apps must declare and handle:
1. **Handheld Mode** (Joy-Cons attached to console).
2. **Dual Joy-Con Grip / Attached** (Wireless).
3. **Nintendo Switch Pro Controller** (Wireless / USB).
4. **Single Joy-Con (Horizontal / Vertical)** — *Optional for media apps, but if unsupported, must gracefully trigger the system Controller Support Applet (`nn::hid::ShowControllerSupport`).*

---

## 5. Nintendo Technical Guidelines (Lotcheck Compliance)

To pass Nintendo certification, the application must strictly adhere to the **Nintendo Technical Guidelines (NX Guidelines)**:

1. **System Sleep / Wake Transitions:**
   - On console sleep (Power button or Home button hold): Immediately pause audio and video decode; release or idle network connections.
   - On wake: Resume smoothly; handle potential network drops or IP address changes with a retry prompt.
2. **Network Interruption & Airplane Mode:**
   - If Wi-Fi is lost or Airplane Mode is engaged, do not crash or infinite-spin. Display an informative user dialog formatted with official Nintendo terminology.
3. **Controller Connection / Disconnection:**
   - If a controller runs out of battery or disconnects, the app must pause playback and present the system controller reconnection applet.
4. **Audio Muting Rules:**
   - When undocked with headphones plugged in: If headphones are removed, the system pauses audio and switches to internal speakers. The app must respect system volume limits and parental controls.
5. **Memory & Thermal Budget:**
   - Maximum available system RAM for applications: ~3.2 GB (of 4.0 GB physical LPDDR4).
   - Ahoy TV media buffer target: `< 250 MB` total memory footprint.
   - Thermal throttling: Must not exceed 60% continuous CPU load to prevent loud fan spin and excessive battery drain in handheld mode.
6. **Nintendo Naming & Terminology Rules:**
   - Never use "controller", "D-Pad", "Start", or "Select" in UI text or help prompts.
   - Must use exact official terms: **"+ Control Pad"**, **"Left Stick"**, **"+ Button"**, **"- Button"**, **"Joy-Con"**, and **"Nintendo eShop"**.

---

## 6. Project Roadmap & Milestones

### Phase 1: 7-Day Sprint (Switch Prototype Milestone)
*Goal: Working controller-driven Ahoy TV client running on Switch hardware simulation and homebrew/test environment.*

- [ ] **Day 1: Project Scaffolding:** Create Unity 2022.3 LTS project with 16:9 1080p/720p canvas.
- [ ] **Day 2: UI Contract Layout:** Port Ahoy header, Live TV, On Demand, Music, and Radio shelves with `#FF0060` focus styling (`TV-UI-CONTRACT.md`).
- [ ] **Day 3: Input & Focus System:** Implement Joy-Con, Pro Controller, and touch navigation. Swap A/B orientation for Nintendo layout.
- [ ] **Day 4: Video Engine Integration:** Hook up HLS/MP4 video player with automated queue advancement, hero preview, and fullscreen toggle.
- [ ] **Day 5: Docked / Undocked Handling:** Test dynamic resolution switching between 1280x720 and 1920x1080.
- [ ] **Day 6: Catalog Integration:** Ingest Ahoy catalog JSON over HTTPS with local fallback cache.
- [ ] **Day 7: Internal Review & Submission Pitch:** Produce demo video capture and prepare Nintendo Developer Partner pitch deck.

### Phase 2: Official Nintendo eShop Release Path (8–14 Weeks)
*Goal: Certified public launch on the Nintendo eShop.*

1. **Week 1–3: Nintendo BizDev Pitch & Onboarding:**
   - Apply at `developer.nintendo.com`.
   - Submit business pitch to Nintendo of America / Nintendo Co., Ltd. for a non-game streaming application.
   - Sign Master NDA and Developer Agreement.
2. **Week 4–5: Devkit Procurement & SDK Setup:**
   - Order Nintendo Switch SDEV/EDEV units.
   - Install **NintendoSDK** and Unity Nintendo Switch Build Support extension.
3. **Week 6–8: Native SDK Integration:**
   - Integrate `nn::hid` (controllers), `nn::oe` (performance modes / sleep), `nn::account` (Nintendo User Accounts), and `nn::err` (error dialogs).
   - Implement IARC age rating integration (Free rating for eShop).
4. **Week 9–10: Internal QA & Guidelines Check:**
   - Run Nintendo Guideline Check Tool (GCT).
   - Verify battery endurance, sleep/wake, and memory leak tests over 24-hour looped video playback.
5. **Week 11–13: Nintendo Lotcheck (Certification):**
   - Submit NSP/NCA package to Nintendo Lotcheck.
   - Address any bug reports / guideline violations (typically 1–2 cycles).
6. **Week 14: eShop Staging & Worldwide Launch:**
   - Finalize store assets (screenshots, trailer, icon, legal text).
   - Release live on Nintendo eShop worldwide.
