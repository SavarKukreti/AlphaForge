function marketView(gen) {
  const explorer = page === "Sector explorer";
  main.innerHTML = `<div class="row title"><div><h1>${explorer ? "Sector explorer" : "NSE market"}</h1>
  <p>Daily closing prices · NSE EQ series · Indian rupees</p></div>
  <div class="row">${explorer ? '<button id="financial">Financial screens & demo</button>' : '<button id="explore">Sector explorer</button>'}<button id="refreshMarket" class="primary">Check for updates</button></div></div>
  <div id="marketStatus" aria-live="polite">Fetching the latest daily report…</div>
  <div id="marketWarning" role="alert"></div>
  <div id="marketContent" hidden>
    <div class="stats" id="breadth"></div>
    ${explorer ? '<div id="leaders" class="row"></div>' : ""}
    <div class="filters">
    <label>Search symbol<input id="ticker" type="search" placeholder="RELIANCE, TCS, INFY…"></label>
    <label>Industry<select id="group"></select></label>
    <label>Show<select id="scope"><option>All symbols</option><option>Starred</option><option>Advances</option><option>Declines</option></select></label>
    <label>Sort by<select id="order"><option>Highest volume</option><option>Biggest rise</option><option>Biggest fall</option><option>Symbol A–Z</option><option>Highest close</option></select></label>
    </div>
    <details class="panel" ${explorer ? "open" : ""}><summary>Price, volume and daily change filters</summary>
    <div class="grid">
    <label>Minimum price (₹)<input type="number" min="0" id="minPrice" step="any"></label>
    <label>Maximum price (₹)<input type="number" min="0" id="maxPrice" step="any"></label>
    <label>Minimum volume<input type="number" min="0" id="minVolume"></label>
    <label>Minimum change (%)<input type="number" id="minChange" step="any"></label>
    <label>Maximum change (%)<input type="number" id="maxChange" step="any"></label></div></details>
    <section class="panel">
    <div class="row"><h2>Stock analyst</h2><span id="matchCount" class="good"></span><span class="spacer"></span><button id="resetMarket">Clear filters</button></div>
    <label>Research question<input id="ask" maxlength="1200" placeholder="Find the five most traded stocks below ₹500 and compare their daily moves"></label>
    <div class="row" style="margin-top:1rem"><button id="saveChat" class="primary">Save for chat</button><button id="ai">Ask OpenAI</button><button id="starMatches">Star matches</button></div>
    <div id="analysisOutput" aria-live="polite"></div>
    <small>Save for chat keeps the latest selection and question locally. In this project chat, say “Analyze my saved screen”.</small>
    <details id="aiSetup"><summary>OpenAI setup and cost</summary>
    <p id="aiStatus"></p><p>Ask OpenAI makes up to two separately billed API calls. It sends your question, industry labels, summary and up to 30 matching rows to OpenAI. All selected symbols are filtered locally. Saving alone sends nothing.</p>
    <p>To enable this option, stop AlphaForge and run these commands in this folder in macOS Terminal. Enter your <a href="https://platform.openai.com/api-keys" target="_blank" rel="noopener">API key</a> only at the hidden prompt.</p>
    <pre>read -rs 'OPENAI_API_KEY?Key: '
export OPENAI_API_KEY
./run.sh</pre></details></section>
    <section class="panel" id="quotes"></section>
  </div>
  <p>Source · <a href="https://github.com/SandeepMandhan/ekdost-nse-data" target="_blank" rel="noopener">EkDost’s public NSE report mirror</a>. Prices may be delayed. Industry labels are available for a subset of symbols. Stars here are saved in this browser.</p>
  <small>Daily prices do not include the audited financials and assessments needed for financial screens or Top 100.</small>`;
  const btn = $("refreshMarket"),
    status = $("marketStatus"),
    warn = $("marketWarning");
  const ticker = $("ticker"),
    group = $("group"),
    scope = $("scope"),
    order = $("order");
  if (explorer)
    $("financial").onclick = () => {
      dailySector = false;
      render();
    };
  else
    $("explore").onclick = () => {
      dailySector = true;
      go("Sector explorer");
    };
  const limits = [
    "minPrice",
    "maxPrice",
    "minVolume",
    "minChange",
    "maxChange",
  ].map($);
  let matches = [],
    aiSymbols = null,
    revision = 0;
  const output = $("analysisOutput"),
    ask = $("ask"),
    ai = $("ai"),
    save = $("saveChat"),
    setup = $("aiSetup"),
    aiStatus = $("aiStatus");
  let ready = false;
  api("/api/analysis/status")
    .then((d) => {
      ready = d.configured;
      aiStatus.textContent = ready
        ? "Configured · " + d.model
        : "No API key configured. Save for chat works without a key.";
      ai.textContent = ready ? "Ask OpenAI · paid" : "Set up OpenAI";
    })
    .catch((e) => (aiStatus.textContent = e.message));
  const pins = new Set(JSON.parse(localStorage.getItem("marketPins") || "[]"));
  let rows = [],
    day = "",
    offset = 0,
    pending = false;
  const fmt = new Intl.NumberFormat("en-IN", {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
  function draw() {
    const term = ticker.value.trim().toUpperCase();
    const [min, max, volume, lo, hi] = limits.map((el) =>
      el.value === "" ? null : Number(el.value),
    );
    const filtered = rows.filter(
      (r) =>
        (aiSymbols === null || aiSymbols.has(r.symbol)) &&
        (min === null || r.close >= min) &&
        (max === null || r.close <= max) &&
        (volume === null || r.volume >= volume) &&
        (lo === null || (r.change !== null && r.change >= lo)) &&
        (hi === null || (r.change !== null && r.change <= hi)) &&
        r.symbol.includes(term) &&
        (!group.value || (r.industry || "Unclassified") === group.value) &&
        [true, pins.has(r.symbol), r.change > 0, r.change < 0][
          scope.selectedIndex
        ],
    );
    filtered.sort(
      [
        (a, b) => b.volume - a.volume,
        (a, b) => (b.change ?? -Infinity) - (a.change ?? -Infinity),
        (a, b) => (a.change ?? Infinity) - (b.change ?? Infinity),
        (a, b) => a.symbol.localeCompare(b.symbol),
        (a, b) => b.close - a.close,
      ][order.selectedIndex],
    );
    matches = filtered;
    $("matchCount").textContent =
      matches.length.toLocaleString("en-IN") +
      " matches" +
      (aiSymbols ? " · AI filter active" : "");
    if (offset >= filtered.length) offset = 0;
    const shown = filtered.slice(offset, offset + 30);
    const labels = [
      "Symbol",
      "Industry",
      "Close (₹)",
      "Change",
      "Open",
      "High",
      "Low",
      "Volume",
    ];
    $("quotes").innerHTML =
      `<div class="row"><h2>${filtered.length.toLocaleString("en-IN")} symbols</h2><span class="spacer"></span>
    ${filtered.length > 30 ? `<small>${offset + 1}–${offset + shown.length} of ${filtered.length}</small><button id="backMarket" ${offset ? "" : "disabled"}>Previous</button><button id="moreMarket" ${offset + 30 < filtered.length ? "" : "disabled"}>Next</button>` : ""}</div>
    ${
      !shown.length
        ? "<p>No matches. Check the filters or star a symbol in All symbols.</p>"
        : `<div class="tablewrap"><table class="records market"><thead><tr>${labels.map((l) => `<th>${l}</th>`).join("")}</tr></thead>
    <tbody>${shown
      .map(
        (
          r,
        ) => `<tr><td><button class="star" aria-label="Star ${esc(r.symbol)}" aria-pressed="${pins.has(r.symbol)}" data-symbol="${esc(r.symbol)}">${icon("star")}</button><b>${esc(r.symbol)}</b></td>
    ${[r.industry || "—", fmt.format(r.close), r.change == null ? "—" : (r.change > 0 ? "+" : "") + fmt.format(r.change) + "%", ...["open", "high", "low"].map((k) => fmt.format(r[k])), r.volume.toLocaleString("en-IN")].map((v, i) => `<td data-label="${labels[i + 1]}" class="${i === 2 ? (r.change > 0 ? "good" : r.change < 0 ? "bad" : "") : ""}">${esc(v)}</td>`).join("")}</tr>`,
      )
      .join("")}</tbody></table></div>`
    }`;
    if ($("backMarket"))
      $("backMarket").onclick = () => {
        offset -= 30;
        draw();
      };
    if ($("moreMarket"))
      $("moreMarket").onclick = () => {
        offset += 30;
        draw();
      };
    for (const b of $("quotes").querySelectorAll(".star"))
      b.onclick = () => {
        const symbol = b.dataset.symbol;
        if (pins.has(symbol)) pins.delete(symbol);
        else pins.add(symbol);
        localStorage.setItem("marketPins", JSON.stringify([...pins]));
        if (scope.selectedIndex === 1) draw();
        else b.setAttribute("aria-pressed", pins.has(symbol));
      };
  }
  function clearAnalysis() {
    revision++;
    aiSymbols = null;
    output.textContent = "";
  }
  $("resetMarket").onclick = () => {
    for (const el of [ticker, ...limits]) el.value = "";
    group.selectedIndex = scope.selectedIndex = order.selectedIndex = 0;
    clearAnalysis();
    offset = 0;
    draw();
  };
  $("starMatches").onclick = () => {
    if (!matches.length) return;
    if (
      matches.length > 1 &&
      !confirm("Star all " + matches.length + " matches in this browser?")
    )
      return;
    matches.forEach((r) => pins.add(r.symbol));
    localStorage.setItem("marketPins", JSON.stringify([...pins]));
    draw();
  };
  async function analyze(use_ai) {
    if (use_ai && !ready) {
      setup.open = true;
      setup.scrollIntoView({ block: "nearest" });
      return;
    }
    if (!matches.length) {
      output.textContent = "No matches. Widen the filters.";
      return;
    }
    if (use_ai && !ask.value.trim()) {
      ask.focus();
      return;
    }
    const rev = ++revision;
    save.disabled = ai.disabled = true;
    output.textContent = use_ai
      ? "Analyzing the selection…"
      : "Saving locally…";
    try {
      const filters = {
        ticker: ticker.value,
        industry: group.value,
        scope: scope.value,
        order: order.value,
        ...Object.fromEntries(limits.map((el) => [el.id, el.value])),
      };
      const d = await post("/api/analysis", {
        day,
        filters,
        symbols: matches.map((r) => r.symbol),
        question: ask.value,
        use_ai,
      });
      if (rev !== revision || gen !== generation) return;
      const s = d.summary;
      output.textContent =
        (use_ai ? d.answer : "Saved for this project chat · " + d.day) +
        "\n" +
        s.count +
        " symbols · " +
        s.advances +
        " up · " +
        s.declines +
        " down · Median change " +
        (s.median_change == null ? "—" : s.median_change + "%");
      if (use_ai) {
        const plan = document.createElement("details");
        plan.innerHTML = "<summary>Applied AI filters</summary><pre></pre>";
        plan.querySelector("pre").textContent = JSON.stringify(d.plan, null, 2);
        output.append(plan);
        const apply = document.createElement("button");
        apply.textContent = "Show " + s.count + " matches";
        apply.onclick = () => {
          aiSymbols = new Set(d.symbols);
          offset = 0;
          draw();
          apply.remove();
        };
        if (s.count) output.append(apply);
      }
    } catch (e) {
      if (rev === revision) output.textContent = e.message;
    } finally {
      save.disabled = ai.disabled = false;
    }
  }
  save.onclick = () => analyze(false);
  ai.onclick = () => analyze(true);
  for (const el of [ticker, group, scope, order, ...limits])
    el.oninput = () => {
      clearAnalysis();
      offset = 0;
      draw();
    };
  async function update(force = false) {
    if (gen !== generation || pending) return;
    clearTimeout(timer);
    pending = true;
    btn.disabled = true;
    let wait = 60000;
    try {
      const d = await (force
        ? post("/api/market/refresh", {})
        : api("/api/market?known=" + day));
      if (gen !== generation) return;
      if (d.updating || (!d.day && !d.error)) wait = 1800;
      status.textContent = d.day
        ? `Trading date · ${d.day}  |  Last checked ${new Date(d.checked).toLocaleString()}  ·  ${d.updating ? "Checking…" : "Automatic hourly checks"}`
        : d.error
          ? "No cached report available."
          : "Fetching the latest daily report…";
      warn.textContent = d.error
        ? (day || d.day ? "Showing cached prices. " : "") + d.error
        : "";
      if (d.rows) {
        if (day && d.day !== day) clearAnalysis();
        rows = d.rows;
        day = d.day;
        const old = group.value;
        const industries = [
          ...new Set(rows.map((r) => r.industry || "Unclassified")),
        ].sort();
        group.innerHTML =
          '<option value="">All industries</option>' +
          industries.map((g) => `<option>${esc(g)}</option>`).join("");
        if (industries.includes(old)) group.value = old;
        if (explorer) {
          const groups = industries
            .filter((g) => g !== "Unclassified")
            .map((name) => {
              const values = rows
                .filter((r) => r.industry === name && r.change !== null)
                .map((r) => r.change);
              return {
                name,
                count: values.length,
                avg: values.reduce((a, b) => a + b, 0) / values.length,
              };
            })
            .filter((g) => g.count >= 5)
            .sort((a, b) => b.avg - a.avg);
          $("leaders").innerHTML =
            "<small>Leading groups · mean daily change (5+ symbols)</small>" +
            groups
              .slice(0, 3)
              .map(
                (g) =>
                  `<button data-group="${esc(g.name)}">${esc(g.name)} · ${fmt.format(g.avg)}%</button>`,
              )
              .join("");
          for (const b of $("leaders").querySelectorAll("button"))
            b.onclick = () => {
              group.value = b.dataset.group;
              group.oninput();
            };
        }
        const stats = [
          ["Symbols", rows.length, "companies", "#80afff"],
          [
            "Advances",
            rows.filter((r) => r.change > 0).length,
            "check",
            "#54e1bd",
          ],
          [
            "Declines",
            rows.filter((r) => r.change < 0).length,
            "review",
            "#ffacac",
          ],
          [
            "Unchanged",
            rows.filter((r) => r.change === 0).length,
            "layers",
            "#b5a0ff",
          ],
        ];
        $("breadth").innerHTML = stats
          .map(
            ([label, n, i, c]) =>
              `<div class="stat"><span class="tile" style="--tone:${c}">${icon(i)}</span><div><div class="label">${label}</div><div class="metric">${n.toLocaleString("en-IN")}</div></div></div>`,
          )
          .join("");
        $("marketContent").hidden = false;
        draw();
      }
    } catch (e) {
      warn.textContent = "Unable to check the local server. " + e.message;
    } finally {
      btn.disabled = false;
      pending = false;
      if (gen === generation) timer = setTimeout(update, wait);
    }
  }
  btn.onclick = () => update(true);
  update();
}
