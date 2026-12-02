'use strict';

(function () {
  var HOSTED_ORIGIN = 'https://app.ahoy.ooo';
  var game = document.getElementById('game');
  var statusEl = document.getElementById('status');
  var rolePill = document.getElementById('role-pill');
  var query = new URLSearchParams(location.search);
  var isXbox = query.has('xbox');
  var mode = (isXbox || query.has('tv')) ? 'tv' : (query.has('join') ? 'join' : 'host');

  var apiUrl = HOSTED_ORIGIN + '/odd-air/api';
  var webBaseUrl = HOSTED_ORIGIN + '/odd-air/';
  var session = null;
  var state = null;
  var busy = false;
  var lastView = '';
  var requestVersion = 0;

  function storageKey() {
    return 'odd-air-v2-' + mode;
  }

  function loadSession() {
    try {
      var raw = sessionStorage.getItem(storageKey());
      session = raw ? JSON.parse(raw) : null;
      var urlCode = (query.get('join') || query.get('code') || '').trim().toUpperCase();
      if (urlCode && session && session.code !== urlCode) {
        session = null;
      }
    } catch (err) {
      session = null;
    }
  }

  function remember(value) {
    session = value;
    try {
      if (value) sessionStorage.setItem(storageKey(), JSON.stringify(value));
      else sessionStorage.removeItem(storageKey());
    } catch (err) {
      // Session still works in-memory when storage is restricted.
    }
  }

  function setMode(nextMode) {
    mode = nextMode;
    state = null;
    lastView = '';
    statusEl.textContent = '';
    document.body.className = mode === 'tv' ? 'tv-mode' : '';
    loadSession();
    if (session && session.code) {
      poll();
    } else {
      render();
    }
  }

  function add(parent, tag, text, className) {
    var el = document.createElement(tag);
    if (text) el.textContent = text;
    if (className) el.className = className;
    parent.appendChild(el);
    return el;
  }

  function btn(parent, text, onClick, secondary) {
    var b = add(parent, 'button', text, secondary ? 'secondary' : '');
    b.type = 'button';
    b.onclick = onClick;
    return b;
  }

  function field(form, labelText, tag, initialValue, maxLen, required) {
    var lbl = add(form, 'label', labelText);
    var input = add(lbl, tag);
    input.value = initialValue || '';
    input.required = required !== false;
    if (maxLen) input.maxLength = maxLen;
    return input;
  }

  // --- Zero-dependency ISO-18004 QR Code SVG generator (Byte mode, ECC Level L, V1-V5) ---
  var QR_VERSIONS = [
    null,
    { size: 21, dataBytes: 19, ecBytes: 7, align: [] },
    { size: 25, dataBytes: 34, ecBytes: 10, align: [6, 18] },
    { size: 29, dataBytes: 55, ecBytes: 15, align: [6, 22] },
    { size: 33, dataBytes: 80, ecBytes: 20, align: [6, 26] },
    { size: 37, dataBytes: 108, ecBytes: 26, align: [6, 30] }
  ];

  function gfMul(a, b) {
    var p = 0;
    for (var i = 0; i < 8; i++) {
      if (b & 1) p ^= a;
      var hi = a & 0x80;
      a = (a << 1) & 0xff;
      if (hi) a ^= 0x1d;
      b >>= 1;
    }
    return p;
  }

  function rsEncode(data, ecLen) {
    var gen = [1];
    var exp = 1;
    for (var i = 0; i < ecLen; i++) {
      var next = new Array(gen.length + 1);
      for (var k = 0; k < next.length; k++) next[k] = 0;
      for (var j = 0; j < gen.length; j++) {
        next[j] ^= gen[j];
        next[j + 1] ^= gfMul(gen[j], exp);
      }
      gen = next;
      exp = gfMul(exp, 2);
    }
    var rem = new Array(ecLen);
    for (var r = 0; r < ecLen; r++) rem[r] = 0;
    for (var d = 0; d < data.length; d++) {
      var factor = data[d] ^ rem[0];
      rem.shift();
      rem.push(0);
      for (var g = 0; g < ecLen; g++) {
        rem[g] ^= gfMul(gen[g + 1], factor);
      }
    }
    return rem;
  }

  function utf8Bytes(str) {
    var out = [];
    for (var i = 0; i < str.length; i++) {
      var c = str.charCodeAt(i);
      if (c < 0x80) out.push(c);
      else if (c < 0x800) {
        out.push(0xc0 | (c >> 6), 0x80 | (c & 0x3f));
      } else {
        out.push(0xe0 | (c >> 12), 0x80 | ((c >> 6) & 0x3f), 0x80 | (c & 0x3f));
      }
    }
    return out;
  }

  function buildQrSvg(text) {
    var payload = utf8Bytes(text);
    var ver = 1;
    while (ver <= 5 && QR_VERSIONS[ver].dataBytes - 2 < payload.length) ver++;
    if (ver > 5) return null;

    var spec = QR_VERSIONS[ver];
    var bits = [];
    function pushBits(val, len) {
      for (var i = len - 1; i >= 0; i--) bits.push((val >> i) & 1);
    }
    pushBits(4, 4); // Byte mode
    pushBits(payload.length, 8);
    for (var b = 0; b < payload.length; b++) pushBits(payload[b], 8);
    var capacityBits = spec.dataBytes * 8;
    for (var t = 0; t < 4 && bits.length < capacityBits; t++) bits.push(0);
    while (bits.length % 8 !== 0) bits.push(0);

    var dataCodewords = [];
    for (var bi = 0; bi < bits.length; bi += 8) {
      var byteVal = 0;
      for (var bit = 0; bit < 8; bit++) byteVal = (byteVal << 1) | bits[bi + bit];
      dataCodewords.push(byteVal);
    }
    var padBytes = [0xec, 0x11];
    var padIdx = 0;
    while (dataCodewords.length < spec.dataBytes) {
      dataCodewords.push(padBytes[padIdx % 2]);
      padIdx++;
    }

    var allCodewords = dataCodewords.concat(rsEncode(dataCodewords, spec.ecBytes));
    var n = spec.size;
    var grid = [];
    var reserved = [];
    for (var r = 0; r < n; r++) {
      grid.push(new Array(n));
      reserved.push(new Array(n));
    }

    function setModule(r, c, dark) {
      if (r >= 0 && r < n && c >= 0 && c < n) {
        grid[r][c] = !!dark;
        reserved[r][c] = true;
      }
    }

    function placeFinder(row, col) {
      for (var dr = -1; dr <= 7; dr++) {
        for (var dc = -1; dc <= 7; dc++) {
          var inside = dr >= 0 && dr <= 6 && dc >= 0 && dc <= 6;
          var border = dr === 0 || dr === 6 || dc === 0 || dc === 6;
          var center = dr >= 2 && dr <= 4 && dc >= 2 && dc <= 4;
          setModule(row + dr, col + dc, inside && (border || center));
        }
      }
    }

    placeFinder(0, 0);
    placeFinder(0, n - 7);
    placeFinder(n - 7, 0);

    if (spec.align.length) {
      var ar = spec.align[1];
      var ac = spec.align[1];
      for (var adr = -2; adr <= 2; adr++) {
        for (var adc = -2; adc <= 2; adc++) {
          var darkAlign = Math.max(Math.abs(adr), Math.abs(adc)) !== 1;
          setModule(ar + adr, ac + adc, darkAlign);
        }
      }
    }

    for (var ti = 8; ti < n - 8; ti++) {
      if (!reserved[6][ti]) setModule(6, ti, ti % 2 === 0);
      if (!reserved[ti][6]) setModule(ti, 6, ti % 2 === 0);
    }
    setModule(n - 8, 8, true);

    for (var fi = 0; fi < 9; fi++) {
      if (!reserved[8][fi]) reserved[8][fi] = true;
      if (!reserved[fi][8]) reserved[fi][8] = true;
    }
    for (var fj = 0; fj < 8; fj++) {
      if (!reserved[8][n - 1 - fj]) reserved[8][n - 1 - fj] = true;
      if (!reserved[n - 1 - fj][8]) reserved[n - 1 - fj][8] = true;
    }

    var streamBits = [];
    for (var cw = 0; cw < allCodewords.length; cw++) {
      for (var sb = 7; sb >= 0; sb--) streamBits.push((allCodewords[cw] >> sb) & 1);
    }

    var bitPtr = 0;
    var upward = true;
    for (var col = n - 1; col >= 1; col -= 2) {
      if (col === 6) col--;
      for (var step = 0; step < n; step++) {
        var row = upward ? (n - 1 - step) : step;
        for (var dx = 0; dx < 2; dx++) {
          var cx = col - dx;
          if (!reserved[row][cx]) {
            var bitVal = bitPtr < streamBits.length ? streamBits[bitPtr++] : 0;
            if ((row + cx) % 2 === 0) bitVal ^= 1; // Mask 0
            grid[row][cx] = bitVal === 1;
          }
        }
      }
      upward = !upward;
    }

    // Format info for ECC Level L (01) + Mask 0 (000) => 0x77c4 (bit 14 MSB .. bit 0 LSB)
    var fmt = 0x77c4;
    var fmtCoordsTL = [
      [8, 0], [8, 1], [8, 2], [8, 3], [8, 4], [8, 5], [8, 7], [8, 8],
      [7, 8], [5, 8], [4, 8], [3, 8], [2, 8], [1, 8], [0, 8]
    ];
    for (var fa = 0; fa < 15; fa++) {
      var fBit = ((fmt >> (14 - fa)) & 1) === 1;
      grid[fmtCoordsTL[fa][0]][fmtCoordsTL[fa][1]] = fBit;
      if (fa < 7) grid[n - 1 - fa][8] = fBit;
      else grid[8][n - 15 + fa] = fBit;
    }

    var quiet = 3;
    var total = n + quiet * 2;
    var dPath = '';
    for (var y = 0; y < n; y++) {
      for (var x = 0; x < n; x++) {
        if (grid[y][x]) {
          dPath += 'M' + (x + quiet) + ',' + (y + quiet) + 'h1v1h-1z';
        }
      }
    }
    var ns = 'http://www.w3.org/2000/svg';
    var svg = document.createElementNS(ns, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + total + ' ' + total);
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'QR code to join room');
    var rect = document.createElementNS(ns, 'rect');
    rect.setAttribute('width', String(total));
    rect.setAttribute('height', String(total));
    rect.setAttribute('fill', '#ffffff');
    svg.appendChild(rect);
    var path = document.createElementNS(ns, 'path');
    path.setAttribute('d', dPath);
    path.setAttribute('fill', '#10111c');
    svg.appendChild(path);
    return svg;
  }

  function joinUrlFor(code) {
    return webBaseUrl + '?join=' + encodeURIComponent(code);
  }

  function renderRoster(parent, players, phase) {
    if (!players || !players.length) {
      add(parent, 'p', 'Waiting for players…', 'muted');
      return;
    }
    var ul = add(parent, 'ul', '', 'roster');
    for (var i = 0; i < players.length; i++) {
      var p = players[i];
      var done = (phase === 'write' && p.answered) || (phase === 'vote' && p.voted);
      var label = p.name;
      if (phase === 'write' || phase === 'vote') {
        label = (done ? '✓ ' : '') + p.name;
      } else if (phase === 'reveal' || phase === 'final') {
        label = p.name + ' · ' + p.score;
      }
      add(ul, 'li', label, done ? 'done' : '');
    }
  }

  function shareInvite(url, code) {
    if (navigator.share) {
      navigator.share({
        title: 'Join AHOY Party Game',
        text: 'Join room ' + code + ' on AHOY Party Game!',
        url: url
      }).catch(function () {});
      return;
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(url).then(function () {
        statusEl.textContent = 'Invite link copied to clipboard.';
      }, function () {
        statusEl.textContent = url;
      });
    } else {
      statusEl.textContent = url;
    }
  }

  function updateRolePill() {
    if (!state) {
      if (mode === 'tv') {
        rolePill.hidden = false;
        rolePill.textContent = isXbox ? 'Xbox Big Screen' : 'TV Display';
      } else {
        rolePill.hidden = true;
      }
      return;
    }
    rolePill.hidden = false;
    if (mode === 'tv') {
      rolePill.textContent = 'TV · Room ' + state.code;
    } else if (state.isHost && state.isPlayer) {
      rolePill.textContent = 'Host · ' + state.playerName + ' · ' + state.code;
    } else if (state.isHost) {
      rolePill.textContent = 'Host · Room ' + state.code;
    } else if (state.isPlayer) {
      rolePill.textContent = state.playerName + ' · Room ' + state.code;
    } else {
      rolePill.textContent = 'Room ' + state.code;
    }
  }

  function renderLanding() {
    if (mode === 'tv') {
      add(game, 'h2', 'Show a room on TV');
      add(game, 'p', 'Host from any phone at app.ahoy.ooo/odd-air, then enter the 4-letter room code below to show prompts, QR code, and scores on the big screen.');
      var tvForm = add(game, 'form');
      var tvCode = field(tvForm, 'Room code', 'input', query.get('code') || '', 4, true);
      tvCode.className = 'code-input';
      tvCode.placeholder = 'ABCD';
      tvCode.autocapitalize = 'characters';
      tvCode.autocomplete = 'off';
      add(tvForm, 'button', 'Watch room');
      tvForm.onsubmit = function (event) {
        event.preventDefault();
        watchRoom(tvCode.value);
      };
      if (!isXbox) {
        var barTv = add(game, 'div', '', 'mode-bar');
        btn(barTv, 'Host a room instead', function () { setMode('host'); }, true);
        btn(barTv, 'Join as a player', function () { setMode('join'); }, true);
      }
      return;
    }

    if (mode === 'join') {
      add(game, 'h2', 'Join the broadcast');
      add(game, 'p', 'No account or app needed — play on Wi-Fi or cellular.', 'muted');
      var joinForm = add(game, 'form');
      var codeInput = field(joinForm, 'Room code', 'input', (query.get('join') || '').toUpperCase(), 4, true);
      codeInput.className = 'code-input';
      codeInput.autocapitalize = 'characters';
      codeInput.autocomplete = 'off';
      var nameInput = field(joinForm, 'Your nickname', 'input', '', 24, true);
      nameInput.placeholder = 'Up to 24 characters';
      add(joinForm, 'button', 'Join room');
      joinForm.onsubmit = function (event) {
        event.preventDefault();
        submit('join', nameInput.value, codeInput.value.trim().toUpperCase());
      };
      var barJoin = add(game, 'div', '', 'mode-bar');
      btn(barJoin, 'Create a room instead', function () { setMode('host'); }, true);
      btn(barJoin, 'TV display mode', function () { setMode('tv'); }, true);
      return;
    }

    add(game, 'h2', 'A broadcast only your friends could make');
    add(game, 'p', 'One phone hosts, and everyone else joins from their phone browser over Wi-Fi or cellular. Pitch a ridiculous idea across 3 rounds, then vote for your favorite.');
    var createForm = add(game, 'form');
    var hostName = field(createForm, 'Your nickname (optional — enter to pitch & vote too)', 'input', '', 24, false);
    hostName.placeholder = 'Leave blank to host without playing';
    add(createForm, 'button', 'Create room');
    createForm.onsubmit = function (event) {
      event.preventDefault();
      submit('create', hostName.value.trim());
    };

    var barHost = add(game, 'div', '', 'mode-bar');
    btn(barHost, 'Join with a room code', function () { setMode('join'); }, true);
    btn(barHost, 'Show on TV / Xbox', function () { setMode('tv'); }, true);
  }

  function renderLobby() {
    var code = state.code || (session && session.code) || '';
    var inviteUrl = joinUrlFor(code);
    var showInvite = state.isHost || mode === 'tv';

    add(game, 'h2', (state.isPlayer && !state.isHost) ? 'You’re in!' : 'Get the crew on air');

    if (showInvite) {
      var grid = add(game, 'div', '', 'lobby-grid');
      var infoCol = add(grid, 'div');
      add(infoCol, 'h3', 'Room Code');
      add(infoCol, 'strong', code, 'code');
      var link = add(infoCol, 'a', inviteUrl, 'join-link');
      link.href = inviteUrl;
      add(infoCol, 'p', 'Scan the QR code or tap the link to join from any phone — Wi-Fi or cellular.', 'muted');
      if (state.isHost) {
        var shareRow = add(infoCol, 'div');
        btn(shareRow, 'Share invite link', function () { shareInvite(inviteUrl, code); }, true);
        add(infoCol, 'p', 'On Xbox? Open Party Game and enter ' + code + ' to put prompts & scores on the TV.', 'muted');
      }

      var qrCol = add(grid, 'div', '', 'qr-wrap');
      var qrBox = add(qrCol, 'div', '', 'qr-box');
      var svg = buildQrSvg(inviteUrl);
      if (svg) qrBox.appendChild(svg);
      add(qrCol, 'p', 'Scan with phone camera', 'muted');
    }

    if (state.isHost && !state.isPlayer) {
      var hostJoinBox = add(game, 'div', '', 'host-box');
      add(hostJoinBox, 'h3', 'Playing from this phone too?');
      var hostJoinForm = add(hostJoinBox, 'form');
      var hostNick = field(hostJoinForm, 'Your nickname', 'input', '', 24, true);
      hostNick.placeholder = 'Enter nickname to pitch & vote';
      add(hostJoinForm, 'button', 'Join as player');
      hostJoinForm.onsubmit = function (event) {
        event.preventDefault();
        submit('join', hostNick.value, code);
      };
    }

    add(game, 'h3', 'Players (' + state.players.length + '/8)');
    renderRoster(game, state.players, 'lobby');

    if (state.isHost) {
      var startBtn = btn(game, 'Start round 1', advance);
      startBtn.disabled = state.players.length < 2;
      if (state.players.length < 2) {
        add(game, 'p', 'Need at least 2 players to start.', 'muted');
      }
    } else if (mode === 'tv') {
      add(game, 'p', 'Waiting for the phone host to start round 1…', 'muted');
      btn(game, 'Change room', leaveRoom, true);
    } else {
      add(game, 'p', 'Waiting for the host to start.');
    }
  }

  function renderHostControls() {
    if (!state.isHost) return;
    var box = add(game, 'div', '', 'host-box');
    add(box, 'h3', 'Host Controls');
    if (state.phase === 'write') {
      add(box, 'p', state.answers + ' of ' + state.players.length + ' pitches in');
      btn(box, state.answers >= 2 ? 'Open voting' : 'Reveal round', advance);
    } else if (state.phase === 'vote') {
      add(box, 'p', state.votes + ' of ' + state.players.length + ' votes in');
      btn(box, 'Reveal results', advance);
    } else if (state.phase === 'reveal') {
      btn(box, 'Start next round', advance);
    } else if (state.phase === 'final') {
      btn(box, 'Play again (same room)', function () { submit('play_again'); });
      btn(box, 'Create another room', function () {
        var keepName = state.isPlayer ? state.playerName : '';
        submit('create', keepName);
      }, true);
    }
  }

  function renderRound() {
    add(game, 'p', 'Round ' + state.round + ' of ' + state.total, 'pill');
    add(game, 'h2', state.prompt);

    if (state.phase === 'write') {
      if (state.isPlayer && !state.answered) {
        var form = add(game, 'form');
        var answer = field(form, 'Your pitch', 'textarea', '', 140, true);
        answer.placeholder = 'Make it unforgettable (up to 140 chars)…';
        add(form, 'button', 'Send pitch');
        form.onsubmit = function (event) {
          event.preventDefault();
          submit('answer', answer.value);
        };
      } else if (state.isPlayer) {
        add(game, 'p', 'Pitch received. Waiting for the host.');
      } else {
        add(game, 'p', state.answers + ' of ' + state.players.length + ' pitches in');
      }

      if (mode === 'tv' || !state.isPlayer) {
        renderRoster(game, state.players, 'write');
      }
      renderHostControls();
      if (mode === 'tv') btn(game, 'Change room', leaveRoom, true);
      return;
    }

    var revealed = state.phase === 'reveal' || state.phase === 'final';
    var ballot = add(game, 'ul', '', 'ballot');
    for (var i = 0; i < state.ballot.length; i++) {
      (function (entry, index) {
        var item = add(ballot, 'li');
        add(item, 'p', entry.text, 'pitch-text');
        if (revealed) {
          add(item, 'p', entry.name + ' · ' + entry.votes + (entry.votes === 1 ? ' vote' : ' votes'), 'muted');
        } else if (state.isPlayer && !state.voted && !entry.own) {
          btn(item, 'Vote for this pitch', function () { submit('vote', String(index)); });
        } else if (state.isPlayer && entry.own) {
          add(item, 'p', 'Your pitch', 'muted');
        }
      })(state.ballot[i], i);
    }

    if (revealed) {
      var topScore = state.players.length ? state.players[0].score : 0;
      var leaders = [];
      for (var p = 0; p < state.players.length; p++) {
        if (state.players[p].score === topScore) leaders.push(state.players[p].name);
      }
      var heading = state.phase === 'final'
        ? (leaders.length === 1 ? 'Winner · ' : 'Tied for first · ') + leaders.join(', ')
        : 'Standings';
      add(game, 'h2', heading);
      var scores = add(game, 'ol', '', 'scores');
      for (var s = 0; s < state.players.length; s++) {
        add(scores, 'li', state.players[s].name + ' · ' + state.players[s].score);
      }
    } else if (state.isPlayer) {
      add(game, 'p', state.voted ? 'Vote received.' : 'Pick your favorite pitch.');
    } else {
      add(game, 'p', state.votes + ' of ' + state.players.length + ' votes in');
      renderRoster(game, state.players, 'vote');
    }

    renderHostControls();
    if (mode === 'tv') btn(game, 'Change room', leaveRoom, true);
  }

  function render() {
    var signature = mode + ':' + JSON.stringify(state);
    if (signature === lastView) return;
    lastView = signature;
    var focusWasInside = game.contains(document.activeElement);
    game.textContent = '';
    updateRolePill();

    if (!state) {
      renderLanding();
    } else if (state.phase === 'lobby') {
      renderLobby();
    } else {
      renderRound();
    }

    if (focusWasInside || isXbox) {
      var focusTarget = game.querySelector('input, textarea, button:not(:disabled)');
      if (focusTarget) focusTarget.focus();
    }
  }

  function leaveRoom() {
    requestVersion++;
    remember(null);
    state = null;
    lastView = '';
    statusEl.textContent = '';
    render();
  }

  function advance() {
    submit('advance');
  }

  function watchRoom(rawCode) {
    var code = (rawCode || '').trim().toUpperCase();
    if (!/^[A-Z]{4}$/.test(code)) {
      statusEl.textContent = 'Enter a 4-letter room code.';
      return;
    }
    remember({ code: code, token: '' });
    statusEl.textContent = 'Connecting to room ' + code + '…';
    poll();
  }

  function submit(action, value, explicitCode) {
    if (busy) return;
    busy = true;
    requestVersion++;
    statusEl.textContent = '';

    var payload = {
      action: action,
      value: value || '',
      code: explicitCode || (session ? session.code : ''),
      phase: state ? state.phase : '',
      round: state ? String(state.round) : '',
      token: (action === 'create') ? '' : (session && session.token ? session.token : '')
    };

    fetch(apiUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'X-Player-Token': payload.token
      },
      body: JSON.stringify(payload)
    }).then(function (response) {
      return response.json().then(function (data) {
        if (!response.ok) throw new Error(data.error || 'Request failed.');
        remember({ code: data.code, token: data.token });
        state = data.state;
        render();
      });
    }).catch(function (err) {
      statusEl.textContent = (err && err.message && !(err instanceof SyntaxError))
        ? err.message
        : 'Could not reach AHOY room service. Check your internet connection.';
    }).then(function () {
      busy = false;
    });
  }

  function poll() {
    if (!session || !session.code || busy) return Promise.resolve();
    var version = requestVersion;
    var url = apiUrl + '?code=' + encodeURIComponent(session.code);
    if (session.token) url += '&token=' + encodeURIComponent(session.token);

    return fetch(url, { cache: 'no-store' }).then(function (response) {
      if (version !== requestVersion) return null;
      if (response.status === 404) {
        remember(null);
        state = null;
        render();
        statusEl.textContent = 'Room not found or has closed.';
        return null;
      }
      if (!response.ok) throw new Error('Poll failed');
      return response.json();
    }).then(function (next) {
      if (!next || version !== requestVersion) return;
      // Preserve in-progress typing in the pitch textarea while waiting in write phase
      if (
        state &&
        state.phase === 'write' &&
        next.phase === 'write' &&
        state.round === next.round &&
        state.isPlayer &&
        !next.answered &&
        document.activeElement &&
        document.activeElement.tagName === 'TEXTAREA'
      ) {
        state.answers = next.answers;
        state.players = next.players;
        var hostCount = game.querySelector('.host-box p');
        if (hostCount) hostCount.textContent = next.answers + ' of ' + next.players.length + ' pitches in';
        return;
      }
      state = next;
      if (
        statusEl.textContent.indexOf('Reconnecting') !== -1 ||
        statusEl.textContent.indexOf('Connecting to room') !== -1
      ) {
        statusEl.textContent = '';
      }
      render();
    }).catch(function () {
      if (version === requestVersion) {
        statusEl.textContent = 'Connection interrupted. Reconnecting…';
      }
    });
  }

  function detectEndpoint() {
    var override = query.get('server');
    if (override) {
      var trimmed = override.replace(/\/+$/, '');
      apiUrl = trimmed + '/odd-air/api';
      webBaseUrl = trimmed + '/odd-air/';
      return Promise.resolve();
    }
    if (location.protocol !== 'http:' && location.protocol !== 'https:') {
      return Promise.resolve();
    }
    var localProbe = location.origin + '/odd-air/api';
    return fetch(localProbe, { cache: 'no-store' }).then(function (resp) {
      if (resp.status === 404) {
        return resp.json().then(function (body) {
          if (body && body.error) {
            apiUrl = localProbe;
            webBaseUrl = location.origin + '/odd-air/';
          }
        });
      }
    }).catch(function () {
      // Fallback remains https://app.ahoy.ooo/odd-air/api
    });
  }

  function start() {
    var back = document.getElementById('back');
    if (back) {
      back.hidden = query.has('join') || isXbox || query.has('tv');
      if (location.hostname && location.hostname.indexOf('ahoy.ooo') !== -1) {
        back.href = '/';
        back.textContent = '← AHOY';
      }
    }
    document.body.className = mode === 'tv' ? 'tv-mode' : '';
    loadSession();

    detectEndpoint().then(function () {
      var initialTvCode = (query.get('code') || '').trim().toUpperCase();
      if (mode === 'tv' && /^[A-Z]{4}$/.test(initialTvCode) && (!session || session.code !== initialTvCode)) {
        remember({ code: initialTvCode, token: '' });
      }
      if (session && session.code) {
        return poll();
      }
    }).then(function () {
      render();
      setInterval(poll, 1200);
    });
  }

  start();
})();
