import { useQuery } from '@tanstack/react-query';
import { useRouter } from 'expo-router';
import React from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { AppShell } from '@/components/AppShell';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { ScreenContainer } from '@/components/ScreenContainer';
import { systemApi } from '@/lib/api';
import { useAuthStore } from '@/stores/authStore';
import { useTheme } from '@/theme';

export default function OverviewScreen() {
  const { colors, spacing, typography } = useTheme();
  const router = useRouter();
  const accessToken = useAuthStore((s) => s.accessToken);
  const user = useAuthStore((s) => s.user);

  const healthQuery = useQuery({
    queryKey: ['system', 'health'],
    queryFn: systemApi.getHealth,
  });

  const sportsQuery = useQuery({
    queryKey: ['system', 'sports'],
    queryFn: systemApi.listSports,
  });

  return (
    <AppShell
      title="Athletic_360"
      subtitle="Rollball-first sports management & athlete ecosystem"
    >
      <ScreenContainer>
        <Card style={{ gap: spacing.md }}>
          <View style={styles.rowBetween}>
            <Text style={[typography.h2, { color: colors.primary }]}>
              Platform Architecture Ready
            </Text>
            <Badge label="Release 1 · Rollball" variant="accent" />
          </View>
          <Text style={[typography.body, { color: colors.textSecondary }]}>
            Unified Expo Web, iOS, and Android client connected to the FastAPI + PostgreSQL + Redis
            modular monolith.
          </Text>
          <View style={styles.actions}>
            {accessToken && user ? (
              <>
                <Button label="My Profile" onPress={() => router.push('/profile' as never)} />
                <Button
                  label="Open Workspace"
                  variant="secondary"
                  onPress={() => router.push('/dashboard')}
                />
              </>
            ) : (
              <>
                <Button label="Sign In" onPress={() => router.push('/login')} />
                <Button
                  label="Create Account"
                  variant="secondary"
                  onPress={() => router.push('/signup' as never)}
                />
              </>
            )}
          </View>
        </Card>

        <View style={styles.grid}>
          <Card style={styles.gridCard}>
            <View style={styles.rowBetween}>
              <Text style={[typography.h3, { color: colors.primary }]}>Backend API</Text>
              <Badge
                label={healthQuery.isSuccess ? 'Connected' : healthQuery.isLoading ? 'Checking' : 'Offline'}
                variant={healthQuery.isSuccess ? 'verified' : healthQuery.isLoading ? 'pending' : 'danger'}
              />
            </View>
            <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
              {healthQuery.data
                ? `${healthQuery.data.service} v${healthQuery.data.version} (${healthQuery.data.environment})`
                : 'Start Docker Compose backend to inspect live /health status.'}
            </Text>
          </Card>

          <Card style={styles.gridCard}>
            <View style={styles.rowBetween}>
              <Text style={[typography.h3, { color: colors.primary }]}>Sports Registry</Text>
              <Badge label="FR-0001" variant="selfReported" />
            </View>
            <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
              {sportsQuery.data && sportsQuery.data.length > 0
                ? `Active: ${sportsQuery.data.map((s) => s.name).join(', ')}`
                : 'Rollball enabled in Release 1; multi-sport adapters isolated in sports_engine.'}
            </Text>
          </Card>

          <Card style={styles.gridCard}>
            <View style={styles.rowBetween}>
              <Text style={[typography.h3, { color: colors.primary }]}>Trust & Verification</Text>
              <Badge label="Verified" variant="verified" />
            </View>
            <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
              Design system separates Verified, Pending, and Self-Reported records across profiles
              and match stats.
            </Text>
          </Card>
        </View>
      </ScreenContainer>
    </AppShell>
  );
}

const styles = StyleSheet.create({
  rowBetween: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
    flexWrap: 'wrap',
  },
  actions: {
    flexDirection: 'row',
    gap: 12,
    flexWrap: 'wrap',
  },
  grid: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 16,
  },
  gridCard: {
    flexGrow: 1,
    flexBasis: 280,
    gap: 8,
  },
});
