export type AuthFieldErrors = Record<string, string>;

export function validateEmail(email: string): string | undefined {
  if (!email.trim()) return "Enter your email.";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return "Enter a valid email address.";
  return undefined;
}

export function validatePassword(password: string): string | undefined {
  if (!password) return "Enter your password.";
  if (password.length < 10) return "Use at least 10 characters.";
  return undefined;
}

export function validateUsername(username: string): string | undefined {
  if (!username.trim()) return "Choose a keeper name.";
  if (username.trim().length < 3) return "Use at least 3 characters.";
  return undefined;
}