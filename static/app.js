const $ = (id) => document.getElementById(id),
  esc = (v) =>
    String(v ?? "—").replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
const paths = {
  upload: "M12 16V3m-6 6 6-6 6 6M4 15v5h16v-5",
  download: "M12 3v13m-6-6 6 6 6-6M4 16v5h16v-5",
  companies: "M3 21h18M5 21V4h9v17m0-12h5v12M8 8h3m-3 4h3m-3 4h3",
  check: "M21 12a9 9 0 1 1-9-9 9 9 0 0 1 9 9M8 12l3 3 5-6",
  review: "M17 10a7 7 0 1 1-14 0 7 7 0 0 1 14 0m-2 5 6 6M10 6v4l2 1",
  layers: "m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5",
  star: "m12 2 3 6.4 7 1-5 5 1.2 7-6.2-3.3-6.2 3.3 1.2-7-5-5 7-1z",
  play: "M6 4v16l13-8z",
  close: "m6 6 12 12M6 18 18 6",
};
const icon = (k) =>
  `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[k]}"/></svg>`;
const pages = [
  "Sector explorer",
  "Top 100",
  "Watchlist",
  "Query lab",
  "Valuation lab",
  "Data sources",
  "Methodology",
  "Market",
];
let dailySector = true;
let config,
  page = "Market",
  sector = "Defence and aerospace",
  strategy = "strict",
  demo = false,
  search = "",
  generation = 0,
  requestId = 0,
  timer;
const main = $("main");
function setSize(large) {
  document.documentElement.classList.toggle("large", large);
  $("size").setAttribute("aria-pressed", large);
}
setSize(localStorage.getItem("large") === "true");
$("size").onclick = () => {
  setSize(!document.documentElement.classList.contains("large"));
  localStorage.setItem(
    "large",
    document.documentElement.classList.contains("large"),
  );
};
async function api(path, opts) {
  const r = await fetch(path, { cache: "no-store", ...opts });
  const d = await r.json();
  if (!r.ok)
    throw Error(
      d.detail?.errors
        ? [d.detail.message, ...d.detail.errors].join("\n")
        : typeof d.detail === "string"
          ? d.detail
          : "Request failed. Check the inputs and try again.",
    );
  return d;
}
const post = (path, data) =>
  api(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
function go(p) {
  page = p;
  search = "";
  $("detail").close();
  render();
  window.scrollTo(0, 0);
}
$("menu").onclick = () => {
  const open = $("nav").classList.toggle("open");
  $("menu").setAttribute("aria-expanded", open);
};
function nav() {
  $("nav").classList.remove("open");
  $("menu").setAttribute("aria-expanded", false);
  $("nav").innerHTML = ["Market", ...pages.slice(0, -1)]
    .map(
      (p) =>
        `<button class="${p === page ? "active" : ""}" ${p === page ? 'aria-current="page"' : ""}>${p}</button>`,
    )
    .join("");
  for (const b of $("nav").children) b.onclick = () => go(b.textContent);
}
const options = () =>
  Object.keys(config.sectors)
    .map((s) => `<option ${s === sector ? "selected" : ""}>${esc(s)}</option>`)
    .join("");
function selectors(all = false, lab = false) {
  return `<div class="filters ${all ? "short" : ""}">
 ${all ? "" : `<label>Industry<select id="sector">${options()}</select></label>`}
 <label>Strategy<select id="strategy">${["strict", "balanced", "emerging"].map((x) => `<option value="${x}" ${x === strategy ? "selected" : ""}>${x[0].toUpperCase() + x.slice(1)}</option>`).join("")}</select></label>
 ${
   lab
     ? ""
     : `<label>Dataset<select id="demo"><option value="false" ${!demo ? "selected" : ""}>Imported data</option><option value="true" ${demo ? "selected" : ""}>Fictional demo</option></select></label>
 <label>Search<input id="search" type="search" placeholder="Company or ISIN" value="${esc(search)}"></label>`
 }</div>`;
}
function bindSelectors() {
  if ($("sector"))
    $("sector").onchange = (e) => {
      sector = e.target.value;
      render();
    };
  $("strategy").onchange = (e) => {
    strategy = e.target.value;
    render();
  };
  if ($("demo"))
    $("demo").onchange = (e) => {
      demo = e.target.value === "true";
      search = "";
      render();
    };
  if ($("search"))
    $("search").oninput = (e) => {
      search = e.target.value;
      clearTimeout(timer);
      requestId++;
      timer = setTimeout(() => loadRanks(), 220);
    };
}
function error(e) {
  if ($("error")) $("error").textContent = e.message;
  else main.innerHTML = `<p role="alert">${esc(e.message)}</p>`;
}
function graphic() {
  const bars = [
    171, 158, 172, 141, 133, 110, 123, 147, 132, 99, 70, 78, 61, 38, 53, 27,
  ];
  return `<svg class="chart" viewBox="0 0 500 240" preserveAspectRatio="none" aria-hidden="true">
 <defs><pattern id="grid" width="40" height="40" patternUnits="userSpaceOnUse"><path d="M40 0H0V40" stroke="#91b6e6" opacity=".13" fill="none"/></pattern>
 <linearGradient id="fade"><stop stop-color="#111c2d"/><stop offset=".5" stop-color="#111c2d" stop-opacity="0"/></linearGradient></defs>
 <rect width="500" height="240" fill="url(#grid)"/>
 <path d="M0 210Q90 177 146 159T237 157T353 108T500 65" fill="none" stroke="#54e1bd" opacity=".55" stroke-width="2"/>
 ${bars
   .map((y, i) => {
     const x = 42 + i * 29,
       c = y > bars[i - 1] ? "#8499f5" : "#54e1bd",
       h = 14 + ((i * 7) % 23);
     return `<g fill="${c}"><path d="M${x} ${y - 10}v${h + 21}" stroke="${c}" stroke-width="2"/><rect x="${x - 7}" y="${y}" width="14" height="${h}" rx="2"/><rect x="${x - 7}" y="${229 - ((i * 11) % 42)}" width="14" height="60" opacity=".16"/></g>`;
   })
   .join("")}
 <rect width="500" height="240" fill="url(#fade)"/></svg>`;
}
function empty(saved, all) {
  if (search.trim())
    return '<section class="panel"><h2>No matching companies</h2><p>Try another name or ISIN, or clear the search.</p><button id="clear">Clear search</button></section>';
  if (saved)
    return `<section class="panel"><h2>Your watchlist is empty</h2><p>Select the star beside a company to save it in this dataset.</p><button id="browse">Browse all sectors</button></section>`;
  return `<section class="panel empty"><div><h2>${all ? "Start your research" : "No companies in this sector yet"}</h2>
 <p>Open Market for free daily prices. Import financial records to screen companies here or explore fictional rankings.</p>
 <div class="row"><button id="marketLink" class="primary">Open market</button><button id="try">${icon("play")}Explore demo</button><button id="browse">${all ? "Import CSV" : "View all sectors"}</button></div></div>${graphic()}</section>`;
}
function dashboard() {
  const all = page !== pages[0],
    saved = page === "Watchlist";
  main.innerHTML = `<div class="row title"><div><h1>${page}</h1><p>${saved ? "Your saved companies across industries." : all ? "Compare the highest-ranked candidates across industries." : "Screen Indian equities using sector-specific financial rules."}</p></div><div class="row"><button id="live">Live quotes</button><button id="import" class="primary">${icon("upload")}Import CSV</button></div></div>
 ${all ? "" : '<button id="dailySector">Switch to daily NSE prices</button>'}
 ${selectors(all)}<div id="rank" aria-live="polite">Loading research…</div>`;
  if ($("dailySector"))
    $("dailySector").onclick = () => {
      dailySector = true;
      render();
    };
  $("import").onclick = () => go("Data sources");
  $("live").onclick = () => {
    go("Data sources");
    $("isin").focus();
  };
  bindSelectors();
  loadRanks();
}
async function loadRanks(offset = 0) {
  const id = ++requestId,
    all = page !== pages[0],
    saved = page === "Watchlist",
    box = $("rank");
  const params = new URLSearchParams({
    sector: all ? "all" : sector,
    strategy,
    demo,
    search,
    saved,
    offset,
  });
  try {
    const d = await api("/api/rank?" + params);
    if (id !== requestId) return;
    const stats = [
      ["Companies", d.count, "companies", "#80afff"],
      ["Qualified", d.qualified, "check", "#54e1bd"],
      ["In review", d.count - d.qualified, "review", "#ffc379"],
      [
        "Industry models",
        Object.keys(config.sectors).length,
        "layers",
        "#b5a0ff",
      ],
    ];
    const watch = new Set(d.watched);
    const more = d.more;
    box.innerHTML = `${demo ? '<div class="notice">Fictional demo · All companies and prices are illustrative.</div>' : ""}
 <div class="stats">${stats.map(([k, v, i, c]) => `<div class="stat"><span class="tile" style="--tone:${c}">${icon(i)}</span><div><div class="label">${k}</div><div class="metric">${v}</div></div></div>`).join("")}</div>
 ${
   !d.count
     ? empty(saved, all)
     : `<p>${demo ? "Demo" : "Imported snapshots"} · Rankings are research priorities. Quotes do not change scores.</p>
 ${d.eligible.length ? `<section class="panel"><h2>Qualified candidates</h2>${table(d.eligible, watch)}</section>` : offset ? "" : '<section class="panel">No companies passed all required checks.</section>'}
 ${d.review.length ? `<section class="panel"><h2>Rejected or pending review</h2>${table(d.review, watch)}</section>` : ""}
 <div class="row">${offset ? '<button id="prev">Previous</button>' : ""}${more ? '<button id="next">Next</button>' : ""}</div>`
 }`;
    if ($("marketLink")) $("marketLink").onclick = () => go("Market");
    if ($("try"))
      $("try").onclick = () => {
        demo = true;
        render();
      };
    if ($("browse"))
      $("browse").onclick = () =>
        go(!all || saved ? "Top 100" : "Data sources");
    if ($("clear"))
      $("clear").onclick = () => {
        search = "";
        render();
      };
    const step = all ? 100 : 10;
    if ($("prev")) $("prev").onclick = () => loadRanks(offset - step);
    if ($("next")) $("next").onclick = () => loadRanks(offset + step);
    const records = [...d.eligible, ...d.review];
    for (const b of box.querySelectorAll("[data-stock]"))
      b.onclick = () =>
        showStock(records.find((r) => r.stock.isin === b.dataset.stock));
    for (const b of box.querySelectorAll(".star"))
      b.onclick = async () => {
        b.disabled = true;
        try {
          const r = await post("/api/watch", { isin: b.dataset.isin });
          b.setAttribute("aria-pressed", r.saved);
          if (saved && id === requestId)
            loadRanks(records.length === 1 ? 0 : offset);
        } catch (e) {
          box.insertAdjacentHTML(
            "afterbegin",
            `<div role="alert">${esc(e.message)}</div>`,
          );
        } finally {
          b.disabled = false;
        }
      };
  } catch (e) {
    if (id === requestId)
      box.innerHTML = `<p role="alert">${esc(e.message)}</p><button id="retry">Retry</button>`;
    if ($("retry")) $("retry").onclick = () => loadRanks();
  }
}
function table(rows, watch) {
  const labels = [
    "Company",
    "Sector",
    "Market cap (₹ cr)",
    "Score",
    "Coverage",
    "Status",
  ];
  return `<div class="tablewrap"><table class="records"><thead><tr>${labels.map((l) => `<th>${l}</th>`).join("")}</tr></thead><tbody>${rows
    .map((x) => {
      const s = x.stock;
      return `<tr><td><button class="star" aria-label="Watch ${esc(s.name)}" aria-pressed="${watch.has(s.isin)}" data-isin="${esc(s.isin)}">${icon("star")}</button><button class="company" data-stock="${esc(s.isin)}">${esc(s.name)}</button></td>${[s.sector, s.market_cap || "—", x.score, x.coverage + "%", x.status].map((v, i) => `<td data-label="${labels[i + 1]}" class="${i === 2 && x.eligible ? "good" : ""}">${esc(v)}</td>`).join("")}</tr>`;
    })
    .join("")}</tbody></table></div>`;
}
function sources() {
  main.innerHTML = `<h1>Data sources</h1><p>Open Market for free automatic NSE daily prices. CSV files are only needed for custom financial screening. Upstox is optional.</p>
 <div class="split"><section class="panel"><h2>Import financial records</h2>
 <p>Download the template and enter one company per row. Map external exports to its column names. Use UTF-8 CSV up to 10 MB.</p>
 <a class="action" href="/static/template.csv" download>${icon("download")}Download CSV template</a>
 <details><summary>Required fields and industry names</summary>
 <p>To import, provide <code>isin</code> (12 characters starting with IN), <code>name</code> and an exact <code>sector</code> from the list below. Leave unknown numbers blank.</p>
 <label>Sector name<select id="industry">${options()}</select></label><p id="fields"></p>
 <p>For qualification, include board (mainboard), source_url, as_of and fy_end (YYYY-MM-DD), market_cap, price, fair_value and five assessment scores from 0 to 100. Set reviewed to yes and risk_gate to clear only after checking the evidence.</p>
 <p>Use ₹ crore for amounts, ₹ per share for prices and EPS, and 25 for 25%. Enter four consecutive years of revenue, profit and EPS from y0 (oldest) to y3. Check Query lab for your strategy’s rules.</p>
 </details>
 <label><input type="file" id="csv" accept=".csv,text/csv" aria-label="Choose CSV"></label>
 <div id="preview" aria-live="polite"></div><div role="alert" id="error"></div>
 </section>
 <section class="panel"><h2>Upstox quotes</h2><p id="provider">Checking configuration…</p>
 <form id="lookup"><label>NSE equity ISIN<input id="isin" required pattern="[iI][nN][a-zA-Z0-9]{10}" maxlength="12" placeholder="12-character ISIN"></label>
 <div style="margin-top:1rem"><button class="primary" id="fetchQuote">Get latest price</button></div></form>
 <div id="quoteResult" aria-live="polite"></div>
 <p>Last traded prices may be delayed or from a previous session. Request again to refresh. Prices are separate from imported records.</p>
 <details id="setup"><summary>Connect Upstox</summary>
 <p>Obtain an <a href="https://upstox.com/developer/api-documentation/authentication/" target="_blank" rel="noopener">Upstox access token</a>. Stop the current server, then run these commands from this folder in macOS Terminal (zsh). Enter the token at the hidden prompt.</p>
 <pre>read -rs 'UPSTOX_ACCESS_TOKEN?Token: '
export UPSTOX_ACCESS_TOKEN
./run.sh</pre>
 <p>Keep your token private. Repeat when it expires. This enables read-only requests on demand.</p></details>
 </section></div>`;
  const fields = $("fields"),
    industry = $("industry");
  industry.onchange = () =>
    (fields.textContent =
      "Default industry metrics · " +
      config.profiles[industry.value].join(", "));
  industry.onchange();
  const provider = $("provider"),
    setup = $("setup");
  api("/api/provider/status")
    .then((d) => {
      provider.textContent = d.upstox_configured
        ? "Token configured · Request a quote to check access."
        : "No token configured. Follow the setup steps below.";
      setup.open = !d.upstox_configured;
    })
    .catch((e) => (provider.textContent = e.message));
  const input = $("csv"),
    preview = $("preview"),
    err = $("error");
  input.onchange = async () => {
    const file = input.files[0];
    preview.textContent = err.textContent = "";
    if (!file) return;
    try {
      if (file.size > 10000000) throw Error("CSV exceeds 10 MB");
      preview.textContent = "Checking records…";
      const d = await api("/api/import?preview=true", {
        method: "POST",
        body: file,
      });
      if (input.files[0] !== file) return;
      preview.innerHTML = `<h3>${d.total} records · ${d.total - d.replacements} new · ${d.replacements} replacements</h3>
 <p>Preview of the first ${d.sample.length} rows</p>${d.sample.map((r) => `<p><b>${esc(r.name)}</b> · ${esc(r.isin)} · ${esc(r.sector)} ${r.replace ? "(replace)" : ""}</p>`).join("")}
 ${d.replacements ? '<div class="notice">Existing rows with matching ISINs will be replaced in full, including blank fields. Back up alpha.db before continuing.</div>' : ""}
 <button id="upload" class="primary">Import ${d.total} records</button>`;
      const upload = $("upload");
      upload.onclick = async () => {
        input.disabled = upload.disabled = true;
        err.textContent = "";
        try {
          const result = await api("/api/import", {
            method: "POST",
            body: file,
          });
          input.value = "";
          preview.innerHTML = `<p class="good">Imported ${result.imported} records.</p><button id="view">View imported data</button>`;
          preview.querySelector("button").onclick = () => {
            demo = false;
            go("Top 100");
          };
        } catch (e) {
          err.textContent = e.message;
        } finally {
          input.disabled = upload.disabled = false;
        }
      };
    } catch (e) {
      if (input.files[0] === file) {
        preview.textContent = "";
        err.textContent = e.message;
      }
    }
  };
  const isin = $("isin"),
    out = $("quoteResult"),
    btn = $("fetchQuote");
  $("lookup").onsubmit = (e) => {
    e.preventDefault();
    fetchQuote(isin.value, btn, out);
  };
}
async function fetchQuote(isin, btn, out) {
  btn.disabled = true;
  out.textContent = "Requesting price…";
  try {
    const q = await api("/api/quote/" + encodeURIComponent(isin));
    const price = (v) =>
      Number(v).toLocaleString("en-IN", { style: "currency", currency: "INR" });
    out.innerHTML = `<b>${esc(q.symbol)} · ${esc(q.isin)}</b><div class="metric">${price(q.price)}</div>
 <small>${q.previous_close != null ? "Previous close " + price(q.previous_close) + " · " : ""}Retrieved ${new Date(q.retrieved).toLocaleString()}</small>`;
  } catch (e) {
    out.textContent = e.message;
  } finally {
    btn.disabled = false;
  }
}

async function render() {
  clearTimeout(timer);
  const gen = ++generation;
  requestId++;
  nav();
  const m = main;
  try {
    if (page === "Market" || (page === pages[0] && dailySector))
      return marketView(gen);
    if (pages.slice(0, 3).includes(page)) return dashboard();
    if (page === "Data sources") return sources();
    if (page === "Query lab") {
      m.innerHTML = `<h1>Query lab</h1><p>Change sector rules and save them locally. Strict annual checks and the default market-cap mandate remain mandatory.</p>${selectors(false, true)}<div class="panel"><label>Screening expression (AND clauses)</label><textarea id="query"></textarea><div class="row"><button class="primary" id="save">Validate & save</button><button id="reset">Restore default</button><span id="error"></span></div><p>Supported fields: ${config.fields.map(esc).join(", ")}</p><p>Operators: &gt;, &gt;=, &lt;, &lt;=, =, !=. Internal fields are not necessarily supported by Screener.in.</p></div>`;
      bindSelectors();
      const d = await api(
        `/api/query?sector=${encodeURIComponent(sector)}&strategy=${strategy}`,
      );
      if (gen !== generation) return;
      $("query").value = d.query;
      $("reset").onclick = () => ($("query").value = d.default);
      $("save").onclick = async () => {
        try {
          await post("/api/query", {
            sector,
            strategy,
            query: $("query").value,
          });
          if (gen !== generation) return;
          $("error").textContent = "Saved successfully.";
        } catch (e) {
          if (gen === generation) error(e);
        }
      };
    } else if (page === "Valuation lab") {
      m.innerHTML = `<h1>Valuation lab</h1><p>Profit and exit-multiple scenario model; excludes dividends, taxes and costs. Not a DCF or target price.</p><div class="panel grid">${[
        ["pat", "Net profit (₹ crore)", 150],
        ["shares", "Diluted shares (crore)", 10],
        ["price", "Current price (₹)", 375],
        ["growth", "Profit CAGR (%)", 25],
        ["exit_pe", "Exit P/E", 20],
        ["dilution", "Annual dilution (%)", 1],
        ["years", "Years", 10],
      ]
        .map(
          ([id, n, v]) =>
            `<div class="field"><label for="${id}">${n}</label><input id="${id}" type="number" step="any" value="${v}"></div>`,
        )
        .join(
          "",
        )}</div><button class="primary" id="calculate">Calculate scenario</button><div id="scenario" class="panel"></div><div id="error"></div>`;
      $("calculate").onclick = async () => {
        try {
          $("error").textContent = $("scenario").textContent = "";
          if ([...m.querySelectorAll("input")].some((el) => !el.value))
            throw Error("Fill in every field");
          const p = Object.fromEntries(
            [
              "pat",
              "shares",
              "price",
              "growth",
              "exit_pe",
              "dilution",
              "years",
            ].map((k) => [k, Number($(k).value)]),
          );
          const d = await post("/api/scenario", p);
          if (gen !== generation) return;
          $("scenario").innerHTML = `<div class="grid">${Object.entries(d)
            .map(
              ([k, v]) =>
                `<div><div class="label">${esc(k.replaceAll("_", " "))}</div><div class="metric">${Number(v).toFixed(2)}</div></div>`,
            )
            .join("")}</div>`;
        } catch (e) {
          if (gen === generation) error(e);
        }
      };
      $("calculate").click();
    } else {
      m.innerHTML = `<h1>Research methodology</h1><div class="panel"><h2>Scoring framework</h2>${Object.entries(
        config.weights,
      )
        .map(
          ([k, v]) =>
            `<p>${esc(k)} · ${v} points</p><div class="bar"><i style="width:${(v / 15) * 100}%"></i></div>`,
        )
        .join(
          "",
        )}</div><div class="panel"><h2>Research gates</h2><p>Market cap ₹1,000–10,000 crore. Strict conventional businesses require three separate annual revenue, profit and EPS growth rates above 25%. Financial and cyclical industries use alternative profiles. Missing data prevents qualification. Governance rejection overrides score. For specialist profiles without a growth rule, scores and coverage are scaled from 85 applicable points to 100.</p><h2>Implementation boundaries</h2><p>This first release uses manually supplied operational metrics, fair values and qualitative assessments. Full forensic formula coverage, automatic document research, automatic statement imports, comprehensive historical backtests and specialist intrinsic valuation models are not yet implemented.</p></div>`;
    }
  } catch (e) {
    if (gen === generation) error(e);
  }
}
function showStock(x) {
  if (!x) return;
  const s = x.stock;
  $("detail").innerHTML =
    `<div class="row"><div class="label">Company research record</div><button id="dismiss" aria-label="Close">${icon("close")}</button></div><h2>${esc(s.name)}</h2><p>${esc(s.sector)} · ${esc(s.isin)} · as of ${esc(s.as_of)} · FY ${esc(s.fy_end)}</p><p>Source: ${esc(s.source_url)} · Review: ${esc(s.reviewed)} · Risk gate: ${esc(s.risk_gate)}</p><p>Snapshot price ₹${esc(s.price || "—")} · Fair value ₹${esc(s.fair_value || "—")}</p>${demo ? "" : '<button id="quote">Get latest NSE price</button><div id="quoteResult" aria-live="polite"></div>'}<h2>Score breakdown</h2>${x.applicable === 85 ? "<p>Scaled from 85 points. Growth is outside this profile.</p>" : ""}<div class="grid">${Object.entries(
      x.subscores,
    )
      .map(
        ([k, v]) =>
          `<div><small>${esc(k)}</small><div class="metric">${v ?? "—"}/${config.weights[k]}</div></div>`,
      )
      .join(
        "",
      )}</div><h2>Basic forensic metrics</h2><p>Non-financial businesses only. Missing inputs are not treated as safe; these ratios do not prove fraud.</p><div class="grid">${Object.entries(
      x.forensics || {},
    )
      .map(
        ([k, v]) =>
          `<div><small>${esc(k)}</small><div class="metric">${v == null ? "—" : v.toFixed(2)}</div></div>`,
      )
      .join(
        "",
      )}</div><h2>Rule audit</h2><div class="tablewrap"><table><tr><th>Metric</th><th>Condition</th><th>Actual</th><th>Result</th></tr>${x.checks.map((c) => `<tr><td>${esc(c.field)}</td><td>${esc(c.op)} ${c.target}</td><td>${c.actual == null ? "—" : Number(c.actual).toFixed(2)}</td><td class="${c.status === "pass" ? "good" : "bad"}">${c.status}</td></tr>`).join("")}</table></div>`;
  $("dismiss").onclick = () => $("detail").close();
  if ($("quote"))
    $("quote").onclick = () => fetchQuote(s.isin, $("quote"), $("quoteResult"));
  $("detail").showModal();
  $("detail").scrollTop = 0;
}
(async () => {
  try {
    config = await api("/api/config");
    render();
  } catch (e) {
    $("main").textContent = e.message;
  }
})();
