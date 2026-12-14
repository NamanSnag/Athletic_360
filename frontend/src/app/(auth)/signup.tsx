import { useRouter, type Href } from 'expo-router';
import React, { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { AppShell } from '@/components/AppShell';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { ScreenContainer } from '@/components/ScreenContainer';
import { TextField } from '@/components/TextField';
import { authApi } from '@/lib/api';
import { ApiError } from '@/lib/apiClient';
import { useAuthStore } from '@/stores/authStore';
import { useTheme } from '@/theme';

export default function SignupScreen() {
  const { colors, spacing, typography } = useTheme();
  const router = useRouter();
  const setPendingOtpChallenge = useAuthStore((s) => s.setPendingOtpChallenge);

  const [displayName, setDisplayName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSignup = async () => {
    setError(null);
    if (displayName.trim().length < 2) {
      setError('Enter your full name or display name (at least 2 characters).');
      return;
    }
    if (!email.trim()) {
      setError('Enter a valid email address.');
      return;
    }
    if (password.length < 8) {
      setError('Password must be at least 8 characters and include a letter and number.');
      return;
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setSubmitting(true);
    try {
      const challenge = await authApi.signup({
        display_name: displayName.trim(),
        email: email.trim().toLowerCase(),
        password,
      });
      setPendingOtpChallenge({
        challengeToken: challenge.challenge_token,
        purpose: challenge.purpose,
        expiresInSeconds: challenge.expires_in_seconds,
        maskedEmail: challenge.masked_email,
        message: challenge.message,
        issuedAtMs: Date.now(),
      });
      router.push('/verify-otp' as Href);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to create account right now.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell title="Sign Up" subtitle="Create your Athletic_360 account">
      <ScreenContainer>
        <Card style={{ gap: spacing.md, maxWidth: 480, alignSelf: 'center', width: '100%' }}>
          <View style={styles.rowBetween}>
            <Text style={[typography.h2, { color: colors.primary }]}>Create Account</Text>
            <Badge label="Argon2id + OTP" variant="accent" />
          </View>
          <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
            Your password is securely hashed in PostgreSQL. After signup, verify the 6-digit OTP
            sent to your email within 2 minutes to access your profile setup.
          </Text>

          <TextField
            testID="signup-name"
            label="Display Name"
            value={displayName}
            onChangeText={setDisplayName}
            placeholder="Aarav Sharma"
          />

          <TextField
            testID="signup-email"
            label="Email Address"
            value={email}
            onChangeText={setEmail}
            placeholder="athlete@example.com"
            keyboardType="email-address"
            autoCapitalize="none"
          />

          <TextField
            testID="signup-password"
            label="Password"
            value={password}
            onChangeText={setPassword}
            placeholder="Minimum 8 chars with letter & number"
            secureTextEntry
            autoCapitalize="none"
          />

          <TextField
            testID="signup-confirm-password"
            label="Confirm Password"
            value={confirmPassword}
            onChangeText={setConfirmPassword}
            placeholder="Re-enter password"
            secureTextEntry
            autoCapitalize="none"
          />

          {error ? (
            <Text testID="signup-error" style={[typography.bodySmall, { color: colors.danger }]}>
              {error}
            </Text>
          ) : null}

          <Button label="Register & Send OTP" loading={submitting} onPress={handleSignup} />

          <View style={styles.footerRow}>
            <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
              Already registered?
            </Text>
            <Button
              label="Sign In"
              variant="outline"
              onPress={() => router.replace('/login' as Href)}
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
