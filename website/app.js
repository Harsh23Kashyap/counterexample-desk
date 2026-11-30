(() => {
  const $ = (id) => document.getElementById(id);
  const labels = {
    both_stable: "Both answers stay stable",
    model_only: "Only the target answer changes",
    program_only: "Only the program answer changes",
    both_change: "Both answers change",
    invalid: "At least one answer is invalid",
  };
  const storageKey = "counterexample-desk:review-queue-v1";
  let overview = null,
    index = [],
    current = null,
    candidateId = null,
    variant = 2,
    queue = [],
    undo = null,
    shown = 20,
    loadId = 0,
    requested = null,
    storageBlocked = false,
    initialized = false;
  let motionTimer = null,
    motionStep = 0,
    observer = null;
  const cache = new Map(),
    drafts = new Map();
  const node = (tag, value, className) => {
    const el = document.createElement(tag);
    el.textContent = value;
    if (className) el.className = className;
    return el;
  };
  const identity = (row) =>
    `${row.case_id}|${row.candidate_id}|${row.variant_index}`;
  const active = () =>
    current?.reviews.find(
      (row) =>
        row.candidate_id === candidateId && row.variant_index === variant,
    );
  async function fetchJSON(path) {
    const response = await fetch(path);
    if (!response.ok)
      throw Error(`Evidence request failed (${response.status}).`);
    if (path.endsWith(".gz")) {
      if (!("DecompressionStream" in window))
        throw Error(
          "This browser cannot open compressed case records. Use a current browser or the repository records.",
        );
      return new Response(
        response.body.pipeThrough(new DecompressionStream("gzip")),
      ).json();
    }
    return response.json();
  }
  function caseData(id) {
    if (!cache.has(id)) {
      const promise = fetchJSON(
        `data/cases/${encodeURIComponent(id)}.json.gz`,
      ).catch((error) => {
        cache.delete(id);
        throw error;
      });
      cache.set(id, promise);
    }
    return cache.get(id);
  }
  function download(value, name, type = "application/json") {
    const body =
        typeof value === "string"
          ? value
          : JSON.stringify(value, null, 2) + "\n",
      url = URL.createObjectURL(new Blob([body], { type })),
      a = document.createElement("a");
    a.href = url;
    a.download = name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  function focusComparison() {
    $("desk").open = true;
    $("case-browser").open = false;
    $("comparison-heading").focus();
    $("comparison-heading").scrollIntoView();
  }
  function persist() {
    if (storageBlocked) return false;
    try {
      localStorage.setItem(
        storageKey,
        JSON.stringify({
          schema: "counterexample-desk-local-v1",
          study_sha256: overview.study_sha256,
          items: queue,
        }),
      );
      $("storage-status").textContent = "Saved in this browser.";
      return true;
    } catch {
      storageBlocked = true;
      $("storage-status").textContent =
        "Browser storage is unavailable. New notes stay in this session and can still be exported.";
      return false;
    }
  }
  function loadStorage() {
    try {
      const raw = localStorage.getItem(storageKey);
      if (!raw) return;
      const value = JSON.parse(raw);
      if (
        value.schema !== "counterexample-desk-local-v1" ||
        value.study_sha256 !== overview.study_sha256 ||
        !Array.isArray(value.items) ||
        value.items.length > 1536
      )
        throw Error("Stale queue");
      const seen = new Set();
      for (const item of value.items) {
        if (
          !item ||
          Object.keys(item).sort().join("|") !==
            "candidate_id|case_id|disposition|note|variant_index" ||
          !index.some((row) => row.id === item.case_id) ||
          !overview.candidates.some(
            (row) =>
              row.call_id === item.candidate_id &&
              row.task === index.find((c) => c.id === item.case_id).task,
          ) ||
          ![1, 2].includes(item.variant_index) ||
          typeof item.note !== "string" ||
          item.note.length > 1600 ||
          ![
            "investigate",
            "parser_fragility",
            "target_disagreement",
            "uncertain",
          ].includes(item.disposition) ||
          seen.has(identity(item))
        )
          throw Error("Malformed queue");
        seen.add(identity(item));
      }
      queue = value.items;
      $("storage-status").textContent = "Restored your saved review queue.";
    } catch {
      storageBlocked = true;
      $("storage-status").textContent =
        "An older or malformed saved queue was left untouched. New notes stay in this session and can be exported.";
    }
  }
  function renderQueue() {
    $("queue-list").replaceChildren();
    $("queue-status").textContent = queue.length
      ? `${queue.length} personal comparison${queue.length === 1 ? "" : "s"} in this queue.`
      : "Your review queue is empty.";
    for (const item of queue) {
      const article = document.createElement("article"),
        open = node(
          "button",
          `${item.case_id.slice(0, 12)} · ${item.candidate_id} · variant ${item.variant_index}`,
        );
      open.onclick = async () => {
        await loadCase(item.case_id, item.candidate_id, item.variant_index);
        focusComparison();
      };
      const remove = node("button", "Remove");
      remove.onclick = () => {
        undo = structuredClone(queue);
        queue = queue.filter((row) => identity(row) !== identity(item));
        persist();
        renderQueue();
      };
      article.append(
        open,
        node("p", item.disposition.replaceAll("_", " "), "small"),
        node("p", item.note || "No personal note.", "queue-note"),
        remove,
      );
      $("queue-list").append(article);
    }
    ["export-queue", "export-markdown", "clear-queue"].forEach(
      (id) => ($(id).disabled = !queue.length),
    );
    $("undo").hidden = !undo;
  }
  function renderNote() {
    const saved = active();
    if (!saved) {
      $("save-note").disabled = true;
      return;
    }
    $("save-note").disabled = false;
    $("note").disabled = false;
    $("disposition").disabled = false;
    $("note-identity").textContent =
      `${saved.case_id} · ${saved.candidate_id} · variant ${saved.variant_index}`;
    const existing =
      drafts.get(identity(saved)) ||
      queue.find((row) => identity(row) === identity(saved));
    $("note").value = existing?.note || "";
    $("disposition").value = existing?.disposition || "investigate";
  }
  function rememberDraft() {
    const saved = active();
    if (saved)
      drafts.set(identity(saved), {
        note: $("note").value,
        disposition: $("disposition").value,
      });
  }
  function answerLane(target, model, program, execution) {
    target.replaceChildren();
    const grid = document.createElement("div");
    grid.className = "answer-row";
    const m = document.createElement("div"),
      p = document.createElement("div");
    m.append(node("small", "Saved target"), node("strong", model || "Invalid"));
    p.append(
      node("small", "Generated program"),
      node("strong", program || "Invalid"),
    );
    grid.append(m, p);
    target.append(grid);
    if (execution.status !== "ok")
      target.append(
        node(
          "p",
          `${execution.status}${execution.error_type ? ": " + execution.error_type : ""}`,
          "small",
        ),
      );
    else if (!program)
      target.append(
        node(
          "p",
          "Python completed, but the output was not a valid Yes/No answer.",
          "small",
        ),
      );
  }
  function diffWords(a, b) {
    const left = a.split(/\s+/),
      right = b.split(/\s+/);
    const grid = Array.from(
      { length: left.length + 1 },
      () => new Uint16Array(right.length + 1),
    );
    for (let i = left.length - 1; i >= 0; i--)
      for (let j = right.length - 1; j >= 0; j--)
        grid[i][j] =
          left[i] === right[j]
            ? 1 + grid[i + 1][j + 1]
            : Math.max(grid[i + 1][j], grid[i][j + 1]);
    const box = $("word-diff");
    box.replaceChildren();
    let i = 0,
      j = 0;
    while (i < left.length || j < right.length) {
      if (i < left.length && j < right.length && left[i] === right[j]) {
        box.append(document.createTextNode(right[j] + " "));
        i++;
        j++;
      } else if (
        j < right.length &&
        (i === left.length || grid[i][j + 1] >= grid[i + 1][j])
      ) {
        box.append(node("mark", "+ " + right[j++] + " "));
      } else {
        box.append(node("del", left[i++] + " "));
      }
    }
  }
  function render() {
    const saved = active();
    if (!saved) return;
    const c = current.case,
      pool = overview.candidates.filter((row) => row.task === c.task),
      candidate = pool.find((row) => row.call_id === candidateId);
    $("case-meta").textContent =
      `${c.task.replaceAll("_", " ")} · ${c.split} · ${c.id}`;
    $("candidates").replaceChildren();
    const selected = overview.summary.tasks[c.task].selectors;
    pool.forEach((row, i) => {
      const button = node("button", row.call_id);
      button.setAttribute("aria-pressed", String(row.call_id === candidateId));
      button.onclick = () => {
        candidateId = row.call_id;
        render();
      };
      $("candidates").append(button);
    });
    document.querySelectorAll("[data-variant]").forEach((button) => {
      const v = Number(button.dataset.variant);
      button.textContent = `Variant ${v} · ${c.variants[v].kind.replaceAll("_", " ")}`;
      button.setAttribute("aria-pressed", String(v === variant));
    });
    const pi = pool.findIndex((row) => row.call_id === candidateId);
    $("selection-note").textContent =
      `${selected.original.selected.includes(pi) ? "Selected" : "Not selected"} by original-only scoring; ${selected.augmented.selected.includes(pi) ? "selected" : "not selected"} by variant-aware scoring. All maximal ties are retained.`;
    $("behavior").textContent =
      `${labels[saved.behavioral_state]} · task label ${saved.gold_label}`;
    $("original-input").textContent = saved.inputs[0];
    $("variant-input").textContent = saved.inputs[1];
    answerLane(
      $("original-answers"),
      saved.model_answers[0],
      saved.program_answers[0],
      saved.execution[0],
    );
    answerLane(
      $("variant-answers"),
      saved.model_answers[1],
      saved.program_answers[1],
      saved.execution[1],
    );
    diffWords(...saved.inputs);
    $("code").textContent = candidate.code ?? "No program was extracted.";
    $("code-hash").textContent =
      `Code SHA256: ${candidate.code_sha256 || "none"}`;
    $("case-scope").textContent = saved.scope;
    $("export-comparison").disabled = false;
    $("copy-code").disabled = candidate.code === null;
    $("save-open").disabled = false;
    renderNote();
    const url = new URL(location.href);
    url.searchParams.set("case", c.id);
    url.searchParams.set("program", candidateId);
    url.searchParams.set("variant", String(variant));
    history.replaceState(null, "", url);
  }
  async function loadCase(id, program = null, v = 2) {
    const token = ++loadId;
    requested = { id, program, v };
    current = null;
    $("export-comparison").disabled = true;
    $("save-open").disabled = true;
    $("save-note").disabled = true;
    $("note").disabled = true;
    $("disposition").disabled = true;
    $("copy-code").disabled = true;
    $("case-meta").textContent = `Loading ${id}…`;
    $("behavior").textContent = "Loading selected comparison…";
    $("load-status").textContent = `Loading saved comparison…`;
    $("retry").hidden = true;
    try {
      if (!index.some((row) => row.id === id))
        throw Error(
          "Unknown registered case. Use the home link or select a question.",
        );
      const data = await caseData(id);
      if (token !== loadId) return;
      const pool = overview.candidates.filter(
        (row) => row.task === data.case.task,
      );
      if (program && !pool.some((row) => row.call_id === program))
        throw Error("Requested program does not belong to this task.");
      if (![1, 2].includes(v)) throw Error("Choose variant 1 or 2.");
      current = data;
      candidateId = program || pool[0].call_id;
      variant = v;
      const state = $("state-filter").value;
      if (state !== "all") {
        const matching = data.reviews.find(
          (row) => row.behavioral_state === state,
        );
        if (matching) {
          candidateId = matching.candidate_id;
          variant = matching.variant_index;
        }
      }
      render();
      $("load-status").textContent = "";
    } catch (error) {
      if (token === loadId) {
        $("load-status").textContent = error.message;
        $("retry").hidden = false;
        $("behavior").textContent = "No comparison loaded.";
      }
    }
  }
  function renderCases() {
    const query = $("search").value.toLowerCase(),
      task = $("task-filter").value,
      split = $("split-filter").value,
      state = $("state-filter").value;
    const rows = index.filter(
      (row) =>
        (task === "all" || row.task === task) &&
        (split === "all" || row.split === split) &&
        (state === "all" || row.states.includes(state)) &&
        `${row.id} ${row.input}`.toLowerCase().includes(query),
    );
    $("case-count").textContent =
      `${rows.length} matching questions · showing ${Math.min(shown, rows.length)}. Behavior matches any saved candidate.`;
    $("case-list").replaceChildren();
    rows.slice(0, shown).forEach((row) => {
      const button = document.createElement("button");
      button.append(
        node(
          "small",
          `${row.task.replaceAll("_", " ")} · ${row.split} · ${row.id.slice(0, 10)}`,
        ),
        node("span", row.input.split("\nOptions:")[0]),
      );
      button.onclick = async () => {
        await loadCase(row.id);
        focusComparison();
      };
      $("case-list").append(button);
    });
    $("more").hidden = shown >= rows.length;
  }
  function exactTable(columns, rows, caption) {
    const wrap = document.createElement("div");
    wrap.className = "table-scroll";
    wrap.tabIndex = 0;
    wrap.setAttribute("role", "region");
    wrap.setAttribute("aria-label", caption);
    const table = document.createElement("table");
    table.append(node("caption", caption));
    const tr = table.createTHead().insertRow();
    columns.forEach((value) => {
      const th = node("th", value);
      th.scope = "col";
      tr.append(th);
    });
    const body = table.createTBody();
    rows.forEach((row) => {
      const tr = body.insertRow();
      row.forEach((value) => tr.append(node("td", String(value))));
    });
    wrap.append(table);
    return wrap;
  }
  function charts() {
    const tasks = Object.keys(overview.summary.tasks),
      methods = ["original", "augmented", "invariance", "constant"],
      names = ["Original-only", "Variant-aware", "Invariance-only", "Constant"];
    $("selector-chart").replaceChildren();
    const rows = [];
    methods.forEach((method, i) => {
      const values = tasks.map(
          (task) =>
            overview.summary.tasks[task].selectors[method].strict_tracking *
            100,
        ),
        mean = values.reduce((a, b) => a + b, 0) / values.length;
      rows.push([
        names[i],
        ...values.map((v) => v.toFixed(4) + "%"),
        mean.toFixed(4) + "%",
      ]);
      const row = document.createElement("div");
      row.className = "chart-row";
      const track = document.createElement("div");
      track.className = "bar-track";
      track.setAttribute("aria-hidden", "true");
      const bar = document.createElement("span");
      bar.className = "bar";
      bar.style.width = mean + "%";
      track.append(bar);
      row.append(
        node("span", names[i]),
        track,
        node("span", mean.toFixed(2) + "%"),
      );
      $("selector-chart").append(row);
    });
    $("selector-table").replaceChildren(
      exactTable(
        [
          "Selector",
          ...tasks.map((t) => t.replaceAll("_", " ")),
          "Equal task mean",
        ],
        rows,
        "Strict held-out tracking",
      ),
    );
    const execution = [];
    $("execution-chart").replaceChildren();
    overview.candidates.forEach((candidate) => {
      const counts = candidate.execution_counts,
        ok = counts.ok || 0,
        total = Object.values(counts).reduce((a, b) => a + b, 0),
        errors = total - ok;
      execution.push([candidate.call_id, candidate.task, ok, errors, total]);
      const row = document.createElement("div");
      row.className = "chart-row";
      const track = document.createElement("div");
      track.className = "bar-track";
      track.setAttribute("aria-hidden", "true");
      const yes = document.createElement("span"),
        no = document.createElement("span");
      yes.className = "bar";
      no.className = "bar error";
      yes.style.width = (100 * ok) / total + "%";
      no.style.width = (100 * errors) / total + "%";
      track.append(yes, no);
      row.append(
        node("span", candidate.call_id),
        track,
        node("span", `${ok} ok / ${errors} errors`),
      );
      $("execution-chart").append(row);
    });
    $("execution-table").replaceChildren(
      exactTable(
        ["Program", "Task", "Successful execution", "Program error", "Total"],
        execution,
        "All training and test program executions",
      ),
    );
    const states = [
      "both_stable",
      "model_only",
      "program_only",
      "both_change",
      "invalid",
    ];
    $("stability-table").replaceChildren(
      exactTable(
        ["Task", ...states.map((s) => labels[s])],
        tasks.map((task) => [
          task,
          ...states.map(
            (state) =>
              overview.summary.tasks[task].selectors.augmented.stability_counts[
                state
              ] || 0,
          ),
        ]),
        "Held-out original/variant observations across selected ties",
      ),
    );
  }
  function stopMotion() {
    clearTimeout(motionTimer);
    motionTimer = null;
    document.querySelector(".hero-diagram")?.classList.remove("playing");
    if ($("play")) $("play").textContent = "Play replay";
  }
  function nextMotion() {
    motionStep = (motionStep + 1) % 3;
    $("motion-step").textContent = [
      "The task answer remains Yes under the registered meaning-preserving variant.",
      "The saved target answers Yes to both wordings.",
      "The generated program answers Yes, then No. This is an observed mismatch, not an internal trace.",
    ][motionStep];
  }
  async function queueExport() {
    const items = [];
    for (const item of queue) {
      const data = await caseData(item.case_id),
        saved = data.reviews.find(
          (row) =>
            row.candidate_id === item.candidate_id &&
            row.variant_index === item.variant_index,
        );
      if (!saved) throw Error("Saved queue identity could not be resolved.");
      items.push({
        review: saved,
        disposition: item.disposition,
        note: item.note,
      });
    }
    return {
      schema: "counterexample-desk-triage-v1",
      study_sha256: overview.study_sha256,
      created_at: new Date().toISOString(),
      items,
    };
  }
  function bind() {
    ["search", "task-filter", "split-filter", "state-filter"].forEach(
      (id) =>
        ($(id).oninput = () => {
          shown = 20;
          renderCases();
        }),
    );
    $("more").onclick = () => {
      shown += 20;
      renderCases();
    };
    document.querySelectorAll("[data-variant]").forEach(
      (button) =>
        (button.onclick = () => {
          if (!current) return;
          variant = Number(button.dataset.variant);
          render();
        }),
    );
    $("inspect").onclick = focusComparison;
    $("queue-open").onclick = () => {
      $("queue-section").open = true;
      $("queue-section").scrollIntoView();
      $("note").focus();
    };
    $("save-open").onclick = () => {
      $("queue-section").open = true;
      renderNote();
      $("note").focus();
      $("note-form").scrollIntoView();
    };
    $("note").oninput = rememberDraft;
    $("disposition").onchange = rememberDraft;
    $("save-note").onclick = () => {
      const saved = active();
      if (!saved) return;
      const item = {
        case_id: saved.case_id,
        candidate_id: saved.candidate_id,
        variant_index: saved.variant_index,
        disposition: $("disposition").value,
        note: $("note").value,
      };
      const position = queue.findIndex(
        (row) => identity(row) === identity(item),
      );
      if (position < 0) queue.push(item);
      else queue[position] = item;
      persist();
      renderQueue();
    };
    $("clear-queue").onclick = () => {
      undo = structuredClone(queue);
      queue = [];
      persist();
      renderQueue();
    };
    $("undo").onclick = () => {
      if (!undo) return;
      queue = undo;
      undo = null;
      persist();
      renderQueue();
    };
    $("export-comparison").onclick = () => {
      const saved = active();
      if (saved)
        download(
          saved,
          `${saved.task}-${saved.candidate_id}-variant-${saved.variant_index}.json`,
        );
    };
    $("export-queue").onclick = async () => {
      try {
        download(await queueExport(), "counterexample-review-queue.json");
        $("queue-status").textContent =
          "Queue prepared for download. Verify it with triage.py before local replay.";
      } catch (error) {
        $("queue-status").textContent = error.message;
      }
    };
    $("export-markdown").onclick = async () => {
      try {
        const value = await queueExport();
        const content = [
          "# Personal counterexample reviews",
          `Study SHA256: ${value.study_sha256}`,
          "Personal notes do not change scientific results.",
          ...value.items.flatMap((item, i) => [
            `\n## ${i + 1}. ${item.review.case_id}`,
            `${item.review.candidate_id}, variant ${item.review.variant_index}, ${labels[item.review.behavioral_state]}`,
            `Disposition: ${item.disposition}`,
            item.note || "No note.",
            `Saved target: ${item.review.model_answers.map((v) => v || "Invalid").join(" / ")}; program: ${item.review.program_answers.map((v) => v || "Invalid").join(" / ")}`,
          ]),
        ].join("\n\n");
        download(content, "counterexample-review-queue.md", "text/markdown");
      } catch (error) {
        $("queue-status").textContent = error.message;
      }
    };
    $("copy-code").onclick = async () => {
      if (!current) return;
      try {
        const candidate = overview.candidates.find(
          (row) => row.call_id === candidateId,
        );
        await navigator.clipboard.writeText(candidate.code || "");
        $("copy-code").textContent = "Copied code";
      } catch {
        $("load-status").textContent =
          "Clipboard unavailable. Select and copy the code text directly.";
      }
    };
    $("retry").onclick = () => {
      if (overview && requested)
        loadCase(requested.id, requested.program, requested.v);
      else init();
    };
    $("theme").onclick = () => {
      document.body.classList.toggle("dark");
      $("theme").textContent = document.body.classList.contains("dark")
        ? "Light theme"
        : "Dark theme";
    };
    $("text-size").onclick = () => {
      const old = Number(
          getComputedStyle(document.documentElement).getPropertyValue(
            "--font-scale",
          ),
        ),
        next = old >= 2.5 ? 1 : Math.min(2.5, old + 0.5);
      if (window.adjSize) window.adjSize(next - old);
      else document.documentElement.style.setProperty("--font-scale", next);
      $("text-size").textContent = `Text ${Math.round(next * 100)}%`;
    };
    $("edit-open").onclick = () => {
      stopMotion();
      window.openEditor?.();
    };
    $("source-open").onclick = () => {
      stopMotion();
      window.openSourceEditor?.();
    };
    $("play").onclick = () => {
      if (motionTimer) {
        stopMotion();
        return;
      }
      if (matchMedia("(prefers-reduced-motion: reduce)").matches) {
        nextMotion();
        return;
      }
      document.querySelector(".hero-diagram").classList.add("playing");
      $("play").textContent = "Pause replay";
      nextMotion();
      motionTimer = setTimeout(stopMotion, 6000);
    };
    $("next-step").onclick = () => {
      stopMotion();
      nextMotion();
    };
    $("reset-motion").onclick = () => {
      stopMotion();
      motionStep = 2;
      nextMotion();
    };
    observer?.disconnect();
    observer = new IntersectionObserver((entries) => {
      if (!entries[0].isIntersecting) stopMotion();
    });
    observer.observe(document.querySelector(".hero-diagram"));
  }
  async function init() {
    bind();
    try {
      if (!overview) {
        [index, overview] = await Promise.all([
          fetchJSON("data/index.json"),
          fetchJSON("data/overview.json"),
        ]);
      }
      if (!initialized) {
        loadStorage();
        initialized = true;
      }
      renderCases();
      renderQueue();
      charts();
      const params = new URL(location.href).searchParams;
      await loadCase(
        params.get("case") || overview.opening.case_id,
        params.get("program") || overview.opening.candidate_id,
        Number(params.get("variant") || overview.opening.variant_index),
      );
    } catch (error) {
      $("load-status").textContent = error.message;
      $("retry").hidden = false;
    }
  }
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) stopMotion();
  });
  document.addEventListener("ui-content-restored", () => {
    stopMotion();
    init();
  });
  init();
})();
