import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useRouter, type Href } from 'expo-router';
import React, { useMemo, useState } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import { AppShell } from '@/components/AppShell';
import { Badge, type BadgeVariant } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { ScreenContainer } from '@/components/ScreenContainer';
import { SelectField, type SelectOption } from '@/components/SelectField';
import { TextField } from '@/components/TextField';
import { authApi, directoryApi, profilesApi } from '@/lib/api';
import { ApiError } from '@/lib/apiClient';
import type {
  DominantSide,
  GenderChoice,
  MyProfilesResponse,
  OrgLevelCode,
  RollballPosition,
  StateSummary,
  VerificationStatus,
} from '@/lib/types';
import {
  hasAdminRole,
  isSuperAdminRole,
  mapRoleSummary,
  useAuthStore,
} from '@/stores/authStore';
import { useTheme } from '@/theme';

type OnboardingRoleTab = 'player' | 'coach' | 'association';

const POSITIONS: { value: RollballPosition; label: string }[] = [
  { value: 'forward', label: 'Forward' },
  { value: 'goalie', label: 'Goalie' },
  { value: 'defender', label: 'Defender' },
  { value: 'snatcher', label: 'Snatcher' },
];

const DOMINANT_SIDES: { value: DominantSide; label: string }[] = [
  { value: 'righty', label: 'Righty' },
  { value: 'lefty', label: 'Lefty' },
  { value: 'ambidextrous', label: 'Ambidextrous' },
];

const GENDERS: { value: GenderChoice; label: string }[] = [
  { value: 'male', label: 'Male' },
  { value: 'female', label: 'Female' },
  { value: 'other', label: 'Other' },
];

const ORG_LEVELS: { value: OrgLevelCode; label: string; approverLabel: string }[] = [
  { value: 'club', label: 'Club / Academy', approverLabel: 'State Federation Approval' },
  { value: 'district', label: 'District Association', approverLabel: 'State Federation Approval' },
  { value: 'state', label: 'State Federation', approverLabel: 'National Federation Approval' },
  {
    value: 'national',
    label: 'National Federation',
    approverLabel: 'Super Admin (International Federation) Approval',
  },
];

function statusVariant(status: VerificationStatus): BadgeVariant {
  if (status === 'verified') return 'verified';
  if (status === 'rejected') return 'danger';
  return 'pending';
}

function isMinorDob(dob: string): boolean {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(dob)) return false;
  const parsed = new Date(`${dob}T00:00:00Z`);
  if (Number.isNaN(parsed.getTime())) return false;
  const now = new Date();
  let age = now.getUTCFullYear() - parsed.getUTCFullYear();
  const monthDiff = now.getUTCMonth() - parsed.getUTCMonth();
  if (monthDiff < 0 || (monthDiff === 0 && now.getUTCDate() < parsed.getUTCDate())) {
    age -= 1;
  }
  return age < 18;
}

function initialRoleTab(data?: MyProfilesResponse): OnboardingRoleTab {
  if (data?.player_profile) return 'player';
  if (data?.coach_profile) return 'coach';
  if (data && data.organizations.length > 0) return 'association';
  return 'player';
}

export default function ProfileScreen() {
  const { colors, spacing, typography } = useTheme();
  const router = useRouter();
  const userId = useAuthStore((s) => s.user?.id ?? null);
  const roles = useAuthStore((s) => s.roles);

  const statesQuery = useQuery({
    queryKey: ['directory', 'states'],
    queryFn: directoryApi.listStates,
  });

  const myProfilesQuery = useQuery({
    queryKey: ['profiles', 'me', userId],
    queryFn: profilesApi.getMyProfiles,
  });

  const isSuperAdmin = isSuperAdminRole(roles);

  return (
    <AppShell title="Profile & Role Onboarding" subtitle="Define your Rollball identity & approver">
      <ScreenContainer>
        {isSuperAdmin ? (
          <Card style={{ gap: spacing.sm }}>
            <TextBadgeHeader
              title="International Federation (Super Admin)"
              badge="Super Admin Active"
              variant="verified"
            />
            <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
              Review National Federation approvals (plus Day-1 fallback requests) and create
              International Rollball tournaments.
            </Text>
            <View style={{ flexDirection: 'row', gap: spacing.sm, flexWrap: 'wrap' }}>
              <Button
                label="National Approvals"
                onPress={() => router.push('/approvals' as Href)}
              />
              <Button
                label="International Tournaments"
                variant="secondary"
                onPress={() => router.push('/tournaments' as Href)}
              />
            </View>
          </Card>
        ) : null}

        {myProfilesQuery.isError ? (
          <Card style={{ gap: spacing.sm }}>
            <Text style={[typography.bodySmall, { color: colors.danger }]}>
              {myProfilesQuery.error instanceof ApiError
                ? myProfilesQuery.error.message
                : 'Unable to load your profile records.'}
            </Text>
            <Button label="Retry" variant="outline" onPress={() => myProfilesQuery.refetch()} />
          </Card>
        ) : myProfilesQuery.isLoading ? (
          <Card style={{ alignItems: 'center', paddingVertical: spacing.xl }}>
            <ActivityIndicator size="small" color={colors.primary} />
          </Card>
        ) : (
          <ProfileBody
            key={userId ?? 'anon'}
            initialProfiles={myProfilesQuery.data}
            states={statesQuery.data ?? []}
          />
        )}
      </ScreenContainer>
    </AppShell>
  );
}

function TextBadgeHeader({
  title,
  badge,
  variant,
}: {
  title: string;
  badge: string;
  variant: BadgeVariant;
}) {
  const { colors, typography } = useTheme();
  return (
    <View style={styles.rowBetween}>
      <Text style={[typography.h3, { color: colors.primary }]}>{title}</Text>
      <Badge label={badge} variant={variant} />
    </View>
  );
}

function ProfileBody({
  initialProfiles,
  states,
}: {
  initialProfiles?: MyProfilesResponse;
  states: StateSummary[];
}) {
  const { colors, radii, spacing, typography } = useTheme();
  const router = useRouter();
  const qc = useQueryClient();
  const user = useAuthStore((s) => s.user);
  const roles = useAuthStore((s) => s.roles);
  const setProfileState = useAuthStore((s) => s.setProfileState);
  const syncUserContext = useAuthStore((s) => s.syncUserContext);

  const playerInit = initialProfiles?.player_profile ?? null;
  const coachInit = initialProfiles?.coach_profile ?? null;

  const [roleTab, setRoleTab] = useState<OnboardingRoleTab>(() => initialRoleTab(initialProfiles));
  const [formError, setFormError] = useState<string | null>(null);
  const [formSuccess, setFormSuccess] = useState<string | null>(null);

  // Player state
  const [playerName, setPlayerName] = useState(playerInit?.full_name ?? user?.displayName ?? '');
  const [playerDob, setPlayerDob] = useState(playerInit?.date_of_birth ?? '');
  const [playerGender, setPlayerGender] = useState<GenderChoice>(
    (playerInit?.gender as GenderChoice) ?? 'male',
  );
  const [playerPhone, setPlayerPhone] = useState(playerInit?.phone ?? '');
  const [heightCm, setHeightCm] = useState(playerInit ? String(playerInit.height_cm) : '');
  const [weightKg, setWeightKg] = useState(playerInit ? String(playerInit.weight_kg) : '');
  const [dominantSide, setDominantSide] = useState<DominantSide>(
    (playerInit?.dominant_side as DominantSide) ?? 'righty',
  );
  const [positions, setPositions] = useState<RollballPosition[]>(
    (playerInit?.playing_positions as RollballPosition[]) ?? ['forward'],
  );
  const [primaryPosition, setPrimaryPosition] = useState<RollballPosition>(
    (playerInit?.primary_position as RollballPosition) ?? 'forward',
  );
  const [jerseyNumber, setJerseyNumber] = useState(
    playerInit && playerInit.jersey_number !== null ? String(playerInit.jersey_number) : '',
  );
  const [playerBio, setPlayerBio] = useState(playerInit?.bio ?? '');
  const [guardianName, setGuardianName] = useState(playerInit?.guardian_name ?? '');
  const [guardianConsent, setGuardianConsent] = useState(playerInit?.guardian_consent ?? false);
  const [playerStateId, setPlayerStateId] = useState<string | null>(playerInit?.state_id ?? null);
  const [playerApproverOrgId, setPlayerApproverOrgId] = useState<string | null>(
    playerInit?.approver_org_id ?? null,
  );

  // Coach state
  const [coachName, setCoachName] = useState(coachInit?.full_name ?? user?.displayName ?? '');
  const [coachDob, setCoachDob] = useState(coachInit?.date_of_birth ?? '');
  const [coachPhone, setCoachPhone] = useState(coachInit?.phone ?? '');
  const [experienceYears, setExperienceYears] = useState(
    coachInit ? String(coachInit.experience_years) : '0',
  );
  const [specialization, setSpecialization] = useState(coachInit?.specialization ?? 'Rollball');
  const [certifications, setCertifications] = useState(coachInit?.certifications ?? '');
  const [coachBio, setCoachBio] = useState(coachInit?.bio ?? '');
  const [coachStateId, setCoachStateId] = useState<string | null>(coachInit?.state_id ?? null);
  const [coachApproverOrgId, setCoachApproverOrgId] = useState<string | null>(
    coachInit?.approver_org_id ?? null,
  );

  // Association state
  const [orgName, setOrgName] = useState('');
  const [orgLevel, setOrgLevel] = useState<OrgLevelCode>('club');
  const [orgStateId, setOrgStateId] = useState<string | null>(null);
  const [parentOrgId, setParentOrgId] = useState<string | null>(null);
  const [regNumber, setRegNumber] = useState('');
  const [orgCity, setOrgCity] = useState('');
  const [orgEmail, setOrgEmail] = useState(user?.email ?? '');
  const [orgPhone, setOrgPhone] = useState('');
  const [editingOrgId, setEditingOrgId] = useState<string | null>(null);

  const activeMemberStateId = roleTab === 'player' ? playerStateId : coachStateId;
  const memberOrgsQuery = useQuery({
    queryKey: ['directory', 'organizations', 'member', activeMemberStateId],
    queryFn: () => directoryApi.listOrganizations({ stateId: activeMemberStateId ?? undefined }),
    enabled: Boolean(activeMemberStateId) && roleTab !== 'association',
  });

  const expectedParentLevel = useMemo(() => {
    if (orgLevel === 'club' || orgLevel === 'district') return 'state';
    if (orgLevel === 'state') return 'national';
    return null;
  }, [orgLevel]);

  const needsOrgState = orgLevel === 'club' || orgLevel === 'district' || orgLevel === 'state';
  const parentOrgsQuery = useQuery({
    queryKey: [
      'directory',
      'organizations',
      'parent',
      expectedParentLevel,
      needsOrgState ? orgStateId : null,
    ],
    queryFn: () =>
      directoryApi.listOrganizations({
        level: expectedParentLevel ?? undefined,
        stateId: expectedParentLevel === 'state' ? orgStateId ?? undefined : undefined,
      }),
    enabled:
      roleTab === 'association' &&
      Boolean(expectedParentLevel) &&
      (expectedParentLevel !== 'state' || Boolean(orgStateId)),
  });

  const refreshMeContext = async (nextType: OnboardingRoleTab) => {
    const generation = useAuthStore.getState().sessionGeneration;
    setProfileState(false, nextType);
    try {
      const me = await authApi.me();
      const mappedRoles = me.roles.map(mapRoleSummary);
      syncUserContext(
        {
          user: {
            id: me.user.id,
            displayName: me.user.display_name,
            email: me.user.email,
            isEmailVerified: me.user.is_email_verified,
            status: me.user.status,
          },
          roles: mappedRoles,
          activeContext: me.active_context
            ? mapRoleSummary(me.active_context)
            : mappedRoles[0] ?? null,
          requiresProfileSetup: me.requires_profile_setup,
          profileType: me.profile_type,
        },
        generation,
      );
    } catch {
      // Non-fatal
    }
    await qc.invalidateQueries({ queryKey: ['profiles', 'me', user?.id ?? null] });
  };

  const playerMutation = useMutation({
    mutationFn: profilesApi.savePlayer,
    onSuccess: async () => {
      setFormError(null);
      setFormSuccess('Player profile submitted for approval.');
      await refreshMeContext('player');
    },
    onError: (err) => {
      setFormSuccess(null);
      setFormError(err instanceof ApiError ? err.message : 'Unable to save player profile.');
    },
  });

  const coachMutation = useMutation({
    mutationFn: profilesApi.saveCoach,
    onSuccess: async () => {
      setFormError(null);
      setFormSuccess('Coach profile submitted for approval.');
      await refreshMeContext('coach');
    },
    onError: (err) => {
      setFormSuccess(null);
      setFormError(err instanceof ApiError ? err.message : 'Unable to save coach profile.');
    },
  });

  const associationMutation = useMutation({
    mutationFn: (payload: Parameters<typeof profilesApi.submitAssociation>[0]) =>
      editingOrgId
        ? profilesApi.resubmitAssociation(editingOrgId, payload)
        : profilesApi.submitAssociation(payload),
    onSuccess: async () => {
      setFormError(null);
      setFormSuccess('Association application submitted into the approval hierarchy.');
      setEditingOrgId(null);
      setOrgName('');
      setRegNumber('');
      await refreshMeContext('association');
    },
    onError: (err) => {
      setFormSuccess(null);
      setFormError(
        err instanceof ApiError ? err.message : 'Unable to submit association application.',
      );
    },
  });

  const stateOptions: SelectOption[] = useMemo(
    () => states.map((st) => ({ value: st.id, label: st.name, subtitle: st.code })),
    [states],
  );

  const memberOrgOptions: SelectOption[] = useMemo(
    () =>
      (memberOrgsQuery.data ?? []).map((org) => ({
        value: org.id,
        label: org.name,
        subtitle: `${org.org_type_name}${org.city ? ` · ${org.city}` : ''}`,
      })),
    [memberOrgsQuery.data],
  );

  const parentOrgOptions: SelectOption[] = useMemo(
    () =>
      (parentOrgsQuery.data ?? []).map((org) => ({
        value: org.id,
        label: org.name,
        subtitle: `${org.org_type_name}${org.state_name ? ` · ${org.state_name}` : ''}`,
      })),
    [parentOrgsQuery.data],
  );

  const togglePosition = (pos: RollballPosition) => {
    setPositions((prev) => {
      if (prev.includes(pos)) {
        if (prev.length === 1) return prev;
        const next = prev.filter((item) => item !== pos);
        if (primaryPosition === pos && next[0]) {
          setPrimaryPosition(next[0]);
        }
        return next;
      }
      return [...prev, pos];
    });
  };

  const resetOrgEditor = () => {
    setEditingOrgId(null);
    setOrgName('');
    setOrgLevel('club');
    setOrgStateId(null);
    setParentOrgId(null);
    setRegNumber('');
    setOrgCity('');
    setOrgEmail(user?.email ?? '');
    setOrgPhone('');
  };

  const handleSubmitPlayer = () => {
    setFormError(null);
    setFormSuccess(null);
    const parsedHeight = Number(heightCm);
    const parsedWeight = Number(weightKg);
    if (!playerName.trim() || !playerDob.trim()) {
      setFormError('Enter full name and date of birth (YYYY-MM-DD).');
      return;
    }
    if (!Number.isFinite(parsedHeight) || parsedHeight < 80 || parsedHeight > 250) {
      setFormError('Enter valid height in cm (80–250).');
      return;
    }
    if (!Number.isFinite(parsedWeight) || parsedWeight < 20 || parsedWeight > 200) {
      setFormError('Enter valid weight in kg (20–200).');
      return;
    }
    const trimmedJersey = jerseyNumber.trim();
    let parsedJersey: number | null = null;
    if (trimmedJersey) {
      if (!/^\d{1,2}$/.test(trimmedJersey)) {
        setFormError('Jersey number must be an integer between 0 and 99.');
        return;
      }
      parsedJersey = Number(trimmedJersey);
    }
    if (!playerStateId) {
      setFormError('Select your State.');
      return;
    }
    if (memberOrgOptions.length > 0 && !playerApproverOrgId) {
      setFormError('Select your Club or Association approver from the dropdown.');
      return;
    }
    const minor = isMinorDob(playerDob.trim());
    if (minor && (!guardianName.trim() || !guardianConsent)) {
      setFormError('Under-18 players require guardian name and guardian consent.');
      return;
    }

    playerMutation.mutate({
      full_name: playerName.trim(),
      date_of_birth: playerDob.trim(),
      gender: playerGender,
      phone: playerPhone.trim() || null,
      height_cm: parsedHeight,
      weight_kg: parsedWeight,
      dominant_side: dominantSide,
      playing_positions: positions,
      primary_position: primaryPosition,
      jersey_number: parsedJersey,
      bio: playerBio.trim() || null,
      guardian_name: minor ? guardianName.trim() : null,
      guardian_consent: minor ? guardianConsent : false,
      state_id: playerStateId,
      approver_org_id: playerApproverOrgId,
    });
  };

  const handleSubmitCoach = () => {
    setFormError(null);
    setFormSuccess(null);
    const exp = Number(experienceYears);
    if (!coachName.trim()) {
      setFormError('Enter your full name.');
      return;
    }
    if (!Number.isFinite(exp) || exp < 0 || exp > 70) {
      setFormError('Enter valid years of experience (0–70).');
      return;
    }
    if (!coachStateId) {
      setFormError('Select your State.');
      return;
    }
    if (memberOrgOptions.length > 0 && !coachApproverOrgId) {
      setFormError('Select your Club or Association approver from the dropdown.');
      return;
    }

    coachMutation.mutate({
      full_name: coachName.trim(),
      date_of_birth: coachDob.trim() || null,
      phone: coachPhone.trim() || null,
      experience_years: Math.floor(exp),
      certifications: certifications.trim() || null,
      specialization: specialization.trim() || null,
      bio: coachBio.trim() || null,
      state_id: coachStateId,
      approver_org_id: coachApproverOrgId,
    });
  };

  const handleSubmitAssociation = () => {
    setFormError(null);
    setFormSuccess(null);
    if (orgName.trim().length < 2) {
      setFormError('Enter the organization or club name.');
      return;
    }
    if (needsOrgState && !orgStateId) {
      setFormError('Select the State for this organization.');
      return;
    }
    if (expectedParentLevel && parentOrgOptions.length > 0 && !parentOrgId) {
      setFormError(`Select the approving ${expectedParentLevel} organization from the dropdown.`);
      return;
    }
    if (!orgEmail.trim()) {
      setFormError('Enter an official contact email.');
      return;
    }

    associationMutation.mutate({
      name: orgName.trim(),
      org_type_code: orgLevel,
      state_id: needsOrgState ? orgStateId : null,
      parent_org_id: expectedParentLevel ? parentOrgId : null,
      registration_number: regNumber.trim() || null,
      city: orgCity.trim() || null,
      contact_email: orgEmail.trim().toLowerCase(),
      contact_phone: orgPhone.trim() || null,
    });
  };

  const isSuperAdmin = isSuperAdminRole(roles);
  const canOpenApprovals = hasAdminRole(roles);
  const playerMinor = isMinorDob(playerDob.trim());
  const selectedOrgLevelInfo = ORG_LEVELS.find((l) => l.value === orgLevel)!;

  return (
    <View style={{ gap: spacing.lg }}>
      {initialProfiles?.player_profile ? (
        <Card style={{ gap: spacing.xs }}>
          <TextBadgeHeader
            title={`Player · ${initialProfiles.player_profile.full_name}`}
            badge={initialProfiles.player_profile.verification_status.toUpperCase()}
            variant={statusVariant(initialProfiles.player_profile.verification_status)}
          />
          <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
            {initialProfiles.player_profile.height_cm} cm ·{' '}
            {initialProfiles.player_profile.weight_kg} kg ·{' '}
            {initialProfiles.player_profile.dominant_side} · Primary:{' '}
            {initialProfiles.player_profile.primary_position} (
            {initialProfiles.player_profile.playing_positions.join(', ')})
          </Text>
          <Text style={[typography.caption, { color: colors.primary }]}>
            State: {initialProfiles.player_profile.state_name} · Approver:{' '}
            {initialProfiles.player_profile.approver_label}
          </Text>
          {initialProfiles.player_profile.rejection_reason ? (
            <Text style={[typography.bodySmall, { color: colors.danger }]}>
              Rejection Reason: {initialProfiles.player_profile.rejection_reason}
            </Text>
          ) : null}
        </Card>
      ) : null}

      {initialProfiles?.coach_profile ? (
        <Card style={{ gap: spacing.xs }}>
          <TextBadgeHeader
            title={`Coach · ${initialProfiles.coach_profile.full_name}`}
            badge={initialProfiles.coach_profile.verification_status.toUpperCase()}
            variant={statusVariant(initialProfiles.coach_profile.verification_status)}
          />
          <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
            {initialProfiles.coach_profile.experience_years} yrs experience ·{' '}
            {initialProfiles.coach_profile.specialization || 'Rollball'}
          </Text>
          <Text style={[typography.caption, { color: colors.primary }]}>
            State: {initialProfiles.coach_profile.state_name} · Approver:{' '}
            {initialProfiles.coach_profile.approver_label}
          </Text>
          {initialProfiles.coach_profile.rejection_reason ? (
            <Text style={[typography.bodySmall, { color: colors.danger }]}>
              Rejection Reason: {initialProfiles.coach_profile.rejection_reason}
            </Text>
          ) : null}
        </Card>
      ) : null}

      {(initialProfiles?.organizations ?? []).map((org) => (
        <Card key={org.id} style={{ gap: spacing.xs }}>
          <TextBadgeHeader
            title={`${org.org_type_name} · ${org.name}`}
            badge={org.verification_status.toUpperCase()}
            variant={statusVariant(org.verification_status)}
          />
          <Text style={[typography.caption, { color: colors.primary }]}>
            {org.state_name ? `State: ${org.state_name} · ` : ''}Approver: {org.approver_label}
          </Text>
          {org.rejection_reason ? (
            <Text style={[typography.bodySmall, { color: colors.danger }]}>
              Rejection Reason: {org.rejection_reason}
            </Text>
          ) : null}
          {org.verification_status !== 'verified' ? (
            <Button
              label="Edit & Resubmit Application"
              variant="outline"
              onPress={() => {
                setRoleTab('association');
                setEditingOrgId(org.id);
                setOrgName(org.name);
                setOrgLevel(org.org_type_code as OrgLevelCode);
                setOrgStateId(org.state_id);
                setParentOrgId(org.parent_org_id);
                setRegNumber(org.registration_number ?? '');
                setOrgCity(org.city ?? '');
                setOrgEmail(org.contact_email);
                setOrgPhone(org.contact_phone ?? '');
              }}
            />
          ) : null}
        </Card>
      ))}

      {canOpenApprovals && !isSuperAdmin ? (
        <Button
          label="Review Subordinate Approvals"
          variant="secondary"
          onPress={() => router.push('/approvals' as Href)}
        />
      ) : null}

      <Card style={{ gap: spacing.md }}>
        <Text style={[typography.h2, { color: colors.primary }]}>Select Your Profile Role</Text>
        <View style={styles.chipRow}>
          {(
            [
              { id: 'player', label: 'Player' },
              { id: 'coach', label: 'Coach' },
              { id: 'association', label: 'Association / Club' },
            ] as const
          ).map((tab) => {
            const active = roleTab === tab.id;
            return (
              <Pressable
                key={tab.id}
                testID={`role-tab-${tab.id}`}
                accessibilityRole="button"
                onPress={() => {
                  setRoleTab(tab.id);
                  setFormError(null);
                  setFormSuccess(null);
                }}
                style={[
                  styles.chip,
                  {
                    backgroundColor: active ? colors.primary : colors.surfaceSubtle,
                    borderColor: active ? colors.primary : colors.borderStrong,
                    borderRadius: radii.full,
                    paddingHorizontal: spacing.lg,
                    paddingVertical: spacing.sm,
                  },
                ]}
              >
                <Text
                  style={[
                    typography.label,
                    { color: active ? colors.textOnPrimary : colors.primary },
                  ]}
                >
                  {tab.label}
                </Text>
              </Pressable>
            );
          })}
        </View>

        {roleTab === 'player' ? (
          <View style={{ gap: spacing.md }}>
            <TextField
              testID="player-full-name"
              label="Full Name"
              value={playerName}
              onChangeText={setPlayerName}
              placeholder="Full legal name"
            />
            <TextField
              testID="player-dob"
              label="Date of Birth (YYYY-MM-DD)"
              value={playerDob}
              onChangeText={setPlayerDob}
              placeholder="2005-08-15"
            />
            {playerMinor ? (
              <Card style={{ gap: spacing.sm, backgroundColor: colors.pendingBg }}>
                <Text style={[typography.label, { color: colors.primary }]}>
                  Under-18 Athlete Safeguarding
                </Text>
                <TextField
                  testID="player-guardian-name"
                  label="Parent / Guardian Name"
                  value={guardianName}
                  onChangeText={setGuardianName}
                  placeholder="Guardian full name"
                />
                <Pressable
                  testID="player-guardian-consent"
                  accessibilityRole="checkbox"
                  accessibilityState={{ checked: guardianConsent }}
                  onPress={() => setGuardianConsent((prev) => !prev)}
                  style={styles.checkboxRow}
                >
                  <View
                    style={[
                      styles.checkboxBox,
                      {
                        borderColor: colors.primary,
                        backgroundColor: guardianConsent ? colors.accent : colors.surface,
                      },
                    ]}
                  />
                  <Text style={[typography.bodySmall, { color: colors.textPrimary, flex: 1 }]}>
                    I confirm parent/guardian consent for this under-18 athlete profile.
                  </Text>
                </Pressable>
              </Card>
            ) : null}

            <View style={{ gap: spacing.xs }}>
              <Text style={[typography.label, { color: colors.primary }]}>Gender</Text>
              <View style={styles.chipRow}>
                {GENDERS.map((g) => {
                  const active = playerGender === g.value;
                  return (
                    <Pressable
                      key={g.value}
                      onPress={() => setPlayerGender(g.value)}
                      style={[
                        styles.chip,
                        {
                          backgroundColor: active ? colors.accent : colors.surfaceSubtle,
                          borderColor: active ? colors.accent : colors.borderStrong,
                          borderRadius: radii.md,
                          paddingHorizontal: spacing.md,
                          paddingVertical: spacing.xs + 2,
                        },
                      ]}
                    >
                      <Text
                        style={[
                          typography.caption,
                          { color: active ? colors.textOnPrimary : colors.textPrimary },
                        ]}
                      >
                        {g.label}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </View>

            <View style={styles.twoCol}>
              <View style={styles.col}>
                <TextField
                  testID="player-height"
                  label="Height (cm)"
                  value={heightCm}
                  onChangeText={setHeightCm}
                  placeholder="172"
                  keyboardType="numeric"
                />
              </View>
              <View style={styles.col}>
                <TextField
                  testID="player-weight"
                  label="Weight (kg)"
                  value={weightKg}
                  onChangeText={setWeightKg}
                  placeholder="64"
                  keyboardType="numeric"
                />
              </View>
            </View>

            <View style={{ gap: spacing.xs }}>
              <Text style={[typography.label, { color: colors.primary }]}>
                Handedness (Lefty / Righty)
              </Text>
              <View style={styles.chipRow}>
                {DOMINANT_SIDES.map((side) => {
                  const active = dominantSide === side.value;
                  return (
                    <Pressable
                      key={side.value}
                      testID={`side-${side.value}`}
                      onPress={() => setDominantSide(side.value)}
                      style={[
                        styles.chip,
                        {
                          backgroundColor: active ? colors.accent : colors.surfaceSubtle,
                          borderColor: active ? colors.accent : colors.borderStrong,
                          borderRadius: radii.md,
                          paddingHorizontal: spacing.md,
                          paddingVertical: spacing.xs + 2,
                        },
                      ]}
                    >
                      <Text
                        style={[
                          typography.caption,
                          { color: active ? colors.textOnPrimary : colors.textPrimary },
                        ]}
                      >
                        {side.label}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </View>

            <View style={{ gap: spacing.xs }}>
              <Text style={[typography.label, { color: colors.primary }]}>
                Rollball Positions (Select one or more)
              </Text>
              <View style={styles.chipRow}>
                {POSITIONS.map((pos) => {
                  const active = positions.includes(pos.value);
                  return (
                    <Pressable
                      key={pos.value}
                      testID={`pos-${pos.value}`}
                      onPress={() => togglePosition(pos.value)}
                      style={[
                        styles.chip,
                        {
                          backgroundColor: active ? colors.primary : colors.surfaceSubtle,
                          borderColor: active ? colors.primary : colors.borderStrong,
                          borderRadius: radii.md,
                          paddingHorizontal: spacing.md,
                          paddingVertical: spacing.xs + 2,
                        },
                      ]}
                    >
                      <Text
                        style={[
                          typography.caption,
                          { color: active ? colors.textOnPrimary : colors.textPrimary },
                        ]}
                      >
                        {pos.label}
                      </Text>
                    </Pressable>
                  );
                })}
              </View>
            </View>

            <SelectField
              label="Primary Position"
              value={primaryPosition}
              searchable={false}
              options={positions.map((pos) => ({
                value: pos,
                label: POSITIONS.find((p) => p.value === pos)?.label ?? pos,
              }))}
              onChange={(val) => setPrimaryPosition(val as RollballPosition)}
            />

            <View style={styles.twoCol}>
              <View style={styles.col}>
                <TextField
                  testID="player-jersey"
                  label="Jersey Number (Optional)"
                  value={jerseyNumber}
                  onChangeText={setJerseyNumber}
                  placeholder="7"
                  keyboardType="numeric"
                />
              </View>
              <View style={styles.col}>
                <TextField
                  label="Phone (Private)"
                  value={playerPhone}
                  onChangeText={setPlayerPhone}
                  placeholder="+91 98XXXXXXXX"
                  keyboardType="phone-pad"
                />
              </View>
            </View>

            <SelectField
              testID="player-state-select"
              label="State"
              value={playerStateId}
              options={stateOptions}
              placeholder="Select State"
              onChange={(val) => {
                setPlayerStateId(val);
                setPlayerApproverOrgId(null);
              }}
            />

            <SelectField
              testID="player-approver-select"
              label="Approving Club / Association"
              value={playerApproverOrgId}
              options={memberOrgOptions}
              disabled={!playerStateId}
              placeholder={
                !playerStateId
                  ? 'Select State first'
                  : memberOrgOptions.length === 0
                    ? 'No verified clubs/associations yet (routes to Super Admin)'
                    : 'Select Club / District / State Association'
              }
              helperText={
                playerStateId && memberOrgOptions.length === 0
                  ? 'No verified Club or Association exists in this State yet. Submitting will route to Platform Super Admin.'
                  : 'Your selected Club/Association (plus parent hierarchy & Super Admin) will verify your profile.'
              }
              onChange={(val) => setPlayerApproverOrgId(val)}
            />

            <TextField
              label="Player Bio / Notes (Optional)"
              value={playerBio}
              onChangeText={setPlayerBio}
              placeholder="Skating experience, tournament background..."
              multiline
              numberOfLines={3}
            />

            <Button
              label="Submit Player Profile"
              loading={playerMutation.isPending}
              onPress={handleSubmitPlayer}
            />
          </View>
        ) : null}

        {roleTab === 'coach' ? (
          <View style={{ gap: spacing.md }}>
            <TextField
              label="Full Name"
              value={coachName}
              onChangeText={setCoachName}
              placeholder="Coach full name"
            />
            <View style={styles.twoCol}>
              <View style={styles.col}>
                <TextField
                  label="Years of Experience"
                  value={experienceYears}
                  onChangeText={setExperienceYears}
                  keyboardType="numeric"
                />
              </View>
              <View style={styles.col}>
                <TextField
                  label="Date of Birth (Optional)"
                  value={coachDob}
                  onChangeText={setCoachDob}
                  placeholder="1988-04-20"
                />
              </View>
            </View>
            <TextField
              label="Specialization"
              value={specialization}
              onChangeText={setSpecialization}
              placeholder="Rollball Goalkeeping / Tactics"
            />
            <TextField
              label="Certifications & Licenses"
              value={certifications}
              onChangeText={setCertifications}
              placeholder="NIS Diploma, State Level Coaching License..."
              multiline
              numberOfLines={2}
            />
            <TextField
              label="Phone (Private)"
              value={coachPhone}
              onChangeText={setCoachPhone}
              placeholder="+91 98XXXXXXXX"
              keyboardType="phone-pad"
            />
            <SelectField
              label="State"
              value={coachStateId}
              options={stateOptions}
              placeholder="Select State"
              onChange={(val) => {
                setCoachStateId(val);
                setCoachApproverOrgId(null);
              }}
            />
            <SelectField
              label="Approving Club / Association"
              value={coachApproverOrgId}
              options={memberOrgOptions}
              disabled={!coachStateId}
              placeholder={
                !coachStateId
                  ? 'Select State first'
                  : memberOrgOptions.length === 0
                    ? 'No verified clubs/associations yet (routes to Super Admin)'
                    : 'Select Club / District / State Association'
              }
              helperText={
                coachStateId && memberOrgOptions.length === 0
                  ? 'No verified Club or Association exists in this State yet. Submitting will route to Platform Super Admin.'
                  : 'Your selected Club/Association (plus parent hierarchy & Super Admin) will verify your profile.'
              }
              onChange={(val) => setCoachApproverOrgId(val)}
            />
            <TextField
              label="Coaching Bio (Optional)"
              value={coachBio}
              onChangeText={setCoachBio}
              multiline
              numberOfLines={3}
            />
            <Button
              label="Submit Coach Profile"
              loading={coachMutation.isPending}
              onPress={handleSubmitCoach}
            />
          </View>
        ) : null}

        {roleTab === 'association' ? (
          <View style={{ gap: spacing.md }}>
            <SelectField
              testID="org-level-select"
              label="Organization Level"
              value={orgLevel}
              searchable={false}
              options={ORG_LEVELS.map((lvl) => ({
                value: lvl.value,
                label: lvl.label,
                subtitle: lvl.approverLabel,
              }))}
              helperText={`Approval routing: ${selectedOrgLevelInfo.approverLabel}`}
              onChange={(val) => {
                const nextLevel = val as OrgLevelCode;
                setOrgLevel(nextLevel);
                setParentOrgId(null);
                if (nextLevel === 'national') {
                  setOrgStateId(null);
                }
              }}
            />

            <TextField
              testID="org-name-input"
              label="Organization / Club Name"
              value={orgName}
              onChangeText={setOrgName}
              placeholder="Pune Rollball Club / Maharashtra Rollball Association"
            />

            {needsOrgState ? (
              <SelectField
                testID="org-state-select"
                label="State"
                value={orgStateId}
                options={stateOptions}
                placeholder="Select State"
                onChange={(val) => {
                  setOrgStateId(val);
                  setParentOrgId(null);
                }}
              />
            ) : null}

            {expectedParentLevel ? (
              <SelectField
                testID="org-parent-select"
                label={`Approving ${expectedParentLevel.toUpperCase()} Association`}
                value={parentOrgId}
                options={parentOrgOptions}
                disabled={expectedParentLevel === 'state' && !orgStateId}
                placeholder={
                  expectedParentLevel === 'state' && !orgStateId
                    ? 'Select State first'
                    : parentOrgOptions.length === 0
                      ? `No verified ${expectedParentLevel} body yet (routes to Super Admin)`
                      : `Select approving ${expectedParentLevel} organization`
                }
                helperText={
                  parentOrgOptions.length === 0
                    ? `Bootstrap mode: no verified ${expectedParentLevel} organization exists yet, so Platform Super Admin will review this application.`
                    : `Submitted to your selected ${expectedParentLevel} organization (and higher hierarchy / Super Admin).`
                }
                onChange={(val) => setParentOrgId(val)}
              />
            ) : (
              <Text style={[typography.caption, { color: colors.accent }]}>
                National Federations route directly to Super Admin (International Federation) for
                approval.
              </Text>
            )}

            <View style={styles.twoCol}>
              <View style={styles.col}>
                <TextField
                  label="City (Optional)"
                  value={orgCity}
                  onChangeText={setOrgCity}
                  placeholder="Pune"
                />
              </View>
              <View style={styles.col}>
                <TextField
                  label="Registration No. (Optional)"
                  value={regNumber}
                  onChangeText={setRegNumber}
                  placeholder="REG-2026-001"
                />
              </View>
            </View>

            <TextField
              label="Official Contact Email"
              value={orgEmail}
              onChangeText={setOrgEmail}
              keyboardType="email-address"
              autoCapitalize="none"
            />

            <TextField
              label="Official Contact Phone (Optional)"
              value={orgPhone}
              onChangeText={setOrgPhone}
              keyboardType="phone-pad"
            />

            <Button
              label={
                editingOrgId
                  ? 'Resubmit Association Application'
                  : 'Submit Association Application'
              }
              loading={associationMutation.isPending}
              onPress={handleSubmitAssociation}
            />
            {editingOrgId ? (
              <Button label="Cancel Edit" variant="outline" onPress={resetOrgEditor} />
            ) : null}
          </View>
        ) : null}

        {formError ? (
          <Text testID="profile-error" style={[typography.bodySmall, { color: colors.danger }]}>
            {formError}
          </Text>
        ) : null}
        {formSuccess ? (
          <Text testID="profile-success" style={[typography.bodySmall, { color: colors.verified }]}>
            {formSuccess}
          </Text>
        ) : null}
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  rowBetween: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: 8,
    flexWrap: 'wrap',
  },
  chipRow: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  chip: {
    borderWidth: 1,
  },
  twoCol: {
    flexDirection: 'row',
    gap: 12,
    flexWrap: 'wrap',
  },
  col: {
    flex: 1,
    minWidth: 180,
  },
  checkboxRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  checkboxBox: {
    width: 18,
    height: 18,
    borderWidth: 1.5,
    borderRadius: 4,
  },
});
