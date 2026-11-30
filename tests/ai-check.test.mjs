import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  PROMPTS,
  MODEL,
  DAILY_LIMIT,
  CACHE_VERSION,
  handleAiCheck,
  aiCheckPage,
  parseNames,
  namesMatch,
} from "../ai-check.js";

function req(body, headers = {}) {
  return new Request("https://example.com/api/ai-check", {
    method: "POST",
    headers: { "content-type": "application/json", ...headers },
    body: JSON.stringify(body),
  });
}

async function readJson(res) {
  return { status: res.status, body: await res.json() };
}

function makeMemoryCache() {
  const store = new Map();
  return {
    store,
    async match(key) {
      const url = typeof key === "string" ? key : key.url;
      const val = store.get(url);
      if (!val) return undefined;
      return new Response(val.body, { headers: val.headers });
    },
    async put(key, response) {
      const url = typeof key === "string" ? key : key.url;
      const headers = {};
      response.headers.forEach((v, k) => {
        headers[k] = v;
      });
      store.set(url, { body: await response.text(), headers });
    },
  };
}

function installFakeCaches() {
  const cache = makeMemoryCache();
  globalThis.caches = { default: cache };
  return cache;
}

function uninstallFakeCaches() {
  delete globalThis.caches;
}

function okAiEnv(extra = {}) {
  return {
    AI_CHECK_LIMIT: {
      async limit() {
        return { success: true };
      },
    },
    AI: {
      async run() {
        return { response: "1. Test Biz" };
      },
    },
    ...extra,
  };
}

describe("PROMPTS and MODEL", () => {
  it("has first 5 prompt templates", () => {
    assert.equal(PROMPTS.length, 5);
    assert.equal(PROMPTS[0], "best {category} in {city}");
    assert.equal(PROMPTS[4], "recommend a good {category} in {city} with great reviews");
  });
  it("uses Llama 3.3 model id", () => {
    assert.equal(MODEL, "@cf/meta/llama-3.3-70b-instruct-fp8-fast");
  });
});

describe("parseNames", () => {
  it("parses numbered and markdown lists", () => {
    const text = `1. **Bright Smile Dental**
2. Happy Teeth - best for kids
3. Care Dental: Plano
- *Family Dentist Co*
• Apex Orthodontics
UNKNOWN`;
    assert.deepEqual(parseNames(text), [
      "Bright Smile Dental",
      "Happy Teeth",
      "Care Dental",
      "Family Dentist Co",
      "Apex Orthodontics",
    ]);
  });

  it("drops UNKNOWN and empties, max 5", () => {
    const text = `1. A
2. B
3. C
4. D
5. E
6. F`;
    assert.deepEqual(parseNames(text), ["A", "B", "C", "D", "E"]);
  });
});

describe("namesMatch / mentioned", () => {
  it("matches ignoring the/llc/inc/dds/pllc", () => {
    assert.equal(namesMatch("The Bright Smile LLC", "Bright Smile"), true);
    assert.equal(namesMatch("Smith DDS", "Smith"), true);
    assert.equal(namesMatch("Acme Inc", "Acme PLLC"), true);
    assert.equal(namesMatch("Other Place", "Bright Smile"), false);
  });
});

describe("handleAiCheck validation", () => {
  it("returns 400 for missing category/city", async () => {
    const r = await readJson(await handleAiCheck(req({ category: "", city: "Plano" }), {}));
    assert.equal(r.status, 400);
    assert.ok(r.body.error);

    const r2 = await readJson(await handleAiCheck(req({ category: "dentist" }), {}));
    assert.equal(r2.status, 400);
  });

  it("returns 400 for invalid charset / length", async () => {
    const r = await readJson(
      await handleAiCheck(req({ category: "a", city: "Plano" }), {}),
    );
    assert.equal(r.status, 400);

    const r2 = await readJson(
      await handleAiCheck(
        req({ category: "dentist<script>", city: "Plano" }),
        {},
      ),
    );
    assert.equal(r2.status, 400);
  });

  it("returns 400 for honeypot website", async () => {
    const r = await readJson(
      await handleAiCheck(
        req({ category: "dentist", city: "Plano", website: "http://spam" }),
        {},
      ),
    );
    assert.equal(r.status, 400);
  });
});

describe("handleAiCheck rate limit", () => {
  it("returns 429 when AI_CHECK_LIMIT denies", async () => {
    const env = {
      AI_CHECK_LIMIT: {
        async limit() {
          return { success: false };
        },
      },
      AI: {
        async run() {
          return { response: "1. Test Biz" };
        },
      },
    };
    const r = await readJson(
      await handleAiCheck(
        req({ category: "dentist", city: "Plano" }, { "CF-Connecting-IP": "1.2.3.4" }),
        env,
      ),
    );
    assert.equal(r.status, 429);
    assert.equal(
      r.body.error,
      "Too many checks in a minute. Please wait a minute and try again.",
    );
  });

  it("skips limiter and daily counter when CF-Connecting-IP missing", async () => {
    const cache = installFakeCaches();
    let limitCalls = 0;
    const env = {
      AI_CHECK_LIMIT: {
        async limit() {
          limitCalls += 1;
          return { success: true };
        },
      },
      AI: {
        async run() {
          return { response: "1. Test Biz" };
        },
      },
    };
    try {
      const r = await readJson(
        await handleAiCheck(req({ category: "dentist", city: "Plano" }), env),
      );
      assert.equal(r.status, 200);
      assert.equal(limitCalls, 0);
      const counterKeys = [...cache.store.keys()].filter((k) => k.includes("/rl-"));
      assert.equal(counterKeys.length, 0);
    } finally {
      uninstallFakeCaches();
    }
  });

  it("returns 429 on 11th distinct-city miss; first 10 are 200", async () => {
    const cache = installFakeCaches();
    const env = okAiEnv();
    const ipHeaders = { "CF-Connecting-IP": "9.9.9.9" };
    try {
      for (let i = 0; i < DAILY_LIMIT; i++) {
        const r = await readJson(
          await handleAiCheck(
            req({ category: "dentist", city: `City${i}` }, ipHeaders),
            env,
          ),
        );
        assert.equal(r.status, 200, `expected 200 for check ${i + 1}`);
      }
      const r11 = await readJson(
        await handleAiCheck(
          req({ category: "dentist", city: "CityOverflow" }, ipHeaders),
          env,
        ),
      );
      assert.equal(r11.status, 429);
      assert.equal(
        r11.body.error,
        `You've used today's ${DAILY_LIMIT} free checks. Please try again tomorrow.`,
      );
      const counterKeys = [...cache.store.keys()].filter((k) => k.includes(`rl-${CACHE_VERSION}`));
      assert.equal(counterKeys.length, 1);
      assert.ok(counterKeys[0].includes(`rl-${CACHE_VERSION}/`));
    } finally {
      uninstallFakeCaches();
    }
  });

  it("cache hits do not increment daily counter", async () => {
    const cache = installFakeCaches();
    let runCount = 0;
    const env = {
      AI_CHECK_LIMIT: {
        async limit() {
          return { success: true };
        },
      },
      AI: {
        async run() {
          runCount += 1;
          return { response: "1. Cached Biz" };
        },
      },
    };
    const ipHeaders = { "CF-Connecting-IP": "8.8.8.8" };
    try {
      const first = await readJson(
        await handleAiCheck(
          req({ category: "dentist", city: "Plano" }, ipHeaders),
          env,
        ),
      );
      assert.equal(first.status, 200);
      assert.equal(runCount, 5);
      const counterKey = [...cache.store.keys()].find((k) => k.includes(`rl-${CACHE_VERSION}`));
      assert.ok(counterKey);
      const countAfterFirst = parseInt(cache.store.get(counterKey).body, 10);
      assert.equal(countAfterFirst, 1);

      for (let i = 0; i < 15; i++) {
        const r = await readJson(
          await handleAiCheck(
            req({ category: "dentist", city: "Plano" }, ipHeaders),
            env,
          ),
        );
        assert.equal(r.status, 200);
        assert.equal(r.body.cached, true);
      }
      assert.equal(runCount, 5);
      assert.equal(parseInt(cache.store.get(counterKey).body, 10), 1);
      const resultKeys = [...cache.store.keys()].filter((k) => k.includes(`res-${CACHE_VERSION}`));
      assert.equal(resultKeys.length, 1);
      assert.ok(resultKeys[0].includes(`res-${CACHE_VERSION}/`));
    } finally {
      uninstallFakeCaches();
    }
  });

  it("AI failure (502) does not increment the daily counter", async () => {
    const cache = installFakeCaches();
    const env = {
      AI_CHECK_LIMIT: {
        async limit() {
          return { success: true };
        },
      },
      AI: {
        async run() {
          throw new Error("boom");
        },
      },
    };
    try {
      const r = await readJson(
        await handleAiCheck(
          req({ category: "dentist", city: "Plano" }, { "CF-Connecting-IP": "7.7.7.7" }),
          env,
        ),
      );
      assert.equal(r.status, 502);
      const counterKeys = [...cache.store.keys()].filter((k) => k.includes("/rl-"));
      assert.equal(counterKeys.length, 0);
    } finally {
      uninstallFakeCaches();
    }
  });

  it("exports CACHE_VERSION v3 and DAILY_LIMIT 10", () => {
    assert.equal(CACHE_VERSION, "v3");
    assert.equal(DAILY_LIMIT, 10);
  });
});

describe("handleAiCheck AI", () => {
  it("returns 503 when AI binding missing", async () => {
    const env = {
      AI_CHECK_LIMIT: {
        async limit() {
          return { success: true };
        },
      },
    };
    const r = await readJson(
      await handleAiCheck(req({ category: "dentist", city: "Plano, TX" }), env),
    );
    assert.equal(r.status, 503);
    assert.equal(r.body.error, "AI is not configured.");
  });

  it("returns 502 when every AI.run throws", async () => {
    const env = {
      AI_CHECK_LIMIT: {
        async limit() {
          return { success: true };
        },
      },
      AI: {
        async run() {
          throw new Error("boom");
        },
      },
    };
    const r = await readJson(
      await handleAiCheck(req({ category: "dentist", city: "Plano" }), env),
    );
    assert.equal(r.status, 502);
    assert.match(r.body.error, /AI check failed/);
  });

  it("aggregates counts and mentioned matching", async () => {
    const answers = [
      "1. Bright Smile Dental\n2. Care Dental",
      "1. Bright Smile Dental\n2. Happy Teeth",
      "1. Care Dental",
      "1. Bright Smile Dental",
      "UNKNOWN",
    ];
    let i = 0;
    const env = {
      AI_CHECK_LIMIT: {
        async limit() {
          return { success: true };
        },
      },
      AI: {
        async run() {
          return { response: answers[i++] };
        },
      },
    };
    const r = await readJson(
      await handleAiCheck(
        req({ category: "dentist", city: "Plano", name: "Bright Smile" }),
        env,
      ),
    );
    assert.equal(r.status, 200);
    assert.equal(r.body.model, MODEL);
    assert.equal(r.body.route, "Cloudflare Workers AI");
    assert.equal(r.body.category, "dentist");
    assert.equal(r.body.city, "Plano");
    assert.equal(r.body.name, "Bright Smile");
    assert.equal(r.body.prompts.length, 5);
    assert.equal(r.body.mentioned, true);
    assert.equal(r.body.mentionedIn, 3);
    assert.equal(r.body.businesses[0].name, "Bright Smile Dental");
    assert.equal(r.body.businesses[0].count, 3);
    const care = r.body.businesses.find((b) => b.name === "Care Dental");
    assert.equal(care.count, 2);
    assert.ok(r.body.note);
  });

  it("includes failedPrompts when some fail", async () => {
    let n = 0;
    const env = {
      AI_CHECK_LIMIT: {
        async limit() {
          return { success: true };
        },
      },
      AI: {
        async run() {
          n += 1;
          if (n <= 2) throw new Error("fail");
          return { response: "1. Solo Clinic" };
        },
      },
    };
    const r = await readJson(
      await handleAiCheck(req({ category: "dentist", city: "Austin" }), env),
    );
    assert.equal(r.status, 200);
    assert.equal(r.body.failedPrompts, 2);
    assert.ok(r.body.businesses.some((b) => b.name === "Solo Clinic"));
  });
});

describe("aiCheckPage", () => {
  it("returns HTML with required copy and no price/ChatGPT", async () => {
    const res = aiCheckPage();
    assert.equal(res.status, 200);
    const html = await res.text();
    assert.match(html, /Does AI recommend you\? Free check \| Prisqo/);
    assert.match(html, /<h1>Does AI recommend you\?<\/h1>/);
    assert.match(html, /canonical.*prisqo\.vilouraai\.com\/ai-check/);
    assert.match(html, /Run the free check/);
    assert.match(html, /name="website"/);
    assert.match(html, /mailto:vilouraai@gmail\.com/);
    assert.doesNotMatch(html, /ChatGPT/);
    assert.doesNotMatch(html, /\$/);
    assert.doesNotMatch(html, /\b19\b/);
    assert.doesNotMatch(html, /pricing/i);
  });
});
