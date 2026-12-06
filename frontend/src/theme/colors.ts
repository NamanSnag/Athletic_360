/**
 * Unified Athletic_360 color tokens.
 * Navy & Teal palette inspired by official sports governance + modern athlete UX.
 */
export const colors = {
  // Brand & Primary
  primary: '#0F2942',
  primaryLight: '#1A3D5E',
  primarySoft: '#E6EEF5',
  accent: '#0D9488',
  accentLight: '#14B8A6',
  accentSoft: '#CCFBF1',

  // Surfaces & Backgrounds
  background: '#F8FAFC',
  surface: '#FFFFFF',
  surfaceSubtle: '#F1F5F9',
  border: '#E2E8F0',
  borderStrong: '#CBD5E1',

  // Typography
  textPrimary: '#0F172A',
  textSecondary: '#475569',
  textMuted: '#64748B',
  textOnPrimary: '#FFFFFF',

  // Verification & Domain Status (PRD FR-0005, FR-0304)
  verified: '#059669',
  verifiedBg: '#D1FAE5',
  pending: '#D97706',
  pendingBg: '#FEF3C7',
  selfReported: '#475569',
  selfReportedBg: '#E2E8F0',
  danger: '#DC2626',
  dangerBg: '#FEE2E2',
  live: '#E11D48',
  liveBg: '#FFE4E6',
} as const;

export type ColorTokens = typeof colors;
