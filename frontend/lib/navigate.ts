/**
 * Load a page in full, so every component starts again with the new session.
 * In its own module so tests can replace it (jsdom cannot change page).
 */
export function goTo(url: string): void {
  window.location.assign(url);
}
