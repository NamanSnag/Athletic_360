import { Ionicons } from '@expo/vector-icons';
import { usePathname, useRouter, type Href } from 'expo-router';
import React from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';

import { authApi } from '@/lib/api';
import { hasAdminRole, useAuthStore } from '@/stores/authStore';
import { useResponsive, useTheme } from '@/theme';

export interface NavItem {
  label: string;
  href: Href;
  icon: keyof typeof Ionicons.glyphMap;
}

interface AppShellProps {
  title: string;
  subtitle?: string;
  children: React.ReactNode;
}

/**
 * Unified responsive navigation shell:
 * - Desktop Web (>= 1024px): persistent sidebar + topbar with active role/org context pill.
 * - Mobile / Tablet (< 1024px): compact header + bottom navigation bar.
 */
export function AppShell({ title, subtitle, children }: AppShellProps) {
  const { colors, layout, radii, spacing, typography } = useTheme();
  const { isDesktop } = useResponsive();
  const pathname = usePathname();
  const router = useRouter();
  const accessToken = useAuthStore((s) => s.accessToken);
  const roles = useAuthStore((s) => s.roles);
  const activeContext = useAuthStore((s) => s.activeContext);

  const isAuthenticated = Boolean(accessToken);
  const canReviewApprovals = hasAdminRole(roles);

  const navItems: NavItem[] = isAuthenticated
    ? [
        { label: 'Profile', href: '/profile' as Href, icon: 'person-outline' },
        ...(canReviewApprovals
          ? [{ label: 'Approvals', href: '/approvals' as Href, icon: 'checkmark-done-outline' as const }]
          : []),
        { label: 'Workspace', href: '/dashboard' as Href, icon: 'grid-outline' },
      ]
    : [
        { label: 'Overview', href: '/' as Href, icon: 'compass-outline' },
        { label: 'Sign In', href: '/login' as Href, icon: 'person-circle-outline' },
        { label: 'Sign Up', href: '/signup' as Href, icon: 'person-add-outline' },
      ];

  const contextLabel = activeContext
    ? `${activeContext.role}${activeContext.organizationName ? ` · ${activeContext.organizationName}` : ''}`
    : isAuthenticated
      ? 'Signed In · Onboarding'
      : 'Guest · Public View';

  const renderNavLink = (item: NavItem, compact = false) => {
    const hrefString = typeof item.href === 'string' ? item.href : String(item.href);
    const active = pathname === hrefString;
    return (
      <Pressable
        key={hrefString}
        accessibilityRole="link"
        accessibilityLabel={item.label}
        onPress={() => router.push(item.href)}
        style={[
          compact ? styles.bottomNavItem : styles.sidebarItem,
          {
            backgroundColor: active && !compact ? colors.primarySoft : 'transparent',
            borderRadius: radii.md,
            paddingHorizontal: compact ? spacing.sm : spacing.md,
            paddingVertical: compact ? spacing.xs : spacing.sm + 2,
          },
        ]}
      >
        <Ionicons
          name={item.icon}
          size={compact ? 20 : 18}
          color={active ? colors.accent : colors.textSecondary}
        />
        <Text
          style={[
            compact ? typography.caption : typography.label,
            { color: active ? colors.primary : colors.textSecondary },
          ]}
        >
          {item.label}
        </Text>
      </Pressable>
    );
  };

  return (
    <SafeAreaView style={[styles.safe, { backgroundColor: colors.background }]}>
      <View style={styles.container}>
        {isDesktop ? (
          <View
            style={[
              styles.sidebar,
              {
                width: layout.sidebarWidth,
                backgroundColor: colors.surface,
                borderRightColor: colors.border,
                padding: spacing.lg,
                gap: spacing.xl,
              },
            ]}
          >
            <View style={{ gap: spacing.xs }}>
              <Text style={[typography.h2, { color: colors.primary }]}>Athletic_360</Text>
              <Text style={[typography.caption, { color: colors.accent }]}>
                Rollball-First Platform
              </Text>
            </View>
            <View style={{ gap: spacing.xs, flex: 1 }}>
              {navItems.map((item) => renderNavLink(item))}
            </View>
            {isAuthenticated ? (
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Sign Out"
                onPress={async () => {
                  await authApi.logout();
                  router.replace('/login' as Href);
                }}
                style={[
                  styles.sidebarItem,
                  {
                    borderRadius: radii.md,
                    paddingHorizontal: spacing.md,
                    paddingVertical: spacing.sm + 2,
                  },
                ]}
              >
                <Ionicons name="log-out-outline" size={18} color={colors.danger} />
                <Text style={[typography.label, { color: colors.danger }]}>Sign Out</Text>
              </Pressable>
            ) : null}
          </View>
        ) : null}

        <View style={styles.main}>
          <View
            style={[
              styles.header,
              {
                minHeight: layout.headerHeight,
                backgroundColor: colors.surface,
                borderBottomColor: colors.border,
                paddingHorizontal: spacing.lg,
                paddingVertical: spacing.sm,
              },
            ]}
          >
            <View style={{ flex: 1 }}>
              <Text style={[typography.h3, { color: colors.primary }]}>{title}</Text>
              {subtitle ? (
                <Text style={[typography.caption, { color: colors.textMuted }]}>
                  {subtitle}
                </Text>
              ) : null}
            </View>
            <View
              style={[
                styles.contextPill,
                {
                  backgroundColor: colors.surfaceSubtle,
                  borderColor: colors.border,
                  borderRadius: radii.full,
                  paddingHorizontal: spacing.md,
                  paddingVertical: spacing.xs + 2,
                },
              ]}
            >
              <Text style={[typography.caption, { color: colors.primary }]}>
                {contextLabel}
              </Text>
            </View>
          </View>

          <View style={styles.content}>{children}</View>

          {!isDesktop ? (
            <View
              style={[
                styles.bottomBar,
                {
                  backgroundColor: colors.surface,
                  borderTopColor: colors.border,
                  paddingVertical: spacing.xs,
                  paddingHorizontal: spacing.md,
                },
              ]}
            >
              {navItems.map((item) => renderNavLink(item, true))}
            </View>
          ) : null}
        </View>
      </View>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  safe: {
    flex: 1,
  },
  container: {
    flex: 1,
    flexDirection: 'row',
  },
  sidebar: {
    borderRightWidth: 1,
  },
  sidebarItem: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  main: {
    flex: 1,
  },
  header: {
    borderBottomWidth: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
  },
  contextPill: {
    borderWidth: 1,
  },
  content: {
    flex: 1,
  },
  bottomBar: {
    borderTopWidth: 1,
    flexDirection: 'row',
    justifyContent: 'space-around',
    alignItems: 'center',
  },
  bottomNavItem: {
    alignItems: 'center',
    gap: 2,
  },
});
