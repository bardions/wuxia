/**
 * Helper to compute reading time estimate based on character/word counts.
 * Average reading speed: ~200-250 words per minute for narrative prose.
 */
export function estimateReadingTime(text?: string | null): string {
  if (!text || !text.trim()) {
    return "1 min read";
  }

  const words = text.trim().split(/\s+/).length;
  const minutes = Math.max(1, Math.ceil(words / 200));

  return `${minutes} min read`;
}
