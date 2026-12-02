"use strict";

// Public-only creative example. No sockets, model calls, forms, or device commands.
(() => {
  const root = document.querySelector(".stage-preview");
  if (!root) return;
  const $ = (selector) => root.querySelector(selector);
  const $$ = (selector) => [...root.querySelectorAll(selector)];
  const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
  let toastTimer;
  let conjureTimer;
  function announce(message) {
    const element = $("#stage-toast");
    clearTimeout(toastTimer);
    element.textContent = message;
    element.hidden = false;
    toastTimer = setTimeout(() => { element.hidden = true; }, 3600);
  }
  const readRecords = (key) => {
    try {
      const value = JSON.parse(localStorage.getItem(`ml.stage.${key}`) || "[]");
      return Array.isArray(value) ? value.slice(-12) : [];
    } catch (_error) { return []; }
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
        const item = document.createElement("li");
        item.className = "stage-empty";
        item.textContent = empty;
        list.append(item);
        return;
      }
      [...records].reverse().forEach((record) => {
        const item = document.createElement("li");
        const title = document.createElement("strong");
        const detail = document.createElement("span");
        title.textContent = record.title;
        detail.textContent = `${record.time} · ${record.detail}`;
        item.append(title, detail);
        list.append(item);
      });
    };
    render("#stage-diary", diary, "Your example Making-Of notes will appear here.");
    render("#stage-stamps", stamps, "No example receipts yet.");
  }
  function addDiary(title, detail) {
    diary.push({ title, detail, time: timeLabel() });
    diary = diary.slice(-12);
    writeRecords("diary", diary);
    renderRecords();
  }
  root.addEventListener("stage:note", (event) => addDiary(event.detail.title, event.detail.detail));

  const presets = {
    alebrije: { name: "Guardian Study", cue: "Show the full guardian and its carved painted-wood silhouette." },
    smokeship: { name: "Layered Wing Study", cue: "Move closer to the layered wings and painted feather relief." },
    hearth: { name: "Carved Face Study", cue: "Inspect the guardian’s face, painted motifs, and brasswork." },
    orb: { name: "Guardian Turntable", cue: "Rotate the guardian slowly for a complete 360-degree inspection." },
  };
  let activePreset = "alebrije";
  let pendingDirection = null;
  function selectPreset(name, updateCue = true) {
    const preset = presets[name];
    if (!preset) return;
    activePreset = name;
    $$('[data-stage-preset]').forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.stagePreset === name)));
    $("#stage-world-name").textContent = preset.name;
    if (updateCue) $("#lantern-cue-input").value = preset.cue;
    root.dispatchEvent(new CustomEvent("stage:preset", { detail: name }));
  }
  function applyDirection(direction) {
    selectPreset(direction.preset, false);
    $("#lantern-cue-input").value = direction.cue;
    if (direction.warmth !== null) {
      $("#stage-warmth").value = direction.warmth;
      $("#stage-warmth").dispatchEvent(new Event("input", { bubbles: true }));
    }
    addDiary("3D direction applied", direction.cue);
  }
  $$('[data-stage-preset]').forEach((button) => button.addEventListener("click", () => {
    selectPreset(button.dataset.stagePreset);
    announce(`${presets[button.dataset.stagePreset].name} loaded. Only the local 3D view changed.`);
  }));
  $("[data-stage-conjure]").addEventListener("click", () => {
    const cue = $("#lantern-cue-input").value.trim();
    if (!cue) { announce("Add a camera direction first."); $("#lantern-cue-input").focus(); return; }
    clearTimeout(conjureTimer);
    $("#stage-conjure-label").textContent = "Mapping direction…";
    $("[data-stage-stop]").hidden = false;
    conjureTimer = setTimeout(() => {
      const lower = cue.toLowerCase();
      const nextPreset = /wing|feather/.test(lower) ? "smokeship" : /face|carv|brass/.test(lower) ? "hearth" : /turntable|360|rotat|orbit/.test(lower) ? "orb" : "alebrije";
      const warmth = /cool|candle/.test(lower) ? 450 : /warm|bright|hearth/.test(lower) ? 1350 : null;
      $("#stage-conjure-label").textContent = "Preview direction";
      $("[data-stage-stop]").hidden = true;
      if ($("#stage-ask").checked) {
        pendingDirection = { preset: nextPreset, cue, warmth };
        $("#stage-demo-cue").textContent = `“${cue}”`;
        $("#stage-demo-title").textContent = "Review this 3D example direction";
        $("#stage-demo-target").textContent = "Browser-only 3D preview";
        $("#stage-demo-change").textContent = `Prepare ${presets[nextPreset].name}${warmth === null ? "" : warmth < 900 ? " with cooler light" : " with warmer light"}`;
        const feedback = $("#stage-demo-feedback");
        feedback.textContent = "Example proposal ready. Approve below to apply it to this 3D preview; nothing will be sent to a project.";
        feedback.hidden = false;
        $("#product-preview").scrollIntoView({ behavior: reducedMotion.matches ? "instant" : "smooth", block: "center" });
        announce("Example proposal is ready for review below. Nothing was sent anywhere.");
        return;
      }
      applyDirection({ preset: nextPreset, cue, warmth });
      announce("The local 3D view updated. No Godot scene or headset was changed.");
    }, reducedMotion.matches ? 20 : 500);
  });
  $("[data-stage-stop]").addEventListener("click", () => {
    clearTimeout(conjureTimer);
    $("#stage-conjure-label").textContent = "Preview direction";
    $("[data-stage-stop]").hidden = true;
    announce("Example update stopped. Nothing was sent anywhere.");
  });

  function paintLook() {
    const solid = Number($("#stage-solid").value);
    const warmth = Number($("#stage-warmth").value);
    const motion = Number($("#stage-motion").value);
    $("#stage-solid-value").textContent = `${solid}%`;
    $("#stage-warmth-value").textContent = warmth < 650 ? "Candle glow" : warmth > 1250 ? "Bright hearth" : "Warm glow";
    $("#stage-motion-value").textContent = `${(motion / 10).toFixed(1)}×`;
  }
  ["#stage-solid", "#stage-warmth", "#stage-motion"].forEach((selector) => $(selector).addEventListener("input", paintLook));
  $("[data-stage-light]").addEventListener("click", (event) => {
    const button = event.currentTarget;
    button.setAttribute("aria-pressed", String(button.getAttribute("aria-pressed") !== "true"));
  });

  $$('[data-stage-hand]').forEach((button) => button.addEventListener("click", () => {
    const hand = $("#stage-hand").value;
    const action = button.dataset.stageHand === "reach" ? "reached toward" : "squeezed near";
    $("#stage-hand-status").textContent = `${hand} virtual hand · ${action} the guardian`;
    addDiary("Gesture rehearsal", `${hand} virtual hand ${action}; no hardware input was sent.`);
    announce(`${hand} virtual hand ${action} in this example only. No hardware input was sent.`);
  }));
  $("[data-stage-capture]").addEventListener("click", () => {
    addDiary("Making-Of note saved in this browser", $("#lantern-cue-input").value.trim());
    announce("Example note saved locally in this browser. No image or video was exported.");
  });
  $("[data-stage-reset]").addEventListener("click", () => {
    clearTimeout(conjureTimer);
    pendingDirection = null;
    selectPreset("alebrije");
    $("#stage-solid").value = 65;
    $("#stage-warmth").value = 950;
    $("#stage-motion").value = 10;
    $("#stage-scale").value = 10;
    $("#stage-scale-value").textContent = "1.0×";
    $("#stage-hand-status").textContent = "Gesture rehearsal · ready";
    $("#stage-conjure-label").textContent = "Preview direction";
    $("[data-stage-stop]").hidden = true;
    $("[data-stage-light]").setAttribute("aria-pressed", "false");
    $("[data-stage-shadow]").setAttribute("aria-pressed", "true");
    diary = [];
    stamps = [];
    writeRecords("diary", diary);
    writeRecords("stamps", stamps);
    renderRecords();
    paintLook();
    announce("The public 3D example and its browser notes were reset.");
  });

  const tabs = $$('[data-stage-tab]');
  function activateTab(button, focus = false) {
    tabs.forEach((item) => {
      const active = item === button;
      item.setAttribute("aria-selected", String(active));
      item.tabIndex = active ? 0 : -1;
    });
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

  $("[data-stage-stamp]").addEventListener("click", () => {
    const stamp = { title: `Example receipt ${stamps.length + 1}`, detail: presets[activePreset].name, time: timeLabel() };
    stamps.push(stamp);
    stamps = stamps.slice(-12);
    writeRecords("stamps", stamps);
    renderRecords();
    addDiary("Example creator receipt added", "Browser-only demonstration; no ledger or legal registry was contacted.");
    announce("Example receipt created in this browser. It is not legal proof of ownership.");
  });
  $("[data-stage-copy-receipt]").addEventListener("click", async () => {
    if (!stamps.length) { announce("Create an example receipt first."); return; }
    const latest = stamps[stamps.length - 1];
    const text = `Magic Lantern — Stage Studio example receipt\n${latest.title}\n${latest.detail}\n${latest.time}\n\nBrowser-only creative demonstration. Not a legal certificate, ledger entry, or live project record.`;
    try {
      if (!navigator.clipboard || !window.isSecureContext) throw new Error("Clipboard unavailable");
      await navigator.clipboard.writeText(text);
      announce("Example receipt copied.");
    } catch (_error) {
      announce("Copy is unavailable. Your example receipt remains visible in the Provenance tab.");
    }
  });

  const examples = [
    { cue: "“Set the status label text to STATUS: RED.”", title: "Change a property in your scene", target: "/root/Main/StatusLabel", change: "Set text to “STATUS: RED”" },
    { cue: "“Warm the courtyard lantern light.”", title: "Adjust an approved scene property", target: "/root/Main/LanternLight", change: "Set light color to warm amber" },
    { cue: "“Check the right-hand reach interaction.”", title: "Test a bounded XR interaction", target: "Right VR controller", change: "Move, press, then inspect the result" },
  ];
  let exampleIndex = 0;
  function paintExample() {
    const example = examples[exampleIndex];
    $("#stage-demo-cue").textContent = example.cue;
    $("#stage-demo-title").textContent = example.title;
    $("#stage-demo-target").textContent = example.target;
    $("#stage-demo-change").textContent = example.change;
    $("#stage-demo-feedback").hidden = true;
  }
  $("[data-stage-demo-next]").addEventListener("click", () => {
    pendingDirection = null;
    exampleIndex = (exampleIndex + 1) % examples.length;
    paintExample();
  });
  $("[data-stage-demo-approve]").addEventListener("click", () => {
    const feedback = $("#stage-demo-feedback");
    if (pendingDirection) {
      applyDirection(pendingDirection);
      pendingDirection = null;
      feedback.textContent = "Example approval applied to the 3D preview only. No Godot project, headset, AI model, or ledger was contacted.";
    } else {
      feedback.textContent = "Example approval recorded visually. No action ran; the installed app would now validate and perform only this approved request.";
    }
    feedback.hidden = false;
  });

  selectPreset("alebrije");
  paintLook();
  renderRecords();
  paintExample();
})();
