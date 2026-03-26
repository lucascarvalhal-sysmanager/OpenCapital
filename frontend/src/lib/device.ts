const DEVICE_ID_COOKIE = "device_id";

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const cookies = document.cookie ? document.cookie.split("; ") : [];
  for (const entry of cookies) {
    const [key, ...rest] = entry.split("=");
    if (key === name) return decodeURIComponent(rest.join("="));
  }
  return null;
}

export function getOrCreateDeviceId(): string {
  const existing = getCookie(DEVICE_ID_COOKIE);
  if (existing) return existing;

  const newId = crypto.randomUUID();
  // Persistent cookie — 10 years
  document.cookie = `${DEVICE_ID_COOKIE}=${newId}; Path=/; SameSite=Lax; Max-Age=${10 * 365 * 24 * 60 * 60}`;
  return newId;
}

export function getDeviceId(): string | null {
  return getCookie(DEVICE_ID_COOKIE);
}
