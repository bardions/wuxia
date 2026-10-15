// Display terminology for canonical terms. Resolved at render time only; data and logic keep canonical names.

export type TermKey =
  | "community_kind"
  | "community_member"
  | "founder"
  | "founding_elder"
  | "elder"
  | "disciple"
  | "practitioner"
  | "momentum"
  | "qi"
  | "cultivation"
  | "training"
  | "breakthrough"
  | "chronicle"
  | "tradition";

export interface TermForms {
  singular: string;
  plural: string;
}

export type TermTable = Record<TermKey, TermForms>;
export type TermCase = "lower" | "sentence" | "title";

export interface SectTerms {
  sect_id: string;
  pack_key: string | null;
  pack_version: string | null;
  terms: TermTable;
}

export interface TermOptions {
  plural?: boolean;
  case?: TermCase;
}

const same = (word: string): TermForms => ({ singular: word, plural: word });
const regular = (word: string): TermForms => ({ singular: word, plural: `${word}s` });

// Shown until the server table loads, and whenever it cannot be loaded. Matches the Wuxia pack.
export const DEFAULT_TERMS: TermTable = {
  community_kind: regular("sect"),
  community_member: regular("disciple"),
  founder: regular("sect master"),
  founding_elder: regular("founding elder"),
  elder: regular("elder"),
  disciple: regular("disciple"),
  practitioner: regular("cultivator"),
  momentum: same("momentum"),
  qi: same("qi"),
  cultivation: same("cultivation"),
  training: same("training"),
  breakthrough: regular("breakthrough"),
  chronicle: regular("chronicle"),
  tradition: regular("tradition"),
};

// Must stay identical to apply_case() in the backend term resolver.
export function applyCase(text: string, termCase: TermCase = "lower"): string {
  if (termCase === "sentence") return text.slice(0, 1).toUpperCase() + text.slice(1);
  if (termCase === "title") return text.replace(/(^|[\s-])(\S)/gu, (_m, sep: string, ch: string) => sep + ch.toUpperCase());
  return text;
}

export function resolveTerm(table: Partial<TermTable> | undefined, key: TermKey, options: TermOptions = {}): string {
  const forms = table?.[key] ?? DEFAULT_TERMS[key];
  return applyCase(options.plural ? forms.plural : forms.singular, options.case ?? "lower");
}

const PLACEHOLDER = /\{([a-z_]+)(?::([a-z,]+))?\}/g;

// Unknown keys or modifiers are left as written so a typo never breaks a page.
export function formatTerms(template: string, table: Partial<TermTable> | undefined): string {
  return template.replace(PLACEHOLDER, (whole, key: string, modifiers?: string) => {
    if (!(key in DEFAULT_TERMS)) return whole;
    const mods = modifiers ? modifiers.split(",") : [];
    if (mods.some((mod) => !["plural", "sentence", "title"].includes(mod))) return whole;
    const termCase: TermCase = mods.includes("title") ? "title" : mods.includes("sentence") ? "sentence" : "lower";
    return resolveTerm(table, key as TermKey, { plural: mods.includes("plural"), case: termCase });
  });
}
