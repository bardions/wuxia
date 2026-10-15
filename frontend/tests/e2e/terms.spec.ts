import { expect, test } from "@playwright/test";
import type { BrowserContext, Page } from "@playwright/test";
import { DEFAULT_TERMS, applyCase, formatTerms, resolveTerm, type TermKey, type TermTable } from "../../lib/terms";
import { deriveAgentRole } from "../../lib/agent-identity";
import type { Agent } from "../../lib/types";

// Mirrors the backend resolver examples (tests/unit/domain/test_term_resolver.py).
type Example = [singular: string, plural: string, title: string];
const EXAMPLES: Record<string, Partial<Record<TermKey, Example>>> = {
  wuxia: {
    community_kind: ["sect", "sects", "Sect"],
    community_member: ["disciple", "disciples", "Disciple"],
    founder: ["sect master", "sect masters", "Sect Master"],
    founding_elder: ["founding elder", "founding elders", "Founding Elder"],
    elder: ["elder", "elders", "Elder"],
    practitioner: ["cultivator", "cultivators", "Cultivator"],
    momentum: ["momentum", "momentum", "Momentum"],
    qi: ["qi", "qi", "Qi"],
    cultivation: ["cultivation", "cultivation", "Cultivation"],
  },
  nordic: {
    community_kind: ["clan", "clans", "Clan"],
    community_member: ["clan member", "clan members", "Clan Member"],
    founder: ["chieftain", "chieftains", "Chieftain"],
    founding_elder: ["law-speaker", "law-speakers", "Law-Speaker"],
    elder: ["hearth-elder", "hearth-elders", "Hearth-Elder"],
    practitioner: ["raider", "raiders", "Raider"],
    momentum: ["wind", "wind", "Wind"],
    qi: ["ember", "ember", "Ember"],
    cultivation: ["forging", "forging", "Forging"],
  },
  scholar: {
    community_kind: ["order", "orders", "Order"],
    community_member: ["fellow", "fellows", "Fellow"],
    founder: ["magister", "magistri", "Magister"],
    founding_elder: ["founding prior", "founding priors", "Founding Prior"],
    elder: ["prior", "priors", "Prior"],
    practitioner: ["scholar", "scholars", "Scholar"],
    momentum: ["diligence", "diligence", "Diligence"],
    qi: ["grace", "grace", "Grace"],
    cultivation: ["study", "study", "Study"],
  },
  great_river: {
    community_kind: ["lineage", "lineages", "Lineage"],
    community_member: ["kinsperson", "kin", "Kinsperson"],
    founder: ["lineage head", "lineage heads", "Lineage Head"],
    founding_elder: ["first elder", "first elders", "First Elder"],
    elder: ["elder", "elders", "Elder"],
    practitioner: ["keeper", "keepers", "Keeper"],
    momentum: ["current", "current", "Current"],
    qi: ["flow", "flow", "Flow"],
    cultivation: ["tending", "tending", "Tending"],
  },
};

function tableFor(culture: string): Partial<TermTable> {
  const table: Partial<TermTable> = {};
  for (const [key, [singular, plural]] of Object.entries(EXAMPLES[culture]) as [TermKey, Example][]) {
    table[key] = { singular, plural };
  }
  return table;
}

for (const culture of Object.keys(EXAMPLES)) {
  test(`terms resolve for ${culture}`, () => {
    const table = tableFor(culture);
    for (const [key, [singular, plural, title]] of Object.entries(EXAMPLES[culture]) as [TermKey, Example][]) {
      expect(resolveTerm(table, key)).toBe(singular);
      expect(resolveTerm(table, key, { plural: true })).toBe(plural);
      expect(resolveTerm(table, key, { case: "title" })).toBe(title);
    }
  });
}

test("default terms match the Wuxia pack so existing wording does not change", () => {
  for (const [key, [singular, plural]] of Object.entries(EXAMPLES.wuxia) as [TermKey, Example][]) {
    expect(DEFAULT_TERMS[key]).toEqual({ singular, plural });
  }
  expect(resolveTerm(undefined, "community_kind", { case: "title" })).toBe("Sect");
});

test("templates render per culture and leave unknown placeholders alone", () => {
  const copy = "People of the {community_kind:title}: 3 {community_member:plural}, led by a {founder:title}";
  expect(formatTerms(copy, tableFor("nordic"))).toBe("People of the Clan: 3 clan members, led by a Chieftain");
  expect(formatTerms(copy, tableFor("great_river"))).toBe("People of the Lineage: 3 kin, led by a Lineage Head");
  expect(formatTerms("{stranger} and {elder:shout}", tableFor("scholar"))).toBe("{stranger} and {elder:shout}");
});

test("case rules match the backend", () => {
  expect(applyCase("hearth-elder", "title")).toBe("Hearth-Elder");
  expect(applyCase("sect master", "sentence")).toBe("Sect master");
  expect(applyCase("", "title")).toBe("");
});

test("role labels use the culture's words while roles stay canonical", () => {
  const elder = { id: "a", name: "Gudrun", cultivation_stage: "foundation", loyalty: 1, qi_affinity: 1, traits: [{ role: "founding_elder" }] } as Agent;
  expect(deriveAgentRole(elder).label).toBe("Founding Elder");
  expect(deriveAgentRole(elder, tableFor("nordic")).label).toBe("Law-Speaker");
  expect(deriveAgentRole(elder, tableFor("nordic"))).toMatchObject({ isElder: true, isMaster: false });
});

// --- People page: wording is resolved at the UI boundary ------------------------------

const origins = ["http://127.0.0.1:3000", "http://localhost:3000", "http://127.0.0.1:13000", "http://localhost:13000"];

async function openPeople(page: Page, context: BrowserContext, terms: { status: number; body: unknown }) {
  await context.addCookies(
    origins.flatMap((url) => [
      { name: "wuxia_access_token", value: "access-token", url },
      { name: "wuxia_csrf_token", value: "csrf-test-token", url },
    ]),
  );
  const json = (body: unknown, status = 200) => ({ status, contentType: "application/json", body: JSON.stringify(body) });
  await page.route("**/api/backend/api/v1/player", (route) =>
    route.fulfill(json({ id: "p1", username: "keeper", email: "k@example.com", arrival_letter_completed_at: "2026-09-01T00:00:00Z", sects: [{ id: "sect-1", name: "Stonefjord", tier: "sky", sect_age: 1, momentum_current: 72, momentum_cap: 100 }] })),
  );
  await page.route("**/api/backend/api/v1/notifications/summary", (route) => route.fulfill(json({ unread_count: 0 })));
  await page.route("**/api/backend/api/v1/notifications", (route) => route.fulfill(json([])));
  await page.route("**/api/backend/api/v1/events**", (route) => route.fulfill(json([])));
  await page.route("**/api/backend/api/v1/relationships/history**", (route) => route.fulfill(json([])));
  await page.route("**/api/backend/api/v1/agents**", (route) =>
    route.fulfill(json([
      { id: "agent-1", sect_id: "sect-1", name: "Gudrun of Ravenhold", cultivation_stage: "Foundation", loyalty: 0.9, qi_affinity: 0.8, traits: [{ role: "founding_elder" }], goals: [] },
      { id: "agent-2", sect_id: "sect-1", name: "Leif of Ashvik", cultivation_stage: "Breath Gathering", loyalty: 0.7, qi_affinity: 0.6, traits: [{ role: "disciple" }], goals: [] },
    ])),
  );
  await page.route("**/api/backend/api/v1/sects/sect-1/terms", (route) => route.fulfill(json(terms.body, terms.status)));
  await page.goto("/agents");
}

test("People page speaks the sect's culture", async ({ page, context }) => {
  const nordic = { sect_id: "sect-1", pack_key: "nordic", pack_version: "1.0.0", terms: { ...DEFAULT_TERMS, ...tableFor("nordic"), disciple: { singular: "oathsworn", plural: "oathsworn" } } };
  await openPeople(page, context, { status: 200, body: nordic });
  await expect(page.getByRole("heading", { name: "People of the Clan" })).toBeVisible();
  await expect(page.getByText("Oathsworn & Hearth-Elders")).toBeVisible();
  await expect(page.getByText("Law-Speaker", { exact: true })).toBeVisible();
  await expect(page.getByText("The Oathsworn (1)")).toBeVisible();
  await expect(page.getByText("People of the Sect")).toHaveCount(0);
});

test("People page keeps the default wording when terms cannot be loaded", async ({ page, context }) => {
  await openPeople(page, context, { status: 503, body: { detail: "unavailable" } });
  await expect(page.getByRole("heading", { name: "People of the Sect" })).toBeVisible();
  await expect(page.getByText("Founding Elder", { exact: true })).toBeVisible();
  await expect(page.getByText("The Disciples (1)")).toBeVisible();
});
