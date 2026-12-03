"use strict";

(() => {
  const root = $("#school");
  if (!root || !window.GODOT_SCHOOL_CONTENT) return;
  const data = window.GODOT_SCHOOL_CONTENT;
  const resources = window.GODOT_SCHOOL_RESOURCES || [];
  const byId = new Map(resources.map((item) => [item.id, item]));
  const escapeHtml = (value) => String(value).replace(/[&<>"']/g, (character) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[character]);
  const sourceLink = (id, label = "Open source", className = "school-step-link") => {
    const source = byId.get(id);
    if (!source) return "";
    return `<a class="${className}" href="${escapeHtml(source.url)}" target="_blank" rel="noopener noreferrer">${escapeHtml(label)}<svg class="icon" aria-hidden="true"><use href="#i-arrow"></use></svg><span class="school-sr-only"> (source ${id}, opens in a new tab)</span></a>`;
  };
  const icon = (name) => `<svg class="icon" aria-hidden="true"><use href="#i-${name}"></use></svg>`;

  function tabs(buttonSelector, activate) {
    const buttons = $$(buttonSelector, root);
    buttons.forEach((button, index) => {
      button.addEventListener("click", () => activate(button, false));
      button.addEventListener("keydown", (event) => {
        let next = null;
        if (event.key === "ArrowRight") next = (index + 1) % buttons.length;
        if (event.key === "ArrowLeft") next = (index - 1 + buttons.length) % buttons.length;
        if (event.key === "Home") next = 0;
        if (event.key === "End") next = buttons.length - 1;
        if (next !== null) { event.preventDefault(); activate(buttons[next], true); }
      });
    });
  }

  let persona = store.get("schoolPersona", "beginner");
  if (!data.paths[persona]) persona = "beginner";
  const completed = store.get("schoolReps", {});
  function paintPath() {
    const path = data.paths[persona];
    const reps = Array.isArray(completed[persona]) ? completed[persona] : [];
    $$('[data-school-persona]', root).forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.schoolPersona === persona)));
    $("#school-path-name", root).textContent = path.name;
    $("#school-path-progress-label", root).textContent = `${reps.length} of 4 reps complete`;
    const progress = $(".school-progress-track", root);
    progress.setAttribute("aria-valuenow", String(reps.length));
    progress.setAttribute("aria-valuetext", `${reps.length} of 4 practice reps complete`);
    $("#school-progress-fill", root).style.width = `${reps.length * 25}%`;
    $("#school-path-detail", root).innerHTML = `<div class="school-path-header"><div><p class="eyebrow">YOUR NEXT RIGHT STEPS</p><h3>${escapeHtml(path.name)}</h3><p>${escapeHtml(path.summary)}</p></div><span>${escapeHtml(path.time)}</span></div><div class="school-path-steps">${path.steps.map((step, index) => `<article class="school-path-step"><div class="school-step-top"><span class="school-step-number">0${index + 1} · ${escapeHtml(step[0]).toUpperCase()}</span><label class="school-step-check"><input type="checkbox" data-school-rep="${index}" ${reps.includes(index) ? "checked" : ""}>Done</label></div><h4>${escapeHtml(step[1])}</h4><p>${escapeHtml(step[2])}</p>${sourceLink(step[3], "Open field notes")}</article>`).join("")}</div>`;
    $("#school-path-caution", root).innerHTML = `<strong>Keep in view:</strong>&nbsp;${escapeHtml(path.caution)}`;
    $("#school-practice-copy", root).textContent = path.practice;
    $$('[data-school-rep]', root).forEach((checkbox) => checkbox.addEventListener("change", () => {
      const index = Number(checkbox.dataset.schoolRep);
      const current = new Set(Array.isArray(completed[persona]) ? completed[persona] : []);
      if (checkbox.checked) current.add(index); else current.delete(index);
      completed[persona] = [...current].sort();
      store.set("schoolReps", completed); paintPath();
      if (checkbox.checked) toast("Rep complete. Keep the evidence—and the insight.");
    }));
  }
  $$('[data-school-persona]', root).forEach((button) => button.addEventListener("click", () => {
    persona = button.dataset.schoolPersona; store.set("schoolPersona", persona); paintPath();
  }));
  $("[data-school-reset-path]", root).addEventListener("click", () => { completed[persona] = []; store.set("schoolReps", completed); paintPath(); toast("Practice reps reset for this path"); });
  paintPath();

  function activateRelease(button, focus) {
    const release = data.releases[button.dataset.schoolRelease];
    $$('[data-school-release]', root).forEach((item) => { const selected = item === button; item.setAttribute("aria-selected", String(selected)); item.tabIndex = selected ? 0 : -1; });
    const panel = $("#school-release-panel", root);
    panel.setAttribute("aria-labelledby", button.id);
    panel.innerHTML = `<div class="school-release-title"><div><h3>${escapeHtml(release.title)}</h3><p>${escapeHtml(release.date)}</p></div><span class="school-release-status ${button.dataset.schoolRelease === "48" ? "preview" : ""}">${escapeHtml(release.status)}</span></div><div class="school-feature-chips">${release.features.map((feature) => `<span>${escapeHtml(feature)}</span>`).join("")}</div><p class="school-release-impact"><strong>What it changes:</strong> ${escapeHtml(release.impact)}</p>${sourceLink(release.source, "Read release evidence")}`;
    if (focus) button.focus();
  }
  tabs("[data-school-release]", activateRelease);
  activateRelease($("[data-school-release='47']", root), false);

  const fitState = Array(data.fit.length).fill("unknown");
  function paintFit() {
    const checked = fitState.filter((state) => state !== "unknown").length;
    const passed = fitState.filter((state) => state === "pass").length;
    const questions = fitState.filter((state) => state === "check").length;
    $("#school-fit-score", root).textContent = `${checked} / 5 checked`;
    $$('[data-school-fit]', root).forEach((button) => {
      const state = fitState[Number(button.dataset.schoolFit)];
      button.dataset.state = state;
      button.textContent = state === "pass" ? "✓ Pass" : state === "check" ? "! Check" : "Mark";
      button.setAttribute("aria-label", `${data.fit[Number(button.dataset.schoolFit)][0]}: ${state}. Activate to change.`);
    });
    const verdict = $("#school-fit-verdict", root);
    if (questions) verdict.innerHTML = `${icon("warning")}<p><strong>Pause before adopting.</strong> Resolve ${questions} open ${questions === 1 ? "question" : "questions"} before this resource becomes a dependency.</p>`;
    else if (passed === 5) verdict.innerHTML = `${icon("check")}<p><strong>Strong candidate.</strong> Pin its version, save license evidence, and try one bounded project before committing the team.</p>`;
    else if (checked) verdict.innerHTML = `${icon("compass")}<p><strong>${5 - checked} signals remain.</strong> No red flags marked yet; finish the check before drawing a conclusion.</p>`;
    else verdict.innerHTML = `${icon("compass")}<p><strong>Keep your hours.</strong> Check the resource before it becomes a dependency.</p>`;
  }
  $("#school-fit-list", root).innerHTML = data.fit.map((criterion, index) => `<div class="school-fit-item"><details><summary>${escapeHtml(criterion[0])}</summary><div>${escapeHtml(criterion[1])}</div></details><button type="button" data-school-fit="${index}" data-state="unknown">Mark</button></div>`).join("");
  $$('[data-school-fit]', root).forEach((button) => button.addEventListener("click", () => {
    const index = Number(button.dataset.schoolFit);
    fitState[index] = fitState[index] === "unknown" ? "pass" : fitState[index] === "pass" ? "check" : "unknown";
    paintFit();
  }));
  $("[data-school-fit-reset]", root).addEventListener("click", () => { fitState.fill("unknown"); paintFit(); });
  paintFit();

  function renderCards(collection) {
    return collection.cards.map((card) => `<article class="school-resource-card"><div class="school-card-top"><span class="school-card-kind">${escapeHtml(card[1])}</span><span class="school-card-version">${escapeHtml(card[2])}</span></div><h3>${escapeHtml(card[0])}</h3><p>${escapeHtml(card[3])}</p><details class="school-card-details"><summary>Details, fit &amp; caveats</summary><ul>${card[5].map((fact) => `<li>${escapeHtml(fact)}</li>`).join("")}</ul><p class="school-card-caution"><strong>Watch:</strong> ${escapeHtml(card[6])}</p></details>${sourceLink(card[4], "Visit resource", "school-card-link")}</article>`).join("");
  }
  function renderNotes(collection, label = "More signals, alternatives & evidence gaps") {
    return collection.notes?.length ? `<details class="school-collection-notes"><summary>${escapeHtml(label)}</summary><ul>${collection.notes.map((note) => `<li>${escapeHtml(note)}</li>`).join("")}</ul></details>` : "";
  }
  function activateLearning(button, focus) {
    const key = button.dataset.schoolLearn;
    const collection = data.learning[key];
    $$('[data-school-learn]', root).forEach((item) => { const selected = item === button; item.setAttribute("aria-selected", String(selected)); item.tabIndex = selected ? 0 : -1; });
    $("#school-learning-intro", root).innerHTML = `<p>${escapeHtml(collection.intro)}</p><span>${escapeHtml(collection.label)}</span>`;
    const panel = $("#school-learning-panel", root);
    panel.setAttribute("aria-labelledby", button.id); panel.innerHTML = renderCards(collection);
    $("#school-learning-notes", root).innerHTML = renderNotes(collection);
    if (focus) button.focus();
  }
  tabs("[data-school-learn]", activateLearning);
  activateLearning($("[data-school-learn='tutorials']", root), false);

  function activateTools(button, focus) {
    const collection = data.tools[button.dataset.schoolTools];
    $$('[data-school-tools]', root).forEach((item) => { const selected = item === button; item.setAttribute("aria-selected", String(selected)); item.tabIndex = selected ? 0 : -1; });
    $("#school-tool-intro", root).innerHTML = `<p>${escapeHtml(collection.intro)}</p><span>${escapeHtml(collection.label)}</span>`;
    const panel = $("#school-tool-panel", root);
    panel.setAttribute("aria-labelledby", button.id); panel.innerHTML = renderCards(collection);
    $("#school-tool-panel + .school-collection-notes")?.remove();
    panel.insertAdjacentHTML("afterend", renderNotes(collection, "More scaffolds, tools & selection notes"));
    if (focus) button.focus();
  }
  tabs("[data-school-tools]", activateTools);
  activateTools($("[data-school-tools='kits']", root), false);

  $("#school-event-list", root).innerHTML = data.events.map((event) => `<details class="school-event-card"><summary><span class="school-event-date">${escapeHtml(event.date)}<strong>${escapeHtml(event.day)}</strong></span><span><span class="school-event-title">${escapeHtml(event.title)}</span><small>${escapeHtml(event.meta)}</small></span></summary><div class="school-event-body"><p>${escapeHtml(event.summary)}</p><ul>${event.facts.map((fact) => `<li>${escapeHtml(fact)}</li>`).join("")}</ul>${sourceLink(event.source, "Open event evidence", "school-card-link")}</div></details>`).join("");

  let sourceFilter = "all";
  let sourceLimit = 12;
  const search = $("#school-library-search", root);
  const categoryLabels = { engine: "Engine", tutorials: "Tutorial", documentation: "Documentation", "starter-kits": "Starter kit", "field-guides": "Field guide", training: "Training", plugins: "Plugin / tool", events: "Event" };
  function filteredSources() {
    const query = search.value.trim().toLowerCase();
    return resources.filter((resource) => (sourceFilter === "all" || resource.category === sourceFilter) && (!query || `${resource.id} ${resource.title} ${resource.url}`.toLowerCase().includes(query)));
  }
  function paintSources() {
    const matches = filteredSources();
    const visible = matches.slice(0, sourceLimit);
    $("#school-source-list", root).innerHTML = visible.map((resource) => `<li><a href="${escapeHtml(resource.url)}" target="_blank" rel="noopener noreferrer"><span class="school-source-number">${String(resource.id).padStart(3, "0")}</span><span><span class="school-source-title">${escapeHtml(resource.title)}</span><span class="school-source-category">${escapeHtml(categoryLabels[resource.category] || resource.category)}</span></span>${icon("arrow")}<span class="school-sr-only">Opens in a new tab</span></a></li>`).join("");
    $("#school-library-count", root).textContent = matches.length ? `Showing ${visible.length} of ${matches.length} matching ${matches.length === 1 ? "source" : "sources"}` : "No matching sources";
    $("#school-library-empty", root).hidden = matches.length > 0;
    $("#school-show-more", root).hidden = visible.length >= matches.length;
    $("#school-show-more", root).textContent = `Show ${Math.min(12, matches.length - visible.length)} more sources`;
    $("[data-school-copy-source]", root).disabled = matches.length === 0;
    $("[data-school-search-clear]", root).hidden = !search.value;
    return matches;
  }
  $$('[data-school-source-filter]', root).forEach((button) => button.addEventListener("click", () => {
    sourceFilter = button.dataset.schoolSourceFilter; sourceLimit = 12;
    $$('[data-school-source-filter]', root).forEach((item) => { const active = item === button; item.classList.toggle("active", active); item.setAttribute("aria-pressed", String(active)); });
    paintSources();
  }));
  search.addEventListener("input", () => { sourceLimit = 12; paintSources(); });
  $("[data-school-search-clear]", root).addEventListener("click", () => { search.value = ""; sourceLimit = 12; paintSources(); search.focus(); });
  $("#school-show-more", root).addEventListener("click", () => { sourceLimit += 12; paintSources(); });
  $("[data-school-library-reset]", root).addEventListener("click", () => {
    search.value = ""; sourceFilter = "all"; sourceLimit = 12;
    $$('[data-school-source-filter]', root).forEach((item) => { const active = item.dataset.schoolSourceFilter === "all"; item.classList.toggle("active", active); item.setAttribute("aria-pressed", String(active)); });
    paintSources(); search.focus();
  });
  $("[data-school-copy-source]", root).addEventListener("click", () => {
    const matches = filteredSources();
    copyText(`Godot School reading list\n${matches.map((resource) => `${resource.id}. ${resource.title}\n${resource.url}`).join("\n\n")}`, `${matches.length} ${matches.length === 1 ? "source" : "sources"} copied as a reading list`);
  });
  paintSources();
  $("[data-school-copy-practice]", root).addEventListener("click", () => {
    const path = data.paths[persona];
    copyText(`Godot School · ${path.name}\n\nPractice brief:\n${path.practice}\n\nReflection:\n1. What did I predict?\n2. What actually happened, and what evidence confirms it?\n3. What will I try differently next time?\n\nBaseline: Godot 4.7.2-stable. Verify current release notes before production.`, "Practice brief copied—go make something small");
  });

})();
