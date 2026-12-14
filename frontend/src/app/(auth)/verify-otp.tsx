import { useRouter, type Href } from 'expo-router';
import React, { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { AppShell } from '@/components/AppShell';
import { Badge } from '@/components/Badge';
import { Button } from '@/components/Button';
import { Card } from '@/components/Card';
import { OtpCountdown } from '@/components/OtpCountdown';
import { ScreenContainer } from '@/components/ScreenContainer';
import { TextField } from '@/components/TextField';
import { applyAuthSession, authApi } from '@/lib/api';
import { ApiError } from '@/lib/apiClient';
import { useAuthStore } from '@/stores/authStore';
import { useTheme } from '@/theme';

export default function VerifyOtpScreen() {
  const { colors, spacing, typography } = useTheme();
  const router = useRouter();
  const challenge = useAuthStore((s) => s.pendingOtpChallenge);
  const setPendingOtpChallenge = useAuthStore((s) => s.setPendingOtpChallenge);

  const [otpCode, setOtpCode] = useState('');
  const [expired, setExpired] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [verifying, setVerifying] = useState(false);
  const [resending, setResending] = useState(false);
  const [verifiedRedirecting, setVerifiedRedirecting] = useState(false);

  if (verifiedRedirecting) {
    return null;
  }

  if (!challenge) {
    return (
      <AppShell title="Verify OTP" subtitle="Two-minute email verification">
        <ScreenContainer>
          <Card style={{ gap: spacing.md, maxWidth: 480, alignSelf: 'center', width: '100%' }}>
            <Text style={[typography.h3, { color: colors.primary }]}>
              No Active Verification Challenge
            </Text>
            <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
              Start by signing in or creating an account to receive your 6-digit email OTP.
            </Text>
            <Button label="Go to Sign In" onPress={() => router.replace('/login' as Href)} />
          </Card>
        </ScreenContainer>
      </AppShell>
    );
  }

  const handleVerify = async () => {
    setError(null);
    setInfo(null);
    const cleaned = otpCode.trim();
    if (!/^\d{6}$/.test(cleaned)) {
      setError('Enter the 6-digit numeric OTP sent to your email.');
      return;
    }

    setVerifying(true);
    try {
      const session = await authApi.verifyOtp({
        challenge_token: challenge.challengeToken,
        otp_code: cleaned,
      });
      setVerifiedRedirecting(true);
      await applyAuthSession(session);
      router.replace('/profile' as Href);
    } catch (err) {
      setVerifiedRedirecting(false);
      setError(err instanceof ApiError ? err.message : 'OTP verification failed.');
    } finally {
      setVerifying(false);
    }
  };

  const handleResend = async () => {
    setError(null);
    setInfo(null);
    setResending(true);
    try {
      const refreshedChallenge = await authApi.resendOtp(challenge.challengeToken);
      setPendingOtpChallenge({
        challengeToken: refreshedChallenge.challenge_token,
        purpose: refreshedChallenge.purpose,
        expiresInSeconds: refreshedChallenge.expires_in_seconds,
        maskedEmail: refreshedChallenge.masked_email,
        message: refreshedChallenge.message,
        issuedAtMs: Date.now(),
      });
      setExpired(false);
      setOtpCode('');
      setInfo('A new 6-digit OTP has been sent. Verify within 2 minutes.');
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Unable to resend OTP right now.');
    } finally {
      setResending(false);
    }
  };

  return (
    <AppShell title="Verify Signup OTP" subtitle="Complete email verification within 2 minutes">
      <ScreenContainer>
        <Card style={{ gap: spacing.md, maxWidth: 480, alignSelf: 'center', width: '100%' }}>
          <View style={styles.rowBetween}>
            <Text style={[typography.h2, { color: colors.primary }]}>Enter 6-Digit OTP</Text>
            <Badge label="Signup Verification" variant="pending" />
          </View>

          <Text style={[typography.bodySmall, { color: colors.textSecondary }]}>
            Code sent to <Text style={{ fontWeight: '600', color: colors.primary }}>{challenge.maskedEmail}</Text>.
          </Text>

          <OtpCountdown
            key={challenge.issuedAtMs}
            issuedAtMs={challenge.issuedAtMs}
            expiresInSeconds={challenge.expiresInSeconds}
            onExpireChange={setExpired}
          />

          <TextField
            testID="otp-code-input"
            label="Verification Code"
            value={otpCode}
            onChangeText={setOtpCode}
            placeholder="123456"
            keyboardType="number-pad"
            maxLength={6}
          />

          {error ? (
            <Text testID="otp-error" style={[typography.bodySmall, { color: colors.danger }]}>
              {error}
            </Text>
          ) : null}
          {info ? (
            <Text style={[typography.bodySmall, { color: colors.verified }]}>{info}</Text>
          ) : null}

          <Button
            label="Verify OTP & Continue"
            loading={verifying}
            disabled={expired}
            onPress={handleVerify}
          />

          <View style={styles.actionsRow}>
            <Button
              label="Resend OTP"
              variant="outline"
              loading={resending}
              onPress={handleResend}
            />
            <Button
              label="Back to Sign Up"
              variant="outline"
              onPress={() => {
                setPendingOtpChallenge(null);
                router.replace('/signup' as Href);
              }}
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
  actionsRow: {
    flexDirection: 'row',
    gap: 12,
    flexWrap: 'wrap',
  },
});
