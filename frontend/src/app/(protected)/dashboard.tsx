import { useRouter, type Href } from 'expo-router';
import React, { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { AppShell } from '@/components/AppShell';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { ScreenContainer } from '@/components/ScreenContainer';
import { authApi } from '@/lib/api';
import { ApiError } from '@/lib/apiClient';
import { hasAdminRole, useAuthStore } from '@/stores/authStore';
import { useTheme } from '@/theme';

export default function DashboardScreen() {
  const { colors, spacing, typography } = useTheme();
  const router = useRouter();
  const user = useAuthStore((s) => s.user);
  const roles = useAuthStore((s) => s.roles);
  const activeContext = useAuthStore((s) => s.activeContext);
  const setActiveContext = useAuthStore((s) => s.setActiveContext);
  const [switchError, setSwitchError] = useState<string | null>(null);

  const canApprove = hasAdminRole(roles);

  return (
    <AppShell title="Workspace" subtitle="Role & organization scoped shell">
      <ScreenContainer>
        <Card style={{ gap: spacing.md }}>
          <View style={styles.rowBetween}>
            <Text style={[typography.h2, { color: colors.primary }]}>
              {user ? `Welcome, ${user.displayName}` : 'Workspace'}
            </Text>
            <Badge label={activeContext?.role ?? 'Onboarding'} variant="accent" />
          </View>
          <Text style={[typography.body, { color: colors.textSecondary }]}>
            {user?.email ? `Signed in as ${user.email}. ` : ''}
            Manage your Rollball profile, switch between verified role contexts, or review
            approvals in your governance hierarchy.
          </Text>
          <View style={styles.actions}>
            <Button label="Profile & Onboarding" onPress={() => router.push('/profile' as Href)} />
            <Button
              label="International Tournaments"
              variant="outline"
              onPress={() => router.push('/tournaments' as Href)}
            />
            {canApprove ? (
              <Button
                label="Approvals Queue"
                variant="secondary"
                onPress={() => router.push('/approvals' as Href)}
              />
            ) : null}
            <Button
              label="Sign Out"
              variant="outline"
              onPress={async () => {
                await authApi.logout();
                router.replace('/login' as Href);
              }}
            />
          </View>
        </Card>

        {roles.length > 0 ? (
          <Card style={{ gap: spacing.sm }}>
            <Text style={[typography.h3, { color: colors.primary }]}>
              Assigned Role Contexts ({roles.length})
            </Text>
            {switchError ? (
              <Text style={[typography.bodySmall, { color: colors.danger }]}>{switchError}</Text>
            ) : null}
            {roles.map((roleItem, idx) => {
              const isSelected =
                activeContext?.roleCode === roleItem.roleCode &&
                activeContext?.organizationId === roleItem.organizationId;
              return (
                <View key={`${roleItem.roleCode ?? roleItem.role}-${idx}`} style={styles.rowBetween}>
                  <View>
                    <Text style={[typography.label, { color: colors.primary }]}>
                      {roleItem.role}
                    </Text>
                    <Text style={[typography.caption, { color: colors.textSecondary }]}>
                      {roleItem.organizationName ?? 'Platform Scope'}
                    </Text>
                  </View>
                  <Button
                    label={isSelected ? 'Active' : 'Switch'}
                    variant={isSelected ? 'secondary' : 'outline'}
                    disabled={isSelected}
                    onPress={async () => {
                      setSwitchError(null);
                      try {
                        const updated = await authApi.switchContext({
                          role_code: roleItem.roleCode ?? '',
                          organization_id: roleItem.organizationId,
                        });
                        setActiveContext({
                          role: updated.role_name,
                          roleCode: updated.role_code,
                          organizationId: updated.organization_id,
                          organizationName: updated.organization_name,
                          organizationLevel: updated.organization_level,
                        });
                      } catch (err) {
                        setSwitchError(
                          err instanceof ApiError ? err.message : 'Unable to switch context.',
                        );
                      }
                    }}
                  />
                </View>
              );
            })}
          </Card>
        ) : null}
      </ScreenContainer>
    </AppShell>
  );
}

const styles = StyleSheet.create({
  rowBetween: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 12,
    flexWrap: 'wrap',
  },
  actions: {
    flexDirection: 'row',
    gap: 12,
    flexWrap: 'wrap',
  },
});
