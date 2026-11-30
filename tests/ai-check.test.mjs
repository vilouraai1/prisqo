import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  PROMPTS,
  MODEL,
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
      await handleAiCheck(req({ category: "dentist", city: "Plano" }), env),
    );
    assert.equal(r.status, 429);
    assert.match(r.body.error, /Too many checks/);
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
