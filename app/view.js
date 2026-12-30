const paths = {
  search: "M16 16l5 5 M18 10a8 8 0 1 1-16 0 8 8 0 1 1 16 0",
  save: "M6 3h12v18l-6-4-6 4Z",
  compare: "M3 5h7v14H3z M14 5h7v14h-7z",
  info: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 16v-5h-1m1-4v.3",
  star: "M12 2l3 6.6 7 .9-5 5 1.2 7-6.2-3.4-6.2 3.4 1.2-7-5-5 7-.9z",
  fork: "M7 7v2q0 2 5 3 5-1 5-3V7m-5 5v5 M9 5a2 2 0 1 1-4 0 2 2 0 1 1 4 0M19 5a2 2 0 1 1-4 0 2 2 0 1 1 4 0M14 19a2 2 0 1 1-4 0 2 2 0 1 1 4 0",
  down: "M6 9l6 6 6-6",
  arrow: "M4 12h16m-6-6 6 6-6 6",
  out: "M6 18 18 6H7m11 0v11",
  filter: "M3 7h3m4 0h11M3 17h11m4 0h3M6 5h4v4H6zM14 15h4v4h-4z",
  export: "M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5",
  clock: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M12 6v6l4 2",
  compass: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M16 8l-3 5-5 3 3-5z",
  close: "M5 5l14 14M5 19 19 5",
};
const icon = (k, n = 17) =>
  `<svg width="${n}" height="${n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${paths[k]}"/></svg>`;
const esc = (v) =>
  String(v ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
const pct = (x) => Math.round(100 * x);
// Seeded landscape makes the illustration stable across updates.
function landscape() {
  let seed = 37;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  function ridge(points, color, trees = 0) {
    let d = "",
      forest = "";
    for (let i = 1; i < points.length; i++) {
      const [a, b] = points[i - 1],
        [x, y] = points[i];
      for (let t = a; t < x; t += 2) {
        const h =
          b +
          ((y - b) * (t - a)) / (x - a) +
          rand() * 4 +
          Math.sin(t * 0.24) * 1.6 +
          Math.cos(t * 0.09) * 2;
        d += `${t},${h.toFixed(1)} `;
        if (trees && rand() > 0.5) {
          let size = trees * (0.16 + rand() ** 3) * (t / 690);
          forest += `<use href="#pine" transform="translate(${t} ${h + 3}) scale(${size / 60})"/>`;
        }
      }
    }
    return `<g fill="${color}"><polygon points="${d} 710,270 0,270"/>${forest}</g>`;
  }
  return `<svg class="scene" aria-hidden="true" viewBox="0 0 700 260" preserveAspectRatio="xMaxYMax meet">
 <defs><path id="pine" d="M0-62L-6-40-3-42-10-29-6-31-14-15-8-18-17-3H-2V2H2V-3H16L9-17L14-15L5-32L10-29L3-42L6-40Z"/>
 <linearGradient id="fade"><stop stop-color="#f4f1e5"/><stop offset=".45" stop-color="#f4f1e5" stop-opacity="0"/></linearGradient>
 <filter id="grain"><feTurbulence baseFrequency=".5" numOctaves="3" stitchTiles="stitch"/></filter></defs>
 <circle cx="483" cy="114" r="78" fill="#fa874d"/>
 <path stroke="#f4f1e5" stroke-width="4" d="M377 92h88m-44-9h-87m175 22h120m-89 7h80"/>
 ${ridge(
   [
     [0, 205],
     [200, 158],
     [253, 120],
     [302, 141],
     [353, 97],
     [401, 150],
     [500, 142],
     [535, 118],
     [620, 80],
     [709, 130],
   ],
   "#c7cbb5",
 )}
 ${ridge(
   [
     [0, 210],
     [229, 191],
     [314, 140],
     [355, 151],
     [418, 102],
     [455, 79],
     [482, 48],
     [509, 75],
     [524, 81],
     [562, 121],
     [584, 115],
     [653, 147],
     [710, 120],
   ],
   "#73938a",
 )}
 <path fill="#365f58" d="M482 47l28 27 15 7 40 40 20-7 80 47-91 31-68-75 15 9-24-38 2 21-18-30-17 18Z"/>
 <path fill="#faf3dc" d="M417 104l38-28 27-30 28 28 15 6 22 26-37-20 5 10-25-24-7 8-2-14-27 37 7-20-18 17 2-8Z"/>
 ${ridge(
   [
     [0, 239],
     [220, 170],
     [277, 156],
     [328, 167],
     [365, 150],
     [401, 176],
     [498, 157],
     [578, 184],
     [710, 125],
   ],
   "#52796b",
   24,
 )}
 ${ridge(
   [
     [0, 210],
     [220, 221],
     [290, 198],
     [350, 189],
     [438, 209],
     [557, 163],
     [600, 154],
     [710, 128],
   ],
   "#224d45",
   48,
 )}
 ${ridge(
   [
     [0, 221],
     [242, 224],
     [309, 209],
     [401, 220],
     [515, 232],
     [622, 201],
     [710, 181],
   ],
   "#103830",
   85,
 )}
 <g fill="#103830"><use href="#pine" transform="translate(649 210) scale(1.95)"/><use href="#pine" transform="translate(680 210) scale(2.7)"/></g>
 <path fill="none" stroke="#153b34" stroke-width="2" d="M326 65q8-3 14 4 3-8 11-9m-45 24q5-3 10 2 2-6 8-6m40-35q5-3 10 2 2-6 8-6"/>
 <rect width="700" height="260" filter="url(#grain)" opacity=".085"/><rect width="700" height="260" fill="url(#fade)"/>
 </svg>`;
}
const scenery = landscape();
export default function ({ parentElement, data, setTriggerValue }) {
  const root = parentElement.querySelector("#scout");
  if (!root || !data) return;
  const { report, example, error, weights } = data;
  const read = () => {
    try {
      return JSON.parse(localStorage.getItem("scout.saved.v1")) || [];
    } catch {
      return [];
    }
  };
  const s = (root.state ??= {
    saved: read(),
    chosen: [],
    page: "Discover",
    limit: 5,
    sort: "Best match",
    text: example ? "" : report.query,
    language: "",
    stars: 10,
    days: 730,
  });
  if (s.version !== data.version) {
    s.version = data.version;
    s.busy = false;
    if (!error) {
      s.chosen = [];
      s.page = "Discover";
      s.limit = 5;
      s.sort = "Best match";
      s.detail = null;
    }
  }
  const id = (x) => x.repo.full_name;
  const has = (list, x) => list.some((y) => id(y) === id(x));
  const link = (x) =>
    `<a target="_blank" rel="noopener noreferrer" href="https://github.com/${encodeURI(id(x))}">${esc(id(x))} ${icon("out")}</a>`;
  const button = (action, label, cls = "", title = "") =>
    `<button type="button" data-act="${action}" class="${cls}" ${title ? 'aria-label="' + title + '" title="' + title + '"' : ""}>${label}</button>`;
  const select = (k, values, label) =>
    `<select aria-label="${label}" data-field="${k}">${values
      .map((v) => {
        let [val, name] = Array.isArray(v) ? v : [v, v];
        return `<option value="${val}" ${s[k] === val ? "selected" : ""}>${name}</option>`;
      })
      .join("")}</select>`;
  const stats = (r) =>
    `<div class="meta"><span><i style="background:${{ Go: "#00a8c5", TypeScript: "#3178c6", Python: "#3572a5", Rust: "#ad5940", JavaScript: "#e9c532" }[r.language] || "#9984c3"}"></i>${esc(r.language || "Other")}</span><span>${icon("star", 15)} ${r.stars.toLocaleString("en-US")}</span><span>${icon("fork", 15)} ${r.forks.toLocaleString("en-US")}</span><span>${icon("clock", 15)} Pushed ${esc(r.pushed_at.slice(0, 10))}</span></div>`;
  function card(x, i) {
    let r = x.repo,
      b = x.score,
      open = s.detail === id(x),
      saved = has(s.saved, x),
      chosen = has(s.chosen, x);
    return `<article><div class="rank">${String(x.rank).padStart(2, "0")}</div>
   <div class="body">${x.task ? `<div class="origin">Search · ${esc(x.task)}</div>` : ""}<h3>${link(x)}</h3><p>${esc(r.description || "No description provided.")}</p>
   <div class="chips">${b.matched_terms.map((w) => `<span>${esc(w)}</span>`).join("")}</div>${stats(r)}</div>
   <div class="side"><div class="score"><strong>${pct(b.final)}</strong>/100</div>
   ${button("why:" + i, "Why this score? " + icon("down", 14), "why")}
   <div class="row">${button("pick:" + i, icon("compare", 15) + (chosen ? " Added" : " Compare"), chosen ? "active" : "")}${button("save:" + i, icon("save"), saved ? "marked" : "", saved ? "Remove bookmark" : "Save repository")}</div></div>
   ${
     open
       ? `<section class="detail"><b>${esc(b.why)}</b><div class="factors">${Object.entries(
           weights,
         )
           .map(
             ([k, w]) =>
               `<div>${k} · ${pct(w)}%<progress max="1" value="${b[k]}"></progress>${pct(b[k])}/100</div>`,
           )
           .join(
             "",
           )}</div>License · ${esc(r.license || "Unspecified")} &nbsp; / &nbsp; Diversity adjustment · −${(100 * b.penalty).toFixed(1)} ranking points</section>`
       : ""
   }</article>`;
  }
  let shown;
  function draw() {
    const discover = s.page === "Discover",
      compare = s.page === "Compare";
    shown = discover
      ? report.items.slice()
      : compare
        ? s.chosen.slice()
        : s.saved.slice();
    if (discover) {
      if (s.sort === "Most stars")
        shown.sort((a, b) => b.repo.stars - a.repo.stars);
      if (s.sort === "Recently pushed")
        shown.sort((a, b) => b.repo.pushed_at.localeCompare(a.repo.pushed_at));
      shown = shown.slice(0, s.limit);
    }
    root.innerHTML = `<header><nav><div class="brand">${icon("compass", 33)}RepoScout</div>
 ${["Discover", "Saved", "Compare"].map((name, i) => button(name, icon(["search", "save", "compare"][i]) + name + (i ? `<small>${i === 1 ? s.saved.length : s.chosen.length}</small>` : ""), s.page === name ? "selected" : "")).join("")}
 ${button("help", icon("info") + "How it works", "help")}</nav></header>
 <div class="wrap">
 ${
   s.help
     ? `<section class="note">${button("help", icon("close"), "right", "Close")}<h2>How RepoScout ranks projects</h2><p>Describe your task in plain English. RepoScout searches public GitHub projects and checks up to 30 READMEs. Chips show terms found in each project.</p><p>The score combines ${Object.entries(
         weights,
       )
         .map(([k, w]) => pct(w) + "% " + k)
         .join(
           ", ",
         )}. Similar projects move down the list. Scores depend on the search pool and are not probabilities.</p><p>Compare up to three projects. Bookmarks stay in this browser. Searches go to GitHub and are cached on the server. Leave out secrets and private details.</p></section>`
     : ""
 }
 ${
   discover
     ? `<div class="hero">${scenery}<div class="intro"><h1>Find the right repo<span>.</span></h1>
 <p>Describe what you’re building. Get ranked GitHub repositories and see why they fit.</p></div>
 <form><div class="bar">${icon("search", 23)}<input required maxlength="300" aria-label="Describe your task" placeholder="What are you building?" value="${esc(s.text)}">
 ${button("filters", icon("filter") + " Filters" + (s.language || s.stars !== 10 || s.days !== 730 ? " •" : ""), "filter")}
 <button class="go" ${s.busy ? "disabled" : ""}>${s.busy ? "Searching…" : "Scout repos " + icon("arrow", 19)}</button></div>
 ${
   s.filters
     ? `<div class="filters"><label>Language ${select("language", [["", "Any language"], "Python", "Go", "JavaScript", "TypeScript", "Rust", "Java", "Ruby", "C++", "C#", "PHP", "Swift", "Kotlin", "Shell", "HCL"], "Language")}</label>
 <label>Minimum stars ${select("stars", [0, 10, 100, 1000, 5000], "Minimum stars")}</label>
 <label>Last push ${select(
   "days",
   [
     [30, "30 days"],
     [180, "6 months"],
     [365, "1 year"],
     [730, "2 years"],
     [3650, "10 years"],
   ],
   "Last push",
 )}</label>${button("reset", "Reset")}</div>`
     : ""
 }
 </form></div>
 <div class="examples">Try ${["Kubernetes monitoring", "FastAPI with PostgreSQL", "React dashboard"].map((v, i) => button("try:" + i, v)).join("")}</div>`
     : ""
 }
 ${s.toast ? `<p role="status">${esc(s.toast)}</p>` : ""}
 ${discover && error ? `<p role="alert">${esc(error)} Previous results are still shown.</p>` : ""}
 ${discover && s.busy ? '<div class="note busy" role="status">Searching GitHub and reading project documentation… This may take a minute.</div>' : ""}
 <div class="toolbar"><div><h2>${discover ? (example ? "Example results" : "Search results") : compare ? "Compare repositories" : "Saved repositories"}</h2>
 ${discover ? button("trace", esc(report.query) + " " + icon("down", 15), "trace") : compare ? "Choose up to three projects." : "Stored on this browser."}</div>
 ${
   discover
     ? select(
         "limit",
         [
           [5, "Top 5"],
           [10, "Top 10"],
           [20, "Top 20"],
         ],
         "Result count",
       ) +
       select(
         "sort",
         ["Best match", "Most stars", "Recently pushed"],
         "Sort by",
       )
     : ""
 }
 ${shown.length ? `<div class="export">${button("export", icon("export") + "Export")}${s.export ? `<div class="menu">${button("json", "JSON") + button("md", "Markdown")}</div>` : ""}</div>` : ""}</div>
 ${discover && s.trace ? `<section class="note">${esc(report.asof.slice(0, 10))} · ${report.candidates} eligible repositories · ${report.indexed} READMEs · ${report.calls} API calls<h4>Generated queries</h4>${report.queries.map((q) => `<code>${esc(q)}</code>`).join("")}</section>` : ""}
 ${discover ? report.warnings.map((w) => `<p role="alert">${esc(w)}</p>`).join("") : ""}
 ${!shown.length ? `<section class="note">${discover ? "No matches. Try fewer technologies or lower the minimum stars." : compare ? "Use Compare on a result to add it here." : "Select the bookmark icon on a repository to save it."} ${button("Discover", "Discover repos")}</section>` : compare ? comparison() : shown.map(card).join("")}
 <footer>RepoScout &nbsp; / &nbsp; Public GitHub repositories ${discover ? " · " + esc(report.asof.slice(0, 10)) : ""}</footer></div>`;
  }
  function comparison() {
    return `${new Set(shown.map((x) => x.task)).size > 1 ? '<p class="note">These scores come from different searches. Compare the underlying signals instead of the totals.</p>' : ""}<div class="table"><table><thead><tr><th>Repository</th>${shown.map((x, i) => `<th>${link(x)}${button("pick:" + i, "Remove")}</th>`).join("")}</tr></thead>
 <tbody>${["task", "language", "license", "stars", "forks", "open_issues", "pushed_at", "matched_terms", ...Object.keys(weights), "final"].map((k) => `<tr><th>${k.replaceAll("_", " ")}</th>${shown.map((x) => `<td>${esc(k === "task" ? x.task : k in x.repo ? (x.repo[k] ?? "Unknown") : k === "matched_terms" ? x.score[k].join(", ") : pct(x.score[k]) + "/100")}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
  }
  root.oninput = (e) => {
    if (e.target.tagName === "INPUT") s.text = e.target.value;
  };
  root.onchange = (e) => {
    let k = e.target.dataset.field;
    if (k) {
      s[k] = typeof s[k] === "number" ? Number(e.target.value) : e.target.value;
      draw();
      root
        .querySelector("[data-field=" + k + "]")
        ?.focus({ preventScroll: true });
    }
  };
  root.onsubmit = (e) => {
    e.preventDefault();
    if (s.busy) return;
    s.busy = true;
    const { text, stars, language, days } = s;
    s.detail = null;
    s.trace = false;
    draw();
    setTriggerValue("search", { text, stars, language, days });
  };
  root.onclick = (e) => {
    const action = e.target.closest("button")?.dataset.act;
    if (!action) return;
    s.toast = "";
    const [key, i] = action.split(":"),
      x = shown[i];
    s.export = key === "export" && !s.export;
    if (["Discover", "Saved", "Compare"].includes(key)) s.page = key;
    if (["filters", "help", "trace"].includes(key)) s[key] = !s[key];
    if (key === "why") s.detail = s.detail === id(x) ? null : id(x);
    if (key === "try")
      s.text = [
        "Kubernetes monitoring with Prometheus",
        "Build a FastAPI backend with PostgreSQL",
        "React analytics dashboard with charts",
      ][i];
    if (key === "reset")
      Object.assign(s, { language: "", stars: 10, days: 730 });
    if (key === "save" || key === "pick") {
      let list = key === "save" ? s.saved : s.chosen;
      if (has(list, x))
        list.splice(
          list.findIndex((y) => id(y) === id(x)),
          1,
        );
      else if (key === "pick" && list.length >= 3)
        s.toast = "Remove one of your three selections in Compare first.";
      else list.push({ ...x, task: x.task || report.query });
      if (key === "save")
        try {
          localStorage.setItem("scout.saved.v1", JSON.stringify(list));
        } catch {
          s.toast = "Storage unavailable. Saved for this session only.";
        }
    }
    if (["md", "json"].includes(key)) {
      const content =
        key === "json"
          ? JSON.stringify(
              s.page === "Discover" ? { ...report, items: shown } : shown,
              null,
              2,
            )
          : shown
              .map(
                (x) =>
                  `## [${id(x)}](https://github.com/${id(x)})\n\n${pct(x.score.final)}/100 · ${x.repo.stars} stars · ${x.score.why}`,
              )
              .join("\n\n");
      const a = document.createElement("a");
      a.href = URL.createObjectURL(new Blob([content], { type: "text/plain" }));
      a.download = "reposcout." + key;
      a.click();
      setTimeout(() => URL.revokeObjectURL(a.href), 1000);
    }
    draw();
    if (key === "try") root.querySelector("input").focus();
    else
      [...root.querySelectorAll("button")]
        .find((b) => b.dataset.act === action)
        ?.focus({ preventScroll: true });
  };
  draw();
}
