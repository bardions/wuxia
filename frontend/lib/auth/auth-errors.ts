export function authErrorMessage(status: number): string {
  if (status === 401) return "The email or password was not recognized.";
  if (status === 409) return "That email is already associated with an account.";
  if (status === 429) return "Too many attempts. Wait a moment, then try again.";
  if (status >= 500) return "The sect archive is temporarily unavailable.";
  return "Something interrupted the exchange. Please try again.";
}