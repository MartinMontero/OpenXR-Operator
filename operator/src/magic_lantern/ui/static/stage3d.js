"use strict";

// Real local WebGL presentation of the Kimi 3D Make asset. No project/device traffic.
(() => {
  const viewer = document.querySelector("#stage-viewer");
  if (!viewer) return;
  const root = viewer.closest(".stage-preview");
  const $ = (selector) => root.querySelector(selector);
  const $$ = (selector) => [...root.querySelectorAll(selector)];
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const views = {
    alebrije: { orbit: "205deg 72deg 125%", target: "0 1 0", fov: 32, kicker: "01 / GUARDIAN STUDY", title: "Carved light. Impossible wings." },
    smokeship: { orbit: "235deg 61deg 76%", target: "0 1.45 0", fov: 29, kicker: "02 / LAYERED WING STUDY", title: "Every feather holds a pattern." },
    hearth: { orbit: "188deg 69deg 58%", target: "0 1.55 0", fov: 27, kicker: "03 / CARVED FACE STUDY", title: "Painted wood. A watchful gaze." },
    orb: { orbit: "205deg 72deg 125%", target: "0 1 0", fov: 32, kicker: "04 / GUARDIAN TURNTABLE", title: "One guardian. Every angle." },
  };
  let active = "alebrije";
  let ready = false;
  const note = (title, detail) => root.dispatchEvent(new CustomEvent("stage:note", { detail: { title, detail } }));
  const updateMotion = () => {
    const speed = Number($("#stage-motion").value);
    viewer.autoRotateSpeed = speed / 3;
    viewer.toggleAttribute("auto-rotate", active === "orb" && speed > 0 && !reduced.matches);
  };
  const paintZoom = () => {
    const scale = Number($("#stage-scale").value) / 10;
    $("#stage-scale-value").textContent = `${scale.toFixed(1)}×`;
    viewer.setAttribute("field-of-view", `${views[active].fov / scale}deg`);
    viewer.jumpCameraToGoal?.();
  };
  const setView = (name) => {
    active = name in views ? name : "alebrije";
    const view = views[active];
    viewer.setAttribute("camera-orbit", view.orbit);
    viewer.setAttribute("camera-target", view.target);
    $("#stage-scale").value = 10;
    paintZoom();
    updateMotion();
    $("#stage-caption-kicker").textContent = view.kicker;
    $("#stage-caption-title").textContent = view.title;
  };
  const paintLight = () => {
    const exposure = Number($("#stage-solid").value);
    const warmth = Number($("#stage-warmth").value);
    const highKey = $("[data-stage-light]").getAttribute("aria-pressed") === "true";
    viewer.exposure = 0.45 + exposure / 100 * 0.75 + (highKey ? 0.3 : 0);
    const amount = Math.abs(warmth - 900) / 700;
    viewer.style.filter = warmth < 900
      ? `hue-rotate(${amount * 10}deg) saturate(${1 + amount * 0.05})`
      : `sepia(${amount * 0.18}) saturate(${1 + amount * 0.08})`;
  };
  const setTint = (hex, name, record = true) => {
    if (!ready) return;
    const color = [1, 3, 5].map((offset) => parseInt(hex.slice(offset, offset + 2), 16) / 255);
    viewer.model?.materials?.forEach((material) => material.pbrMetallicRoughness?.setBaseColorFactor?.([...color, 1]));
    $$('[data-stage-color]').forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.stageColor === hex)));
    $("#stage-tint-name").textContent = name;
    if (record) note("Whole-asset tint tried", `${name} · browser preview only; the GLB was not edited`);
  };
  root.addEventListener("stage:preset", (event) => setView(event.detail));
  ["#stage-solid", "#stage-warmth"].forEach((selector) => {
    $(selector).addEventListener("input", paintLight);
    $(selector).addEventListener("change", () => note("Studio light adjusted", `${$(selector).labels?.[0]?.textContent || "Light"} · local preview only`));
  });
  $("#stage-motion").addEventListener("input", updateMotion);
  $("#stage-scale").addEventListener("input", paintZoom);
  $("[data-stage-light]").addEventListener("click", () => {
    paintLight();
    note("Inspection light changed", `${$("[data-stage-light]").getAttribute("aria-pressed") === "true" ? "High key" : "Standard"} · local preview only`);
  });
  $("[data-stage-shadow]").addEventListener("click", (event) => {
    const button = event.currentTarget;
    const enabled = button.getAttribute("aria-pressed") !== "true";
    button.setAttribute("aria-pressed", String(enabled));
    viewer.setAttribute("shadow-intensity", enabled ? "0.65" : "0");
  });
  $$('[data-stage-color]').forEach((button) => button.addEventListener("click", () => setTint(button.dataset.stageColor, button.dataset.stageColorName)));
  $("[data-stage-reset]").addEventListener("click", () => {
    setView("alebrije");
    paintLight();
    updateMotion();
    viewer.setAttribute("shadow-intensity", "0.65");
    setTint("#ffffff", "Original", false);
  });
  viewer.addEventListener("load", () => {
    ready = true;
    viewer.dataset.ready = "true";
    $(".stage-viewer-loading").hidden = true;
    $$('[data-stage-color]').forEach((button) => { button.disabled = false; });
    setView(active);
    paintLight();
    updateMotion();
  });
  viewer.addEventListener("error", () => {
    ready = false;
    viewer.dataset.ready = "error";
    $(".stage-viewer-loading").hidden = true;
    $$('[data-stage-color]').forEach((button) => { button.disabled = true; });
    $("#stage-drag-hint").textContent = "The 3D viewer is unavailable in this browser. No project data was sent or changed.";
  });
  reduced.addEventListener?.("change", updateMotion);
  setView(active);
  paintLight();
  if (viewer.loaded) viewer.dispatchEvent(new Event("load"));
})();
