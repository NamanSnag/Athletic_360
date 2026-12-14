import React, { useEffect, useState } from 'react';
import { Text, View } from 'react-native';

import { Badge } from '@/components/Badge';
import { useTheme } from '@/theme';

interface OtpCountdownProps {
  issuedAtMs: number;
  expiresInSeconds: number;
  onExpireChange?: (expired: boolean) => void;
}

export function formatSeconds(seconds: number): string {
  const clamped = Math.max(0, Math.floor(seconds));
  const mins = Math.floor(clamped / 60);
  const secs = clamped % 60;
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`;
}

export function OtpCountdown({
  issuedAtMs,
  expiresInSeconds,
  onExpireChange,
}: OtpCountdownProps) {
  const { colors, typography } = useTheme();
  const [nowMs, setNowMs] = useState<number>(() => Date.now());

  const remaining = Math.max(
    0,
    Math.ceil((issuedAtMs + expiresInSeconds * 1000 - nowMs) / 1000),
  );
  const expired = remaining <= 0;

  useEffect(() => {
    onExpireChange?.(expired);
  }, [expired, onExpireChange]);

  useEffect(() => {
    if (expired) {
      return;
    }
    const timer = setInterval(() => {
      const current = Date.now();
      setNowMs(current);
      if (current >= issuedAtMs + expiresInSeconds * 1000) {
        clearInterval(timer);
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [expired, issuedAtMs, expiresInSeconds]);

  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
      <Text style={[typography.bodySmall, { color: expired ? colors.danger : colors.textSecondary }]}>
        {expired ? 'Verification code expired' : 'Code expires in'}
      </Text>
      <Badge
        label={expired ? 'Expired (00:00)' : formatSeconds(remaining)}
        variant={expired ? 'danger' : remaining <= 30 ? 'pending' : 'accent'}
      />
    </View>
  );
}
