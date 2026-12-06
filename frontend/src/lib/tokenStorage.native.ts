import * as SecureStore from 'expo-secure-store';

const REFRESH_TOKEN_KEY = 'athletic360_refresh_token';

/**
 * Native token storage adapter using hardware-backed SecureStore.
 * Refresh tokens are never placed in AsyncStorage.
 */
export const tokenStorage = {
  async getRefreshToken(): Promise<string | null> {
    return SecureStore.getItemAsync(REFRESH_TOKEN_KEY);
  },
  async setRefreshToken(token: string): Promise<void> {
    await SecureStore.setItemAsync(REFRESH_TOKEN_KEY, token);
  },
  async clearRefreshToken(): Promise<void> {
    await SecureStore.deleteItemAsync(REFRESH_TOKEN_KEY);
  },
};
