export type SearchStateUpdates = Record<string, string | null>;

export function createSearchStateHref(
  pathname: string,
  currentSearch: { toString(): string },
  updates: SearchStateUpdates,
): string {
  const params = new URLSearchParams(currentSearch.toString());
  for (const [key, value] of Object.entries(updates)) {
    if (value === null) params.delete(key);
    else params.set(key, value);
  }
  const query = params.toString();
  return query ? `${pathname}?${query}` : pathname;
}
