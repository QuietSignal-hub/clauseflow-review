// Remembers the chosen demo persona. Storage can be unavailable (private windows, blocked
// site data), so every access is wrapped and the app works without it.

const KEY = "clauseflow.demoUser";

export function readStoredDemoUser(): string | null {
  try {
    return window.localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

export function storeDemoUser(email: string): void {
  try {
    window.localStorage.setItem(KEY, email);
  } catch {
    /* storage unavailable: the choice lasts for this page load only */
  }
}

export function clearStoredDemoUser(): void {
  try {
    window.localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
}
