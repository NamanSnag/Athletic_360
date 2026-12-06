import React from 'react';
import { ScrollView, StyleSheet, View, type ViewStyle } from 'react-native';

import { useTheme } from '@/theme';

interface ScreenContainerProps {
  children: React.ReactNode;
  scrollable?: boolean;
  style?: ViewStyle;
}

export function ScreenContainer({
  children,
  scrollable = true,
  style,
}: ScreenContainerProps) {
  const { colors, layout, spacing } = useTheme();

  const inner = (
    <View
      style={[
        styles.inner,
        {
          maxWidth: layout.maxContentWidth,
          padding: spacing.lg,
          gap: spacing.lg,
        },
        style,
      ]}
    >
      {children}
    </View>
  );

  if (!scrollable) {
    return (
      <View style={[styles.root, { backgroundColor: colors.background }]}>
        {inner}
      </View>
    );
  }

  return (
    <ScrollView
      style={[styles.root, { backgroundColor: colors.background }]}
      contentContainerStyle={styles.scrollContent}
    >
      {inner}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  root: {
    flex: 1,
  },
  scrollContent: {
    flexGrow: 1,
    alignItems: 'center',
  },
  inner: {
    width: '100%',
    alignSelf: 'center',
  },
});
