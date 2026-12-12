/* Havells DigiTap Web Frontend */
(() => {
  "use strict";

  const state = {
    data: null,
    page: "home",
    activeRoom: "All Devices",
    sceneTab: "tap_to_run",
    activeBrand: "Havells",
    studioDeviceId: null,
    studioTab: "adjust",
    qrToken: "",
    qrTimer: null,
    musicTimer: null,
    musicHue: 0,
    ws: null,
    dragCommitTimer: null,
    padYRatio: 0.5,
  };

  const $ = (id) => document.getElementById(id);

  function showToast(msg) {
    const t = $("toast");
    t.textContent = msg;
    t.classList.remove("hidden");
    clearTimeout(t._tid);
    t._tid = setTimeout(() => t.classList.add("hidden"), 3000);
  }

  async function api(path, method = "GET", body = null) {
    const opts = { method, headers: {} };
    if (body !== null) {
      opts.headers["Content-Type"] = "application/json";
      opts.body = JSON.stringify(body);
    }
    const res = await fetch(path, opts);
    const json = await res.json().catch(() => ({}));
    if (json && json.state) {
      applyState(json.state);
    }
    return { ok: res.ok && json.ok !== false, status: res.status, ...json };
  }

  function applyState(next) {
    state.data = next;
    renderAll();
  }

  // ---------------------------------------------------------------------------
  // Color & Bulb SVG Helpers
  // ---------------------------------------------------------------------------
  function hsvToRgb(h, s, v = 100) {
    const hn = ((h % 360) + 360) % 360;
    const sn = Math.max(0, Math.min(1, s / 100));
    const vn = Math.max(0, Math.min(1, v / 100));
    const c = vn * sn;
    const x = c * (1 - Math.abs(((hn / 60) % 2) - 1));
    const m = vn - c;
    let r = 0, g = 0, b = 0;
    if (hn < 60) [r, g, b] = [c, x, 0];
    else if (hn < 120) [r, g, b] = [x, c, 0];
    else if (hn < 180) [r, g, b] = [0, c, x];
    else if (hn < 240) [r, g, b] = [0, x, c];
    else if (hn < 300) [r, g, b] = [x, 0, c];
    else [r, g, b] = [c, 0, x];
    return [Math.round((r + m) * 255), Math.round((g + m) * 255), Math.round((b + m) * 255)];
  }

  function tempPctToRgb(pct) {
    const t = Math.max(0, Math.min(1, pct / 100));
    if (t <= 0.5) {
      const ratio = t / 0.5;
      return [255, Math.round(202 + 50 * ratio), Math.round(122 + 123 * ratio)];
    }
    const ratio = (t - 0.5) / 0.5;
    return [Math.round(255 - 48 * ratio), Math.round(252 - 16 * ratio), Math.round(245 + 10 * ratio)];
  }

  function colorNameFromHsv(h, s) {
    if (s < 15) return "Pure White";
    const hn = ((h % 360) + 360) % 360;
    if (hn < 15 || hn >= 345) return "Red";
    if (hn < 42) return "Orange";
    if (hn < 68) return "Yellow";
    if (hn < 155) return "Green";
    if (hn < 195) return "Cyan";
    if (hn < 255) return "Blue";
    if (hn < 290) return "Purple";
    return "Pink";
  }

  function bulbSvg(dev, size = 56, hero = false) {
    const lit = dev.online && dev.power;
    const [r, g, b] = dev.current_rgb || (dev.mode === "colour" ? hsvToRgb(dev.hue, dev.saturation) : tempPctToRgb(dev.color_temp));
    const uid = `b_${dev.id}_${hero ? "h" : "c"}`.replace(/[^a-zA-Z0-9_]/g, "_");
    const alpha = lit ? Math.max(0.25, (dev.brightness || 80) / 100) : 0;
    const glow = lit ? `filter: drop-shadow(0 0 ${hero ? 24 : 10}px rgba(${r},${g},${b},${(alpha * 0.85).toFixed(2)}));` : "";
    const fillAttr = !lit && !hero
      ? `url(#rainbow_${uid})`
      : lit
        ? `rgb(${r},${g},${b})`
        : "#D7DCE5";

    return `
      <svg width="${size}" height="${Math.round(size * 1.15)}" viewBox="0 0 100 115" style="${glow} flex-shrink:0;">
        <defs>
          <linearGradient id="rainbow_${uid}" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#6EF3D6"/>
            <stop offset="48%" stop-color="#74B9FF"/>
            <stop offset="100%" stop-color="#FF9FF3"/>
          </linearGradient>
          <radialGradient id="shine_${uid}" cx="35%" cy="30%" r="70%">
            <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.85"/>
            <stop offset="65%" stop-color="#FFFFFF" stop-opacity="0"/>
          </radialGradient>
        </defs>
        <circle cx="50" cy="38" r="29" fill="${fillAttr}"/>
        <circle cx="50" cy="38" r="29" fill="url(#shine_${uid})"/>
        <path d="M27 52 L36 74 L64 74 L73 52 Z" fill="#F1F5F9"/>
        <rect x="37" y="75" width="26" height="16" rx="4" fill="#94A3B8"/>
        <line x1="38" y1="80" x2="62" y2="80" stroke="#64748B" stroke-width="1.5"/>
        <line x1="38" y1="86" x2="62" y2="86" stroke="#64748B" stroke-width="1.5"/>
        <rect x="43" y="92" width="14" height="5" rx="2.5" fill="#475569"/>
      </svg>`;
  }

  // ---------------------------------------------------------------------------
  // WebSocket Live Sync
  // ---------------------------------------------------------------------------
  function connectWs() {
    const proto = location.protocol === "https:" ? "wss:" : "ws:";
    try {
      const ws = new WebSocket(`${proto}//${location.host}/ws`);
      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        if (msg.type === "state" && msg.data) {
          applyState(msg.data);
        }
      };
      ws.onclose = () => setTimeout(connectWs, 4000);
      state.ws = ws;
    } catch (_) {
      /* Serverless fallback uses REST polling */
    }
  }

  // ---------------------------------------------------------------------------
  // Rendering
  // ---------------------------------------------------------------------------
  function renderAll() {
    if (!state.data) return;
    const { session, regions } = state.data;

    // Populate region select
    const regSel = $("loginRegion");
    if (regSel && regSel.options.length === 0) {
      regions.forEach((r) => {
        const opt = document.createElement("option");
        opt.value = r;
        opt.textContent = r;
        regSel.appendChild(opt);
      });
    }
    if (session.region && regSel) regSel.value = session.region;
    if (session.email && !$("loginEmail").value) $("loginEmail").value = session.email;
    if (session.user_code && !$("loginUserCode").value) $("loginUserCode").value = session.user_code;

    if (!session.logged_in) {
      $("loginView").classList.remove("hidden");
      $("appShell").classList.add("hidden");
      $("studioOverlay").classList.add("hidden");
      return;
    }

    $("loginView").classList.add("hidden");
    $("appShell").classList.remove("hidden");

    $("sessionChip").innerHTML = `
      <strong>Signed in:</strong><br/>
      ${esc(session.email || "Guest")}<br/>
      Region: ${esc(session.region)} (${esc(session.connection_mode)})
    `;

    renderHome();
    renderScenes();
    renderAddDevice();
    renderMe();
    if (state.studioDeviceId) renderStudio();
  }

  function renderHome() {
    const { session, devices } = state.data;
    const online = devices.filter((d) => d.online).length;
    const onCount = devices.filter((d) => d.online && d.power).length;
    $("homeSubtitle").textContent = `${session.email || "Signed in"} • ${session.region} • ${devices.length} device(s) (${online} online, ${onCount} on)`;

    // Rooms
    const rooms = ["All Devices"];
    devices.forEach((d) => {
      if (d.room && !rooms.includes(d.room)) rooms.push(d.room);
    });
    const roomBar = $("roomBar");
    roomBar.innerHTML = "";
    rooms.forEach((r) => {
      const b = document.createElement("button");
      b.className = `room-chip ${r === state.activeRoom ? "active" : ""}`;
      b.textContent = r;
      b.onclick = () => { state.activeRoom = r; renderHome(); };
      roomBar.appendChild(b);
    });

    // Grid
    const grid = $("deviceGrid");
    grid.innerHTML = "";
    const list = devices.filter((d) => state.activeRoom === "All Devices" || d.room === state.activeRoom);
    if (list.length === 0) {
      grid.innerHTML = `<div class="card" style="padding:36px;text-align:center;color:var(--text-muted);grid-column:1/-1;">No smart lights yet. Click <strong>+</strong> &rarr; <strong>Add Device</strong>.</div>`;
      return;
    }

    list.forEach((dev) => {
      const card = document.createElement("div");
      card.className = "card device-card";
      const modeTag = {
        demo: "Virtual / Demo",
        tuya_sharing: "DigiTap Cloud",
        tuya_cloud: "Tuya OpenAPI",
        local_lan: `Local Wi-Fi (${dev.ip || "Auto"})`,
      }[dev.source] || dev.source;

      const pCls = !dev.online ? "offline" : dev.power ? "on" : "off";
      card.innerHTML = `
        ${bulbSvg(dev, 52, false)}
        <div class="dev-info">
          <div class="dev-name">${esc(dev.name)}</div>
          <div class="dev-status">${esc(dev.status_summary)}</div>
          <div class="dev-meta">${esc(dev.room)} &bull; ${esc(modeTag)}</div>
        </div>
        <button class="power-circle ${pCls}" title="Toggle Power">&#9211;</button>
      `;
      card.querySelector(".power-circle").onclick = async (e) => {
        e.stopPropagation();
        await api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", { action: "power", power: !dev.power });
      };
      card.onclick = () => openStudio(dev.id);
      grid.appendChild(card);
    });
  }

  function renderScenes() {
    const onlyEnabled = $("sceneFilter").value === "enabled";
    const items = state.data.scenes.filter((s) => s.kind === state.sceneTab && (!onlyEnabled || s.enabled));
    const list = $("sceneList");
    list.innerHTML = "";

    if (items.length === 0) {
      const label = state.sceneTab === "tap_to_run" ? 'No "Tap-To-Run"' : 'No "Automation"';
      list.innerHTML = `
        <div class="card" style="padding:44px 24px;text-align:center;">
          <h3 style="margin:0 0 8px;">${label}</h3>
          <p style="margin:0 0 18px;color:var(--text-sec);">Create a task and tap it to run. This enables easy control of your smart devices.</p>
          <button class="btn-red" id="emptyCreateScene">Create</button>
        </div>`;
      $("emptyCreateScene").onclick = () => openCreateSceneModal(state.sceneTab);
      return;
    }

    items.forEach((sc) => {
      const card = document.createElement("div");
      card.className = "card scene-card";
      const taskTxt = `${sc.tasks.length} task(s)` + (sc.kind === "automation" ? ` &bull; Scheduled daily at ${esc(sc.schedule_time)}` : "");
      const targets = sc.tasks.length ? sc.tasks.slice(0, 4).map((t) => `&#128161; ${esc(t.device_name)}`).join(" &nbsp; ") : "Cloud Scene";
      card.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;">
          <div>
            <div style="font-size:16px;font-weight:700;">${esc(sc.name)}</div>
            <div style="font-size:12px;color:var(--text-muted);">${taskTxt}</div>
          </div>
          <div style="display:flex;gap:8px;align-items:center;">
            <button class="btn-sec run-sc-btn">&#9654; Run Now</button>
            <button class="btn-sec del-sc-btn" style="padding:8px 10px;">&#128465;</button>
          </div>
        </div>
        <div style="display:flex;justify-content:space-between;align-items:center;">
          <div style="font-size:12px;color:var(--text-sec);">&#128339; &rarr; ${targets}</div>
          ${sc.kind === "automation" ? `<label class="switch green"><input type="checkbox" class="sc-toggle" ${sc.enabled ? "checked" : ""}/><span class="slider-pill"></span></label>` : ""}
        </div>
      `;
      card.querySelector(".run-sc-btn").onclick = async () => {
        const res = await api(`/api/scenes/${encodeURIComponent(sc.id)}/run`, "POST");
        showToast(`Executed '${sc.name}' across ${res.executed} light(s).`);
      };
      card.querySelector(".del-sc-btn").onclick = () => api(`/api/scenes/${encodeURIComponent(sc.id)}`, "DELETE");
      const tg = card.querySelector(".sc-toggle");
      if (tg) {
        tg.onchange = () => api(`/api/scenes/${encodeURIComponent(sc.id)}`, "PATCH", { enabled: tg.checked });
      }
      list.appendChild(card);
    });
  }

  function renderAddDevice() {
    const catalog = state.data.catalog || {};
    const sb = $("brandSidebar");
    sb.innerHTML = "";
    Object.keys(catalog).forEach((brand) => {
      const b = document.createElement("button");
      b.className = `brand-item ${brand === state.activeBrand ? "active" : ""}`;
      b.textContent = brand;
      b.onclick = () => { state.activeBrand = brand; renderAddDevice(); };
      sb.appendChild(b);
    });

    const grid = $("modelGrid");
    grid.innerHTML = "";
    (catalog[state.activeBrand] || []).forEach((item) => {
      const card = document.createElement("div");
      card.className = "card model-card";
      const emoji = item.category === "dj" || item.category === "dd" ? "&#128161;" : "&#128268;";
      card.innerHTML = `
        <div style="font-size:26px;">${emoji}</div>
        <div style="font-weight:700;font-size:14px;">${esc(item.name)}</div>
        <div style="font-size:11px;color:var(--text-muted);flex:1;">${esc(item.model)}</div>
        <button class="btn-red" style="padding:8px 12px;font-size:12px;">Add / Pair</button>
      `;
      card.querySelector("button").onclick = () => openPairModal(state.activeBrand, item.name, item.category);
      grid.appendChild(card);
    });
  }

  function renderMe() {
    const { session, settings } = state.data;
    $("meEmail").textContent = session.email || "Guest User";
    $("meRegionMode").textContent = `Region: ${session.region} • Connection: ${session.connection_mode}`;
    $("accRegion").textContent = session.region;
    $("accEmail").textContent = session.email ? `${session.email} (Linked)` : "Not linked";
    $("accUserCode").textContent = session.user_code || "Not set";
    $("touchToneToggle").checked = !!settings.touch_tone;
    $("tempUnitSelect").value = settings.temperature_unit || "C";
  }

  // ---------------------------------------------------------------------------
  // Light Control Studio
  // ---------------------------------------------------------------------------
  function openStudio(deviceId) {
    state.studioDeviceId = deviceId;
    state.studioTab = "adjust";
    $("studioOverlay").classList.remove("hidden");
    switchStudioTab("adjust");
    renderStudio();
  }

  function closeStudio() {
    clearInterval(state.musicTimer);
    state.musicTimer = null;
    $("musicCycleBtn").textContent = "▶ Start Ambient Color Cycle";
    state.studioDeviceId = null;
    $("studioOverlay").classList.add("hidden");
  }

  function getStudioDevice() {
    return state.data?.devices.find((d) => d.id === state.studioDeviceId) || null;
  }

  function switchStudioTab(tab) {
    state.studioTab = tab;
    ["adjust", "scene", "music", "timer"].forEach((t) => {
      $(`studioTab-${t}`).classList.toggle("hidden", t !== tab);
    });
    document.querySelectorAll(".studio-bottom button").forEach((b) => {
      b.classList.toggle("active", b.dataset.stab === tab);
    });
    if (tab === "adjust") requestAnimationFrame(drawPadCanvas);
  }

  function renderStudio() {
    const dev = getStudioDevice();
    if (!dev) return;
    $("studioTitle").textContent = dev.name;
    $("studioSwitch").checked = !!dev.power;
    $("studioMeta").innerHTML = `${esc(dev.brand)} &bull; ${esc(dev.model)}<br/>Mode: ${esc(dev.mode)} &bull; Timer: ${dev.timer_seconds}s`;
    $("studioHeroBulb").innerHTML = bulbSvg(dev, 125, true);
    $("timerStatusLbl").textContent = `Active Timer: ${dev.timer_seconds}s`;

    const isColor = dev.mode === "colour";
    $("segColorBtn").classList.toggle("active", isColor);
    $("segWhiteBtn").classList.toggle("active", !isColor);

    // Preset circles
    const dots = $("presetDots");
    dots.innerHTML = "";
    const settings = state.data.settings;
    if (isColor) {
      (settings.color_presets || []).forEach(([h, s]) => {
        const [r, g, b] = hsvToRgb(h, s);
        const d = document.createElement("button");
        d.className = "preset-dot";
        d.style.background = `rgb(${r},${g},${b})`;
        d.onclick = () => api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", {
          action: "color", hue: h, saturation: s, brightness: dev.brightness,
        });
        dots.appendChild(d);
      });
    } else {
      (settings.white_presets || []).forEach((t) => {
        const [r, g, b] = tempPctToRgb(t);
        const d = document.createElement("button");
        d.className = "preset-dot";
        d.style.background = `rgb(${r},${g},${b})`;
        d.onclick = () => api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", {
          action: "white", brightness: dev.brightness, color_temp: t,
        });
        dots.appendChild(d);
      });
    }
    const addPreset = document.createElement("button");
    addPreset.className = "preset-add";
    addPreset.textContent = "+";
    addPreset.title = "Save current preset";
    addPreset.onclick = () => api("/api/presets", "POST", {
      mode: dev.mode, hue: dev.hue, saturation: dev.saturation, color_temp: dev.color_temp,
    });
    dots.appendChild(addPreset);

    // Brightness bar
    const [ar, ag, ab] = dev.current_rgb || tempPctToRgb(dev.color_temp);
    $("brightFill").style.width = `${dev.brightness}%`;
    $("brightFill").style.background = `linear-gradient(90deg, #3B3E54 0%, rgb(${ar},${ag},${ab}) 100%)`;
    $("brightLabel").innerHTML = `&#9728;&nbsp;&nbsp; ${dev.brightness}%`;

    // Mood grid
    const mg = $("moodGrid");
    mg.innerHTML = "";
    (state.data.scene_presets || []).forEach((p) => {
      const mb = document.createElement("button");
      mb.className = "mood-btn";
      mb.style.borderLeftColor = p.accent;
      mb.textContent = `● ${p.name}`;
      mb.onclick = () => api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", { action: "preset", preset: p });
      mg.appendChild(mb);
    });

    if (state.studioTab === "adjust") drawPadCanvas();
  }

  function drawPadCanvas() {
    const dev = getStudioDevice();
    const canvas = $("padCanvas");
    const wrap = $("padWrap");
    if (!dev || !canvas || !wrap) return;
    const rect = wrap.getBoundingClientRect();
    const w = Math.max(260, Math.round(rect.width));
    const h = Math.max(155, Math.round(rect.height));
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w;
      canvas.height = h;
    }
    const ctx = canvas.getContext("2d");
    ctx.clearRect(0, 0, w, h);

    const isColor = dev.mode === "colour";
    let kx, ky, badgeText, rgb;
    if (isColor) {
      const hg = ctx.createLinearGradient(0, 0, w, 0);
      hg.addColorAt?.(0, "#FF0000");
      hg.addColorStop(0.00, "#FF0000");
      hg.addColorStop(0.17, "#FFFF00");
      hg.addColorStop(0.33, "#00FF00");
      hg.addColorStop(0.50, "#00FFFF");
      hg.addColorStop(0.67, "#0000FF");
      hg.addColorStop(0.83, "#FF00FF");
      hg.addColorStop(1.00, "#FF0000");
      ctx.fillStyle = hg;
      ctx.fillRect(0, 0, w, h);

      const wg = ctx.createLinearGradient(0, 0, 0, h);
      wg.addColorStop(0, "rgba(255,255,255,0.96)");
      wg.addColorStop(0.88, "rgba(255,255,255,0)");
      ctx.fillStyle = wg;
      ctx.fillRect(0, 0, w, h);

      kx = Math.max(18, Math.min(w - 18, (dev.hue / 360) * w));
      ky = Math.max(18, Math.min(h - 18, (dev.saturation / 100) * h));
      rgb = hsvToRgb(dev.hue, dev.saturation);
      badgeText = colorNameFromHsv(dev.hue, dev.saturation);
    } else {
      const tg = ctx.createLinearGradient(0, 0, w, 0);
      tg.addColorStop(0, "#FFD074");
      tg.addColorStop(0.52, "#FFFFFF");
      tg.addColorStop(1, "#CBEBFF");
      ctx.fillStyle = tg;
      ctx.fillRect(0, 0, w, h);

      kx = Math.max(18, Math.min(w - 18, (dev.color_temp / 100) * w));
      ky = Math.max(18, Math.min(h - 18, state.padYRatio * h));
      rgb = tempPctToRgb(dev.color_temp);
      badgeText = `${dev.color_temp}%`;
    }

    // Pill badge
    ctx.font = "600 12px Segoe UI, sans-serif";
    const bw = Math.max(52, ctx.measureText(badgeText).width + 20);
    ctx.fillStyle = "rgba(0,0,0,0.42)";
    roundRect(ctx, 12, 12, bw, 24, 12);
    ctx.fill();
    ctx.fillStyle = "#FFFFFF";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(badgeText, 12 + bw / 2, 24);

    // Thumb circle
    ctx.beginPath();
    ctx.arc(kx, ky, 15, 0, Math.PI * 2);
    ctx.fillStyle = `rgb(${rgb[0]},${rgb[1]},${rgb[2]})`;
    ctx.fill();
    ctx.lineWidth = 3.5;
    ctx.strokeStyle = "#FFFFFF";
    ctx.stroke();
  }

  function roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.moveTo(x + r, y);
    ctx.arcTo(x + w, y, x + w, y + h, r);
    ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r);
    ctx.arcTo(x, y, x + w, y, r);
    ctx.closePath();
  }

  function setupPadInteractions() {
    const canvas = $("padCanvas");
    let dragging = false;

    const handlePt = (ev, commitNow) => {
      const dev = getStudioDevice();
      if (!dev) return;
      const rect = canvas.getBoundingClientRect();
      const xr = Math.max(0, Math.min(1, (ev.clientX - rect.left) / Math.max(1, rect.width)));
      const yr = Math.max(0, Math.min(1, (ev.clientY - rect.top) / Math.max(1, rect.height)));
      state.padYRatio = Math.max(0.15, Math.min(0.85, yr));

      if (dev.mode === "colour") {
        dev.hue = Math.round(xr * 3600) / 10;
        dev.saturation = Math.round(yr * 1000) / 10;
        dev.current_rgb = hsvToRgb(dev.hue, dev.saturation);
      } else {
        dev.color_temp = Math.round(xr * 100);
        dev.current_rgb = tempPctToRgb(dev.color_temp);
      }
      renderStudio();

      clearTimeout(state.dragCommitTimer);
      const send = () => {
        if (dev.mode === "colour") {
          api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", {
            action: "color", hue: dev.hue, saturation: dev.saturation, brightness: dev.brightness,
          });
        } else {
          api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", {
            action: "white", brightness: dev.brightness, color_temp: dev.color_temp,
          });
        }
      };
      if (commitNow) send();
      else state.dragCommitTimer = setTimeout(send, 120);
    };

    canvas.addEventListener("pointerdown", (e) => {
      dragging = true;
      canvas.setPointerCapture(e.pointerId);
      handlePt(e, false);
    });
    canvas.addEventListener("pointermove", (e) => { if (dragging) handlePt(e, false); });
    canvas.addEventListener("pointerup", (e) => { if (dragging) { dragging = false; handlePt(e, true); } });

    // Brightness Bar
    const bar = $("brightBar");
    let bDrag = false;
    const handleB = (ev, commitNow) => {
      const dev = getStudioDevice();
      if (!dev) return;
      const rect = bar.getBoundingClientRect();
      const xr = Math.max(0.01, Math.min(1, (ev.clientX - rect.left) / Math.max(1, rect.width)));
      dev.brightness = Math.max(1, Math.min(100, Math.round(xr * 100)));
      renderStudio();
      clearTimeout(state.dragCommitTimer);
      const send = () => api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", {
        action: "brightness", brightness: dev.brightness,
      });
      if (commitNow) send();
      else state.dragCommitTimer = setTimeout(send, 120);
    };
    bar.addEventListener("pointerdown", (e) => { bDrag = true; bar.setPointerCapture(e.pointerId); handleB(e, false); });
    bar.addEventListener("pointermove", (e) => { if (bDrag) handleB(e, false); });
    bar.addEventListener("pointerup", (e) => { if (bDrag) { bDrag = false; handleB(e, true); } });
  }

  // ---------------------------------------------------------------------------
  // Modals
  // ---------------------------------------------------------------------------
  function showModal(html) {
    $("modalBox").innerHTML = html;
    $("modalBackdrop").classList.remove("hidden");
  }
  function closeModal() {
    $("modalBackdrop").classList.add("hidden");
  }

  function openPairModal(brand, modelName, category, prefill = {}) {
    showModal(`
      <h3>Add ${esc(brand)} &mdash; ${esc(modelName)}</h3>
      <div style="font-size:12px;color:var(--text-sec);">
        Put your Havells bulb in pairing mode or enter Device ID, IP &amp; Local Key for Wi-Fi LAN control (leave blank for virtual light).
      </div>
      <div><label class="field-lbl">Light Name</label><input id="mDevName" value="${esc(modelName)}"/></div>
      <div><label class="field-lbl">Room</label><input id="mDevRoom" value="Bedroom"/></div>
      <div><label class="field-lbl">Device ID (optional)</label><input id="mDevId" value="${esc(prefill.id || "")}"/></div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
        <div><label class="field-lbl">Local IP</label><input id="mDevIp" value="${esc(prefill.ip || "")}" placeholder="192.168.1.45"/></div>
        <div><label class="field-lbl">Protocol</label><input id="mDevVer" value="${esc(prefill.version || "3.3")}"/></div>
      </div>
      <div><label class="field-lbl">Local Key</label><input id="mDevKey" placeholder="16-char Local Key"/></div>
      <div class="modal-actions">
        <button class="btn-sec" id="mCancel">Cancel</button>
        <button class="btn-red" id="mSave">Add Light</button>
      </div>
    `);
    $("mCancel").onclick = closeModal;
    $("mSave").onclick = async () => {
      await api("/api/devices", "POST", {
        name: $("mDevName").value,
        room: $("mDevRoom").value,
        brand,
        model: modelName,
        category,
        device_id: $("mDevId").value,
        ip: $("mDevIp").value,
        local_key: $("mDevKey").value,
        protocol_version: $("mDevVer").value,
      });
      closeModal();
      navigate("home");
      showToast("Smart light added.");
    };
  }

  function openDeviceSettingsModal() {
    const dev = getStudioDevice();
    if (!dev) return;
    showModal(`
      <h3>Device Settings &mdash; ${esc(dev.name)}</h3>
      <div><label class="field-lbl">Name</label><input id="edName" value="${esc(dev.name)}"/></div>
      <div style="font-size:12px;color:var(--text-sec);">Device ID: <code>${esc(dev.id)}</code></div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
        <div><label class="field-lbl">Local IP</label><input id="edIp" value="${esc(dev.ip || "")}"/></div>
        <div><label class="field-lbl">Protocol</label><input id="edVer" value="${esc(dev.protocol_version || "3.3")}"/></div>
      </div>
      <div><label class="field-lbl">Local Key</label><input id="edKey" value="${esc(dev.local_key || "")}"/></div>
      <div class="modal-actions" style="justify-content:space-between;">
        <button class="btn-sec" id="edDel" style="color:var(--red);">Remove</button>
        <div style="display:flex;gap:8px;">
          <button class="btn-sec" id="edCancel">Cancel</button>
          <button class="btn-blue" id="edSave">Save</button>
        </div>
      </div>
    `);
    $("edCancel").onclick = closeModal;
    $("edDel").onclick = async () => {
      await api(`/api/devices/${encodeURIComponent(dev.id)}`, "DELETE");
      closeModal();
      closeStudio();
      showToast("Device removed.");
    };
    $("edSave").onclick = async () => {
      await api(`/api/devices/${encodeURIComponent(dev.id)}`, "PATCH", {
        name: $("edName").value,
        ip: $("edIp").value,
        local_key: $("edKey").value,
        protocol_version: $("edVer").value,
      });
      closeModal();
      showToast("Device updated.");
    };
  }

  function openCreateSceneModal(defaultKind = "tap_to_run") {
    const devs = state.data.devices || [];
    const checks = devs.map((d) => `
      <label style="display:flex;align-items:center;gap:8px;font-size:13px;">
        <input type="checkbox" class="sc-dev-chk" value="${esc(d.id)}" data-name="${esc(d.name)}" checked style="width:auto;"/>
        ${esc(d.name)} (${esc(d.room)})
      </label>`).join("");

    showModal(`
      <h3>Create Scene / Automation</h3>
      <div><label class="field-lbl">Scene Name</label><input id="scName" value="${defaultKind === "automation" ? "light on" : "Evening Glow"}"/></div>
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:10px;">
        <div>
          <label class="field-lbl">Type</label>
          <select id="scKind">
            <option value="tap_to_run" ${defaultKind === "tap_to_run" ? "selected" : ""}>Tap-to-Run</option>
            <option value="automation" ${defaultKind === "automation" ? "selected" : ""}>Automation (Daily)</option>
          </select>
        </div>
        <div><label class="field-lbl">Schedule Time</label><input id="scTime" type="time" value="18:30"/></div>
      </div>
      <div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;">
        <div><label class="field-lbl">Power</label><select id="scPower"><option value="1">ON</option><option value="0">OFF</option></select></div>
        <div><label class="field-lbl">Brightness %</label><input id="scBright" type="number" min="1" max="100" value="84"/></div>
        <div><label class="field-lbl">White Temp %</label><input id="scTemp" type="number" min="0" max="100" value="94"/></div>
      </div>
      <div><label class="field-lbl">Lights Included</label><div style="display:flex;flex-direction:column;gap:6px;max-height:120px;overflow-y:auto;">${checks}</div></div>
      <div class="modal-actions">
        <button class="btn-sec" id="scCancel">Cancel</button>
        <button class="btn-red" id="scSave">Save Scene</button>
      </div>
    `);
    $("scCancel").onclick = closeModal;
    $("scSave").onclick = async () => {
      const tasks = [];
      document.querySelectorAll(".sc-dev-chk:checked").forEach((el) => {
        tasks.push({
          device_id: el.value,
          device_name: el.dataset.name,
          power: $("scPower").value === "1",
          mode: "white",
          brightness: Number($("scBright").value) || 84,
          color_temp: Number($("scTemp").value) || 94,
        });
      });
      await api("/api/scenes", "POST", {
        name: $("scName").value || "New Scene",
        kind: $("scKind").value,
        schedule_time: $("scTime").value || "18:30",
        tasks,
      });
      closeModal();
      showToast("Scene saved.");
    };
  }

  function openLinkAccountModal() {
    const sess = state.data.session;
    showModal(`
      <h3>Link Real Havells Smart Lights</h3>
      <div>
        <label class="field-lbl">Option A: DigiTap App QR Link (User Code)</label>
        <div style="display:flex;gap:8px;">
          <input id="mQrCode" value="${esc(sess.user_code || "")}" placeholder="User Code from DigiTap Account & Security"/>
          <button class="btn-blue" id="mGenQr" style="white-space:nowrap;">Get QR</button>
        </div>
        <div id="mQrArea" style="margin-top:10px;text-align:center;"></div>
      </div>
      <hr style="border:none;border-top:1px solid var(--border);margin:6px 0;"/>
      <div>
        <label class="field-lbl">Option B: Tuya IoT Cloud OpenAPI</label>
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:8px;">
          <input id="mCid" placeholder="Access ID"/>
          <input id="mCsec" type="password" placeholder="Access Secret"/>
        </div>
        <button class="btn-red" id="mCloudGo" style="width:100%;">Connect Tuya Cloud</button>
      </div>
      <div class="modal-actions">
        <button class="btn-sec" id="mLinkClose">Close</button>
      </div>
    `);
    $("mLinkClose").onclick = () => { clearInterval(state.qrTimer); closeModal(); };
    $("mGenQr").onclick = async () => {
      const uc = $("mQrCode").value.trim();
      const res = await api("/api/auth/qr/start", "POST", { user_code: uc });
      if (!res.ok) {
        $("mQrArea").innerHTML = `<div style="color:var(--red);font-size:12px;">${esc(res.error)}</div>`;
        return;
      }
      $("mQrArea").innerHTML = `<img src="${res.qr_data_url}" style="width:160px;height:160px;"/><div id="mQrPoll" style="font-size:12px;color:var(--blue);font-weight:600;">Scan in DigiTap app (+ &rarr; Scan)...</div>`;
      clearInterval(state.qrTimer);
      state.qrTimer = setInterval(async () => {
        const p = await api("/api/auth/qr/poll", "POST", { qr_token: res.qr_token, user_code: uc });
        if (p.ok) {
          clearInterval(state.qrTimer);
          closeModal();
          showToast(p.message);
        }
      }, 2500);
    };
    $("mCloudGo").onclick = async () => {
      const res = await api("/api/auth/cloud", "POST", {
        region: sess.region || "India",
        access_id: $("mCid").value,
        access_secret: $("mCsec").value,
      });
      if (res.ok) {
        closeModal();
        showToast(res.message);
      } else {
        showToast(res.message || "Cloud connection failed.");
      }
    };
  }

  // ---------------------------------------------------------------------------
  // Navigation & Events
  // ---------------------------------------------------------------------------
  function navigate(page) {
    state.page = page;
    ["home", "scene", "add", "me"].forEach((p) => {
      $(`page-${p}`).classList.toggle("hidden", p !== page);
    });
    document.querySelectorAll(".nav-btn, .mnav-btn").forEach((b) => {
      b.classList.toggle("active", b.dataset.page === page);
    });
    if (page === "add") runWifiScan();
  }

  async function runWifiScan() {
    $("radarCircle").classList.add("scanning");
    $("scanHeading").textContent = "Searching for nearby devices on Wi-Fi...";
    $("scanResults").innerHTML = "";
    const res = await api("/api/devices/scan", "POST");
    $("radarCircle").classList.remove("scanning");
    const found = res.devices || [];
    if (found.length === 0) {
      $("scanHeading").textContent = "No unlinked local UDP beacons detected — pick a Havells model below.";
      return;
    }
    $("scanHeading").textContent = `Found ${found.length} device(s) on your Wi-Fi! Click to add:`;
    found.forEach((d) => {
      const btn = document.createElement("button");
      btn.className = "btn-sec";
      btn.style.textAlign = "left";
      btn.textContent = `IP: ${d.ip} | ID: ${d.id} | v${d.version}`;
      btn.onclick = () => openPairModal("Havells", "Havells Smart Light", "dj", d);
      $("scanResults").appendChild(btn);
    });
  }

  function wireEvents() {
    // Login tabs
    document.querySelectorAll("[data-ltab]").forEach((btn) => {
      btn.onclick = () => {
        document.querySelectorAll("[data-ltab]").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        ["qr", "cloud", "lan"].forEach((t) => $(`ltab-${t}`).classList.toggle("hidden", t !== btn.dataset.ltab));
      };
    });

    $("emailSignInBtn").onclick = async () => {
      const res = await api("/api/auth/login", "POST", {
        email: $("loginEmail").value,
        region: $("loginRegion").value,
        user_code: $("loginUserCode").value,
      });
      if (!res.ok) {
        $("loginMsg").style.color = "var(--red)";
        $("loginMsg").textContent = res.message;
      } else {
        navigate("home");
      }
    };

    $("lanSignInBtn").onclick = async () => {
      const res = await api("/api/auth/login", "POST", {
        email: $("loginEmail").value,
        region: $("loginRegion").value,
        mode: "local_lan",
      });
      if (res.ok) navigate("add");
      else $("loginMsg").textContent = res.message;
    };

    $("genQrBtn").onclick = async () => {
      const uc = $("loginUserCode").value.trim();
      if ($("loginEmail").value.trim()) {
        await api("/api/auth/login", "POST", { email: $("loginEmail").value, region: $("loginRegion").value, user_code: uc, mode: "tuya_sharing" });
      }
      const res = await api("/api/auth/qr/start", "POST", { user_code: uc });
      if (!res.ok) {
        $("qrStatus").style.color = "var(--red)";
        $("qrStatus").textContent = res.error;
        return;
      }
      $("qrPreviewBox").innerHTML = `<img src="${res.qr_data_url}" alt="QR Code"/>`;
      $("qrStatus").style.color = "var(--blue)";
      $("qrStatus").textContent = "Waiting for QR scan in Havells DigiTap app...";
      clearInterval(state.qrTimer);
      state.qrTimer = setInterval(async () => {
        const p = await api("/api/auth/qr/poll", "POST", { qr_token: res.qr_token, user_code: uc });
        if (p.ok) {
          clearInterval(state.qrTimer);
          showToast(p.message);
          navigate("home");
        }
      }, 2500);
    };

    $("connectCloudBtn").onclick = async () => {
      if ($("loginEmail").value.trim()) {
        await api("/api/auth/login", "POST", { email: $("loginEmail").value, region: $("loginRegion").value, mode: "tuya_cloud" });
      }
      const res = await api("/api/auth/cloud", "POST", {
        region: $("loginRegion").value,
        access_id: $("cloudAccessId").value,
        access_secret: $("cloudAccessSecret").value,
      });
      if (res.ok) { showToast(res.message); navigate("home"); }
      else { $("loginMsg").style.color = "var(--red)"; $("loginMsg").textContent = res.message; }
    };

    // Shell navigation
    document.querySelectorAll(".nav-btn, .mnav-btn").forEach((b) => {
      b.onclick = () => navigate(b.dataset.page);
    });

    // Plus menu
    $("plusMenuBtn").onclick = (e) => { e.stopPropagation(); $("plusMenu").classList.toggle("hidden"); };
    document.addEventListener("click", () => $("plusMenu").classList.add("hidden"));
    $("pmAddDevice").onclick = () => navigate("add");
    $("pmCreateScene").onclick = () => { navigate("scene"); openCreateSceneModal("tap_to_run"); };
    $("pmLinkQr").onclick = openLinkAccountModal;
    $("syncDevicesBtn").onclick = async () => { await api("/api/devices/sync", "POST"); showToast("Devices synced."); };

    // Scene page
    document.querySelectorAll("[data-stab]").forEach((b) => {
      b.onclick = () => {
        if (b.closest(".studio-bottom")) return;
        document.querySelectorAll("#page-scene [data-stab]").forEach((x) => x.classList.remove("active"));
        b.classList.add("active");
        state.sceneTab = b.dataset.stab;
        renderScenes();
      };
    });
    $("sceneFilter").onchange = renderScenes;
    $("createSceneBtn").onclick = () => openCreateSceneModal(state.sceneTab);

    // Add device
    $("scanWifiBtn").onclick = runWifiScan;

    // Me page
    $("openLinkModalBtn").onclick = openLinkAccountModal;
    $("editUserCodeBtn").onclick = async () => {
      const uc = prompt("Enter DigiTap User Code:", state.data.session.user_code || "");
      if (uc !== null) await api("/api/settings", "PATCH", { user_code: uc });
    };
    $("touchToneToggle").onchange = (e) => api("/api/settings", "PATCH", { touch_tone: e.target.checked });
    $("tempUnitSelect").onchange = (e) => api("/api/settings", "PATCH", { temperature_unit: e.target.value });
    $("diagBtn").onclick = async () => {
      const r = await api("/api/diagnosis");
      const d = r.diagnosis;
      showModal(`
        <h3>Network Diagnosis</h3>
        <div class="kv-row"><span>Local Wi-Fi IP</span><strong>${esc(d.lan_ip)}</strong></div>
        <div class="kv-row"><span>Cloud Reachable</span><strong>${d.cloud_reachable ? "Yes" : "No"}</strong></div>
        <div class="kv-row"><span>Active Mode</span><strong>${esc(d.connection_mode)}</strong></div>
        <div class="kv-row"><span>Devices Online</span><strong>${d.online_count} / ${d.device_count}</strong></div>
        <div class="modal-actions"><button class="btn-blue" id="diagOk">OK</button></div>
      `);
      $("diagOk").onclick = closeModal;
    };
    $("clearCacheBtn").onclick = async () => {
      const r = await api("/api/cache/clear", "POST");
      showToast(`Cache cleared (${r.freed_bytes} bytes freed).`);
    };
    $("alexaInfoBtn").onclick = () => {
      showModal(`
        <h3>Alexa &amp; Google Home</h3>
        <p style="color:var(--text-sec);font-size:13px;line-height:1.5;">
          In Amazon Alexa or Google Home app, search for <strong>Havells DigiTap</strong> and link with your DigiTap email address to enable voice control.
        </p>
        <div class="modal-actions"><button class="btn-blue" id="svcOk">OK</button></div>
      `);
      $("svcOk").onclick = closeModal;
    };
    $("logoutBtn").onclick = () => api("/api/auth/logout", "POST");

    // Studio
    $("studioBackBtn").onclick = closeStudio;
    $("studioMoreBtn").onclick = openDeviceSettingsModal;
    $("studioSwitch").onchange = (e) => {
      const dev = getStudioDevice();
      if (dev) api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", { action: "power", power: e.target.checked });
    };
    $("segColorBtn").onclick = () => {
      const dev = getStudioDevice();
      if (dev) api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", {
        action: "color", hue: dev.hue, saturation: dev.saturation, brightness: dev.brightness,
      });
    };
    $("segWhiteBtn").onclick = () => {
      const dev = getStudioDevice();
      if (dev) api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", {
        action: "white", brightness: dev.brightness, color_temp: dev.color_temp,
      });
    };
    document.querySelectorAll(".studio-bottom button").forEach((b) => {
      b.onclick = () => switchStudioTab(b.dataset.stab);
    });
    document.querySelectorAll("[data-tsec]").forEach((b) => {
      b.onclick = () => {
        const dev = getStudioDevice();
        if (dev) api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", {
          action: "timer", seconds: Number(b.dataset.tsec),
        });
      };
    });
    $("applyTimerBtn").onclick = () => {
      const dev = getStudioDevice();
      const mins = Math.max(1, Number($("customTimerMin").value) || 10);
      if (dev) api(`/api/devices/${encodeURIComponent(dev.id)}/control`, "POST", {
        action: "timer", seconds: mins * 60,
      });
    };
    $("musicCycleBtn").onclick = () => {
      const dev = getStudioDevice();
      if (!dev) return;
      if (state.musicTimer) {
        clearInterval(state.musicTimer);
        state.musicTimer = null;
        $("musicCycleBtn").textContent = "▶ Start Ambient Color Cycle";
      } else {
        $("musicCycleBtn").textContent = "⏹ Stop Ambient Color Cycle";
        state.musicTimer = setInterval(() => {
          state.musicHue = (state.musicHue + 35) % 360;
          const cur = getStudioDevice();
          if (cur) api(`/api/devices/${encodeURIComponent(cur.id)}/control`, "POST", {
            action: "color", hue: state.musicHue, saturation: 92, brightness: cur.brightness,
          });
        }, 900);
      }
    };

    $("modalBackdrop").onclick = (e) => { if (e.target === $("modalBackdrop")) closeModal(); };
    window.addEventListener("resize", () => { if (state.studioDeviceId && state.studioTab === "adjust") drawPadCanvas(); });
    setupPadInteractions();
  }

  function esc(str) {
    return String(str ?? "").replace(/[&<>"']/g, (m) => ({
      "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
    }[m]));
  }

  async function init() {
    wireEvents();
    await api("/api/state");
    connectWs();
  }

  init();
})();
