import { QueryClientProvider } from '@tanstack/react-query';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import React, { useEffect } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { hydrateSessionOnce } from '@/lib/api';
import { queryClient } from '@/lib/queryClient';
import { ThemeProvider } from '@/theme';

function SessionBootstrap() {
  useEffect(() => {
    hydrateSessionOnce().catch(() => false);
  }, []);
  return null;
}

export default function RootLayout() {
  return (
    <SafeAreaProvider>
      <QueryClientProvider client={queryClient}>
        <ThemeProvider>
          <SessionBootstrap />
          <StatusBar style="dark" />
          <Stack screenOptions={{ headerShown: false }} />
        </ThemeProvider>
      </QueryClientProvider>
    </SafeAreaProvider>
  );
}
