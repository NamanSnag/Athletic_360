import { useRouter } from 'expo-router';
import React from 'react';
import { Text, View } from 'react-native';

import { AppShell } from '@/components/AppShell';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { ScreenContainer } from '@/components/ScreenContainer';
import { useAuthStore } from '@/stores/authStore';
import { useTheme } from '@/theme';

export default function DashboardScreen() {
  const { colors, spacing, typography } = useTheme();
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const activeContext = useAuthStore((s) => s.activeContext);
  const clearSession = useAuthStore((s) => s.clearSession);

  return (
    <AppShell title="Workspace" subtitle="Role & organization scoped shell">
      <ScreenContainer>
        <Card style={{ gap: spacing.md }}>
          <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
            <Text style={[typography.h2, { color: colors.primary }]}>
              {user ? `Welcome, ${user.displayName}` : 'Workspace Shell'}
            </Text>
            <Badge label={activeContext?.role ?? 'Unauthenticated Shell'} variant="accent" />
          </View>
          <Text style={[typography.body, { color: colors.textSecondary }]}>
            This layout adapts automatically between the desktop Web sidebar and mobile bottom
            navigation while sharing theme tokens and TanStack Query / Zustand state.
          </Text>
          <View style={{ flexDirection: 'row', gap: spacing.md }}>
            <Button
              label="Clear Session"
              variant="outline"
              onPress={async () => {
                await clearSession();
                router.replace('/');
              }}
            />
          </View>
        </Card>
      </ScreenContainer>
    </AppShell>
  );
}
