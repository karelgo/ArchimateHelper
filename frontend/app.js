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
    box.appendChild(el("strong", { text: "Something went wrong" }));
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
    box.textContent = message || "Working…";
    box.hidden = !on;
  }

  function setSaveState(stateName, text) {
    var node = $("am-save-indicator");
    node.dataset.state = stateName;
    node.textContent = text;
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
          throw new Error("The backend returned a response that was not JSON (HTTP " + response.status + ").");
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
    setBusy(true, "Creating a session…");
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
    setBusy(true, "Loading session…");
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
    $("am-session-id").textContent = state.sessionId ? "session " + state.sessionId : "";
    var name = (state.project.name || "").trim();
    $("am-project-name").textContent = name || "ArchiMate Viewpoint Interviewer";
    $("am-project-purpose").textContent =
      (state.project.purpose || "").trim() ||
      "An interview that turns what you know about your project into ArchiMate viewpoints and a draw.io file.";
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
        meta = "generate here";
      } else if (step.total === 0) {
        meta = "nothing to ask";
      } else {
        meta = step.answered + " of " + step.total + " answered";
        if (step.element_count) meta += " · " + step.element_count + " elements";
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
        el("span", { class: "am-rail-meta", text: "out of scope" })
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
    setBusy(true, "Loading step…");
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
      "Step " + (state.stepIndex + 1) + " of " + steps.length;
    $("am-step-title").textContent = step.title;
    $("am-step-blurb").textContent = step.blurb || "";

    var container = $("am-questions");
    clear(container);

    if (!questions.length) {
      container.appendChild(el("div", { class: "am-empty" }, [
        "There is nothing to ask here yet. ",
        step.id === "relationships"
          ? "Connections are offered once you have named the things to connect: go back and add some elements first."
          : "Every question in this step depends on an answer you have not given yet."
      ]));
    }

    questions.forEach(function (question) {
      container.appendChild(renderQuestion(question));
    });

    $("am-prev").disabled = state.stepIndex === 0;
    $("am-next").textContent =
      state.stepIndex >= steps.length - 1 ? "Finish" : "Next";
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
        body = el("p", { class: "am-empty", text: "Unsupported question type: " + question.type });
    }

    var header = [
      el("span", { class: "am-question-prompt", id: "label-" + question.id, text: question.prompt })
    ];
    if (question.hint) {
      header.push(el("p", { class: "am-question-hint", text: question.hint }));
    }
    header.push(
      el("details", { class: "am-why" }, [
        el("summary", { text: "Why is this asked?" }),
        el("p", { text: question.why })
      ])
    );
    if (question.required) {
      header.push(el("p", { class: "am-question-hint", text: "This one is needed." }));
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
    }, [el("option", { value: "", text: "— not answered —" })]);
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

  var FIELD_LABELS = {
    name: "Name",
    description: "One-line description",
    status: "Status",
    owner: "Owner",
    criticality: "How critical?",
    cost_build: "Build cost (free text)",
    cost_run: "Run cost (free text)"
  };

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
      placeholder: "Paste a paragraph or two about the project, then ask for suggestions."
    });
    brief.value = suggestedBrief();

    var results = el("div", {});
    var status = el("p", { class: "am-question-hint" });

    var askButton = el("button", {
      type: "button",
      class: "am-button am-button-small",
      text: "Suggest from this brief",
      onclick: function () {
        clear(results);
        askButton.disabled = true;
        status.textContent = "Asking " + (assist.model || "the model") + "…";
        request("/api/session/" + state.sessionId + "/suggest", {
          method: "POST",
          body: { question_id: question.id, brief: brief.value }
        })
          .then(function (payload) {
            status.textContent = payload.suggestions.length
              ? payload.note
              : "The model found nothing in that brief for this question. Type the items yourself.";
            renderSuggestions(question, payload.suggestions, results, status, redraw);
          })
          .catch(function (error) {
            // A model that cannot answer is not an interview failure.
            status.textContent = error.message + " You can carry on typing.";
          })
          .then(function () { askButton.disabled = false; });
      }
    });

    var details = el("details", { class: "am-suggest" }, [
      el("summary", { text: "Suggest items from a project brief" }),
      el("p", { class: "am-question-hint" }, [
        "A model reads the brief and proposes candidates. Nothing is added until " +
        "you tick it, and anything you accept is recorded as suggested until you " +
        "confirm it. The diagrams themselves are never generated by a model."
      ]),
      el("div", { class: "am-field" }, [
        el("label", { for: briefId, text: "Project brief" }),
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
        text: "Add the ticked items",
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
            status.textContent = "Nothing was ticked, so nothing was added.";
            return;
          }
          saveItems(question);
          clear(host);
          status.textContent =
            added + " item" + (added === 1 ? "" : "s") +
            " added, marked as suggested. Confirm each one once you have checked it.";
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
          "Nothing here yet. That is a valid answer: this part will simply be left out of the diagrams."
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
      var labelText = labels[field] || FIELD_LABELS[field] || field;
      var control;
      if (field === "status" || field === "criticality") {
        var options = field === "status" ? state.catalogue.statuses : state.catalogue.criticalities;
        control = el("select", {
          id: controlId,
          dataset: { field: field },
          onchange: function (event) { item[field] = event.target.value; saveItems(question); }
        }, options.map(function (value) {
          return el("option", { value: value, text: value });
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
          el("span", { class: "am-badge am-badge-warn", text: "suggested by the model" }),
          el("button", {
            type: "button",
            class: "am-button am-button-small",
            text: "I have checked this",
            onclick: function () {
              item.confidence = "stated";
              saveItems(question);
              redraw();
            }
          })
        ])
      : el("div", { class: "am-option" }, [
          assumed,
          el("label", { for: assumedId, text: "Assumed, not confirmed" })
        ]);

    return el("div", {
      class: item.confidence === "suggested" ? "am-item am-item-suggested" : "am-item"
    }, [
      el("div", { class: "am-item-head" }, [
        el("span", { class: "am-item-number", text: "#" + (index + 1) }),
        provenance,
        el("button", {
          type: "button",
          class: "am-button am-button-small",
          text: "Remove",
          "aria-label": "Remove item " + (index + 1),
          onclick: function () {
            itemDraft(question).splice(index, 1);
            saveItems(question);
            redraw();
          }
        })
      ]),
      grid
    ]);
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

  // --- relationship_grid --------------------------------------------------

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
      placeholder: "type to narrow the rows"
    });
    var colFilter = el("input", {
      type: "text",
      id: "filter-cols-" + question.id,
      placeholder: "type to narrow the columns"
    });
    filters.appendChild(el("div", { class: "am-field" }, [
      el("label", { for: "filter-rows-" + question.id, text: "Filter rows" }), rowFilter
    ]));
    filters.appendChild(el("div", { class: "am-field" }, [
      el("label", { for: "filter-cols-" + question.id, text: "Filter columns" }), colFilter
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
        messages.push("Showing the first " + GRID_LIMIT + " of " + rows.length + " rows; use the filter to reach the rest.");
        rows = rows.slice(0, GRID_LIMIT);
      }
      if (cols.length > GRID_LIMIT) {
        messages.push("Showing the first " + GRID_LIMIT + " of " + cols.length + " columns; use the filter to reach the rest.");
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
      return el("span", { class: "am-subtle", text: "—", title: "An element cannot connect to itself" });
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
    }, [el("option", { value: "", text: "— no —" })]);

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
        text: "(no exact ArchiMate relationship for this pair)"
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

  function scheduleSave(questionId, value, delay) {
    clearTimeout(state.saveTimers[questionId]);
    setSaveState("saving", "Unsaved changes");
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
    setSaveState("saving", "Saving…");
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
          setSaveState("error", "Not saved");
          showError(error.message, error.detail);
        })
        .then(function () {
          state.pendingSaves -= 1;
          if (state.pendingSaves === 0 && $("am-save-indicator").dataset.state !== "error") {
            setSaveState("saved", "Saved");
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
      "Step " + (state.stepIndex + 1) + " of " + steps.length;

    var summary = $("am-review-summary");
    clear(summary);
    var overview = state.overview || { layers: [], elements: 0, relationships: 0 };
    summary.appendChild(el("p", {
      text: overview.elements + " element" + (overview.elements === 1 ? "" : "s") +
        " and " + overview.relationships + " relationship" +
        (overview.relationships === 1 ? "" : "s") + " captured."
    }));
    (overview.layers || []).forEach(function (layer) {
      summary.appendChild(el("div", { class: "am-overview-row" }, [
        el("span", { class: "am-overview-layer", text: layer.label }),
        el("span", { class: "am-overview-count", text: layer.count + " element" + (layer.count === 1 ? "" : "s") }),
        el("span", {
          class: "am-overview-types",
          text: layer.by_type.map(function (row) { return row.label + " (" + row.count + ")"; }).join(", ") || "—"
        })
      ]));
    });
    if (overview.fallback_associations) {
      summary.appendChild(el("p", { class: "am-grid-note" }, [
        overview.fallback_associations + " connection(s) had no legal ArchiMate relationship " +
        "for the pair and were drawn as a plain association. They are flagged in the summary."
      ]));
    }

    setBusy(true, "Loading the model…");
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
        "No elements were captured. You can still generate: you will get a summary " +
        "listing every viewpoint and the step that would enable it."
      ]));
      return;
    }
    var table = el("table", { class: "am-table" });
    table.appendChild(el("thead", {}, [
      el("tr", {}, [
        el("th", { scope: "col", text: "Type" }),
        el("th", { scope: "col", text: "Name" }),
        el("th", { scope: "col", text: "Status" }),
        el("th", { scope: "col", text: "Owner" })
      ])
    ]));
    var body = el("tbody", {});
    elements.forEach(function (element) {
      var nameInput = el("input", {
        type: "text",
        "aria-label": "Name of " + element.name,
        onchange: function (event) { editElement(element.id, { name: event.target.value }); }
      });
      nameInput.value = element.name;

      var statusSelect = el("select", {
        "aria-label": "Status of " + element.name,
        onchange: function (event) { editElement(element.id, { status: event.target.value }); }
      }, state.catalogue.statuses.map(function (value) {
        return el("option", { value: value, text: value });
      }));
      statusSelect.value = element.status;

      var ownerInput = el("input", {
        type: "text",
        "aria-label": "Owner of " + element.name,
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
    setSaveState("saving", "Saving…");
    saveQueue = saveQueue.then(function () {
      return request("/api/session/" + state.sessionId + "/elements", {
        method: "POST",
        body: { edits: [edit] }
      })
        .then(function (payload) {
          applyState(payload.state);
          setSaveState("saved", "Saved");
        })
        .catch(function (error) {
          setSaveState("error", "Not saved");
          showError(error.message, error.detail);
        });
    });
  }

  // ---------------------------------------------------------------------
  // Generate and results
  // ---------------------------------------------------------------------

  function generate() {
    clearError();
    setBusy(true, "Generating diagrams and running the self-check…");
    return flushPendingSaves()
      .then(function () {
        return request("/api/session/" + state.sessionId + "/generate", { method: "POST", body: {} });
      })
      .then(function (payload) {
        applyState(payload.state);
        renderResults(payload);
        showScreen("am-screen-results");
      })
      .catch(function (error) { showError(error.message, error.detail); })
      .then(function () { setBusy(false); });
  }

  function renderResults(payload) {
    var host = $("am-results-body");
    clear(host);

    host.appendChild(el("p", {
      text: payload.viewpoints.length
        ? payload.viewpoints.length + " page" + (payload.viewpoints.length === 1 ? "" : "s") +
          " generated at " + payload.generated_at + ". Each page is one tab in the .drawio file."
        : "No viewpoint could be generated yet. Everything that is missing is listed below."
    }));

    payload.viewpoints.forEach(function (viewpoint) {
      var card = el("section", { class: "am-viewpoint" }, [
        el("h3", { text: viewpoint.name }),
        el("p", { class: "am-viewpoint-meta", text: "For: " + viewpoint.stakeholders.join(", ") }),
        el("p", { text: viewpoint.purpose }),
        el("p", { text: viewpoint.prose })
      ]);
      if (viewpoint.note) {
        card.appendChild(el("p", { class: "am-grid-note", text: viewpoint.note }));
      }
      card.appendChild(buildDetails(
        "Elements on this page (" + viewpoint.elements.length + ")",
        buildTable(
          ["Type", "Name", "Status", "Owner"],
          viewpoint.elements.map(function (element) {
            return [element.type_label, element.name, element.status, element.owner || "—"];
          })
        )
      ));
      card.appendChild(buildDetails(
        "Relationships on this page (" + viewpoint.relationships.length + ")",
        viewpoint.relationships.length
          ? buildTable(
              ["From", "Relationship", "To", "Note"],
              viewpoint.relationships.map(function (row) {
                var note = row.note || "";
                if (row.legality === "fallback-association") {
                  note = (note ? note + " " : "") + "(weaker association used)";
                }
                return [row.from, row.label, row.to, note || "—"];
              })
            )
          : el("p", { class: "am-subtle", text: "No relationships on this page." })
      ));
      host.appendChild(card);
    });

    host.appendChild(el("h3", { text: "Viewpoints that were not generated" }));
    if (!payload.skipped.length) {
      host.appendChild(el("p", { text: "Every viewpoint in the registry had enough input." }));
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
      host.appendChild(el("h3", { text: "Questions still open" }));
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
    setBusy(true, "Preparing the download…");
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
          host.appendChild(el("p", { class: "am-subtle", text: "No saved sessions yet." }));
          return;
        }
        var table = el("table", { class: "am-table" });
        table.appendChild(el("thead", {}, [
          el("tr", {}, [
            el("th", { scope: "col", text: "Project" }),
            el("th", { scope: "col", text: "Elements" }),
            el("th", { scope: "col", text: "Last change" }),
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
                text: "Open",
                onclick: function () { resumeSession(row.session_id); }
              })
            ])
          ]));
        });
        table.appendChild(body);
        host.appendChild(el("div", { class: "am-table-wrap" }, [table]));
      })
      .catch(function (error) {
        host.appendChild(el("p", { class: "am-subtle", text: "Could not list sessions: " + error.message }));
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
    setSaveState("idle", "Ready");

    loadQuestionnaire()
      .then(function () {
        renderSessionList();
        var saved = null;
        try { saved = window.localStorage.getItem(STORAGE_KEY); } catch (e) { /* private mode */ }
        if (saved) $("am-resume-id").value = saved;
      })
      .catch(function (error) {
        showError("Could not reach the backend: " + error.message);
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
