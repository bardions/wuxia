import type { Sect } from "./types";

export type RevealDay = 1 | 3 | 5 | 10 | 20;

export function getSectDay(sect?: Sect): number {
  const age = (sect as (Sect & { sect_age?: number; chronicle_day?: number }) | undefined)?.sect_age;
  const chronicleDay = (sect as (Sect & { sect_age?: number; chronicle_day?: number }) | undefined)?.chronicle_day;
  const day = age ?? chronicleDay;
  return typeof day === "number" && Number.isFinite(day) && day >= 1 ? Math.floor(day) : 1;
}

export function canReveal(day: number, threshold: RevealDay): boolean {
  return day >= threshold;
}

export function isEarlyGameRoute(pathname: string): boolean {
  return pathname === "/" || pathname.startsWith("/agents") || pathname.startsWith("/chronicles");
}
