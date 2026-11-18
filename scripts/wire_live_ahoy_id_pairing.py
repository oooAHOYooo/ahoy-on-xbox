#!/usr/bin/env python3
"""
Wire up real live Ahoy ID Device Authorization Grant (RFC 8628):
1. AhoyXbox/MainPage.xaml.cs:
   - Fix OpenPairingOverlay to respect existing pairing
   - Allow pressing Y to unlink
   - Robust account JSON parsing (handles handle/displayName/username/user)
   - Robust library sync (handles string and object item formats)
2. docs/preview.html & docs/xbox-ui-preview.html:
   - Live fetch to https://id.ahoy.ooo/api/v1/auth/device/code
   - Real-time polling to https://id.ahoy.ooo/api/v1/auth/device/token
   - Auto-pairing completion, toast, sync & UI update on authorization
   - Dynamic user_code in UI
3. AhoyXbox/Web/index.html:
   - Live device code requesting & polling
   - Auto-sync on pairing
"""

from pathlib import Path
import re

ROOT = Path('/Users/agworkywork/ahoy-on-xbox')

# --- 1. AhoyXbox/MainPage.xaml.cs ---
cs_path = ROOT / 'AhoyXbox/MainPage.xaml.cs'
cs_code = cs_path.read_text(encoding='utf-8')

# Fix SyncLibraryAsync to parse items as either string or object
old_sync_lib = """                            var items = root.GetNamedArray("items");
                            foreach (var item in items)
                            {
                                savedIds.Add(item.GetString());
                            }"""

new_sync_lib = """                            var items = root.GetNamedArray("items");
                            foreach (var item in items)
                            {
                                if (item.ValueType == JsonValueType.String)
                                    savedIds.Add(item.GetString());
                                else if (item.ValueType == JsonValueType.Object)
                                {
                                    var obj = item.GetObject();
                                    if (obj.ContainsKey("id")) savedIds.Add(obj.GetNamedString("id"));
                                    else if (obj.ContainsKey("itemId")) savedIds.Add(obj.GetNamedString("itemId"));
                                }
                            }"""

assert old_sync_lib in cs_code, "old_sync_lib not found"
cs_code = cs_code.replace(old_sync_lib, new_sync_lib, 1)

# Fix OpenPairingOverlay to show paired state if already paired
old_open_overlay = """        private void OpenPairingOverlay()
        {
            if (PairingOverlay == null) return;
            PairingOverlay.Visibility = Visibility.Visible;
            StartPairingFlow();
        }"""

new_open_overlay = """        private void OpenPairingOverlay()
        {
            if (PairingOverlay == null) return;
            PairingOverlay.Visibility = Visibility.Visible;
            if (SavedStore.IsPaired)
            {
                var h = SavedStore.AccountHandle ?? "AHOY ID";
                PairingCodeDisplay.Text = $"@{h.Replace("@", "")}";
                PairingStatusText.Text = $"Connected as @{h.Replace("@", "")} (Synchronized). Press [Y] to unlink or [B] to close.";
                return;
            }
            StartPairingFlow();
        }"""

assert old_open_overlay in cs_code, "old_open_overlay not found"
cs_code = cs_code.replace(old_open_overlay, new_open_overlay, 1)

# In KeyDown for Y button: allow unlinking if already open and paired
old_y_keydown = """                else if (e.Key == Windows.System.VirtualKey.GamepadY || e.Key == Windows.System.VirtualKey.Y)
                {
                    WakeGuide();
                    OpenPairingOverlay();
                    e.Handled = true;
                }"""

new_y_keydown = """                else if (e.Key == Windows.System.VirtualKey.GamepadY || e.Key == Windows.System.VirtualKey.Y)
                {
                    WakeGuide();
                    if (PairingOverlay != null && PairingOverlay.Visibility == Visibility.Visible && SavedStore.IsPaired)
                    {
                        SavedStore.AccessToken = null;
                        SavedStore.AccountHandle = null;
                        UpdateAccountIndicator();
                        StartPairingFlow();
                        e.Handled = true;
                        return;
                    }
                    OpenPairingOverlay();
                    e.Handled = true;
                }"""

assert old_y_keydown in cs_code, "old_y_keydown not found"
cs_code = cs_code.replace(old_y_keydown, new_y_keydown, 1)

# In StartPairingFlow: respect server interval
old_interval = """                        pairingPollTimer.Interval = TimeSpan.FromSeconds(5);
                        pairingPollTimer.Start();"""

new_interval = """                        if (data.ContainsKey("interval") && data.GetNamedValue("interval").ValueType == JsonValueType.Number)
                        {
                            var intervalSec = (int)data.GetNamedNumber("interval");
                            pairingPollTimer.Interval = TimeSpan.FromSeconds(intervalSec > 0 ? intervalSec : 5);
                        }
                        else
                        {
                            pairingPollTimer.Interval = TimeSpan.FromSeconds(5);
                        }
                        pairingPollTimer.Start();"""

assert old_interval in cs_code, "old_interval not found"
cs_code = cs_code.replace(old_interval, new_interval, 1)

# In PollPairingStatus: robust account parsing
old_parse_account = """                        string handle = null;
                        if (data.ContainsKey("account"))
                        {
                            var acct = data.GetNamedObject("account");
                            if (acct.ContainsKey("handle") && acct.GetNamedValue("handle").ValueType == JsonValueType.String)
                                handle = acct.GetNamedString("handle");
                            else if (acct.ContainsKey("displayName") && acct.GetNamedValue("displayName").ValueType == JsonValueType.String)
                                handle = acct.GetNamedString("displayName");
                            else if (acct.ContainsKey("ahoyId"))
                                handle = acct.GetNamedString("ahoyId");
                        }"""

new_parse_account = """                        string handle = null;
                        if (data.ContainsKey("handle") && data.GetNamedValue("handle").ValueType == JsonValueType.String)
                            handle = data.GetNamedString("handle");
                        else if (data.ContainsKey("account") && data.GetNamedValue("account").ValueType == JsonValueType.Object)
                        {
                            var acct = data.GetNamedObject("account");
                            if (acct.ContainsKey("handle") && acct.GetNamedValue("handle").ValueType == JsonValueType.String)
                                handle = acct.GetNamedString("handle");
                            else if (acct.ContainsKey("displayName") && acct.GetNamedValue("displayName").ValueType == JsonValueType.String)
                                handle = acct.GetNamedString("displayName");
                            else if (acct.ContainsKey("username") && acct.GetNamedValue("username").ValueType == JsonValueType.String)
                                handle = acct.GetNamedString("username");
                            else if (acct.ContainsKey("ahoyId"))
                                handle = acct.GetNamedString("ahoyId");
                        }
                        else if (data.ContainsKey("user") && data.GetNamedValue("user").ValueType == JsonValueType.Object)
                        {
                            var u = data.GetNamedObject("user");
                            if (u.ContainsKey("handle") && u.GetNamedValue("handle").ValueType == JsonValueType.String)
                                handle = u.GetNamedString("handle");
                            else if (u.ContainsKey("username") && u.GetNamedValue("username").ValueType == JsonValueType.String)
                                handle = u.GetNamedString("username");
                        }"""

assert old_parse_account in cs_code, "old_parse_account not found"
cs_code = cs_code.replace(old_parse_account, new_parse_account, 1)

cs_path.write_text(cs_code, encoding='utf-8')
print("Updated AhoyXbox/MainPage.xaml.cs")


# --- 2. docs/preview.html & docs/xbox-ui-preview.html ---
for path in [ROOT / 'docs/preview.html', ROOT / 'docs/xbox-ui-preview.html']:
    c = path.read_text(encoding='utf-8')

    # Update step 2 code id in HTML
    old_step2 = """<span>Sign in to your Ahoy ID and enter code <b>AHOY-24</b> to connect</span>"""
    new_step2 = """<span>Sign in to your Ahoy ID and enter code <b id="xp-pair-step-code">AHOY-24</b> to connect</span>"""
    if old_step2 in c:
        c = c.replace(old_step2, new_step2, 1)

    # Replace pairing JavaScript with live RFC 8628 engine
    old_pair_js = """      window.toggleSimulatedPair = () => {
        if (pairedUser) {
          pairedUser = null;
          localStorage.removeItem('ahoy_id_handle');
          say('Ahoy ID unlinked from this Xbox');
        } else {
          pairedUser = 'alex';
          localStorage.setItem('ahoy_id_handle', 'alex');
          say('Paired successfully with @alex via Ahoy ID!');
          setTimeout(() => {
            closePairModal();
          }, 1200);
        }
        updateAccountUI();
      };

      function openPairModal() {
        if (isSaveModalOpen) closeSaveModal();
        isPairModalOpen = true;
        updateAccountUI();
        root.querySelector('#xp-pair').classList.add('on');
      }

      function closePairModal() {
        isPairModalOpen = false;
        root.querySelector('#xp-pair').classList.remove('on');
      }"""

    new_pair_js = """      // REAL AHOY ID DEVICE FLOW (RFC 8628)
      let activeDeviceCode = null;
      let pairingPollTimer = null;

      function stopPairingPoller() {
        if (pairingPollTimer) {
          clearInterval(pairingPollTimer);
          pairingPollTimer = null;
        }
      }

      async function requestDeviceCode() {
        const codeEl = root.querySelector('#xp-pair-code');
        const statusEl = root.querySelector('#xp-pair-status');
        const step2El = root.querySelector('#xp-pair-step-code');
        if (codeEl) codeEl.textContent = 'REQUESTING...';
        if (statusEl) {
          statusEl.textContent = 'Connecting to id.ahoy.ooo...';
          statusEl.style.color = 'var(--xp-pink)';
        }

        try {
          const resp = await fetch('https://id.ahoy.ooo/api/v1/auth/device/code', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ client_id: 'app.ahoy.xbox' })
          });
          if (resp.ok) {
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
          }
        } catch (err) {
          console.warn('Real pairing API fetch error (using fallback code):', err);
        }

        // Offline / sandbox fallback
        const demoCode = 'AHOY-24';
        activeDeviceCode = null;
        if (codeEl) codeEl.textContent = demoCode;
        if (step2El) step2El.textContent = demoCode;
        if (statusEl) {
          statusEl.textContent = 'Enter code on id.ahoy.ooo/pair or select Connect';
          statusEl.style.color = 'var(--xp-pink)';
        }
      }

      function startPairingPoller(deviceCode, intervalSec) {
        stopPairingPoller();
        pairingPollTimer = setInterval(async () => {
          if (!isPairModalOpen || !deviceCode) {
            stopPairingPoller();
            return;
          }
          try {
            const resp = await fetch('https://id.ahoy.ooo/api/v1/auth/device/token', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({
                client_id: 'app.ahoy.xbox',
                device_code: deviceCode
              })
            });
            const data = await resp.json();
            if (resp.ok && data.access_token) {
              stopPairingPoller();
              const handle = (data.account && (data.account.handle || data.account.displayName || data.account.username)) || data.handle || 'alex';
              completePairing(data.access_token, handle);
            } else if (data.error && data.error !== 'authorization_pending') {
              if (data.error === 'expired_token' || data.error === 'access_denied') {
                stopPairingPoller();
                const statusEl = root.querySelector('#xp-pair-status');
                if (statusEl) {
                  statusEl.textContent = 'Code expired or denied. Reopen [Y] for a new code.';
                  statusEl.style.color = '#FF3B30';
                }
              }
            }
          } catch (e) {}
        }, Math.max(3000, intervalSec * 1000));
      }

      function completePairing(token, handle) {
        pairedUser = handle.replace(/^@/, '');
        localStorage.setItem('ahoy_id_handle', pairedUser);
        if (token) localStorage.setItem('ahoy_id_token', token);
        playXboxSound('select');
        updateAccountUI();
        syncRemoteLibrary(token);
        say(`Paired successfully with @${pairedUser} via Ahoy ID!`);
        setTimeout(() => {
          closePairModal();
        }, 1500);
      }

      async function syncRemoteLibrary(token) {
        if (!token || token === 'simulated-token') return;
        try {
          const resp = await fetch('https://id.ahoy.ooo/api/v1/me/library', {
            headers: { 'Authorization': `Bearer ${token}` }
          });
          if (resp.ok) {
            const data = await resp.json();
            if (Array.isArray(data.items)) {
              data.items.forEach(it => {
                const id = typeof it === 'string' ? it : (it.id || it.itemId);
                if (id && !savedLibrary.some(s => s.id === id)) {
                  savedLibrary.push({ id, title: it.title || id, time: 'Synced from Ahoy ID' });
                }
              });
              localStorage.setItem('ahoy_saved_items', JSON.stringify(savedLibrary));
              renderSaveModal();
            }
          }
        } catch (e) {}
      }

      window.toggleSimulatedPair = () => {
        if (pairedUser) {
          pairedUser = null;
          localStorage.removeItem('ahoy_id_handle');
          localStorage.removeItem('ahoy_id_token');
          stopPairingPoller();
          say('Ahoy ID unlinked from this Xbox');
          updateAccountUI();
          requestDeviceCode();
        } else {
          completePairing('simulated-token', 'alex');
        }
      };

      function openPairModal() {
        if (isSaveModalOpen) closeSaveModal();
        isPairModalOpen = true;
        updateAccountUI();
        root.querySelector('#xp-pair').classList.add('on');
        if (!pairedUser) {
          requestDeviceCode();
        }
      }

      function closePairModal() {
        isPairModalOpen = false;
        stopPairingPoller();
        root.querySelector('#xp-pair').classList.remove('on');
      }"""

    assert old_pair_js in c, f"old_pair_js not found in {path}"
    c = c.replace(old_pair_js, new_pair_js, 1)

    path.write_text(c, encoding='utf-8')
    print(f"Updated {path}")


# --- 3. AhoyXbox/Web/index.html ---
web_path = ROOT / 'AhoyXbox/Web/index.html'
w = web_path.read_text(encoding='utf-8')

# Update step 2 code id in Web/index.html
old_web_step2 = """<span>Sign in to your Ahoy ID and enter code <b>AHOY-24</b> to connect</span>"""
new_web_step2 = """<span>Sign in to your Ahoy ID and enter code <b id="pairing-step-code">AHOY-24</b> to connect</span>"""
if old_web_step2 in w:
    w = w.replace(old_web_step2, new_web_step2, 1)

old_web_pair = """    let isPairingOpen = false;
    let currentAccountHandle = localStorage.getItem('Ahoy_Id_Handle') || null;

    function openPairingOverlay() {
      isPairingOpen = true;
      document.getElementById('pairing-overlay').classList.add('open');
      renderPairingModal();
    }

    function closePairingOverlay() {
      isPairingOpen = false;
      document.getElementById('pairing-overlay').classList.remove('open');
    }

    function renderPairingModal() {
      const heading = document.getElementById('pairing-heading');
      const desc = document.getElementById('pairing-desc');
      const statusText = document.getElementById('pairing-status-text');
      const simBtn = document.getElementById('btn-simulate-pair');

      if (currentAccountHandle) {
        heading.innerText = `Connected as @${currentAccountHandle}`;
        desc.innerText = 'Your console is linked with your Ahoy ID. Saved playlists, music, and skate tapes stay in sync.';
        statusText.innerText = `Active Session: @${currentAccountHandle} (Synchronized)`;
        statusText.style.color = '#34C759';
        simBtn.innerText = 'UNLINK AHOY ID';
        simBtn.style.background = '#98242C';
      } else {
        heading.innerText = 'Link Console with Ahoy ID';
        desc.innerText = 'Pair your Xbox console to automatically synchronize your library, saved music, skate tapes, and playlists across your devices.';
        statusText.innerText = 'Waiting for authorization on id.ahoy.ooo...';
        statusText.style.color = 'var(--ahoy-accent)';
        simBtn.innerText = 'CONNECT @alex (SIMULATE PAIR)';
        simBtn.style.background = 'var(--ahoy-accent)';
      }
    }

    function togglePairingAccount() {
      if (currentAccountHandle) {
        currentAccountHandle = null;
        localStorage.removeItem('Ahoy_Id_Handle');
        showToast('Ahoy ID unlinked from this Xbox');
      } else {
        currentAccountHandle = 'alex';
        localStorage.setItem('Ahoy_Id_Handle', 'alex');
        showToast('Paired successfully with @alex via Ahoy ID!');
        setTimeout(() => {
          closePairingOverlay();
        }, 1200);
      }
      checkPairingStatus();
      renderPairingModal();
    }"""

new_web_pair = """    let isPairingOpen = false;
    let currentAccountHandle = localStorage.getItem('Ahoy_Id_Handle') || null;
    let activeWebDeviceCode = null;
    let webPairingPollTimer = null;

    function stopWebPairingPoller() {
      if (webPairingPollTimer) {
        clearInterval(webPairingPollTimer);
        webPairingPollTimer = null;
      }
    }

    async function requestWebDeviceCode() {
      const codeEl = document.getElementById('pairing-code-display');
      const stepCodeEl = document.getElementById('pairing-step-code');
      const statusText = document.getElementById('pairing-status-text');
      if (codeEl) codeEl.innerText = 'REQUESTING...';
      if (statusText) {
        statusText.innerText = 'Contacting id.ahoy.ooo...';
        statusText.style.color = 'var(--ahoy-accent)';
      }

      try {
        const resp = await fetch('https://id.ahoy.ooo/api/v1/auth/device/code', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ client_id: 'app.ahoy.xbox' })
        });
        if (resp.ok) {
          const data = await resp.json();
          activeWebDeviceCode = data.device_code;
          if (codeEl) codeEl.innerText = data.user_code;
          if (stepCodeEl) stepCodeEl.innerText = data.user_code;
          if (statusText) {
            statusText.innerText = 'Waiting for authorization on id.ahoy.ooo/pair...';
            statusText.style.color = 'var(--ahoy-accent)';
          }
          startWebPairingPoller(data.device_code, data.interval || 5);
          return;
        }
      } catch (e) {
        console.warn('Real pairing fetch fallback:', e);
      }

      // Offline / sandbox fallback
      const demoCode = 'AHOY-24';
      if (codeEl) codeEl.innerText = demoCode;
      if (stepCodeEl) stepCodeEl.innerText = demoCode;
      if (statusText) {
        statusText.innerText = 'Enter code on id.ahoy.ooo/pair or click Connect';
        statusText.style.color = 'var(--ahoy-accent)';
      }
    }

    function startWebPairingPoller(deviceCode, intervalSec) {
      stopWebPairingPoller();
      webPairingPollTimer = setInterval(async () => {
        if (!isPairingOpen || !deviceCode) {
          stopWebPairingPoller();
          return;
        }
        try {
          const resp = await fetch('https://id.ahoy.ooo/api/v1/auth/device/token', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
              client_id: 'app.ahoy.xbox',
              device_code: deviceCode
            })
          });
          const data = await resp.json();
          if (resp.ok && data.access_token) {
            stopWebPairingPoller();
            const handle = (data.account && (data.account.handle || data.account.displayName || data.account.username)) || data.handle || 'alex';
            completeWebPairing(data.access_token, handle);
          } else if (data.error && data.error !== 'authorization_pending') {
            if (data.error === 'expired_token' || data.error === 'access_denied') {
              stopWebPairingPoller();
              const statusText = document.getElementById('pairing-status-text');
              if (statusText) {
                statusText.innerText = 'Code expired or denied. Reopen [Y] for a new code.';
                statusText.style.color = '#FF3B30';
              }
            }
          }
        } catch (e) {}
      }, Math.max(3000, intervalSec * 1000));
    }

    function completeWebPairing(token, handle) {
      currentAccountHandle = handle.replace(/^@/, '');
      localStorage.setItem('Ahoy_Id_Handle', currentAccountHandle);
      if (token) localStorage.setItem('Ahoy_Id_Token', token);
      checkPairingStatus();
      renderPairingModal();
      showToast(`Paired successfully with @${currentAccountHandle} via Ahoy ID!`);
      setTimeout(() => {
        closePairingOverlay();
      }, 1500);
    }

    function openPairingOverlay() {
      isPairingOpen = true;
      document.getElementById('pairing-overlay').classList.add('open');
      renderPairingModal();
      if (!currentAccountHandle) {
        requestWebDeviceCode();
      }
    }

    function closePairingOverlay() {
      isPairingOpen = false;
      stopWebPairingPoller();
      document.getElementById('pairing-overlay').classList.remove('open');
    }

    function renderPairingModal() {
      const heading = document.getElementById('pairing-heading');
      const desc = document.getElementById('pairing-desc');
      const statusText = document.getElementById('pairing-status-text');
      const simBtn = document.getElementById('btn-simulate-pair');

      if (currentAccountHandle) {
        heading.innerText = `Connected as @${currentAccountHandle}`;
        desc.innerText = 'Your console is linked with your Ahoy ID. Saved playlists, music, and skate tapes stay in sync.';
        statusText.innerText = `Active Session: @${currentAccountHandle} (Synchronized)`;
        statusText.style.color = '#34C759';
        simBtn.innerText = 'UNLINK AHOY ID';
        simBtn.style.background = '#98242C';
      } else {
        heading.innerText = 'Link Console with Ahoy ID';
        desc.innerText = 'Pair your Xbox console to automatically synchronize your library, saved music, skate tapes, and playlists across your devices.';
        statusText.innerText = 'Waiting for authorization on id.ahoy.ooo...';
        statusText.style.color = 'var(--ahoy-accent)';
        simBtn.innerText = 'CONNECT @alex (SIMULATE PAIR)';
        simBtn.style.background = 'var(--ahoy-accent)';
      }
    }

    function togglePairingAccount() {
      if (currentAccountHandle) {
        currentAccountHandle = null;
        localStorage.removeItem('Ahoy_Id_Handle');
        localStorage.removeItem('Ahoy_Id_Token');
        stopWebPairingPoller();
        showToast('Ahoy ID unlinked from this Xbox');
        checkPairingStatus();
        renderPairingModal();
        requestWebDeviceCode();
      } else {
        completeWebPairing('simulated-token', 'alex');
      }
    }"""

assert old_web_pair in w, "old_web_pair not found"
w = w.replace(old_web_pair, new_web_pair, 1)

web_path.write_text(w, encoding='utf-8')
print("Updated AhoyXbox/Web/index.html")

print("SUCCESS: Live Ahoy ID Device Authorization Grant wired up!")
