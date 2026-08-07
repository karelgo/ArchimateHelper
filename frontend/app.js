/*
  Dataiku JS tab content. Vanilla JavaScript, no framework, no build step, no
  external request. This file never references body.html or app.css by URL: DSS
  loads all three from their own tabs and run_local.py wraps them locally.

  Every request goes through backendUrl(), so the code works both at the site
  root (local) and under the DSS backend prefix.
*/

(function () {
  "use strict";

  // ---------------------------------------------------------------------
  // Backend URL resolution: the one thing that differs between the two modes.
  // ---------------------------------------------------------------------

  function backendUrl(path) {
    // Dataiku injects getWebAppBackendUrl into the standard webapp JS context.
    if (typeof getWebAppBackendUrl === "function") return getWebAppBackendUrl(path);
    return path; // local mode: same origin
  }

  var STORAGE_KEY = "archimate-interviewer.session";

  // Every visible string comes from the ui.* block that /api/questionnaire
  // serves for the configured locale. Nothing user-facing is hardcoded here,
  // so the same file is pasted into the English and the Dutch webapp.
  function t(key, params) {
    var table = (state.catalogue && state.catalogue.ui) || {};
    var value = table[key];
    if (value === undefined) return key;
    if (!params) return value;
    return value.replace(/\{(\w+)\}/g, function (whole, name) {
      return params[name] === undefined ? whole : params[name];
    });
  }

  var state = {
    questionnaire: null,
    catalogue: null,
    sessionId: null,
    steps: [],
    stepIndex: 0,
    project: {},
    overview: null,
    itemDrafts: {},
    gridDrafts: {},
    exportPayload: null,
    saveTimers: {},
    pendingSaves: 0
  };

  // ---------------------------------------------------------------------
  // Small helpers
  // ---------------------------------------------------------------------

  function $(id) {
    return document.getElementById(id);
  }

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    attrs = attrs || {};
    Object.keys(attrs).forEach(function (key) {
      var value = attrs[key];
      if (value === null || value === undefined || value === false) return;
      if (key === "text") node.textContent = value;
      else if (key === "html") node.innerHTML = value;
      else if (key === "class") node.className = value;
      else if (key === "dataset") {
        Object.keys(value).forEach(function (k) { node.dataset[k] = value[k]; });
      } else if (key.indexOf("on") === 0 && typeof value === "function") {
        node.addEventListener(key.slice(2), value);
      } else if (value === true) node.setAttribute(key, "");
      else node.setAttribute(key, value);
    });
    (children || []).forEach(function (child) {
      if (child === null || child === undefined) return;
      node.appendChild(typeof child === "string" ? document.createTextNode(child) : child);
    });
    return node;
  }

  function clear(node) {
    while (node.firstChild) node.removeChild(node.firstChild);
  }

  function showError(message, detail) {
    var box = $("am-error");
    clear(box);
    box.appendChild(el("strong", { text: t("error.title") }));
    box.appendChild(el("p", { text: message, style: "margin:6px 0 0" }));
    if (detail && detail.length) {
      box.appendChild(el("pre", { text: detail.join("\n") }));
    }
    box.hidden = false;
    box.scrollIntoView({ block: "nearest" });
  }

  function clearError() {
    $("am-error").hidden = true;
  }

  function setBusy(on, message) {
    var box = $("am-busy");
    box.textContent = message || t("busy.default");
    box.hidden = !on;
  }

  function setSaveState(stateName, text) {
    var node = $("am-save-indicator");
    node.dataset.state = stateName;
    node.textContent = text;
  }

  // The visible chip is aria-hidden and updates on every debounce; this only
  // speaks when something is worth interrupting for, so a screen reader is not
  // told "Saving… Saved" after every keystroke.
  function announce(text) {
    var node = $("am-live");
    if (!node) return;
    node.textContent = "";
    window.setTimeout(function () { node.textContent = text; }, 60);
  }

  // Moving focus to the new heading is what tells a screen-reader user the
  // screen changed at all; scrolling to the top is what tells everybody else.
  function focusHeading(id, spoken) {
    var node = $(id);
    if (!node) return;
    node.focus({ preventScroll: true });
    if (window.scrollY > 0) window.scrollTo({ top: 0, behavior: "auto" });
    if (spoken) announce(spoken);
  }

  function request(path, options) {
    options = options || {};
    var init = { method: options.method || "GET", headers: {} };
    if (options.body !== undefined) {
      init.headers["Content-Type"] = "application/json";
      init.body = JSON.stringify(options.body);
    }
    return fetch(backendUrl(path), init).then(function (response) {
      return response
        .json()
        .catch(function () {
          throw new Error(t("error.not_json", { status: response.status }));
        })
        .then(function (payload) {
          if (!response.ok) {
            var error = new Error(payload.error || "HTTP " + response.status);
            error.detail = payload.detail;
            throw error;
          }
          return payload;
        });
    });
  }

  function download(filename, text, mimetype) {
    var blob = new Blob([text], { type: mimetype || "application/octet-stream" });
    var url = URL.createObjectURL(blob);
    var anchor = el("a", { href: url, download: filename });
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
    setTimeout(function () { URL.revokeObjectURL(url); }, 2000);
  }

  // ---------------------------------------------------------------------
  // Screens
  // ---------------------------------------------------------------------

  var SCREENS = ["am-screen-start", "am-screen-step", "am-screen-review", "am-screen-results"];

  function showScreen(id) {
    SCREENS.forEach(function (name) { $(name).hidden = name !== id; });
    clearError();
  }

  // ---------------------------------------------------------------------
  // Session lifecycle
  // ---------------------------------------------------------------------

  function loadQuestionnaire() {
    return request("/api/questionnaire").then(function (payload) {
      state.questionnaire = payload.questionnaire;
      state.catalogue = payload;
      return payload;
    });
  }

  function newSession() {
    clearError();
    setBusy(true, t("busy.creating"));
    return request("/api/session", { method: "POST", body: {} })
      .then(function (payload) {
        state.sessionId = payload.session_id;
        try { window.localStorage.setItem(STORAGE_KEY, payload.session_id); } catch (e) { /* private mode */ }
        applyState(payload.state);
        goToStepIndex(0);
      })
      .catch(function (error) { showError(error.message, error.detail); })
      .then(function () { setBusy(false); });
  }

  function resumeSession(sessionId) {
    clearError();
    setBusy(true, t("busy.loading_session"));
    return request("/api/session/" + encodeURIComponent(sessionId))
      .then(function (payload) {
        state.sessionId = sessionId;
        try { window.localStorage.setItem(STORAGE_KEY, sessionId); } catch (e) { /* private mode */ }
        applyState(payload.state);
        goToStepIndex(0);
      })
      .catch(function (error) {
        showError(error.message, error.detail);
        showScreen("am-screen-start");
      })
      .then(function () { setBusy(false); });
  }

  function applyState(payload) {
    state.steps = payload.steps || [];
    state.project = payload.project || {};
    state.overview = payload.overview || null;
    state.generated = payload.generated || null;
    state.exportPayload = null;
    $("am-session-id").textContent = state.sessionId ? t("session", { id: state.sessionId }) : "";
    var name = (state.project.name || "").trim();
    $("am-project-name").textContent = name || t("app.title");
    $("am-project-purpose").textContent =
      (state.project.purpose || "").trim() || t("app.subtitle");
    renderRail();
  }

  function visibleSteps() {
    return state.steps.filter(function (step) { return step.visible; });
  }

  function renderRail() {
    var list = $("am-rail-list");
    clear(list);
    var steps = visibleSteps();
    steps.forEach(function (step, index) {
      var meta;
      if (step.id === "review") {
        meta = t("rail.generate_here");
      } else if (step.total === 0) {
        meta = t("rail.nothing");
      } else {
        meta = t("rail.answered", { answered: step.answered, total: step.total });
        if (step.element_count) meta += " · " + t("rail.elements", { count: step.element_count });
      }
      var button = el("button", {
        type: "button",
        class: "am-rail-item",
        "aria-current": index === state.stepIndex ? "step" : null,
        onclick: function () { goToStepIndex(index); }
      }, [
        el("span", { text: step.title }),
        el("span", { class: "am-rail-meta", text: meta })
      ]);
      list.appendChild(el("li", {}, [button]));
    });
    var skipped = state.steps.filter(function (step) { return !step.visible; });
    skipped.forEach(function (step) {
      var button = el("button", {
        type: "button",
        class: "am-rail-item",
        disabled: true,
        title: step.skipped_reason || ""
      }, [
        el("span", { text: step.title }),
        el("span", { class: "am-rail-meta", text: t("rail.out_of_scope") })
      ]);
      list.appendChild(el("li", {}, [button]));
    });
  }

  function goToStepIndex(index) {
    var steps = visibleSteps();
    if (!steps.length) return;
    state.stepIndex = Math.max(0, Math.min(index, steps.length - 1));
    var step = steps[state.stepIndex];
    renderRail();
    if (step.id === "review") {
      renderReview(step);
    } else {
      loadStep(step);
    }
  }

  function loadStep(step) {
    clearError();
    setBusy(true, t("busy.loading_step"));
    return request("/api/session/" + state.sessionId + "/step/" + step.id)
      .then(function (payload) {
        renderStep(payload.step, payload.questions);
        showScreen("am-screen-step");
      })
      .catch(function (error) { showError(error.message, error.detail); })
      .then(function () { setBusy(false); });
  }

  // ---------------------------------------------------------------------
  // Rendering one step
  // ---------------------------------------------------------------------

  function renderStep(step, questions) {
    var steps = visibleSteps();
    $("am-step-counter").textContent =
      t("step.counter", { index: state.stepIndex + 1, total: steps.length });
    $("am-step-title").textContent = step.title;
    $("am-step-blurb").textContent = step.blurb || "";

    var container = $("am-questions");
    clear(container);

    if (step.id === "relationships") {
      renderConnect(step, container);
      focusHeading("am-step-title", t("a11y.step_changed", {
        title: step.title, index: state.stepIndex + 1, total: steps.length }));
      $("am-prev").disabled = state.stepIndex === 0;
      $("am-next").textContent =
        state.stepIndex >= steps.length - 1 ? t("step.finish") : t("step.next");
      return;
    }

    if (!questions.length) {
      container.appendChild(el("div", { class: "am-empty" }, [
        t("step.nothing_here"),
        step.id === "relationships" ? t("step.empty_relationships") : t("step.empty_depends")
      ]));
    }

    questions.forEach(function (question) {
      container.appendChild(renderQuestion(question));
    });

    $("am-prev").disabled = state.stepIndex === 0;
    $("am-next").textContent =
      state.stepIndex >= steps.length - 1 ? t("step.finish") : t("step.next");
    focusHeading("am-step-title", t("a11y.step_changed", {
      title: step.title, index: state.stepIndex + 1, total: steps.length }));
  }

  function renderQuestion(question) {
    var body;
    switch (question.type) {
      case "text": body = renderText(question, false); break;
      case "textarea": body = renderText(question, true); break;
      case "single_select": body = renderSingleSelect(question); break;
      case "multi_select": body = renderMultiSelect(question); break;
      case "item_list": body = renderItemList(question); break;
      case "relationship_grid": body = renderGrid(question); break;
      default:
        body = el("p", { class: "am-empty", text: t("question.unsupported", { type: question.type }) });
    }

    var header = [
      el("span", { class: "am-question-prompt", id: "label-" + question.id, text: question.prompt })
    ];
    if (question.hint) {
      header.push(el("p", { class: "am-question-hint", text: question.hint }));
    }
    header.push(
      el("details", { class: "am-why" }, [
        el("summary", { text: t("question.why") }),
        el("p", { text: question.why })
      ])
    );
    if (question.required) {
      header.push(el("p", { class: "am-question-hint", text: t("question.required") }));
    }

    return el("section", { class: "am-question", "aria-labelledby": "label-" + question.id },
      header.concat([body]));
  }

  function renderText(question, multiline) {
    var inputId = "q-" + question.id;
    var node = el(multiline ? "textarea" : "input", {
      id: inputId,
      type: multiline ? null : "text",
      placeholder: question.placeholder || "",
      "aria-labelledby": "label-" + question.id,
      oninput: function (event) { scheduleSave(question.id, event.target.value); }
    });
    node.value = question.value || "";
    return el("div", { class: "am-field" }, [node]);
  }

  function renderSingleSelect(question) {
    var select = el("select", {
      id: "q-" + question.id,
      "aria-labelledby": "label-" + question.id,
      onchange: function (event) { scheduleSave(question.id, event.target.value, 0); }
    }, [el("option", { value: "", text: t("question.unanswered") })]);
    question.options.forEach(function (option) {
      select.appendChild(el("option", { value: option.value, text: option.label }));
    });
    select.value = question.value || "";
    return el("div", { class: "am-field" }, [select]);
  }

  function renderMultiSelect(question) {
    var chosen = question.value || question.default || [];
    var wrap = el("div", { class: "am-options", role: "group", "aria-labelledby": "label-" + question.id });
    question.options.forEach(function (option, index) {
      var boxId = "q-" + question.id + "-" + index;
      var box = el("input", {
        type: "checkbox",
        id: boxId,
        value: option.value,
        onchange: function () {
          var values = [];
          wrap.querySelectorAll("input[type=checkbox]").forEach(function (node) {
            if (node.checked) values.push(node.value);
          });
          scheduleSave(question.id, values, 0);
        }
      });
      box.checked = chosen.indexOf(option.value) !== -1;
      wrap.appendChild(el("div", { class: "am-option" }, [
        box,
        el("label", { for: boxId, text: option.label })
      ]));
    });
    return wrap;
  }

  // --- item_list ---------------------------------------------------------

  function fieldLabel(field) {
    return t("field." + field);
  }

  function itemDraft(question) {
    if (!state.itemDrafts[question.id]) {
      state.itemDrafts[question.id] = (question.value || []).map(function (item) {
        return Object.assign({}, item);
      });
    }
    return state.itemDrafts[question.id];
  }

  // --- model suggestions -------------------------------------------------
  // The model proposes; the person disposes. Nothing here writes to the
  // session: accepted items are appended to the local draft and then saved
  // through the ordinary answer route, marked "suggested" until confirmed.

  function renderSuggestPanel(question, redraw) {
    var assist = state.catalogue.llm_assist || {};
    if (!assist.enabled || !assist.ready) return null;

    var briefId = "brief-" + question.id;
    var brief = el("textarea", {
      id: briefId,
      placeholder: t("suggest.brief_placeholder")
    });
    brief.value = suggestedBrief();

    var results = el("div", {});
    var status = el("p", { class: "am-question-hint" });

    var askButton = el("button", {
      type: "button",
      class: "am-button am-button-small",
      text: t("suggest.ask"),
      onclick: function () {
        clear(results);
        askButton.disabled = true;
        status.textContent = t("suggest.asking", { model: assist.model || "" });
        request("/api/session/" + state.sessionId + "/suggest", {
          method: "POST",
          body: { question_id: question.id, brief: brief.value }
        })
          .then(function (payload) {
            status.textContent = payload.suggestions.length
              ? payload.note
              : t("suggest.empty");
            renderSuggestions(question, payload.suggestions, results, status, redraw);
          })
          .catch(function (error) {
            // A model that cannot answer is not an interview failure.
            status.textContent = error.message + t("suggest.carry_on");
          })
          .then(function () { askButton.disabled = false; });
      }
    });

    var details = el("details", { class: "am-suggest" }, [
      el("summary", { text: t("suggest.summary") }),
      el("p", { class: "am-question-hint" }, [
        t("suggest.explain")
      ]),
      el("div", { class: "am-field" }, [
        el("label", { for: briefId, text: t("suggest.brief") }),
        brief
      ]),
      el("div", { class: "am-actions" }, [askButton]),
      status,
      results
    ]);
    return details;
  }

  function suggestedBrief() {
    return [state.project.purpose, state.project.decision, state.project.scope_in]
      .filter(function (part) { return (part || "").trim(); })
      .join("\n");
  }

  function renderSuggestions(question, suggestions, host, status, redraw) {
    clear(host);
    if (!suggestions.length) return;
    var boxes = [];
    var list = el("div", { class: "am-items" });
    suggestions.forEach(function (suggestion, index) {
      var boxId = "sugg-" + question.id + "-" + index;
      var box = el("input", { type: "checkbox", id: boxId });
      boxes.push({ box: box, suggestion: suggestion });
      list.appendChild(el("div", { class: "am-item am-suggestion" }, [
        el("div", { class: "am-option" }, [
          box,
          el("label", { for: boxId }, [
            el("strong", { text: suggestion.name }),
            suggestion.description
              ? el("span", { class: "am-grid-type", text: suggestion.description })
              : null
          ])
        ])
      ]));
    });
    host.appendChild(list);
    host.appendChild(el("div", { class: "am-actions" }, [
      el("button", {
        type: "button",
        class: "am-button am-button-small am-button-primary",
        text: t("suggest.add"),
        onclick: function () {
          var added = 0;
          boxes.forEach(function (entry) {
            if (!entry.box.checked) return;
            itemDraft(question).push({
              name: entry.suggestion.name,
              description: entry.suggestion.description,
              confidence: "suggested"
            });
            added += 1;
          });
          if (!added) {
            status.textContent = t("suggest.nothing_ticked");
            return;
          }
          saveItems(question);
          clear(host);
          status.textContent = t(
            added === 1 ? "suggest.added_one" : "suggest.added_many", { count: added });
          redraw();
        }
      })
    ]));
  }

  function renderItemList(question) {
    var wrap = el("div", {});
    var suggestPanel = null;
    var items = el("div", { class: "am-items", id: "items-" + question.id });
    wrap.appendChild(items);

    function redraw() {
      clear(items);
      var draft = itemDraft(question);
      if (!draft.length) {
        items.appendChild(el("div", { class: "am-empty" }, [
          t("item.empty")
        ]));
      }
      draft.forEach(function (item, index) {
        items.appendChild(renderItemRow(question, item, index, redraw));
      });
    }

    redraw();
    wrap.appendChild(el("div", { class: "am-actions" }, [
      el("button", {
        type: "button",
        class: "am-button am-button-small",
        text: question.add_label || "Add an item",
        onclick: function () {
          itemDraft(question).push({ name: "", confidence: "stated" });
          redraw();
          var inputs = items.querySelectorAll("input[data-field=name]");
          if (inputs.length) inputs[inputs.length - 1].focus();
        }
      })
    ]));
    suggestPanel = renderSuggestPanel(question, redraw);
    if (suggestPanel) wrap.appendChild(suggestPanel);
    return wrap;
  }

  function renderItemRow(question, item, index, redraw) {
    var labels = question.field_labels || {};
    var grid = el("div", { class: "am-item-grid" });

    question.fields.forEach(function (field) {
      var controlId = "q-" + question.id + "-" + index + "-" + field;
      var labelText = labels[field] || fieldLabel(field) || field;
      var control;
      if (field === "status" || field === "criticality") {
        var options = field === "status" ? state.catalogue.statuses : state.catalogue.criticalities;
        control = el("select", {
          id: controlId,
          dataset: { field: field },
          onchange: function (event) { item[field] = event.target.value; saveItems(question); }
        }, options.map(function (option) {
          return el("option", { value: option.value, text: option.label });
        }));
        control.value = item[field] || (field === "status" ? "as-is" : "unknown");
        if (!item[field]) item[field] = control.value;
      } else {
        control = el("input", {
          type: "text",
          id: controlId,
          dataset: { field: field },
          oninput: function (event) {
            item[field] = event.target.value;
            scheduleItemSave(question);
          }
        });
        control.value = item[field] || "";
      }
      grid.appendChild(el("div", { class: "am-field" }, [
        el("label", { for: controlId, text: labelText }),
        control
      ]));
    });

    var assumedId = "q-" + question.id + "-" + index + "-assumed";
    var assumed = el("input", {
      type: "checkbox",
      id: assumedId,
      onchange: function (event) {
        item.confidence = event.target.checked ? "assumed" : "stated";
        saveItems(question);
        redraw();
      }
    });
    assumed.checked = item.confidence === "assumed";

    // A suggested item shows where it came from and offers one click to own it,
    // instead of the plain assumed/stated checkbox.
    var provenance = item.confidence === "suggested"
      ? el("div", { class: "am-option" }, [
          el("span", { class: "am-badge am-badge-warn", text: t("item.suggested_badge") }),
          el("button", {
            type: "button",
            class: "am-button am-button-small",
            text: t("item.confirm"),
            onclick: function () {
              item.confidence = "stated";
              saveItems(question);
              redraw();
            }
          })
        ])
      : el("div", { class: "am-option" }, [
          assumed,
          el("label", { for: assumedId, text: t("item.assumed") })
        ]);

    return el("div", {
      class: item.confidence === "suggested" ? "am-item am-item-suggested" : "am-item"
    }, [
      el("div", { class: "am-item-head" }, [
        el("span", { class: "am-item-number", text: t("item.number", { index: index + 1 }) }),
        provenance,
        el("button", {
          type: "button",
          class: "am-button am-button-small",
          text: t("item.remove"),
          "aria-label": t("item.remove_aria", { index: index + 1 }),
          onclick: function () {
            var removed = itemDraft(question).splice(index, 1)[0];
            saveItems(question);
            redraw();
            offerUndo(question, removed, index, redraw);
          }
        })
      ]),
      grid
    ]);
  }

  // Deleting an item also drops every connection attached to it, so there has
  // to be a way back. Nielsen's "user control and freedom": an undo beats a
  // confirmation dialog, because it does not interrupt the 99% of removals
  // that were meant.
  function offerUndo(question, removed, index, redraw) {
    var host = $("am-error");
    clear(host);
    host.appendChild(el("span", { text: t("item.removed", { name: removed.name || "" }) }));
    host.appendChild(el("button", {
      type: "button",
      class: "am-button am-button-small",
      style: "margin-left:12px",
      text: t("item.undo"),
      onclick: function () {
        itemDraft(question).splice(index, 0, removed);
        saveItems(question);
        redraw();
        clearError();
      }
    }));
    host.hidden = false;
  }

  function scheduleItemSave(question) {
    clearTimeout(state.saveTimers["items-" + question.id]);
    state.saveTimers["items-" + question.id] = setTimeout(function () {
      saveItems(question);
    }, 700);
  }

  function saveItems(question) {
    clearTimeout(state.saveTimers["items-" + question.id]);
    var payload = itemDraft(question).filter(function (item) {
      return (item.name || "").trim().length > 0;
    });
    save(question.id, payload);
  }


  // ---------------------------------------------------------------------
  // The connect screen: one source element at a time.
  //
  // The matrix this replaces asked the user to consider every source against
  // every target - 753 cells on one screen for a 62-element model, 705 tab
  // stops. This asks about one element at a time, so the working set is a
  // handful of checkboxes and skipping an element is one action instead of
  // leaving thirty selects on "no". The stored answers are unchanged: they are
  // still keyed by grid question id, so the model, the legality rules and the
  // export never learn that the screen was redesigned.
  // ---------------------------------------------------------------------

  function renderConnect(step, container) {
    // The step blurb above already says what this screen is for; repeating it
    // here would be the same sentence twice.
    var host = el("div", {});
    container.appendChild(host);

    request("/api/session/" + state.sessionId + "/connect")
      .then(function (payload) {
        state.connect = { subjects: payload.subjects, index: state.connect ? state.connect.index : 0 };
        if (state.connect.index >= payload.subjects.length) state.connect.index = 0;
        drawConnect(host);
      })
      .catch(function (error) { showError(error.message, error.detail); });
  }

  function connectAnswers(questionId) {
    // Rebuild one grid's answer from every subject, so a change to one element
    // never drops connections recorded against another.
    var out = [];
    state.connect.subjects.forEach(function (subject) {
      subject.groups.forEach(function (group) {
        if (group.question_id !== questionId) return;
        group.targets.forEach(function (target) {
          if (!target.selected) return;
          var entry = { source: subject.element.id, target: target.id };
          if (target.selected_type) entry.type = target.selected_type;
          if (group.access_modes && target.access_mode) entry.access_mode = target.access_mode;
          out.push(entry);
        });
      });
    });
    return out;
  }

  function drawConnect(host) {
    clear(host);
    var subjects = state.connect.subjects;
    if (!subjects.length) {
      host.appendChild(el("div", { class: "am-empty", text: t("connect.nothing_to_connect") }));
      return;
    }
    var index = state.connect.index;
    var subject = subjects[index];
    var done = subjects.filter(function (s) { return s.chosen > 0; }).length;

    host.appendChild(el("p", {
      class: "am-connect-progress",
      text: t("connect.progress", { done: done, total: subjects.length })
    }));

    // Jump list: 57 elements is too many to march through, and somebody who
    // knows their model wants to go straight to the one they care about.
    var jumpId = "am-connect-jump";
    var jump = el("select", {
      id: jumpId,
      onchange: function (event) {
        state.connect.index = parseInt(event.target.value, 10);
        drawConnect(host);
      }
    }, subjects.map(function (s, i) {
      return el("option", {
        value: String(i),
        text: s.element.name + " — " + s.element.type_label +
          " (" + (s.chosen ? t(s.chosen === 1 ? "connect.chosen_one" : "connect.chosen_many",
            { count: s.chosen }) : t("connect.chosen_none")) + ")"
      });
    }));
    jump.value = String(index);
    host.appendChild(el("div", { class: "am-field am-connect-jump" }, [
      el("label", { for: jumpId, text: t("connect.jump") }), jump
    ]));

    host.appendChild(el("div", { class: "am-connect-head" }, [
      el("div", {}, [
        el("h3", { class: "am-connect-subject", id: "am-connect-subject", tabindex: "-1",
                   text: subject.element.name }),
        el("span", { class: "am-connect-type", text: subject.element.type_label })
      ]),
      el("span", {
        class: "am-connect-counter",
        text: t("connect.subject_counter", { index: index + 1, total: subjects.length })
      })
    ]));

    subject.groups.forEach(function (group) {
      host.appendChild(connectGroup(subject, group, host));
    });

    host.appendChild(el("div", { class: "am-nav" }, [
      el("button", {
        type: "button", class: "am-button", disabled: index === 0,
        text: t("connect.previous"),
        onclick: function () { state.connect.index -= 1; drawConnect(host); afterJump(); }
      }),
      el("button", {
        type: "button", class: "am-button am-button-primary",
        disabled: index >= subjects.length - 1,
        text: t("connect.next"),
        onclick: function () { state.connect.index += 1; drawConnect(host); afterJump(); }
      })
    ]));
  }

  function afterJump() {
    var heading = $("am-connect-subject");
    if (heading) heading.focus({ preventScroll: true });
  }

  function connectGroup(subject, group, host) {
    var fieldset = el("fieldset", { class: "am-group" });
    fieldset.appendChild(el("legend", { text: group.prompt }));
    if (group.hint) {
      fieldset.appendChild(el("p", { class: "am-question-hint", text: group.hint }));
    }
    fieldset.appendChild(el("details", { class: "am-why" }, [
      el("summary", { text: t("question.why") }),
      el("p", { text: group.why })
    ]));

    var list = el("div", {});
    var filterValue = "";

    function draw() {
      clear(list);
      var shown = group.targets.filter(function (target) {
        if (!filterValue) return true;
        var needle = filterValue.toLowerCase();
        return target.name.toLowerCase().indexOf(needle) !== -1 ||
          target.type_label.toLowerCase().indexOf(needle) !== -1;
      });
      shown.forEach(function (target) {
        list.appendChild(connectTarget(subject, group, target, host, draw));
      });
    }

    if (group.targets.length > 8) {
      var filterId = "filter-" + group.question_id + "-" + subject.element.id;
      var filter = el("input", {
        type: "text", id: filterId, placeholder: t("connect.filter_placeholder"),
        oninput: function (event) { filterValue = event.target.value; draw(); }
      });
      fieldset.appendChild(el("div", { class: "am-field" }, [
        el("label", { for: filterId, text: t("connect.filter") }), filter
      ]));
    }

    draw();
    fieldset.appendChild(list);
    return fieldset;
  }

  function connectTarget(subject, group, target, host, redrawList) {
    var boxId = "c-" + group.question_id + "-" + subject.element.id + "-" + target.id;
    var detail = el("div", { class: "am-target-detail" });

    function save() {
      state.exportPayload = null;
      var chosen = 0;
      state.connect.subjects.forEach(function (s) {
        s.chosen = s.groups.reduce(function (n, g) {
          g.chosen = g.targets.filter(function (x) { return x.selected; }).length;
          return n + g.chosen;
        }, 0);
      });
      save_answer(group.question_id, connectAnswers(group.question_id));
      return chosen;
    }

    function drawDetail() {
      clear(detail);
      if (!target.selected) return;
      // Only offer a relationship choice when there is genuinely a choice.
      if (target.allowed.length > 1 && !(group.access_modes && target.allowed[0] === "access")) {
        var selId = boxId + "-rel";
        var select = el("select", {
          id: selId,
          "aria-label": t("connect.as") + " — " + target.name,
          onchange: function (event) { target.selected_type = event.target.value; save(); }
        }, target.allowed.map(function (name) {
          return el("option", { value: name, text: state.catalogue.relationship_labels[name] || name });
        }));
        select.value = target.selected_type || target.default;
        detail.appendChild(el("span", { class: "am-target-type", text: t("connect.as") }));
        detail.appendChild(select);
      }
      if (group.access_modes) {
        var modeId = boxId + "-mode";
        var modes = el("select", {
          id: modeId,
          "aria-label": target.name,
          onchange: function (event) { target.access_mode = event.target.value; save(); }
        }, ["read", "write", "readwrite"].map(function (mode) {
          return el("option", { value: mode, text: t("connect.access_" + mode) });
        }));
        modes.value = target.access_mode || "readwrite";
        if (!target.access_mode) target.access_mode = modes.value;
        detail.appendChild(modes);
      }
      if (!target.exact) {
        detail.appendChild(el("span", { class: "am-target-type", text: t("connect.no_exact") }));
      }
    }

    var box = el("input", {
      type: "checkbox",
      id: boxId,
      onchange: function (event) {
        target.selected = event.target.checked;
        if (target.selected && !target.selected_type) target.selected_type = target.default;
        drawDetail();
        save();
      }
    });
    box.checked = !!target.selected;
    drawDetail();

    return el("div", { class: "am-target" }, [
      box,
      el("label", { for: boxId }, [
        el("span", { text: target.name }),
        el("span", { class: "am-target-type", text: target.type_label })
      ]),
      detail
    ]);
  }

  // --- relationship_grid (kept for reference; the connect screen replaces it) ---

  var GRID_LIMIT = 25;

  function gridDraft(question) {
    if (!state.gridDrafts[question.id]) {
      var map = {};
      (question.value || []).forEach(function (entry) {
        map[entry.source + "|" + entry.target] = entry;
      });
      state.gridDrafts[question.id] = map;
    }
    return state.gridDrafts[question.id];
  }

  function renderGrid(question) {
    var wrap = el("div", {});
    var filters = el("div", { class: "am-grid-filter" });
    var rowFilter = el("input", {
      type: "text",
      id: "filter-rows-" + question.id,
      placeholder: t("grid.filter_rows_placeholder")
    });
    var colFilter = el("input", {
      type: "text",
      id: "filter-cols-" + question.id,
      placeholder: t("grid.filter_cols_placeholder")
    });
    filters.appendChild(el("div", { class: "am-field" }, [
      el("label", { for: "filter-rows-" + question.id, text: t("grid.filter_rows") }), rowFilter
    ]));
    filters.appendChild(el("div", { class: "am-field" }, [
      el("label", { for: "filter-cols-" + question.id, text: t("grid.filter_cols") }), colFilter
    ]));
    wrap.appendChild(filters);

    var tableWrap = el("div", { class: "am-grid-wrap" });
    var note = el("p", { class: "am-grid-note" });
    wrap.appendChild(tableWrap);
    wrap.appendChild(note);

    function redraw() {
      var rows = filterElements(question.sources, rowFilter.value);
      var cols = filterElements(question.targets, colFilter.value);
      var messages = [];
      if (rows.length > GRID_LIMIT) {
        messages.push(t("grid.rows_capped", { shown: GRID_LIMIT, total: rows.length }));
        rows = rows.slice(0, GRID_LIMIT);
      }
      if (cols.length > GRID_LIMIT) {
        messages.push(t("grid.cols_capped", { shown: GRID_LIMIT, total: cols.length }));
        cols = cols.slice(0, GRID_LIMIT);
      }
      note.textContent = messages.join(" ");
      clear(tableWrap);
      tableWrap.appendChild(buildGridTable(question, rows, cols));
    }

    rowFilter.addEventListener("input", redraw);
    colFilter.addEventListener("input", redraw);
    redraw();
    return wrap;
  }

  function filterElements(list, term) {
    term = (term || "").trim().toLowerCase();
    if (!term) return list.slice();
    return list.filter(function (item) {
      return item.name.toLowerCase().indexOf(term) !== -1 ||
        item.type_label.toLowerCase().indexOf(term) !== -1;
    });
  }

  function buildGridTable(question, rows, cols) {
    var table = el("table", { class: "am-grid" });
    var head = el("tr", {}, [el("th", { scope: "col", text: "" })]);
    cols.forEach(function (target) {
      head.appendChild(el("th", { scope: "col" }, [
        el("span", { text: target.name }),
        el("span", { class: "am-grid-type", text: target.type_label })
      ]));
    });
    table.appendChild(el("thead", {}, [head]));

    var body = el("tbody", {});
    rows.forEach(function (source) {
      var tr = el("tr", {}, [
        el("th", { scope: "row" }, [
          el("span", { text: source.name }),
          el("span", { class: "am-grid-type", text: source.type_label })
        ])
      ]);
      cols.forEach(function (target) {
        tr.appendChild(el("td", {}, [gridCell(question, source, target)]));
      });
      body.appendChild(tr);
    });
    table.appendChild(body);
    return table;
  }

  function gridCell(question, source, target) {
    if (source.id === target.id) {
      return el("span", { class: "am-subtle", text: "—", title: t("grid.self") });
    }
    var pair = question.pair_options[source.type + ">" + target.type];
    if (!pair) {
      return el("span", { class: "am-subtle", text: "—" });
    }
    var draft = gridDraft(question);
    var key = source.id + "|" + target.id;
    var existing = draft[key];

    var select = el("select", {
      "aria-label": source.name + " to " + target.name,
      onchange: function (event) {
        var value = event.target.value;
        if (!value) delete draft[key];
        else {
          var entry = { source: source.id, target: target.id };
          if (value.indexOf("access:") === 0) {
            entry.type = "access";
            entry.access_mode = value.slice("access:".length);
          } else {
            entry.type = value;
          }
          draft[key] = entry;
        }
        event.target.dataset.set = value ? "1" : "0";
        saveGrid(question);
      }
    }, [el("option", { value: "", text: t("grid.none") })]);

    pair.allowed.forEach(function (name) {
      if (name === "access" && question.access_modes) {
        select.appendChild(el("option", { value: "access:read", text: "accesses (read)" }));
        select.appendChild(el("option", { value: "access:write", text: "accesses (write)" }));
        select.appendChild(el("option", { value: "access:readwrite", text: "accesses (read/write)" }));
        return;
      }
      var label = state.catalogue.relationship_labels[name] || name;
      select.appendChild(el("option", { value: name, text: label }));
    });

    if (!pair.exact) {
      select.appendChild(el("option", {
        value: "",
        disabled: true,
        text: t("grid.no_exact")
      }));
    }

    var current = "";
    if (existing) {
      current = existing.type || pair.default;
      if (current === "access" && existing.access_mode) current = "access:" + existing.access_mode;
    }
    select.value = current;
    if (select.value !== current) select.value = ""; // the stored option is gone
    select.dataset.set = select.value ? "1" : "0";
    return select;
  }

  function saveGrid(question) {
    var draft = gridDraft(question);
    var payload = Object.keys(draft).sort().map(function (key) { return draft[key]; });
    save(question.id, payload);
  }

  // ---------------------------------------------------------------------
  // Saving
  // ---------------------------------------------------------------------

  function save_answer(questionId, value) { return save(questionId, value); }

  function scheduleSave(questionId, value, delay) {
    clearTimeout(state.saveTimers[questionId]);
    setSaveState("saving", t("save.unsaved"));
    state.saveTimers[questionId] = setTimeout(function () {
      save(questionId, value);
    }, delay === undefined ? 600 : delay);
  }

  // Saves are queued rather than fired in parallel. The backend reloads the
  // session for each one, so two overlapping requests would lose whichever
  // answer was written first. The backend locks per session as well; this side
  // keeps the request count low and the save indicator honest.
  var saveQueue = Promise.resolve();

  function save(questionId, value) {
    clearTimeout(state.saveTimers[questionId]);
    state.exportPayload = null;
    state.pendingSaves += 1;
    setSaveState("saving", t("save.saving"));
    saveQueue = saveQueue.then(function () {
      return request("/api/session/" + state.sessionId + "/answer", {
        method: "POST",
        body: { question_id: questionId, value: value }
      })
        .then(function (payload) {
          applyState(payload.state);
          clearError();
        })
        .catch(function (error) {
          setSaveState("error", t("save.error"));
          showError(error.message, error.detail);
        })
        .then(function () {
          state.pendingSaves -= 1;
          if (state.pendingSaves === 0 && $("am-save-indicator").dataset.state !== "error") {
            setSaveState("saved", t("save.saved"));
          }
        });
    });
    return saveQueue;
  }

  function flushPendingSaves() {
    Object.keys(state.saveTimers).forEach(function (key) {
      clearTimeout(state.saveTimers[key]);
    });
    Object.keys(state.itemDrafts).forEach(function (questionId) {
      var payload = state.itemDrafts[questionId].filter(function (item) {
        return (item.name || "").trim().length > 0;
      });
      save(questionId, payload);
    });
    return saveQueue;
  }

  // ---------------------------------------------------------------------
  // Review
  // ---------------------------------------------------------------------

  function renderReview(step) {
    showScreen("am-screen-review");
    var steps = visibleSteps();
    $("am-review-counter").textContent =
      t("step.counter", { index: state.stepIndex + 1, total: steps.length });

    var summary = $("am-review-summary");
    clear(summary);
    var overview = state.overview || { layers: [], elements: 0, relationships: 0 };
    summary.appendChild(el("p", {
      text: t("review.counts", {
        elements: overview.elements, relationships: overview.relationships })
    }));
    (overview.layers || []).forEach(function (layer) {
      summary.appendChild(el("div", { class: "am-overview-row" }, [
        el("span", { class: "am-overview-layer", text: layer.label }),
        el("span", { class: "am-overview-count", text: t("review.elements_word", { count: layer.count }) }),
        el("span", {
          class: "am-overview-types",
          text: layer.by_type.map(function (row) { return row.label + " (" + row.count + ")"; }).join(", ") || "—"
        })
      ]));
    });
    if (overview.fallback_associations) {
      summary.appendChild(el("p", { class: "am-grid-note" }, [
        t("review.fallbacks", { count: overview.fallback_associations })
      ]));
    }

    focusHeading("am-review-title");
    setBusy(true, t("busy.loading_model"));
    request("/api/session/" + state.sessionId + "/step/review")
      .then(function (payload) { renderReviewTable(payload.elements); })
      .catch(function (error) { showError(error.message, error.detail); })
      .then(function () { setBusy(false); });
  }

  function renderReviewTable(elements) {
    var host = $("am-review-table");
    clear(host);
    if (!elements.length) {
      host.appendChild(el("div", { class: "am-empty" }, [
        t("review.empty")
      ]));
      return;
    }
    var table = el("table", { class: "am-table" });
    table.appendChild(el("thead", {}, [
      el("tr", {}, [
        el("th", { scope: "col", text: t("review.col_type") }),
        el("th", { scope: "col", text: t("review.col_name") }),
        el("th", { scope: "col", text: t("review.col_status") }),
        el("th", { scope: "col", text: t("review.col_owner") })
      ])
    ]));
    var body = el("tbody", {});
    elements.forEach(function (element) {
      var nameInput = el("input", {
        type: "text",
        "aria-label": t("review.name_aria", { name: element.name }),
        onchange: function (event) { editElement(element.id, { name: event.target.value }); }
      });
      nameInput.value = element.name;

      var statusSelect = el("select", {
        "aria-label": t("review.status_aria", { name: element.name }),
        onchange: function (event) { editElement(element.id, { status: event.target.value }); }
      }, state.catalogue.statuses.map(function (option) {
        return el("option", { value: option.value, text: option.label });
      }));
      statusSelect.value = element.status;

      var ownerInput = el("input", {
        type: "text",
        "aria-label": t("review.owner_aria", { name: element.name }),
        onchange: function (event) { editElement(element.id, { owner: event.target.value }); }
      });
      ownerInput.value = element.owner || "";

      body.appendChild(el("tr", {}, [
        el("td", {}, [
          el("span", { text: element.type_label }),
          el("span", { class: "am-grid-type", text: element.layer })
        ]),
        el("td", {}, [nameInput]),
        el("td", {}, [statusSelect]),
        el("td", {}, [ownerInput])
      ]));
    });
    table.appendChild(body);
    host.appendChild(table);
  }

  function editElement(elementId, changes) {
    var edit = Object.assign({ id: elementId }, changes);
    state.exportPayload = null;
    setSaveState("saving", t("save.saving"));
    saveQueue = saveQueue.then(function () {
      return request("/api/session/" + state.sessionId + "/elements", {
        method: "POST",
        body: { edits: [edit] }
      })
        .then(function (payload) {
          applyState(payload.state);
          setSaveState("saved", t("save.saved"));
        })
        .catch(function (error) {
          setSaveState("error", t("save.error"));
          showError(error.message, error.detail);
        });
    });
  }

  // ---------------------------------------------------------------------
  // Generate and results
  // ---------------------------------------------------------------------

  function generate() {
    clearError();
    setBusy(true, t("busy.generating"));
    return flushPendingSaves()
      .then(function () {
        return request("/api/session/" + state.sessionId + "/generate", { method: "POST", body: {} });
      })
      .then(function (payload) {
        applyState(payload.state);
        renderResults(payload);
        showScreen("am-screen-results");
        focusHeading("am-results-title");
      })
      .catch(function (error) { showError(error.message, error.detail); })
      .then(function () { setBusy(false); });
  }

  function renderResults(payload) {
    var host = $("am-results-body");
    clear(host);

    host.appendChild(el("p", {
      text: payload.viewpoints.length
        ? t(payload.viewpoints.length === 1 ? "results.count_one" : "results.count_many",
            { count: payload.viewpoints.length, generated: payload.generated_at })
        : t("results.none")
    }));

    payload.viewpoints.forEach(function (viewpoint) {
      var card = el("section", { class: "am-viewpoint" }, [
        el("h3", { text: viewpoint.name }),
        el("p", { class: "am-viewpoint-meta", text: t("results.for", { stakeholders: viewpoint.stakeholders.join(", ") }) }),
        el("p", { text: viewpoint.purpose }),
        el("p", { text: viewpoint.prose })
      ]);
      if (viewpoint.note) {
        card.appendChild(el("p", { class: "am-grid-note", text: viewpoint.note }));
      }
      card.appendChild(buildDetails(
        t("results.elements", { count: viewpoint.elements.length }),
        buildTable(
          [t("review.col_type"), t("review.col_name"), t("review.col_status"), t("review.col_owner")],
          viewpoint.elements.map(function (element) {
            return [element.type_label, element.name, element.status, element.owner || "—"];
          })
        )
      ));
      card.appendChild(buildDetails(
        t("results.relationships", { count: viewpoint.relationships.length }),
        viewpoint.relationships.length
          ? buildTable(
              [t("results.col_from"), t("results.col_relationship"), t("results.col_to"), t("results.col_note")],
              viewpoint.relationships.map(function (row) {
                var note = row.note || "";
                if (row.legality === "fallback-association") {
                  note = (note ? note + " " : "") + t("results.fallback_note");
                }
                return [row.from, row.label, row.to, note || "—"];
              })
            )
          : el("p", { class: "am-subtle", text: t("results.no_relationships") })
      ));
      host.appendChild(card);
    });

    host.appendChild(el("h3", { text: t("results.skipped_title") }));
    if (!payload.skipped.length) {
      host.appendChild(el("p", { text: t("results.skipped_none") }));
    } else {
      var list = el("ul", { class: "am-skipped" });
      payload.skipped.forEach(function (entry) {
        list.appendChild(el("li", {}, [
          el("strong", { text: entry.name || entry.viewpoint }),
          el("span", { text: entry.reason })
        ]));
      });
      host.appendChild(list);
    }

    if (payload.open_questions && payload.open_questions.length) {
      host.appendChild(el("h3", { text: t("results.open_title") }));
      var open = el("ul");
      payload.open_questions.forEach(function (question) {
        open.appendChild(el("li", {}, [
          el("strong", { text: question.step_title + ": " }),
          el("span", { text: question.prompt })
        ]));
      });
      host.appendChild(open);
    }
  }

  function buildDetails(summaryText, content) {
    return el("details", {}, [el("summary", { text: summaryText }), content]);
  }

  function buildTable(headers, rows) {
    var table = el("table", { class: "am-table" });
    table.appendChild(el("thead", {}, [
      el("tr", {}, headers.map(function (header) {
        return el("th", { scope: "col", text: header });
      }))
    ]));
    table.appendChild(el("tbody", {}, rows.map(function (row) {
      return el("tr", {}, row.map(function (value) {
        return el("td", { text: value === null || value === undefined || value === "" ? "—" : String(value) });
      }));
    })));
    return el("div", { class: "am-table-wrap" }, [table]);
  }

  function ensureExport() {
    if (state.exportPayload) return Promise.resolve(state.exportPayload);
    setBusy(true, t("busy.download"));
    return request("/api/session/" + state.sessionId + "/export")
      .then(function (payload) {
        state.exportPayload = payload;
        setBusy(false);
        return payload;
      })
      .catch(function (error) {
        setBusy(false);
        showError(error.message, error.detail);
        throw error;
      });
  }

  // ---------------------------------------------------------------------
  // Session listing
  // ---------------------------------------------------------------------

  function renderSessionList() {
    var host = $("am-session-list");
    clear(host);
    request("/api/sessions")
      .then(function (payload) {
        if (!payload.sessions.length) {
          host.appendChild(el("p", { class: "am-subtle", text: t("start.no_sessions") }));
          return;
        }
        var table = el("table", { class: "am-table" });
        table.appendChild(el("thead", {}, [
          el("tr", {}, [
            el("th", { scope: "col", text: t("start.col_project") }),
            el("th", { scope: "col", text: t("start.col_elements") }),
            el("th", { scope: "col", text: t("start.col_updated") }),
            el("th", { scope: "col", text: "" })
          ])
        ]));
        var body = el("tbody", {});
        payload.sessions.slice(0, 15).forEach(function (row) {
          body.appendChild(el("tr", {}, [
            el("td", { text: row.name }),
            el("td", { text: String(row.elements) }),
            el("td", { text: row.updated || "—" }),
            el("td", {}, [
              el("button", {
                type: "button",
                class: "am-button am-button-small",
                text: t("start.open"),
                onclick: function () { resumeSession(row.session_id); }
              })
            ])
          ]));
        });
        table.appendChild(body);
        host.appendChild(el("div", { class: "am-table-wrap" }, [table]));
      })
      .catch(function (error) {
        host.appendChild(el("p", { class: "am-subtle", text: t("start.list_failed", { message: error.message }) }));
      });
  }

  // ---------------------------------------------------------------------
  // Wiring
  // ---------------------------------------------------------------------

  function next() {
    var steps = visibleSteps();
    flushPendingSaves().then(function () {
      if (state.stepIndex >= steps.length - 1) {
        var reviewIndex = steps.findIndex(function (step) { return step.id === "review"; });
        goToStepIndex(reviewIndex >= 0 ? reviewIndex : steps.length - 1);
      } else {
        goToStepIndex(state.stepIndex + 1);
      }
    });
  }

  function previous() {
    flushPendingSaves().then(function () {
      goToStepIndex(state.stepIndex - 1);
    });
  }

  // body.html ships with English placeholders so it renders before the first
  // request lands; this swaps in the configured locale as soon as it does.
  var STATIC_TEXT = {
    "am-project-name": "app.title",
    "am-project-purpose": "app.subtitle",
    "am-rail-title": "steps",
    "am-restart": "restart",
    "am-start-title": "start.title",
    "am-start-intro1": "start.intro1",
    "am-start-intro2": "start.intro2",
    "am-new-session": "start.new",
    "am-start-resume-title": "start.resume_title",
    "am-start-resume-help": "start.resume_help",
    "am-resume-label": "start.session_id",
    "am-resume": "start.resume",
    "am-prev": "step.previous",
    "am-next": "step.next",
    "am-review-title": "review.title",
    "am-review-help": "review.help",
    "am-review-prev": "step.previous",
    "am-generate": "review.generate",
    "am-results-title": "results.title",
    "am-download-drawio": "results.download_drawio",
    "am-download-md": "results.download_md",
    "am-download-json": "results.download_json",
    "am-back-to-review": "results.back",
    "am-footer-note": "app.footer"
  };

  function applyStaticText() {
    Object.keys(STATIC_TEXT).forEach(function (id) {
      var node = $(id);
      if (node) node.textContent = t(STATIC_TEXT[id]);
    });
    var resumeInput = $("am-resume-id");
    if (resumeInput) resumeInput.placeholder = t("start.session_id_placeholder");
    // Scope the language to this app. In Dataiku the surrounding page is DSS's,
    // and stamping <html lang> would relabel the whole console.
    $("am-app").setAttribute("lang", state.catalogue.locale || "en");
    var skip = $("am-skip");
    if (skip) skip.textContent = t("a11y.skip");
  }

  function init() {
    $("am-new-session").addEventListener("click", newSession);
    $("am-resume").addEventListener("click", function () {
      var value = $("am-resume-id").value.trim();
      if (value) resumeSession(value);
    });
    $("am-restart").addEventListener("click", function () {
      state.itemDrafts = {};
      state.gridDrafts = {};
      showScreen("am-screen-start");
      renderSessionList();
    });
    $("am-next").addEventListener("click", next);
    $("am-prev").addEventListener("click", previous);
    $("am-review-prev").addEventListener("click", previous);
    $("am-generate").addEventListener("click", generate);
    $("am-back-to-review").addEventListener("click", function () {
      var steps = visibleSteps();
      var reviewIndex = steps.findIndex(function (step) { return step.id === "review"; });
      goToStepIndex(reviewIndex >= 0 ? reviewIndex : steps.length - 1);
    });

    $("am-download-drawio").addEventListener("click", function () {
      ensureExport().then(function (payload) {
        download(payload.filename, payload.drawio, "application/xml");
      }).catch(function () { /* already reported */ });
    });
    $("am-download-md").addEventListener("click", function () {
      ensureExport().then(function (payload) {
        download(payload.summary_filename, payload.summary_md, "text/markdown");
      }).catch(function () { /* already reported */ });
    });
    $("am-download-json").addEventListener("click", function () {
      ensureExport().then(function (payload) {
        download(payload.model_filename, payload.model_json, "application/json");
      }).catch(function () { /* already reported */ });
    });

    showScreen("am-screen-start");

    loadQuestionnaire()
      .then(function () {
        applyStaticText();
        setSaveState("idle", t("save.ready"));
        renderSessionList();
        var saved = null;
        try { saved = window.localStorage.getItem(STORAGE_KEY); } catch (e) { /* private mode */ }
        if (saved) $("am-resume-id").value = saved;
      })
      .catch(function (error) {
        showError(t("error.no_backend", { message: error.message }));
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
