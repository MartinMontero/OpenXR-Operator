"use strict";

document.documentElement.classList.add("js");

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];
const store = {
  get(key, fallback = null) {
    try { const value = localStorage.getItem(`magic-lantern.${key}`); return value === null ? fallback : JSON.parse(value); }
    catch (_error) { return fallback; }
  },
  set(key, value) { try { localStorage.setItem(`magic-lantern.${key}`, JSON.stringify(value)); } catch (_error) {} },
  remove(key) { try { localStorage.removeItem(`magic-lantern.${key}`); } catch (_error) {} },
};

let toastTimer;
function toast(message) {
  const element = $("#toast");
  if (!element) return;
  clearTimeout(toastTimer);
  element.textContent = message;
  element.hidden = false;
  toastTimer = setTimeout(() => { element.hidden = true; }, 2800);
}

async function copyText(text, success = "Copied to clipboard") {
  try {
    if (navigator.clipboard && window.isSecureContext) await navigator.clipboard.writeText(text);
    else {
      const field = document.createElement("textarea");
      field.value = text; field.style.position = "fixed"; field.style.opacity = "0";
      document.body.appendChild(field); field.select();
      const copied = document.execCommand("copy"); field.remove();
      if (!copied) throw new Error("copy unavailable");
    }
    toast(success);
  } catch (_error) { toast("Copy is unavailable. Select the text and copy it manually."); }
}

// Explicit theme choice persists; otherwise the operating-system preference wins.
const themeButton = $("[data-theme-toggle]");
function paintTheme(theme) {
  document.documentElement.dataset.theme = theme;
  const dark = theme === "dark";
  if (themeButton) {
    themeButton.setAttribute("aria-pressed", String(dark));
    themeButton.setAttribute("aria-label", dark ? "Use light theme" : "Use dark theme");
  }
}
paintTheme(store.get("theme", matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));
themeButton?.addEventListener("click", () => {
  const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  paintTheme(next); store.set("theme", next);
});

// Hash navigation keeps deep links and works as ordinary anchors without JavaScript.
const views = $$('[data-view]');
const publicWorkspace = document.body.classList.contains("public-deployment");
const contexts = { overview: "Overview", about: "About Us", operate: "Stage Studio", learn: "Field Guide", school: "Godot School", festival: "Festival Lab", kit: "Wonderworks Starter Kit" };
const viewAliases = { home: "overview", story: "about", "about-us": "about", "our-story": "about", stage: "operate", studio: "operate", guide: "learn", "field-guide": "learn", "godot-school": "school", academy: "school", lab: "festival", wonderworks: "kit", setup: "kit" };
const pageTitles = { overview: "Give wings to new worlds.", about: "Our Story", operate: "Stage Studio", learn: "Field Guide", school: "Godot School", festival: "Festival Lab", kit: "Wonderworks Starter Kit" };
function requestedView() {
  const id = location.hash.slice(1).toLowerCase();
  if (contexts[id]) return id;
  if (viewAliases[id]) return viewAliases[id];
  const target = document.getElementById(location.hash.slice(1));
  return target?.closest("[data-view]")?.dataset.view || (publicWorkspace ? "overview" : "operate");
}
function showView(name) {
  views.forEach((view) => { view.hidden = view.dataset.view !== name; });
  $$('.primary-nav [data-view-link]').forEach((link) => {
    if (link.dataset.viewLink === name) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  if ($("#view-context")) $("#view-context").textContent = contexts[name];
  document.title = `${pageTitles[name] || "Magic Lantern"} — Magic Lantern`;
}
function followHash() {
  const name = requestedView(); showView(name);
  const target = document.getElementById(location.hash.slice(1));
  if (target && !contexts[target.id] && !viewAliases[target.id.toLowerCase()]) requestAnimationFrame(() => target.scrollIntoView());
  else requestAnimationFrame(() => window.scrollTo(0, 0));
}
window.addEventListener("hashchange", followHash);
followHash();

// Optional, user-initiated onboarding. Native dialog supplies focus containment and Escape.
const tour = $("#tour-dialog");
let tourSlide = 0;
function paintTour() {
  $$('[data-tour-slide]', tour).forEach((slide) => { slide.hidden = Number(slide.dataset.tourSlide) !== tourSlide; });
  $$(".tour-dots span", tour).forEach((dot, index) => dot.classList.toggle("active", index === tourSlide));
  $("[data-tour-back]", tour).disabled = tourSlide === 0;
  $("[data-tour-next]", tour).textContent = tourSlide === 2 ? "Open field guide" : "Next";
}
$$('[data-open-tour]').forEach((button) => button.addEventListener("click", () => {
  tourSlide = 0; paintTour(); tour.showModal();
}));
$("[data-close-tour]")?.addEventListener("click", () => tour.close());
$("[data-tour-back]")?.addEventListener("click", () => { tourSlide = Math.max(0, tourSlide - 1); paintTour(); });
$("[data-tour-next]")?.addEventListener("click", () => {
  if (tourSlide < 2) { tourSlide += 1; paintTour(); }
  else { store.set("tourComplete", true); tour.close(); location.hash = "learn"; }
});

const seal = $("#seal-dialog");
$$('[data-open-seal]').forEach((button) => button.addEventListener("click", () => seal?.showModal()));
$$('[data-close-seal]').forEach((button) => button.addEventListener("click", () => seal?.close()));

// The Overview approval card is a labelled creative example, never a project mutation.
const heroIdeas = [
  { cue: "“Place a carved jaguar-serpent guardian at the center of the courtyard and warm the lantern light.”", summary: "Adds a carved guardian sculpture at eye level, warms the lantern glow, and checks a comfortable viewing distance." },
  { cue: "“Add a floating marigold light orb that chimes softly when a guest squeezes it in VR.”", summary: "Proposes a glowing orb, a gentle interaction cue, and a controller-reach check for the creative example." },
  { cue: "“Turn the rising copal smoke into a golden three-masted ship drifting across the room.”", summary: "Reimagines the smoke as a golden sailing ship and proposes a slow, comfortable drifting motion." },
];
let heroIdea = 0;
function paintHeroIdea() {
  if (!$("#hero-demo-cue")) return;
  $("#hero-demo-cue").textContent = heroIdeas[heroIdea].cue;
  $("#hero-demo-summary").textContent = heroIdeas[heroIdea].summary;
  $("#hero-demo-count").textContent = `Idea ${heroIdea + 1} of ${heroIdeas.length}`;
  $("#hero-demo-feedback").hidden = true;
}
$("[data-hero-next]")?.addEventListener("click", () => { heroIdea = (heroIdea + 1) % heroIdeas.length; paintHeroIdea(); });
$("[data-hero-approve]")?.addEventListener("click", () => {
  const feedback = $("#hero-demo-feedback");
  feedback.textContent = "Example approved. No Godot project or headset was changed; the installed Stage Studio handles real approvals.";
  feedback.hidden = false;
});
paintHeroIdea();

$$('[data-task-example]').forEach((button) => button.addEventListener("click", () => {
  const task = $("#task"); task.value = button.dataset.taskExample; task.focus();
}));

function selectDetail(buttons, panels, key, active) {
  buttons.forEach((button) => {
    const selected = button.dataset[key] === active;
    button.classList.toggle("active", selected); button.setAttribute("aria-pressed", String(selected));
  });
  panels.forEach((panel) => { panel.hidden = panel.dataset[`${key}Panel`] !== active; });
}
const modelButtons = $$('[data-model-step]');
const modelPanels = $$('[data-model-panel]');
modelButtons.forEach((button) => button.addEventListener("click", () => {
  const active = button.dataset.modelStep;
  modelButtons.forEach((item) => { const yes = item === button; item.classList.toggle("active", yes); item.setAttribute("aria-pressed", String(yes)); });
  modelPanels.forEach((panel) => { panel.hidden = panel.dataset.modelPanel !== active; });
  $$(".arch-node").forEach((node) => node.classList.toggle("selected", node.classList.contains(active) || (active === "server" && node.classList.contains("proxy"))));
  $$(".arch-addon").forEach((node) => node.classList.toggle("selected", active === "layer"));
}));

const scenarios = {
  menu: { art: "scenario-menu.webp", alt: "Menu check simulation: a motion controller aims at the Comfort mode toggle in a Settings panel. An evidence card compares Comfort OFF before with ON after and calls for a fresh capture. No device commands are sent.", prompt: "Open the settings panel, select the comfort option, and verify the visible state with a capture.", steps: [
    ["Read the live scene.", "Find the menu canvas, inspect its buttons, and capture the starting state."],
    ["Choose the smallest useful action.", "Use the scene and session state to select a bounded menu interaction."],
    ["Aim, then activate.", "Move to the target and issue controller input. This simulation sends nothing."],
    ["Check the claim.", "Read the control again and compare before-and-after captures. A person checks clarity and comfort."],
  ]},
  place: { art: "scenario-place.webp", alt: "Place and press simulation: a translucent starting controller pose follows a dotted smooth-approach path to the final controller, whose ray targets the spatial Play Chapter button. Evidence lists a 12-sample 0.60-second move, primary input changing from false to true, and button.pressed equals true. No device commands are sent.", prompt: "Move to the spatial button with a smooth pose, press the primary input, and verify its state plus a capture.", steps: [
    ["Locate target and pose.", "Read the button, controller pose, and starting frame before moving."],
    ["Plan a smooth approach.", "Choose an interpolated pose rather than an unexplained jump."],
    ["Move and press.", "Set the pose, issue the primary button input, then read the resulting state."],
    ["Verify cause and effect.", "Compare pose, control state, and visual evidence. Do not infer unobserved qualities."],
  ]},
  room: { art: "scenario-room.webp", alt: "Room scan simulation: a 3D room labels floor_01, wall_north and table_top, highlights a clear floor boundary and a bounded object placed on the table, and verifies the object bottom and tabletop height at 1.12 meters. No device commands are sent.", prompt: "List the room surfaces and their semantic labels, choose one surface, and capture the intended placement.", steps: [
    ["Read the room structure.", "List floors, walls, tables, furniture, poses, and semantic labels."],
    ["Choose a valid surface.", "Use spatial math and coordinate conversion to reason about placement."],
    ["Make the bounded change.", "Use the appropriate app or custom tool. In a live Godot workspace, review its approval card."],
    ["Inspect the relationship.", "Verify the object against the intended surface and capture evidence. A person checks the real room."],
  ]},
};
let scenarioName = "menu";
let loopStep = 0;
let loopTimer = null;
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");
function paintLoop() {
  const scenario = scenarios[scenarioName];
  const art = $("#scenario-art");
  if (art && art.dataset.scenarioArt !== scenarioName) {
    art.src = art.getAttribute("src").replace(/scenario-(menu|place|room)\.webp(?=\?|$)/, scenario.art);
    art.alt = scenario.alt;
    art.dataset.scenarioArt = scenarioName;
  }
  const [title, copy] = scenario.steps[loopStep];
  $("#loop-step-label").textContent = `STEP ${loopStep + 1} · ${["OBSERVE", "DECIDE", "ACT", "VERIFY"][loopStep]}`;
  $("#loop-step-title").textContent = title; $("#loop-step-copy").textContent = copy;
  $("#scenario-prompt").textContent = scenario.prompt;
  $$('[data-loop-step]').forEach((button) => button.closest("li").classList.toggle("active", Number(button.dataset.loopStep) === loopStep));
  $(".loop-stage").dataset.step = String(loopStep);
}
function stopLoop() { clearInterval(loopTimer); loopTimer = null; $("[data-play-loop]").innerHTML = '<svg class="icon" aria-hidden="true"><use href="#i-play"></use></svg>Play loop'; }
$$('[data-scenario]').forEach((button) => button.addEventListener("click", () => {
  scenarioName = button.dataset.scenario; loopStep = 0; stopLoop();
  $$('[data-scenario]').forEach((item) => { const yes = item === button; item.classList.toggle("active", yes); item.setAttribute("aria-pressed", String(yes)); }); paintLoop();
}));
$$('[data-loop-step]').forEach((button) => button.addEventListener("click", () => { stopLoop(); loopStep = Number(button.dataset.loopStep); paintLoop(); }));
$("[data-play-loop]")?.addEventListener("click", () => {
  if (loopTimer) { stopLoop(); return; }
  if (reducedMotion.matches) { loopStep = (loopStep + 1) % 4; paintLoop(); return; }
  loopStep = 0; paintLoop(); $("[data-play-loop]").textContent = "Pause loop";
  loopTimer = setInterval(() => { loopStep += 1; paintLoop(); if (loopStep === 3) stopLoop(); }, 1400);
});
paintLoop();

$$('[data-capability-filter]').forEach((button) => button.addEventListener("click", () => {
  const filter = button.dataset.capabilityFilter;
  $$('[data-capability-filter]').forEach((item) => { const yes = item === button; item.classList.toggle("active", yes); item.setAttribute("aria-pressed", String(yes)); });
  $$('[data-capability]').forEach((card) => { card.hidden = filter !== "all" && !card.dataset.capability.split(" ").includes(filter); });
}));

// Accessible tab sets: click, arrows, Home, and End.
function wireTabs(buttonSelector, panelSelector, dataKey, onChange) {
  const buttons = $$(buttonSelector); const panels = $$(panelSelector);
  function activate(button, focus = false) {
    const active = button.dataset[dataKey];
    buttons.forEach((item) => { const yes = item === button; item.setAttribute("aria-selected", String(yes)); item.tabIndex = yes ? 0 : -1; });
    panels.forEach((panel) => { panel.hidden = panel.dataset[`${dataKey}Panel`] !== active; });
    if (focus) button.focus(); if (onChange) onChange(active);
  }
  buttons.forEach((button, index) => {
    button.addEventListener("click", () => activate(button));
    button.addEventListener("keydown", (event) => {
      let next = null;
      if (event.key === "ArrowRight") next = (index + 1) % buttons.length;
      if (event.key === "ArrowLeft") next = (index - 1 + buttons.length) % buttons.length;
      if (event.key === "Home") next = 0; if (event.key === "End") next = buttons.length - 1;
      if (next !== null) { event.preventDefault(); activate(buttons[next], true); }
    });
  });
  return activate;
}
const activateEngine = wireTabs("[data-engine]", "[data-engine-panel]", "engine", (engine) => { store.set("engine", engine); });
const savedEngine = store.get("engine", "godot");
const initialEngine = $(`[data-engine="${savedEngine}"]`);
if (initialEngine) activateEngine(initialEngine);
wireTabs("[data-platform]", "[data-platform-panel]", "platform");
const activateFormat = wireTabs("[data-format]", "[data-format-panel]", "format", (format) => { $("#planner-format").value = format; updatePlanner(); });

const journeyButtons = $$('[data-journey]');
journeyButtons.forEach((button) => button.addEventListener("click", () => {
  const active = button.dataset.journey;
  journeyButtons.forEach((item) => { const yes = item === button; item.classList.toggle("active", yes); item.setAttribute("aria-pressed", String(yes)); });
  $$('[data-journey-panel]').forEach((panel) => { panel.hidden = panel.dataset.journeyPanel !== active; });
}));

const promptFields = ["#build-target", "#build-action", "#build-evidence"].map((id) => $(id));
function updatePrompt() {
  const [target, action, evidence] = promptFields.map((field) => field.value);
  const sentence = action.charAt(0).toUpperCase() + action.slice(1);
  $("#generated-prompt").textContent = `Work with ${target} in the running app: ${sentence}. ${evidence}`;
}
promptFields.forEach((field) => field.addEventListener("change", updatePrompt)); updatePrompt();
$$('[data-copy]').forEach((button) => button.addEventListener("click", () => {
  const source = document.getElementById(button.dataset.copy); copyText(source.textContent.trim(), button.dataset.copySuccess || "Practice prompt copied");
}));

const planner = { participants: $("#participant-count"), format: $("#planner-format"), access: $("#access-track") };
function plannerValues() {
  const participants = Math.min(120, Math.max(4, Number(planner.participants.value) || 4));
  const pairs = Math.ceil(participants / 2); const facilitators = Math.max(1, Math.ceil(pairs / 4));
  const devices = pairs + Math.ceil(pairs * 0.1);
  return { participants, pairs, facilitators, devices, format: planner.format.value, access: planner.access.checked };
}
function updatePlanner(save = true) {
  const plan = plannerValues();
  $("#teams-output").textContent = plan.pairs; $("#pods-output").textContent = plan.pairs;
  $("#facilitators-output").textContent = plan.facilitators; $("#devices-output").textContent = plan.devices;
  if (save) store.set("festivalPlan", plan);
  return plan;
}
const savedPlan = store.get("festivalPlan");
if (savedPlan) {
  planner.participants.value = savedPlan.participants; planner.format.value = savedPlan.format; planner.access.checked = savedPlan.access !== false;
  const formatButton = $(`[data-format="${savedPlan.format}"]`); if (formatButton) activateFormat(formatButton);
}
planner.participants.addEventListener("input", () => updatePlanner());
planner.format.addEventListener("change", () => { const button = $(`[data-format="${planner.format.value}"]`); if (button) activateFormat(button); else updatePlanner(); });
planner.access.addEventListener("change", () => updatePlanner()); updatePlanner(false);
$("[data-copy-plan]")?.addEventListener("click", () => {
  const plan = updatePlanner(); const format = planner.format.options[planner.format.selectedIndex].text;
  copyText(`Vancouver Magic Lantern festival — capacity sketch\n${format}\nParticipants: ${plan.participants}\nPairs / active pods: ${plan.pairs}\nFloating facilitators: ${plan.facilitators}\nDevices including 10% spares: ${plan.devices}\nHeadset-free equivalent: ${plan.access ? "Included" : "Not included"}\n\nJourney: Arrive → Brief → Pair → Make → Test → Share → Reflect.\nEach pair produces a consented recipe: prompt + approved action + capture + human reflection.\n\nPlanning heuristic only: two people per pod, one floating facilitator per four pods (minimum one), 10% spare devices. Add dedicated access/safety, welcome, technical, and gallery roles. Validate venue, safeguarding, accessibility, retention, and emergency procedures. Independent community concept; not a booked event.`, "Production brief copied");
});
$("[data-reset-plan]")?.addEventListener("click", () => {
  store.remove("festivalPlan"); planner.participants.value = 24; planner.format.value = "90"; planner.access.checked = true;
  activateFormat($('[data-format="90"]')); updatePlanner(); toast("Planner reset to the 24-person taster");
});

$$('[data-wisdom]').forEach((button) => button.addEventListener("click", () => {
  const group = button.closest("div");
  $$('[data-wisdom]', group).forEach((item) => item.removeAttribute("data-selected"));
  button.dataset.selected = button.dataset.wisdom;
  const feedback = $(".wisdom-feedback", group); feedback.textContent = button.dataset.feedback;
  feedback.dataset.outcome = button.dataset.wisdom;
}));

const productionChecks = $$('[data-production-check]');
const savedChecks = store.get("productionChecks", {});
productionChecks.forEach((checkbox) => {
  checkbox.checked = Boolean(savedChecks[checkbox.dataset.productionCheck]);
  checkbox.addEventListener("change", () => {
    const checks = {}; productionChecks.forEach((item) => { checks[item.dataset.productionCheck] = item.checked; });
    store.set("productionChecks", checks);
  });
});
$("[data-reset-checklist]")?.addEventListener("click", () => {
  productionChecks.forEach((checkbox) => { checkbox.checked = false; }); store.remove("productionChecks"); toast("Production checks reset");
});

// A newly arrived human decision receives focus only after a status-driven reload.
const operatorRoot = $("[data-operator-status]");
if (operatorRoot && JSON.parse(operatorRoot.dataset.pending || "[]").length > 0 && requestedView() === "operate") {
  requestAnimationFrame(() => $("#approval-heading")?.focus());
}
