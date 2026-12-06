const DEFAULT_API_URL = 'http://localhost:8000';

export const env = {
  apiUrl: (process.env.EXPO_PUBLIC_API_URL ?? DEFAULT_API_URL).replace(/\/+$/, ''),
} as const;
