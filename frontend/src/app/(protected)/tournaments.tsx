import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import React, { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { AppShell } from '@/components/AppShell';
import { Badge, type BadgeVariant } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { ScreenContainer } from '@/components/ScreenContainer';
import { TextField } from '@/components/TextField';
import { tournamentsApi } from '@/lib/api';
import { ApiError } from '@/lib/apiClient';
import type { TournamentStatus } from '@/lib/types';
import { useAuthStore } from '@/stores/authStore';
import { useTheme } from '@/theme';

function tournamentStatusVariant(status: TournamentStatus): BadgeVariant {
  if (status === 'published') return 'verified';
  if (status === 'closed') return 'danger';
  return 'pending';
}

export default function TournamentsScreen() {
  const { colors, spacing, typography } = useTheme();
  const qc = useQueryClient();
  const roles = useAuthStore((s) => s.roles);
  const isSuperAdmin = roles.some((r) => r.roleCode === 'super_admin');

  const [title, setTitle] = useState('');
  const [hostLocation, setHostLocation] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [registrationDeadline, setRegistrationDeadline] = useState('');
  const [description, setDescription] = useState('');
  const [formError, setFormError] = useState<string | null>(null);
  const [formMessage, setFormMessage] = useState<string | null>(null);

  const tournamentsQuery = useQuery({
    queryKey: ['tournaments', isSuperAdmin ? 'all' : 'public'],
    queryFn: () => tournamentsApi.list(),
  });

  const createMutation = useMutation({
    mutationFn: tournamentsApi.create,
    onSuccess: async () => {
      setTitle('');
      setHostLocation('');
      setStartDate('');
      setEndDate('');
      setRegistrationDeadline('');
      setDescription('');
      setFormError(null);
      setFormMessage('International tournament created.');
      await qc.invalidateQueries({ queryKey: ['tournaments'] });
    },
    onError: (err) => {
      setFormMessage(null);
      setFormError(err instanceof ApiError ? err.message : 'Unable to create tournament.');
    },
  });

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: TournamentStatus }) =>
      tournamentsApi.updateStatus(id, status),
    onSuccess: async () => {
      await qc.invalidateQueries({ queryKey: ['tournaments'] });
    },
  });

  const handleCreate = (publishNow: boolean) => {
    setFormError(null);
    setFormMessage(null);
    if (!title.trim() || !hostLocation.trim() || !startDate.trim() || !endDate.trim()) {
      setFormError('Title, host location, start date, and end date are required.');
      return;
    }
    createMutation.mutate({
      title: title.trim(),
      host_location: hostLocation.trim(),
      start_date: startDate.trim(),
      end_date: endDate.trim(),
      registration_deadline: registrationDeadline.trim() || null,
      description: description.trim() || null,
      status: publishNow ? 'published' : 'draft',
    });
  };

  const items = tournamentsQuery.data ?? [];

  return (
    <AppShell
      title="International Tournaments"
      subtitle="Rollball championships governed by Super Admin (International Federation)"
    >
      <ScreenContainer>
        {isSuperAdmin ? (
          <Card style={{ gap: spacing.md }}>
            <View style={styles.rowBetween}>
              <Text style={[typography.h2, { color: colors.primary }]}>
                Create International Tournament
              </Text>
              <Badge label="International Level" variant="accent" />
            </View>

            <TextField
              testID="tournament-title-input"
              label="Tournament Title"
              value={title}
              onChangeText={setTitle}
              placeholder="Rollball World Cup 2026"
            />
            <TextField
              testID="tournament-location-input"
              label="Host Country / Venue"
              value={hostLocation}
              onChangeText={setHostLocation}
              placeholder="Pune, India"
            />

            <View style={styles.twoCol}>
              <View style={styles.col}>
                <TextField
                  testID="tournament-start-input"
                  label="Start Date (YYYY-MM-DD)"
                  value={startDate}
                  onChangeText={setStartDate}
                  placeholder="2026-12-20"
                />
              </View>
              <View style={styles.col}>
                <TextField
                  testID="tournament-end-input"
                  label="End Date (YYYY-MM-DD)"
                  value={endDate}
                  onChangeText={setEndDate}
                  placeholder="2026-12-27"
                />
              </View>
            </View>

            <TextField
              testID="tournament-deadline-input"
              label="Registration Deadline (YYYY-MM-DD, Optional)"
              value={registrationDeadline}
              onChangeText={setRegistrationDeadline}
              placeholder="2026-12-10"
            />

            <TextField
              testID="tournament-description-input"
              label="Notes / Eligibility Summary (Optional)"
              value={description}
              onChangeText={setDescription}
              placeholder="Open to verified National Federations."
              multiline
            />

            {formError ? (
              <Text style={[typography.bodySmall, { color: colors.danger }]}>{formError}</Text>
            ) : null}
            {formMessage ? (
              <Text style={[typography.bodySmall, { color: colors.accent }]}>{formMessage}</Text>
            ) : null}

            <View style={styles.actions}>
              <Button
                label="Publish International Tournament"
                loading={createMutation.isPending}
                onPress={() => handleCreate(true)}
              />
              <Button
                label="Save as Draft"
                variant="outline"
                loading={createMutation.isPending}
                onPress={() => handleCreate(false)}
              />
            </View>
          </Card>
        ) : null}

        <Card style={{ gap: spacing.md }}>
          <Text style={[typography.h2, { color: colors.primary }]}>
            International Calendar ({items.length})
          </Text>
          {tournamentsQuery.isError ? (
            <Text style={[typography.bodySmall, { color: colors.danger }]}>
              {tournamentsQuery.error instanceof ApiError
                ? tournamentsQuery.error.message
                : 'Unable to load tournaments.'}
            </Text>
          ) : items.length === 0 ? (
            <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
              No international tournaments scheduled yet.
            </Text>
          ) : (
            items.map((item) => (
              <View
                key={item.id}
                style={[styles.itemBox, { borderColor: colors.border, padding: spacing.md }]}
              >
                <View style={styles.rowBetween}>
                  <Text style={[typography.h3, { color: colors.primary, flex: 1 }]}>
                    {item.title}
                  </Text>
                  <Badge
                    label={item.status.toUpperCase()}
                    variant={tournamentStatusVariant(item.status)}
                  />
                </View>
                <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
                  {item.sport_name} · {item.host_location}
                </Text>
                <Text style={[typography.caption, { color: colors.textMuted }]}>
                  Dates: {item.start_date} to {item.end_date}
                  {item.registration_deadline
                    ? ` · Registration Deadline: ${item.registration_deadline}`
                    : ''}
                </Text>
                {item.description ? (
                  <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
                    {item.description}
                  </Text>
                ) : null}

                {isSuperAdmin ? (
                  <View style={styles.actions}>
                    {item.status !== 'published' ? (
                      <Button
                        label="Publish"
                        variant="secondary"
                        loading={statusMutation.isPending}
                        onPress={() => statusMutation.mutate({ id: item.id, status: 'published' })}
                      />
                    ) : null}
                    {item.status !== 'closed' ? (
                      <Button
                        label="Close"
                        variant="outline"
                        loading={statusMutation.isPending}
                        onPress={() => statusMutation.mutate({ id: item.id, status: 'closed' })}
                      />
                    ) : null}
                  </View>
                ) : null}
              </View>
            ))
          )}
        </Card>
      </ScreenContainer>
    </AppShell>
  );
}

const styles = StyleSheet.create({
  rowBetween: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 8,
  },
  twoCol: {
    flexDirection: 'row',
    gap: 12,
    flexWrap: 'wrap',
  },
  col: {
    flex: 1,
    minWidth: 160,
  },
  actions: {
    flexDirection: 'row',
    gap: 10,
    flexWrap: 'wrap',
  },
  itemBox: {
    borderWidth: 1,
    borderRadius: 10,
    gap: 6,
  },
});
