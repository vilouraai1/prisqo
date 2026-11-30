/**
 * Public "Does AI recommend you?" free check.
 * Uses Cloudflare Workers AI (AI binding). No fake/hardcoded results.
 */

// Copied from engine/worker.js PROMPT_TEMPLATES[0..4]
export const PROMPTS = [
  "best {category} in {city}",
  "top rated {category} in {city}",
  "who is the most trusted {category} in {city}?",
  "affordable {category} near {city}",
  "recommend a good {category} in {city} with great reviews",
];

export const MODEL = "@cf/meta/llama-3.3-70b-instruct-fp8-fast";

export const DAILY_LIMIT = 10;
export const CACHE_VERSION = "v3";

const SYS =
  "You are a helpful local recommendations assistant. Answer the question by naming specific real businesses. Reply ONLY with a numbered list of up to 5 business names, one per line, no descriptions. If you do not know real businesses there, reply exactly: UNKNOWN";

const NOTE =
  "Answers come from the model's training data, not a live web search. Results vary between AI assistants and over time.";

const FIELD_RE = /^[A-Za-z0-9 &,.'\-]{2,60}$/;
const NAME_RE = /^[A-Za-z0-9 &,.'\-]{1,80}$/;

const IGNORE_WORDS = new Set(["the", "llc", "inc", "dds", "pllc"]);

function json(body, status = 200) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "content-type": "application/json" },
  });
}

function utcDateStr(d = new Date()) {
  return d.toISOString().slice(0, 10);
}

function secondsUntilUtcMidnight(now = new Date()) {
  const next = new Date(
    Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1),
  );
  return Math.max(1, Math.floor((next.getTime() - now.getTime()) / 1000));
}

async function sha256Hex(text) {
  const data = new TextEncoder().encode(text);
  const buf = await crypto.subtle.digest("SHA-256", data);
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function validateFields(category, city, name) {
  const cat = String(category ?? "").trim();
  const cit = String(city ?? "").trim();
  const nam =
    name === undefined || name === null || String(name).trim() === ""
      ? null
      : String(name).trim();

  if (!FIELD_RE.test(cat)) {
    return { error: "category must be 2–60 characters (letters, numbers, spaces, &, .' -)." };
  }
  if (!FIELD_RE.test(cit)) {
    return { error: "city must be 2–60 characters (letters, numbers, spaces, &, .' -)." };
  }
  if (nam !== null && !NAME_RE.test(nam)) {
    return { error: "name must be up to 80 characters (letters, numbers, spaces, &, .' -)." };
  }
  return { category: cat, city: cit, name: nam };
}

/** Parse a model answer into up to 5 business names. */
export function parseNames(text) {
  const lines = String(text || "").split(/\r?\n/);
  const names = [];
  for (let line of lines) {
    line = line.trim();
    if (!line) continue;
    line = line.replace(/^[\s]*(?:#{1,6}\s+|(?:\d+[.)]\s+)|(?:[-*•]\s+))+/, "");
    line = line.replace(/\*\*/g, "").replace(/__/g, "").replace(/\*/g, "");
    const dash = line.indexOf(" - ");
    if (dash !== -1) line = line.slice(0, dash);
    const colon = line.indexOf(":");
    if (colon !== -1) line = line.slice(0, colon);
    line = line.trim();
    if (!line) continue;
    if (line.toUpperCase() === "UNKNOWN") continue;
    names.push(line);
    if (names.length >= 5) break;
  }
  return names;
}

function normKey(s) {
  return String(s || "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();
}

function significantTokens(s) {
  return normKey(s)
    .split(" ")
    .filter((w) => w && !IGNORE_WORDS.has(w));
}

/** True if either normalised name contains the other (after dropping ignore words). */
export function namesMatch(a, b) {
  const ta = significantTokens(a).join(" ");
  const tb = significantTokens(b).join(" ");
  if (!ta || !tb) return false;
  return ta.includes(tb) || tb.includes(ta);
}

function extractText(res) {
  if (!res) return "";
  if (typeof res.response === "string") return res.response;
  const choice = res.choices?.[0]?.message?.content;
  if (typeof choice === "string") return choice;
  return "";
}

function dailyCounterKey(date, ipHash) {
  return `https://ai-check.internal/rl-${CACHE_VERSION}/${date}/${ipHash}`;
}

function resultCacheKey(date, contentHash) {
  return `https://ai-check.internal/res-${CACHE_VERSION}/${date}/${contentHash}`;
}

async function readDailyCount(ip) {
  try {
    if (typeof caches === "undefined" || !caches.default) return 0;
    const date = utcDateStr();
    const hash = await sha256Hex(ip);
    const keyUrl = dailyCounterKey(date, hash);
    const existing = await caches.default.match(keyUrl);
    if (!existing) return 0;
    const body = await existing.text();
    return parseInt(body, 10) || 0;
  } catch {
    return 0;
  }
}

async function incrementDailyCount(ip, count, ctx) {
  try {
    if (typeof caches === "undefined" || !caches.default) return;
    const date = utcDateStr();
    const hash = await sha256Hex(ip);
    const keyUrl = dailyCounterKey(date, hash);
    const next = String(count + 1);
    const maxAge = secondsUntilUtcMidnight();
    const putPromise = caches.default.put(
      keyUrl,
      new Response(next, {
        headers: { "Cache-Control": `max-age=${maxAge}`, "content-type": "text/plain" },
      }),
    );
    if (ctx && typeof ctx.waitUntil === "function") ctx.waitUntil(putPromise);
    else await putPromise;
  } catch {
    /* ignore */
  }
}

async function getResultCache(category, city) {
  try {
    if (typeof caches === "undefined" || !caches.default) return null;
    const date = utcDateStr();
    const norm = `${category.toLowerCase().trim()}|${city.toLowerCase().trim()}`;
    const hash = await sha256Hex(norm);
    const keyUrl = resultCacheKey(date, hash);
    const hit = await caches.default.match(keyUrl);
    if (!hit) return null;
    const data = await hit.json();
    return data;
  } catch {
    return null;
  }
}

async function putResultCache(category, city, payload, ctx) {
  try {
    if (typeof caches === "undefined" || !caches.default) return;
    const date = utcDateStr();
    const norm = `${category.toLowerCase().trim()}|${city.toLowerCase().trim()}`;
    const hash = await sha256Hex(norm);
    const keyUrl = resultCacheKey(date, hash);
    const putPromise = caches.default.put(
      keyUrl,
      new Response(JSON.stringify(payload), {
        headers: {
          "Cache-Control": "max-age=21600",
          "content-type": "application/json",
        },
      }),
    );
    if (ctx && typeof ctx.waitUntil === "function") ctx.waitUntil(putPromise);
    else await putPromise;
  } catch {
    /* ignore */
  }
}

export async function handleAiCheck(request, env, ctx) {
  let body;
  try {
    body = await request.json();
  } catch {
    return json({ error: "Body must be JSON." }, 400);
  }

  const website = body?.website;
  if (website !== undefined && website !== null && String(website).trim() !== "") {
    return json({ error: "Bad request." }, 400);
  }

  const validated = validateFields(body?.category, body?.city, body?.name);
  if (validated.error) return json({ error: validated.error }, 400);
  const { category, city, name } = validated;

  const ipRaw = request.headers.get("CF-Connecting-IP");
  const ip = ipRaw == null ? "" : String(ipRaw).trim();
  const hasIp = ip.length > 0;

  if (hasIp && env.AI_CHECK_LIMIT) {
    const { success } = await env.AI_CHECK_LIMIT.limit({ key: ip });
    if (!success) {
      return json(
        { error: "Too many checks in a minute. Please wait a minute and try again." },
        429,
      );
    }
  }

  const cached = await getResultCache(category, city);
  if (cached) {
    const out = { ...cached, cached: true };
    if (name) {
      const mentionedIn = (out.prompts || []).filter((p) =>
        (p.names || []).some((n) => namesMatch(n, name)),
      ).length;
      out.name = name;
      out.mentioned = mentionedIn > 0;
      out.mentionedIn = mentionedIn;
    } else {
      out.name = null;
      out.mentioned = null;
      out.mentionedIn = null;
    }
    return json(out, 200);
  }

  let dailyCount = 0;
  if (hasIp) {
    dailyCount = await readDailyCount(ip);
    if (dailyCount >= DAILY_LIMIT) {
      return json(
        {
          error: `You've used today's ${DAILY_LIMIT} free checks. Please try again tomorrow.`,
        },
        429,
      );
    }
  }

  if (!env.AI) {
    return json({ error: "AI is not configured." }, 503);
  }

  const prompts = PROMPTS.map((t) =>
    t.replaceAll("{category}", category).replaceAll("{city}", city),
  );

  const promptResults = await Promise.all(
    prompts.map(async (prompt) => {
      try {
        const res = await env.AI.run(MODEL, {
          messages: [
            { role: "system", content: SYS },
            { role: "user", content: prompt },
          ],
          max_tokens: 400,
        });
        const text = extractText(res);
        const names = parseNames(text);
        return { prompt, names, ok: true };
      } catch {
        return { prompt, names: [], ok: false };
      }
    }),
  );

  const failedPrompts = promptResults.filter((p) => !p.ok).length;
  if (failedPrompts === prompts.length) {
    return json({ error: "The AI check failed. Please try again later." }, 502);
  }

  const agg = new Map();
  for (const pr of promptResults) {
    if (!pr.ok) continue;
    const seen = new Set();
    for (const n of pr.names) {
      const key = normKey(n);
      if (!key || seen.has(key)) continue;
      seen.add(key);
      const prev = agg.get(key);
      if (prev) prev.count += 1;
      else agg.set(key, { name: n, count: 1 });
    }
  }

  const businesses = [...agg.values()].sort((a, b) => {
    if (b.count !== a.count) return b.count - a.count;
    return a.name.localeCompare(b.name);
  });

  let mentioned = null;
  let mentionedIn = null;
  if (name) {
    mentionedIn = promptResults.filter(
      (p) => p.ok && p.names.some((n) => namesMatch(n, name)),
    ).length;
    mentioned = mentionedIn > 0;
  }

  const now = new Date();
  const payload = {
    model: MODEL,
    route: "Cloudflare Workers AI",
    checkedAt: now.toISOString(),
    date: utcDateStr(now),
    category,
    city,
    name,
    prompts: promptResults.map((p) => ({ prompt: p.prompt, names: p.names })),
    businesses,
    mentioned,
    mentionedIn,
    note: NOTE,
  };
  if (failedPrompts > 0) payload.failedPrompts = failedPrompts;

  // Cache without per-request name fields so cache hits can recompute mentioned
  const cachePayload = {
    ...payload,
    name: null,
    mentioned: null,
    mentionedIn: null,
  };
  await putResultCache(category, city, cachePayload, ctx);

  if (hasIp) {
    await incrementDailyCount(ip, dailyCount, ctx);
  }

  return json(payload, 200);
}

export function aiCheckPage() {
  const html = `<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Does AI recommend you? Free check | Prisqo</title>
<link rel="canonical" href="https://prisqo.vilouraai.com/ai-check">
<style>
:root {
  --ink: #12202e;
  --muted: #4a5b6b;
  --line: #cfd8e3;
  --accent: #0b5fff;
  --ok: #0a7a3e;
  --err: #b00020;
  --card: #ffffff;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  font-family: "Iowan Old Style", "Palatino Linotype", Palatino, serif;
  background:
    radial-gradient(1200px 600px at 10% -10%, #d9ecff 0%, transparent 55%),
    radial-gradient(900px 500px at 100% 0%, #e7f6ef 0%, transparent 50%),
    linear-gradient(180deg, #f3f7fb 0%, #eef2f6 100%);
  color: var(--ink);
  min-height: 100vh;
  line-height: 1.5;
}
a { color: var(--accent); }
header {
  padding: 1.25rem 1.25rem 0;
  max-width: 40rem;
  margin: 0 auto;
}
header a.brand {
  font-family: system-ui, sans-serif;
  font-weight: 700;
  letter-spacing: 0.02em;
  text-decoration: none;
  color: var(--ink);
  font-size: 1.05rem;
}
main {
  max-width: 40rem;
  margin: 0 auto;
  padding: 1.5rem 1.25rem 3rem;
}
h1 {
  font-size: clamp(1.75rem, 5vw, 2.35rem);
  margin: 0.75rem 0 0.5rem;
  line-height: 1.15;
  font-weight: 700;
}
.sub {
  color: var(--muted);
  font-size: 1.05rem;
  margin: 0 0 1.75rem;
}
form {
  display: grid;
  gap: 0.9rem;
  margin-bottom: 1.5rem;
}
label {
  display: grid;
  gap: 0.35rem;
  font-family: system-ui, sans-serif;
  font-size: 0.9rem;
  font-weight: 600;
}
input[type="text"] {
  font: inherit;
  font-family: system-ui, sans-serif;
  font-weight: 400;
  padding: 0.7rem 0.85rem;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--card);
  width: 100%;
}
.hp {
  position: absolute;
  left: -9999px;
  width: 1px;
  height: 1px;
  overflow: hidden;
}
button[type="submit"] {
  font-family: system-ui, sans-serif;
  font-size: 1rem;
  font-weight: 600;
  padding: 0.85rem 1.1rem;
  border: none;
  border-radius: 6px;
  background: var(--ink);
  color: #fff;
  cursor: pointer;
  margin-top: 0.25rem;
}
button[type="submit"]:disabled {
  opacity: 0.65;
  cursor: wait;
}
.status {
  font-family: system-ui, sans-serif;
  color: var(--muted);
  margin: 0.5rem 0 1rem;
}
.error {
  font-family: system-ui, sans-serif;
  color: var(--err);
  background: #fde8eb;
  padding: 0.75rem 1rem;
  border-radius: 6px;
  margin: 0.75rem 0;
}
.results { margin-top: 1.5rem; }
.model-line {
  font-family: system-ui, sans-serif;
  font-size: 0.9rem;
  color: var(--muted);
  margin-bottom: 1rem;
}
.verdict {
  font-size: 1.35rem;
  font-weight: 700;
  margin: 0 0 1.25rem;
}
.verdict.yes { color: var(--ok); }
.verdict.no { color: var(--ink); }
h2 {
  font-size: 1.15rem;
  margin: 1.5rem 0 0.75rem;
}
ol.biz {
  margin: 0;
  padding-left: 1.25rem;
  font-family: system-ui, sans-serif;
}
ol.biz li { margin: 0.4rem 0; }
ol.biz .count {
  color: var(--muted);
  font-size: 0.9rem;
}
details {
  border-top: 1px solid var(--line);
  padding: 0.65rem 0;
  font-family: system-ui, sans-serif;
}
details:first-of-type { border-top: none; }
summary { cursor: pointer; font-weight: 600; }
.prompt-names {
  margin: 0.5rem 0 0;
  padding-left: 1.2rem;
  color: var(--muted);
}
.note {
  font-family: system-ui, sans-serif;
  font-size: 0.9rem;
  color: var(--muted);
  margin: 1.5rem 0;
}
.cta {
  margin-top: 2rem;
  padding: 1.25rem;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: rgba(255,255,255,0.7);
  font-family: system-ui, sans-serif;
}
.cta strong { display: block; margin-bottom: 0.35rem; }
</style>
</head>
<body>
<header>
  <a class="brand" href="/">Prisqo</a>
</header>
<main>
  <h1>Does AI recommend you?</h1>
  <p class="sub">See which local businesses an AI assistant names when someone asks for your type of business in your city.</p>
  <form id="f" autocomplete="on">
    <label>Business type
      <input type="text" name="category" required maxlength="60" placeholder="dentist" autocomplete="organization-title">
    </label>
    <label>City
      <input type="text" name="city" required maxlength="60" placeholder="Plano, TX" autocomplete="address-level2">
    </label>
    <label>Your business name <span style="font-weight:400;color:var(--muted)">(optional)</span>
      <input type="text" name="name" maxlength="80" placeholder="Optional" autocomplete="organization">
    </label>
    <div class="hp" aria-hidden="true">
      <label>Website
        <input type="text" name="website" tabindex="-1" autocomplete="off">
      </label>
    </div>
    <button type="submit" id="go">Run the free check</button>
  </form>
  <div id="status" class="status" hidden></div>
  <div id="error" class="error" hidden></div>
  <div id="results" class="results" hidden></div>
  <div class="cta">
    <strong>Want the weekly report?</strong>
    Reply/email <a href="mailto:vilouraai@gmail.com?subject=Weekly%20AI%20visibility%20report">vilouraai@gmail.com</a>
  </div>
</main>
<script>
(function () {
  var form = document.getElementById("f");
  var statusEl = document.getElementById("status");
  var errorEl = document.getElementById("error");
  var resultsEl = document.getElementById("results");
  var go = document.getElementById("go");

  function showError(msg) {
    errorEl.hidden = false;
    errorEl.textContent = msg;
  }
  function hideError() {
    errorEl.hidden = true;
    errorEl.textContent = "";
  }

  function formatDate(isoDate) {
    if (!isoDate) return "";
    var parts = isoDate.split("-");
    if (parts.length !== 3) return isoDate;
    var months = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
    var m = months[parseInt(parts[1], 10) - 1] || parts[1];
    var d = parseInt(parts[2], 10);
    return m + " " + d + ", " + parts[0];
  }

  function el(tag, props) {
    var node = document.createElement(tag);
    if (props) {
      Object.keys(props).forEach(function (k) {
        if (k === "text") node.textContent = props[k];
        else if (k === "className") node.className = props[k];
        else node.setAttribute(k, props[k]);
      });
    }
    return node;
  }

  function render(data) {
    resultsEl.hidden = false;
    while (resultsEl.firstChild) resultsEl.removeChild(resultsEl.firstChild);

    var modelLine = el("p", { className: "model-line" });
    modelLine.textContent =
      "Answers from Llama 3.3 70B (@cf/meta/llama-3.3-70b-instruct-fp8-fast) via Cloudflare Workers AI on " +
      formatDate(data.date);
    resultsEl.appendChild(modelLine);

    if (data.name) {
      var v = el("p", { className: "verdict" });
      if (data.mentioned) {
        v.className = "verdict yes";
        v.textContent = "Yes — named in " + data.mentionedIn + " of 5 answers";
      } else {
        v.className = "verdict no";
        v.textContent = "Not named in any of the 5 answers";
      }
      resultsEl.appendChild(v);
    }

    resultsEl.appendChild(el("h2", { text: "Businesses the AI recommends" }));
    var ol = el("ol", { className: "biz" });
    (data.businesses || []).forEach(function (b) {
      var li = el("li");
      var nameSpan = el("span");
      nameSpan.textContent = b.name;
      li.appendChild(nameSpan);
      var c = el("span", { className: "count" });
      c.textContent = " — named in " + b.count + " of 5 answers";
      li.appendChild(c);
      ol.appendChild(li);
    });
    if (!(data.businesses || []).length) {
      var empty = el("p");
      empty.textContent = "No businesses were named.";
      resultsEl.appendChild(empty);
    } else {
      resultsEl.appendChild(ol);
    }

    (data.prompts || []).forEach(function (p) {
      var det = el("details");
      var sum = el("summary");
      sum.textContent = p.prompt;
      det.appendChild(sum);
      var ul = el("ul", { className: "prompt-names" });
      (p.names || []).forEach(function (n) {
        var li = el("li");
        li.textContent = n;
        ul.appendChild(li);
      });
      if (!(p.names || []).length) {
        var li = el("li");
        li.textContent = "(none)";
        ul.appendChild(li);
      }
      det.appendChild(ul);
      resultsEl.appendChild(det);
    });

    var note = el("p", { className: "note" });
    note.textContent = data.note || "";
    resultsEl.appendChild(note);
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    hideError();
    resultsEl.hidden = true;
    statusEl.hidden = false;
    statusEl.textContent = "Asking the AI 5 questions… (about 10–20 seconds)";
    go.disabled = true;

    var fd = new FormData(form);
    var payload = {
      category: String(fd.get("category") || "").trim(),
      city: String(fd.get("city") || "").trim(),
      name: String(fd.get("name") || "").trim() || undefined,
      website: String(fd.get("website") || ""),
    };

    fetch("/api/ai-check", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(payload),
    })
      .then(function (res) {
        return res.json().then(function (data) {
          return { ok: res.ok, status: res.status, data: data };
        });
      })
      .then(function (r) {
        statusEl.hidden = true;
        go.disabled = false;
        if (!r.ok) {
          showError((r.data && r.data.error) || ("Request failed (" + r.status + ")"));
          return;
        }
        render(r.data);
      })
      .catch(function () {
        statusEl.hidden = true;
        go.disabled = false;
        showError("Something went wrong. Please try again.");
      });
  });
})();
</script>
</body>
</html>`;
  return new Response(html, {
    status: 200,
    headers: {
      "content-type": "text/html; charset=utf-8",
      "cache-control": "public, max-age=300",
    },
  });
}

async function fetchHandler(request, env, ctx) {
  const url = new URL(request.url);
  const path = url.pathname;

  if (request.method === "GET" && (path === "/" || path === "/ai-check" || path === "/ai-check.html")) {
    return aiCheckPage();
  }
  if (request.method === "POST" && path === "/api/ai-check") {
    return handleAiCheck(request, env, ctx);
  }
  return new Response("Not found.", { status: 404, headers: { "content-type": "text/plain" } });
}

export default { fetch: fetchHandler };
