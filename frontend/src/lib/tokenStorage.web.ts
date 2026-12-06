/**
 * Web token storage adapter.
 * On Expo Web, refresh tokens reside in FastAPI HttpOnly cookies;
 * client storage never holds refresh or access tokens.
 */
export const tokenStorage = {
  async getRefreshToken(): Promise<string | null> {
    return null;
  },
  async setRefreshToken(_token: string): Promise<void> {
    // Handled via HttpOnly cookie by backend on Web
  },
  async clearRefreshToken(): Promise<void> {
    // Cleared via backend logout endpoint on Web
  },
};
