import React from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { useTheme } from '@/theme';

export type BadgeVariant = 'verified' | 'pending' | 'selfReported' | 'accent' | 'live' | 'danger';

interface BadgeProps {
  label: string;
  variant?: BadgeVariant;
}

export function Badge({ label, variant = 'accent' }: BadgeProps) {
  const { colors, radii, spacing, typography } = useTheme();

  const palette = {
    verified: { bg: colors.verifiedBg, fg: colors.verified },
    pending: { bg: colors.pendingBg, fg: colors.pending },
    selfReported: { bg: colors.selfReportedBg, fg: colors.selfReported },
    accent: { bg: colors.accentSoft, fg: colors.accent },
    live: { bg: colors.liveBg, fg: colors.live },
    danger: { bg: colors.dangerBg, fg: colors.danger },
  }[variant];

  return (
    <View
      accessibilityRole="text"
      style={[
        styles.container,
        {
          backgroundColor: palette.bg,
          borderRadius: radii.full,
          paddingHorizontal: spacing.sm + 2,
          paddingVertical: spacing.xs,
        },
      ]}
    >
      <Text style={[typography.caption, { color: palette.fg, fontWeight: '600' }]}>
        {label}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  container: {
    alignSelf: 'flex-start',
  },
});
