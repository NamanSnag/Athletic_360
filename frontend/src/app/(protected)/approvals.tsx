import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import React, { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { AppShell } from '@/components/AppShell';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { ScreenContainer } from '@/components/ScreenContainer';
import { TextField } from '@/components/TextField';
import { approvalsApi } from '@/lib/api';
import { ApiError } from '@/lib/apiClient';
import type { VerificationStatus } from '@/lib/types';
import { useAuthStore } from '@/stores/authStore';
import { useTheme } from '@/theme';

export default function ApprovalsScreen() {
  const { colors, radii, spacing, typography } = useTheme();
  const qc = useQueryClient();
  const userId = useAuthStore((s) => s.user?.id ?? null);

  const [statusFilter, setStatusFilter] = useState<VerificationStatus>('pending');
  const [rejectingKey, setRejectingKey] = useState<string | null>(null);
  const [rejectReason, setRejectReason] = useState('');
  const [actionError, setActionError] = useState<string | null>(null);

  const queueQuery = useQuery({
    queryKey: ['approvals', 'queue', userId, statusFilter],
    queryFn: () => approvalsApi.getQueue(statusFilter),
  });

  const decideOrgMutation = useMutation({
    mutationFn: ({
      orgId,
      decision,
      reason,
    }: {
      orgId: string;
      decision: 'approved' | 'rejected';
      reason?: string;
    }) => approvalsApi.decideOrganization(orgId, { decision, reason }),
    onSuccess: async () => {
      setRejectingKey(null);
      setRejectReason('');
      setActionError(null);
      await qc.invalidateQueries({ queryKey: ['approvals'] });
      await qc.invalidateQueries({ queryKey: ['directory'] });
    },
    onError: (err) => {
      setActionError(err instanceof ApiError ? err.message : 'Unable to submit decision.');
    },
  });

  const decideProfileMutation = useMutation({
    mutationFn: ({
      profileType,
      profileId,
      decision,
      reason,
    }: {
      profileType: 'player' | 'coach';
      profileId: string;
      decision: 'approved' | 'rejected';
      reason?: string;
    }) => approvalsApi.decideProfile(profileType, profileId, { decision, reason }),
    onSuccess: async () => {
      setRejectingKey(null);
      setRejectReason('');
      setActionError(null);
      await qc.invalidateQueries({ queryKey: ['approvals'] });
    },
    onError: (err) => {
      setActionError(err instanceof ApiError ? err.message : 'Unable to submit decision.');
    },
  });

  const data = queueQuery.data;
  const totalCount =
    (data?.organizations.length ?? 0) + (data?.players.length ?? 0) + (data?.coaches.length ?? 0);

  return (
    <AppShell
      title="Approvals Queue"
      subtitle="Hierarchical verification across Clubs, District, State, National, International & Super Admin"
    >
      <ScreenContainer>
        <View style={styles.tabRow}>
          {(['pending', 'verified', 'rejected'] as const).map((tab) => {
            const active = statusFilter === tab;
            return (
              <Pressable
                key={tab}
                onPress={() => {
                  setStatusFilter(tab);
                  setRejectingKey(null);
                  setActionError(null);
                }}
                style={[
                  styles.tab,
                  {
                    backgroundColor: active ? colors.primary : colors.surface,
                    borderColor: active ? colors.primary : colors.borderStrong,
                    borderRadius: radii.full,
                    paddingHorizontal: spacing.lg,
                    paddingVertical: spacing.xs + 2,
                  },
                ]}
              >
                <Text
                  style={[
                    typography.label,
                    { color: active ? colors.textOnPrimary : colors.primary },
                  ]}
                >
                  {tab.toUpperCase()}
                </Text>
              </Pressable>
            );
          })}
        </View>

        {actionError ? (
          <Text style={[typography.bodySmall, { color: colors.danger }]}>{actionError}</Text>
        ) : null}

        {queueQuery.isError ? (
          <Card>
            <Text style={[typography.bodySmall, { color: colors.danger }]}>
              {queueQuery.error instanceof ApiError
                ? queueQuery.error.message
                : 'You do not have permission to view this approval queue.'}
            </Text>
          </Card>
        ) : null}

        {!queueQuery.isLoading && !queueQuery.isError && totalCount === 0 ? (
          <Card>
            <Text style={[typography.body, { color: colors.textSecondary }]}>
              No {statusFilter} submissions found in your governance scope.
            </Text>
          </Card>
        ) : null}

        {data && data.organizations.length > 0 ? (
          <View style={{ gap: spacing.md }}>
            <Text style={[typography.h3, { color: colors.primary }]}>
              Associations & Clubs ({data.organizations.length})
            </Text>
            {data.organizations.map((org) => {
              const key = `org:${org.id}`;
              return (
                <Card key={org.id} style={{ gap: spacing.sm }}>
                  <View style={styles.rowBetween}>
                    <Text style={[typography.h3, { color: colors.primary }]}>
                      {org.name}
                    </Text>
                    <Badge label={org.org_type_name} variant="accent" />
                  </View>
                  <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
                    {org.state_name ? `State: ${org.state_name} · ` : ''}
                    {org.city ? `City: ${org.city} · ` : ''}
                    Email: {org.contact_email}
                  </Text>
                  <Text style={[typography.caption, { color: colors.primary }]}>
                    Routed Approver: {org.approver_label}
                  </Text>

                  {statusFilter === 'pending' ? (
                    <View style={{ gap: spacing.sm }}>
                      <View style={styles.actionsRow}>
                        <Button
                          label="Approve"
                          loading={decideOrgMutation.isPending}
                          onPress={() =>
                            decideOrgMutation.mutate({ orgId: org.id, decision: 'approved' })
                          }
                        />
                        <Button
                          label="Reject"
                          variant="outline"
                          onPress={() => {
                            setRejectingKey(key);
                            setRejectReason('');
                          }}
                        />
                      </View>
                      {rejectingKey === key ? (
                        <View style={{ gap: spacing.sm }}>
                          <TextField
                            label="Rejection Reason"
                            value={rejectReason}
                            onChangeText={setRejectReason}
                            placeholder="Explain why this application is rejected"
                          />
                          <Button
                            label="Confirm Rejection"
                            variant="secondary"
                            onPress={() =>
                              decideOrgMutation.mutate({
                                orgId: org.id,
                                decision: 'rejected',
                                reason: rejectReason,
                              })
                            }
                          />
                        </View>
                      ) : null}
                    </View>
                  ) : null}
                </Card>
              );
            })}
          </View>
        ) : null}

        {data && data.players.length > 0 ? (
          <View style={{ gap: spacing.md }}>
            <Text style={[typography.h3, { color: colors.primary }]}>
              Players ({data.players.length})
            </Text>
            {data.players.map((player) => {
              const key = `player:${player.id}`;
              return (
                <Card key={player.id} style={{ gap: spacing.sm }}>
                  <View style={styles.rowBetween}>
                    <Text style={[typography.h3, { color: colors.primary }]}>
                      {player.full_name}
                    </Text>
                    <Badge
                      label={player.is_minor ? 'Player (Under-18)' : 'Player'}
                      variant="accent"
                    />
                  </View>
                  <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
                    Height: {player.height_cm} cm · Weight: {player.weight_kg} kg ·{' '}
                    {player.dominant_side} · Positions: {player.playing_positions.join(', ')}{' '}
                    (Primary: {player.primary_position})
                  </Text>
                  <Text style={[typography.caption, { color: colors.primary }]}>
                    State: {player.state_name} · Approver: {player.approver_label}
                  </Text>

                  {statusFilter === 'pending' ? (
                    <View style={{ gap: spacing.sm }}>
                      <View style={styles.actionsRow}>
                        <Button
                          label="Approve"
                          loading={decideProfileMutation.isPending}
                          onPress={() =>
                            decideProfileMutation.mutate({
                              profileType: 'player',
                              profileId: player.id,
                              decision: 'approved',
                            })
                          }
                        />
                        <Button
                          label="Reject"
                          variant="outline"
                          onPress={() => {
                            setRejectingKey(key);
                            setRejectReason('');
                          }}
                        />
                      </View>
                      {rejectingKey === key ? (
                        <View style={{ gap: spacing.sm }}>
                          <TextField
                            label="Rejection Reason"
                            value={rejectReason}
                            onChangeText={setRejectReason}
                            placeholder="Explain what needs correction"
                          />
                          <Button
                            label="Confirm Rejection"
                            variant="secondary"
                            onPress={() =>
                              decideProfileMutation.mutate({
                                profileType: 'player',
                                profileId: player.id,
                                decision: 'rejected',
                                reason: rejectReason,
                              })
                            }
                          />
                        </View>
                      ) : null}
                    </View>
                  ) : null}
                </Card>
              );
            })}
          </View>
        ) : null}

        {data && data.coaches.length > 0 ? (
          <View style={{ gap: spacing.md }}>
            <Text style={[typography.h3, { color: colors.primary }]}>
              Coaches ({data.coaches.length})
            </Text>
            {data.coaches.map((coach) => {
              const key = `coach:${coach.id}`;
              return (
                <Card key={coach.id} style={{ gap: spacing.sm }}>
                  <View style={styles.rowBetween}>
                    <Text style={[typography.h3, { color: colors.primary }]}>
                      {coach.full_name}
                    </Text>
                    <Badge label="Coach" variant="accent" />
                  </View>
                  <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
                    {coach.experience_years} yrs experience · {coach.specialization || 'Rollball'}
                    {coach.certifications ? ` · ${coach.certifications}` : ''}
                  </Text>
                  <Text style={[typography.caption, { color: colors.primary }]}>
                    State: {coach.state_name} · Approver: {coach.approver_label}
                  </Text>

                  {statusFilter === 'pending' ? (
                    <View style={{ gap: spacing.sm }}>
                      <View style={styles.actionsRow}>
                        <Button
                          label="Approve"
                          loading={decideProfileMutation.isPending}
                          onPress={() =>
                            decideProfileMutation.mutate({
                              profileType: 'coach',
                              profileId: coach.id,
                              decision: 'approved',
                            })
                          }
                        />
                        <Button
                          label="Reject"
                          variant="outline"
                          onPress={() => {
                            setRejectingKey(key);
                            setRejectReason('');
                          }}
                        />
                      </View>
                      {rejectingKey === key ? (
                        <View style={{ gap: spacing.sm }}>
                          <TextField
                            label="Rejection Reason"
                            value={rejectReason}
                            onChangeText={setRejectReason}
                            placeholder="Explain what needs correction"
                          />
                          <Button
                            label="Confirm Rejection"
                            variant="secondary"
                            onPress={() =>
                              decideProfileMutation.mutate({
                                profileType: 'coach',
                                profileId: coach.id,
                                decision: 'rejected',
                                reason: rejectReason,
                              })
                            }
                          />
                        </View>
                      ) : null}
                    </View>
                  ) : null}
                </Card>
              );
            })}
          </View>
        ) : null}
      </ScreenContainer>
    </AppShell>
  );
}

const styles = StyleSheet.create({
  tabRow: {
    flexDirection: 'row',
    gap: 8,
    flexWrap: 'wrap',
  },
  tab: {
    borderWidth: 1,
  },
  rowBetween: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 8,
    flexWrap: 'wrap',
  },
  actionsRow: {
    flexDirection: 'row',
    gap: 10,
    flexWrap: 'wrap',
  },
});
