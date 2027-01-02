import view from "./view.js";
import initial from "./initial.js";

let data = { ...initial, version: 0, example: true, error: "" };
function render() {
  view({ parentElement: document, data, setTriggerValue: submit });
}
async function submit(_, filters) {
  let result;
  try {
    const response = await fetch("/api/search", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(filters),
      signal: AbortSignal.timeout(90000),
    });
    result = await response.json();
    if (!result.report && !result.matches && !result.error) throw Error();
  } catch {
    result = { error: "Search unavailable. Please try again shortly." };
  }
  data = {
    ...data,
    matches: null,
    error: "",
    ...result,
    example: result.report ? false : data.example,
    version: data.version + 1,
  };
  render();
}
render();
