import { useRouter, type Href } from 'expo-router';
import React, { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { AppShell } from '@/components/AppShell';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { ScreenContainer } from '@/components/ScreenContainer';
import { TextField } from '@/components/TextField';
import { applyAuthSession, authApi } from '@/lib/api';
import { ApiError } from '@/lib/apiClient';
import { useTheme } from '@/theme';

export default function LoginScreen() {
  const { colors, spacing, typography } = useTheme();
  const router = useRouter();

  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleLogin = async () => {
    setError(null);
    if (!email.trim() || !password) {
      setError('Enter your email address and password.');
      return;
    }

    setSubmitting(true);
    try {
      const session = await authApi.login({
        email: email.trim().toLowerCase(),
        password,
      });
      await applyAuthSession(session);
      router.replace('/profile' as Href);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to sign in right now.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell title="Sign In" subtitle="Sign in with email and password">
      <ScreenContainer>
        <Card style={{ gap: spacing.md, maxWidth: 480, alignSelf: 'center', width: '100%' }}>
          <View style={styles.rowBetween}>
            <Text style={[typography.h2, { color: colors.primary }]}>Account Sign In</Text>
            <Badge label="JWT Session" variant="accent" />
          </View>
          <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
            Sign in with your verified email and password. Your session stays active across reloads
            using JWT access tokens and secure refresh rotation.
          </Text>

          <TextField
            testID="login-email"
            label="Email Address"
            value={email}
            onChangeText={setEmail}
            placeholder="athlete@example.com"
            keyboardType="email-address"
            autoCapitalize="none"
          />

          <TextField
            testID="login-password"
            label="Password"
            value={password}
            onChangeText={setPassword}
            placeholder="Enter your password"
            secureTextEntry
            autoCapitalize="none"
          />

          {error ? (
            <Text testID="login-error" style={[typography.bodySmall, { color: colors.danger }]}>
              {error}
            </Text>
          ) : null}

          <Button label="Sign In" loading={submitting} onPress={handleLogin} />

          <View style={styles.footerRow}>
            <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
              New to Athletic_360?
            </Text>
            <Button
              label="Create Account"
              variant="outline"
              onPress={() => router.push('/signup' as Href)}
            />
          </View>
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
  footerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 12,
    marginTop: 4,
    flexWrap: 'wrap',
  },
});
