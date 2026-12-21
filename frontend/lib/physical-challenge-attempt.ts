import { z } from "zod";

const KEY = "wuxia_pending_physical_challenge";
const AttemptSchema = z.object({
  playerId: z.string(), sectId: z.string(), performerAgentId: z.string(),
  challengeId: z.string(), idempotencyKey: z.string().min(8).max(160),
});
export type PhysicalChallengeAttempt = z.infer<typeof AttemptSchema>;

export function clearPhysicalChallengeAttempt() {
  window.sessionStorage.removeItem(KEY);
}

export function readPhysicalChallengeAttempt(playerId: string, sectId: string) {
  const raw = window.sessionStorage.getItem(KEY);
  if (raw === null) return null;
  const attempt = AttemptSchema.parse(JSON.parse(raw));
  if (attempt.playerId !== playerId || attempt.sectId !== sectId) {
    clearPhysicalChallengeAttempt();
    return null;
  }
  return attempt;
}

export function savePhysicalChallengeAttempt(attempt: PhysicalChallengeAttempt) {
  window.sessionStorage.setItem(KEY, JSON.stringify(attempt));
}
