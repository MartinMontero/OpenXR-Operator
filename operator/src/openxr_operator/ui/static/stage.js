"use strict";

// Public-only creative illustration. No sockets, model calls, forms, or device commands.
(() => {
  const root = document.querySelector(".stage-preview");
  if (!root) return;
  const $ = (selector) => root.querySelector(selector);
  const $$ = (selector) => [...root.querySelectorAll(selector)];
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  let toastTimer;
  let conjureTimer;
  const initialSceneMarkup = $("#stage-scene").innerHTML;
  function announce(message) {
    const element = $("#stage-toast");
    clearTimeout(toastTimer);
    element.textContent = message;
    element.hidden = false;
    toastTimer = setTimeout(() => { element.hidden = true; }, 3600);
  }
  const readRecords = (key) => {
    try { const value = JSON.parse(localStorage.getItem(`ml.stage.${key}`) || "[]"); return Array.isArray(value) ? value.slice(-12) : []; }
    catch (_error) { return []; }
  };
  const writeRecords = (key, records) => {
    try { localStorage.setItem(`ml.stage.${key}`, JSON.stringify(records.slice(-12))); } catch (_error) {}
  };
  let diary = readRecords("diary");
  let stamps = readRecords("stamps");
  const timeLabel = () => new Intl.DateTimeFormat(undefined, { hour: "2-digit", minute: "2-digit" }).format(new Date());
  function renderRecords() {
    const render = (selector, records, empty) => {
      const list = $(selector);
      list.replaceChildren();
      if (!records.length) {
        const item = document.createElement("li"); item.className = "stage-empty"; item.textContent = empty; list.append(item); return;
      }
      [...records].reverse().forEach((record) => {
        const item = document.createElement("li");
        const title = document.createElement("strong"); title.textContent = record.title;
        const detail = document.createElement("span"); detail.textContent = `${record.time} · ${record.detail}`;
        item.append(title, detail); list.append(item);
      });
    };
    render("#stage-diary", diary, "Your example Making-Of notes will appear here.");
    render("#stage-stamps", stamps, "No example receipts yet.");
  }
  function addDiary(title, detail) {
    diary.push({ title, detail, time: timeLabel() }); diary = diary.slice(-12); writeRecords("diary", diary); renderRecords();
  }

  const presets = {
    alebrije: { name: "Zapotec Guardian Courtyard", cue: "Place a carved jaguar-serpent guardian at the center of the courtyard and warm the lantern light.", visible: ["#stage-chimera", "#stage-lanterns"] },
    smokeship: { name: "The Copal Smoke-Ship", cue: "Turn the rising copal smoke into a golden three-masted ship drifting across the courtyard.", visible: ["#stage-ship", "#stage-lanterns"] },
    hearth: { name: "The Marigold Lantern Ring", cue: "Gather a warm ring of floating lanterns around a welcoming courtyard table.", visible: ["#stage-lanterns"] },
    orb: { name: "The Grab-Orb Study", cue: "Add a floating marigold orb for an example VR hand squeeze interaction.", visible: ["#stage-chimera", "#stage-lanterns", "#stage-orb"] },
  };
  let activePreset = "alebrije";
  let pendingDirection = null;
  function selectPreset(name, updateCue = true) {
    const preset = presets[name]; if (!preset) return;
    activePreset = name;
    $$('[data-stage-preset]').forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.stagePreset === name)));
    ["#stage-chimera", "#stage-ship", "#stage-lanterns", "#stage-orb"].forEach((selector) => { const node = $(selector); const visible = preset.visible.includes(selector); node.toggleAttribute("hidden", !visible); node.style.display = visible ? "" : "none"; });
    $("#stage-world-name").textContent = preset.name;
    $("#stage-scene-title").textContent = `${preset.name} creative example`;
    if (updateCue) $("#lantern-cue-input").value = preset.cue;
  }
  $$('[data-stage-preset]').forEach((button) => button.addEventListener("click", () => { selectPreset(button.dataset.stagePreset); announce(`${presets[button.dataset.stagePreset].name} loaded as an illustration. No project changed.`); }));
  $("[data-stage-conjure]").addEventListener("click", () => {
    const cue = $("#lantern-cue-input").value.trim();
    if (!cue) { announce("Add a story direction first."); $("#lantern-cue-input").focus(); return; }
    clearTimeout(conjureTimer);
    $("#stage-conjure-label").textContent = "Shaping example…";
    $("[data-stage-stop]").hidden = false;
    conjureTimer = setTimeout(() => {
      const lower = cue.toLowerCase();
      const nextPreset = lower.includes("ship") ? "smokeship" : lower.includes("orb") ? "orb" : lower.includes("ring") || lower.includes("lantern") ? "hearth" : "alebrije";
      $("#stage-conjure-label").textContent = "Breathe into light"; $("[data-stage-stop]").hidden = true;
      if ($("#stage-ask").checked) {
        pendingDirection = { preset: nextPreset, cue };
        $("#stage-demo-cue").textContent = `“${cue}”`;
        $("#stage-demo-title").textContent = "Review this example direction";
        $("#stage-demo-target").textContent = "Lantern Glass illustration";
        $("#stage-demo-change").textContent = `Prepare the ${presets[nextPreset].name} example`;
        const feedback = $("#stage-demo-feedback");
        feedback.textContent = "Example proposal ready. Choose Approve change below to apply it to the illustration; nothing will be sent to a project.";
        feedback.hidden = false;
        $("#product-preview").scrollIntoView({ behavior: reducedMotion.matches ? "instant" : "smooth", block: "center" });
        announce("Example proposal is ready for review below. Nothing was sent anywhere.");
        return;
      }
      selectPreset(nextPreset, false);
      $("#lantern-cue-input").value = cue;
      addDiary("Direction illustrated", cue);
      announce("Creative illustration updated. No Godot scene or headset was changed.");
    }, reducedMotion.matches ? 20 : 700);
  });
  $("[data-stage-stop]").addEventListener("click", () => {
    clearTimeout(conjureTimer); $("#stage-conjure-label").textContent = "Breathe into light"; $("[data-stage-stop]").hidden = true; announce("Example update stopped. Nothing was sent anywhere.");
  });

  function paintLook() {
    const solid = Number($("#stage-solid").value); const warmth = Number($("#stage-warmth").value); const motion = Number($("#stage-motion").value);
    $("#stage-solid-value").textContent = `${solid}%`;
    $("#stage-warmth-value").textContent = warmth < 650 ? "Candle glow" : warmth > 1250 ? "Bright hearth" : "Warm glow";
    $("#stage-motion-value").textContent = `${(motion / 10).toFixed(1)}×`;
    $("#stage-world").style.opacity = String(.35 + solid / 100 * .65);
    $("#stage-sun").style.opacity = String(.2 + (warmth - 250) / 1350 * .75);
    root.style.setProperty("--stage-float-duration", motion === 0 ? "0s" : `${8 / (motion / 10)}s`);
    root.classList.toggle("stage-no-motion", motion === 0);
  }
  ["#stage-solid", "#stage-warmth", "#stage-motion"].forEach((selector) => $(selector).addEventListener("input", paintLook));
  $("[data-stage-wireframe]").addEventListener("click", (event) => {
    const active = root.classList.toggle("stage-carved-lines"); event.currentTarget.setAttribute("aria-pressed", String(active)); event.currentTarget.textContent = active ? "Carved lines" : "Painted wood";
  });
  $$('[data-stage-hand]').forEach((button) => button.addEventListener("click", () => {
    const hand = $("#stage-hand").value; const action = button.dataset.stageHand === "reach" ? "reached toward" : "squeezed";
    $("#stage-hand-status").textContent = `${hand} example hand · ${action} the scene`;
    addDiary("Hand interaction simulated", `${hand} hand ${action}; no hardware input was sent.`);
    announce(`${hand} hand ${action} in the illustration only.`);
  }));
  $("[data-stage-capture]").addEventListener("click", () => {
    addDiary("Making-Of note saved in this browser", $("#lantern-cue-input").value.trim());
    announce("Example note saved locally in this browser. No image or video was exported.");
  });
  $("[data-stage-reset]").addEventListener("click", () => {
    clearTimeout(conjureTimer); pendingDirection = null; $("#stage-scene").innerHTML = initialSceneMarkup; selectPreset("alebrije");
    $("#stage-solid").value = 92; $("#stage-warmth").value = 950; $("#stage-motion").value = 10;
    $("#stage-scale").value = 10; $("#stage-scale-value").textContent = "1.0×";
    $("#stage-hand-status").textContent = "Virtual hands · example ready";
    $("#stage-conjure-label").textContent = "Breathe into light"; $("[data-stage-stop]").hidden = true;
    root.classList.remove("stage-carved-lines"); $("[data-stage-wireframe]").setAttribute("aria-pressed", "false"); $("[data-stage-wireframe]").textContent = "Painted wood";
    diary = []; stamps = []; writeRecords("diary", diary); writeRecords("stamps", stamps); renderRecords(); paintLook(); announce("The public illustration and its browser notes were reset.");
  });

  const propTargets = { body: "#stage-chimera-body", wings: "#stage-chimera-wings", lantern: "#stage-central-lantern" };
  const propNames = { body: "Carved chimera body", wings: "Folkloric wings", lantern: "Central lantern" };
  let selectedProp = "body";
  const selectedElement = () => $(propTargets[selectedProp]);
  $$('[data-stage-prop]').forEach((button) => button.addEventListener("click", () => {
    selectedProp = button.dataset.stageProp;
    $$('[data-stage-prop]').forEach((item) => item.setAttribute("aria-pressed", String(item === button)));
    $("#stage-selected-prop").textContent = propNames[selectedProp];
    const visible = selectedElement().style.display !== "none";
    $("[data-stage-visibility]").textContent = visible ? "Visible" : "Hidden";
    $("[data-stage-visibility]").setAttribute("aria-pressed", String(visible));
  }));
  $$('[data-stage-color]').forEach((button) => button.addEventListener("click", () => {
    const target = selectedElement();
    if (target.tagName.toLowerCase() === "g") target.querySelectorAll("rect,circle,path").forEach((part) => { if (part.getAttribute("fill") !== "none") part.style.fill = button.dataset.stageColor; });
    else target.style.fill = button.dataset.stageColor;
    addDiary("Pigment tried", `${propNames[selectedProp]} · ${button.dataset.stageColor} · illustration only`);
  }));
  $("[data-stage-visibility]").addEventListener("click", (event) => {
    const target = selectedElement(); const visible = target.style.display === "none";
    target.style.display = visible ? "" : "none"; event.currentTarget.textContent = visible ? "Visible" : "Hidden"; event.currentTarget.setAttribute("aria-pressed", String(visible));
  });
  $("#stage-scale").addEventListener("input", (event) => {
    const scale = Number(event.currentTarget.value) / 10; $("#stage-scale-value").textContent = `${scale.toFixed(1)}×`;
    selectedElement().style.transformBox = "fill-box"; selectedElement().style.transformOrigin = "center"; selectedElement().style.transform = `scale(${scale})`;
  });

  const tabs = $$('[data-stage-tab]');
  function activateTab(button, focus = false) {
    tabs.forEach((item) => { const active = item === button; item.setAttribute("aria-selected", String(active)); item.tabIndex = active ? 0 : -1; });
    $$('[data-stage-panel]').forEach((panel) => { panel.hidden = panel.dataset.stagePanel !== button.dataset.stageTab; });
    if (focus) button.focus();
  }
  tabs.forEach((button, index) => {
    button.addEventListener("click", () => activateTab(button));
    button.addEventListener("keydown", (event) => {
      let next = null;
      if (event.key === "ArrowRight") next = (index + 1) % tabs.length;
      if (event.key === "ArrowLeft") next = (index - 1 + tabs.length) % tabs.length;
      if (event.key === "Home") next = 0;
      if (event.key === "End") next = tabs.length - 1;
      if (next !== null) { event.preventDefault(); activateTab(tabs[next], true); }
    });
  });

  // A small pointer shift makes the 2D illustration tactile without claiming a 3D render.
  let drag = null;
  const glass = $("#stage-glass");
  glass.addEventListener("pointerdown", (event) => { if (event.target.closest("button,input,select")) return; drag = { x: event.clientX, y: event.clientY }; glass.setPointerCapture(event.pointerId); glass.classList.add("stage-dragging"); });
  glass.addEventListener("pointermove", (event) => {
    if (!drag) return;
    const x = Math.max(-12, Math.min(12, (event.clientX - drag.x) / 8)); const y = Math.max(-6, Math.min(6, (event.clientY - drag.y) / 12));
    $("#stage-world").style.transform = `translate(${x}px, ${y}px)`;
    $("#stage-drag-hint").textContent = `Illustration offset ${Math.round(x)} × ${Math.round(y)} · creative preview, not a headset feed.`;
  });
  const stopDrag = () => { drag = null; glass.classList.remove("stage-dragging"); };
  glass.addEventListener("pointerup", stopDrag); glass.addEventListener("pointercancel", stopDrag);
  $("[data-stage-stamp]").addEventListener("click", () => {
    const stamp = { title: `Example receipt ${stamps.length + 1}`, detail: presets[activePreset].name, time: timeLabel() };
    stamps.push(stamp); stamps = stamps.slice(-12); writeRecords("stamps", stamps); renderRecords();
    addDiary("Example creator receipt added", "Browser-only demonstration; no ledger or legal registry was contacted.");
    announce("Example receipt created in this browser. It is not legal proof of ownership.");
  });
  $("[data-stage-copy-receipt]").addEventListener("click", async () => {
    if (!stamps.length) { announce("Create an example receipt first."); return; }
    const latest = stamps[stamps.length - 1];
    const text = `Magic Lantern — Stage Studio example receipt\n${latest.title}\n${latest.detail}\n${latest.time}\n\nBrowser-only creative demonstration. Not a legal certificate, ledger entry, or live project record.`;
    try {
      if (!navigator.clipboard || !window.isSecureContext) throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(text); announce("Example receipt copied.");
    } catch (_error) { announce("Copy is unavailable. Your example receipt remains visible in the Ownership tab."); }
  });

  const examples = [
    { cue: "“Set the status label text to STATUS: RED.”", title: "Change a property in your scene", target: "/root/Main/StatusLabel", change: "Set text to “STATUS: RED”" },
    { cue: "“Warm the courtyard lantern light.”", title: "Adjust an approved scene property", target: "/root/Main/LanternLight", change: "Set light color to warm amber" },
    { cue: "“Check the right-hand reach interaction.”", title: "Test a bounded XR interaction", target: "Right VR controller", change: "Move, press, then inspect the result" },
  ];
  let exampleIndex = 0;
  function paintExample() {
    const example = examples[exampleIndex];
    $("#stage-demo-cue").textContent = example.cue; $("#stage-demo-title").textContent = example.title;
    $("#stage-demo-target").textContent = example.target; $("#stage-demo-change").textContent = example.change;
    $("#stage-demo-feedback").hidden = true;
  }
  $("[data-stage-demo-next]").addEventListener("click", () => { pendingDirection = null; exampleIndex = (exampleIndex + 1) % examples.length; paintExample(); });
  $("[data-stage-demo-approve]").addEventListener("click", () => {
    const feedback = $("#stage-demo-feedback");
    if (pendingDirection) {
      selectPreset(pendingDirection.preset, false);
      $("#lantern-cue-input").value = pendingDirection.cue;
      addDiary("Approved example direction", pendingDirection.cue);
      pendingDirection = null;
      feedback.textContent = "Example approval applied to the illustration only. No Godot project, headset, model, or ledger was contacted.";
    } else {
      feedback.textContent = "Example approval recorded visually. No action ran; the installed app would now validate and perform only this approved request.";
    }
    feedback.hidden = false;
  });

  selectPreset("alebrije"); paintLook(); renderRecords(); paintExample();
})();
