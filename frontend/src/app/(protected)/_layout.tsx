import { Redirect, Stack } from 'expo-router';
import React, { useEffect, useState } from 'react';
import { ActivityIndicator, View } from 'react-native';

import { hydrateSessionOnce } from '@/lib/api';
import { useAuthStore } from '@/stores/authStore';
import { useTheme } from '@/theme';

export default function ProtectedLayout() {
  const { colors } = useTheme();
  const accessToken = useAuthStore((s) => s.accessToken);
  const [restoreAttempted, setRestoreAttempted] = useState(false);

  useEffect(() => {
    if (accessToken || restoreAttempted) {
      return;
    }
    let mounted = true;
    hydrateSessionOnce()
      .catch(() => false)
      .finally(() => {
        if (mounted) {
          setRestoreAttempted(true);
        }
      });
    return () => {
      mounted = false;
    };
  }, [accessToken, restoreAttempted]);

  if (!accessToken && !restoreAttempted) {
    return (
      <View
        style={{
          flex: 1,
          alignItems: 'center',
          justifyContent: 'center',
          backgroundColor: colors.background,
        }}
      >
        <ActivityIndicator size="large" color={colors.primary} />
      </View>
    );
  }

  if (!accessToken) {
    return <Redirect href="/login" />;
  }

  return <Stack screenOptions={{ headerShown: false }} />;
}
