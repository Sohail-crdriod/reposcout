const paths = {
  moon: "M20 14A9 9 0 0 1 10 3 9 9 0 1 0 20 14Z",
  sun: "M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0",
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
 <filter id="grain"><feTurbulence baseFrequency=".5" numOctaves="3" stitchTiles="stitch"/></filter></defs>
 <circle cx="483" cy="114" r="78" fill="#fa874d"/>
 <path stroke="#edf6ff" stroke-width="4" d="M377 92h88m-44-9h-87m175 22h120m-89 7h80"/>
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
 <rect width="700" height="260" filter="url(#grain)" opacity=".085"/>
 </svg>`;
}
const scenery = landscape();
export default function ({ parentElement, data, setTriggerValue }) {
  const root = parentElement.querySelector("#scout");
  if (!root || !data) return;
  // Both palettes are native. Avoid a second recoloring pass in the app frame.
  const doc = root.ownerDocument;
  if (!doc.head.querySelector('meta[name="darkreader-lock"]')) {
    const lock = doc.createElement("meta");
    lock.name = "darkreader-lock";
    doc.head.append(lock);
  }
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
    dark: (() => {
      try {
        const t = localStorage.getItem("scout.theme");
        if (t) return t === "dark";
      } catch {}
      return matchMedia("(prefers-color-scheme: dark)").matches;
    })(),
    chosen: [],
    page: "Discover",
    limit: 5,
    sort: "Best match",
    text: example ? "" : (report.task ?? report.query),
    owner: report.owner || "",
    language: "",
    stars: 10,
    days: 730,
  });
  if (s.version !== data.version) {
    s.version = data.version;
    s.matches = data.matches;
    s.busy = false;
    if (!error) {
      // Refresh bookmarked metadata after a new search without losing its origin.
      let changed = false;
      s.saved = s.saved.map(item => {
        const fresh = report.items.find(hit => hit.repo.full_name === item.repo.full_name);
        if (fresh?.repo.empty || (item.repo.empty && fresh)) {
          changed = true;
          return {...fresh, task:item.task};
        }
        return item;
      });
      if (changed) {
        try {
          localStorage.setItem("scout.saved.v1", JSON.stringify(s.saved));
        } catch {
          s.toast = "Updated scores are available for this session only.";
        }
      }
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
  function scoreWeights(score) {
    if (score.matched_terms.length) return weights;
    const { relevance, ...other } = weights;
    return Object.fromEntries(
      Object.entries(other).map(([k, w]) => [k, w / (1 - relevance)]),
    );
  }
  function alternatives(item) {
    if (s.page !== "Discover" || item.repo.empty) return "";
    const topics = new Set(item.repo.topics);
    const peers = report.items.filter(other =>
      id(item) !== id(other) && !other.repo.empty &&
      (other.repo.topics.some(t => topics.has(t)) ||
       other.score.matched_terms.some(t => item.score.matched_terms.includes(t)))
    ).sort((a,b) => b.repo.stars - a.repo.stars).slice(0,3);
    if (!peers.length) return "";
    return `<details class="peers"><summary>Related projects</summary>
      <p>From these results, ordered by GitHub stars</p>
      ${peers.map(other => {
        const shared = [...new Set([
          ...other.repo.topics.filter(t => topics.has(t)),
          ...other.score.matched_terms.filter(t => item.score.matched_terms.includes(t))
        ])];
        return `<div>${link(other)} · ${other.repo.stars.toLocaleString()} stars · ${esc(shared.slice(0,3).join(", "))}</div>`;
      }).join("")}</details>`;
  }
  function card(x, i) {
    let r = x.repo,
      b = x.score,
      open = s.detail === id(x),
      saved = has(s.saved, x),
      chosen = has(s.chosen, x);
    return `<article><div class="rank">${String(x.rank).padStart(2, "0")}</div>
   <div class="body">${x.task ? `<div class="origin">Search · ${esc(x.task)}</div>` : ""}<h3>${link(x)}</h3><p>${esc(r.description || "No description provided.")}</p>
   <div class="chips">${b.matched_terms.map((w) => `<span>${esc(w)}</span>`).join("")}</div>${stats(r)}${r.empty ? '<div class="empty">Empty repository · No commits</div>' : alternatives(x)}</div>
   <div class="side"><div class="score"><strong>${pct(b.final)}</strong>/100</div>
   ${button("why:" + i, "Why this score? " + icon("down", 14), "why")}
   <div class="row">${button("pick:" + i, icon("compare", 15) + (chosen ? " Added" : " Compare"), chosen ? "active" : "")}${button("save:" + i, icon("save"), saved ? "marked" : "", saved ? "Remove bookmark" : "Save repository")}</div></div>
   ${
     open
       ? `<section class="detail"><b>${esc(b.why)}</b><div class="factors">${Object.entries(
           scoreWeights(b),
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
    root.classList.toggle("dark", s.dark);
    doc.documentElement.style.setProperty("--scout-page", s.dark ? "#101e20" : "#ffffff");
    root.setAttribute("aria-busy", String(!!s.busy));
    root.innerHTML = `<header><nav><div class="brand">${icon("compass", 33)}RepoScout</div>
 <div class="navlinks">${["Discover", "Saved", "Compare"].map((name, i) => button(name, icon(["search", "save", "compare"][i]) + name + (i ? `<small>${i === 1 ? s.saved.length : s.chosen.length}</small>` : ""), s.page === name ? "selected" : "")).join("")}</div>
 ${button("help", icon("info") + "How it works", "help")}${button("theme", icon(s.dark ? "sun" : "moon", 20), "theme", s.dark ? "Switch to light mode" : "Switch to dark mode")}</nav></header>
 <div class="wrap">
 ${
   s.help
     ? `<section class="note">${button("help", icon("close"), "right", "Close")}<h2>How RepoScout ranks projects</h2><p>Describe your task in plain English. RepoScout searches public GitHub projects and checks up to 30 READMEs. Chips show terms found in each project. Related phrases can earn partial credit. Projects with no commits get zero.</p><p>The score combines ${Object.entries(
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
     ? `<div class="hero">${s.dark ? scenery.replaceAll("#edf6ff", "#1b3437").replaceAll("#fa874d", "#ffe2a2").replaceAll("#c7cbb5", "#536d78").replaceAll("#73938a", "#396164") : scenery}<div class="intro"><h1>Find the right repo<span>.</span></h1>
 <p>Describe what you’re building. Get ranked GitHub repositories and see why they fit.</p></div>
 <form><div class="bar">${icon("search", 23)}<input maxlength="300" aria-label="Describe your task" placeholder="Search repositories or describe a task" value="${esc(s.text)}">
 ${button("filters", icon("filter") + " Filters", "filter" + (s.owner.trim() ? " has-owner" : "") + (s.language || s.stars !== 10 || s.days !== 730 ? " applied" : ""))}
 <button class="go" ${s.busy ? "disabled" : ""}>${s.busy ? "Searching…" : "Scout repos " + icon("arrow", 19)}</button></div>
 ${
   s.filters
     ? `<div class="filters"><label class="owner">GitHub user (optional) <input name="owner" aria-label="GitHub user" autocomplete="off" autocapitalize="none" spellcheck="false" maxlength="80" placeholder="@handle or full name" value="${esc(s.owner)}"></label><label>Language ${select("language", [["", "Any language"], "Python", "Go", "JavaScript", "TypeScript", "Rust", "Java", "Ruby", "C++", "C#", "PHP", "Swift", "Kotlin", "Shell", "HCL"], "Language")}</label>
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
 )}</label>${button("reset", "Reset")}<span class="hint">Leave blank to search all owners. Use a GitHub handle or enter a full name to choose an account.</span></div>`
     : ""
 }
 ${!s.filters && s.owner.trim() ? button("clearOwner", "@" + esc(s.owner.trim().replace(/^@/, "")) + icon("close", 15), "owner-tag", "Remove GitHub user filter") : ""}
 </form>
 ${s.matches && !s.busy ? `<section class="accounts note" aria-live="polite">
 <b>${s.matches.logins.length ? "Choose a GitHub account for " : "No accounts found for "}${esc(s.matches.name)}</b>
 <p>${s.matches.logins.length ? "Check the profile before choosing. Selecting a handle runs your search with the current filters." : "Try a different spelling or enter the exact GitHub handle."}</p>
 <div class="choices">${s.matches.logins.map((login, i) => `<div>${button("account:" + i, "@" + esc(login))}<a href="https://github.com/${encodeURIComponent(login)}" target="_blank" rel="noopener noreferrer" aria-label="View profile of ${esc(login)}">Profile ↗</a></div>`).join("")}</div></section>` : ""}
 </div>
 <div class="examples">Try ${["Kubernetes monitoring", "FastAPI with PostgreSQL", "React dashboard"].map((v, i) => button("try:" + i, v)).join("")}</div>`
     : ""
 }
 ${s.toast ? `<p role="status">${esc(s.toast)}</p>` : ""}
 ${discover && error ? `<p role="alert">${esc(error)} Previous results are still shown.</p>` : ""}
 ${s.busy ? `<dialog class="busy" aria-label="Searching GitHub"><div role="status">
 ${icon("compass", 58)}
 <b>${/\s/.test(s.owner.trim()) ? "Finding GitHub accounts…" : "Scouting repositories…"}</b>
 <span>${/\s/.test(s.owner.trim()) ? "Looking up matching profiles on GitHub" : "Checking projects and ranking matches"}</span>
 </div></dialog>` : ""}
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
 ${discover ? report.warnings.map((w) => `<p role="alert">${esc(report.readme_reset && w.includes("README limit") ? w.split("GitHub quota")[0] + "Try again after " + new Date(report.readme_reset * 1000).toLocaleTimeString(undefined, { timeZoneName: "short" }) + "." : w)}</p>`).join("") : ""}
 ${!shown.length ? `<section class="note">${discover ? "No matches. Try clearing the task, lowering the minimum stars or widening Last push. Only eligible public repositories appear." : compare ? "Use Compare on a result to add it here." : "Select the bookmark icon on a repository to save it."} ${button("Discover", "Discover repos")}</section>` : compare ? comparison() : shown.map(card).join("")}
 <footer>RepoScout &nbsp; / &nbsp; Public GitHub repositories ${discover ? " · " + esc(report.asof.slice(0, 10)) : ""}</footer></div>`;
    const loader = root.querySelector("dialog.busy");
    if (loader) {
      loader.oncancel = event => event.preventDefault();
      loader.showModal();
    }
  }
  function comparison() {
    const mixed = new Set(shown.map((x) => x.task)).size > 1;
    const samePool = !mixed && shown.length > 1;
    const headers = shown
      .map((x, i) => {
        const [owner, name] = id(x).split("/");
        const value = pct(x.score.final);
        return `<th scope="col" class="project tone${i}">
        <div class="identity"><span>${esc(owner)}</span>${button("pick:" + i, icon("close", 16), "remove", "Remove " + esc(name))}</div>
        <a href="https://github.com/${encodeURI(id(x))}" target="_blank" rel="noopener noreferrer">${esc(name)} ${icon("out", 14)}</a>
        <div class="summary"><span class="dial" style="--amount:${value}%"><b>${value}</b></span>
        <div>${x.score.matched_terms.length ? "Match" : "Project"} score<br><small>${value} / 100</small></div></div></th>`;
      })
      .join("");
    const row = (label, values, bars = false, highlight = false) => {
      if (s.diff && shown.length > 1 && new Set(values).size === 1) return "";
      const best = highlight && values.length > 1 ? Math.max(...values) : null;
      return `<tr><th scope="row">${label}</th>${values
        .map((v, i) => {
          const lead = v === best && values.filter((x) => x === v).length === 1;
          const display = typeof v === "number" ? v.toLocaleString() : esc(v);
          return `<td class="tone${i}"><div class="reading">${display}${bars ? "%" : ""}${lead ? '<span class="lead">Highest</span>' : ""}</div>
        ${bars ? `<div class="track"><div style="width:${v}%"></div></div>` : ""}</td>`;
        })
        .join("")}</tr>`;
    };
    const factors = Object.keys(weights)
      .filter(
        (k) =>
          k !== "relevance" || shown.every((x) => x.score.matched_terms.length),
      )
      .map((k) =>
        row(
          k[0].toUpperCase() + k.slice(1),
          shown.map((x) => pct(x.score[k])),
          true,
          k !== "relevance" || samePool,
        ),
      )
      .join("");
    const details =
      [
        ["Stars", "stars"],
        ["Forks", "forks"],
        ["Open issues & PRs", "open_issues"],
        ["Last push", "pushed_at"],
        ["Language", "language"],
        ["License", "license"],
      ]
        .map(([label, k]) =>
          row(
            label,
            shown.map((x) =>
              k === "pushed_at"
                ? new Date(x.repo[k]).toLocaleDateString(undefined, {
                    dateStyle: "medium",
                  })
                : (x.repo[k] ?? "Unknown"),
            ),
          ),
        )
        .join("") +
      row(
        "Matched terms",
        shown.map((x) => x.score.matched_terms.join(", ")),
      );
    const group = (title, rows) =>
      rows
        ? `<tr class="group"><th colspan="${shown.length + 1}">${title}</th></tr>${rows}`
        : "";
    return `<section class="comparebar"><div>${mixed ? "Different searches use different score scales. Compare the individual signals." : esc(shown[0].task || "Saved projects")}</div>
      ${shown.length > 1 ? button("diff", s.diff ? "Show all rows" : "Differences only", s.diff ? "active" : "") : ""}
      ${shown.length < 3 ? button("Discover", "+ Add repository") : ""}</section>
      <div class="table" tabindex="0" aria-label="Repository comparison"><table>
      <thead><tr><th scope="col"><span class="cut">Comparing</span><b>${shown.length} of 3</b></th>${headers}</tr></thead>
      <tbody>${
        mixed
          ? row(
              "Task",
              shown.map((x) => x.task || "Unknown"),
            )
          : ""
      }
      ${group("Score breakdown", factors)}${group("Project details", details)}
      ${!factors && !details ? group("All displayed metrics match", " ") : ""}</tbody></table></div>`;
  }
  root.oninput = (e) => {
    if (e.target.name === "owner") {
      s.matches = null;
      root.querySelector(".accounts")?.remove();
      s.owner = e.target.value;
      root
        .querySelector('[data-act="filters"]')
        .classList.toggle("has-owner", !!s.owner.trim());
      if (!s.starsExplicit) {
        s.stars = s.owner.trim() ? 0 : 10;
        root.querySelector('[data-field="stars"]').value = String(s.stars);
      }
    } else if (e.target.tagName === "INPUT") s.text = e.target.value;
  };
  root.onchange = (e) => {
    let k = e.target.dataset.field;
    if (k) {
      if (k === "stars") s.starsExplicit = true;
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
    if (!s.text.trim() && !s.owner.trim()) {
      s.toast = "Enter a task or a GitHub username in Filters.";
      draw();
      return;
    }
    s.toast = "";
    s.busy = true;
    const { text, stars, language, days, owner } = s;
    s.detail = null;
    s.trace = false;
    draw();
    setTriggerValue("search", { text, stars, language, days, owner });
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
    if (key === "theme") {
      s.dark = !s.dark;
      try {
        localStorage.setItem("scout.theme", s.dark ? "dark" : "light");
      } catch {}
    }
    if (key === "diff") s.diff = !s.diff;
    if (key === "why") s.detail = s.detail === id(x) ? null : id(x);
    if (key === "try")
      s.text = [
        "Kubernetes monitoring with Prometheus",
        "Build a FastAPI backend with PostgreSQL",
        "React analytics dashboard with charts",
      ][i];
    if (key === "account" && s.matches) {
      s.owner = s.matches.logins[i];
      s.matches = null;
      draw();
      root.querySelector("form").requestSubmit();
      return;
    }
    if (key === "reset" || key === "clearOwner") s.matches = null;
    if (key === "clearOwner") {
      s.owner = "";
      if (!s.starsExplicit) s.stars = 10;
    }
    if (key === "reset")
      Object.assign(s, {
        owner: "",
        language: "",
        starsExplicit: false,
        stars: 10,
        days: 730,
      });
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
