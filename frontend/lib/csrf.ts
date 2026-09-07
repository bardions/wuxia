const CSRF_COOKIE_NAME = "wuxia_csrf_token";

export function getCsrfToken(): string | undefined {
  if (typeof document === "undefined") {
    return undefined;
  }

  const cookie = document.cookie
    .split(";")
    .map((part) => part.trim())
    .find((part) => part.startsWith(`${CSRF_COOKIE_NAME}=`));

  if (!cookie) {
    return undefined;
  }

  const [, value] = cookie.split("=");
  return value ? decodeURIComponent(value) : undefined;
}
