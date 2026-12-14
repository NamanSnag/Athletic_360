import React, { useState } from 'react';
import {
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
  type KeyboardTypeOptions,
} from 'react-native';

import { useTheme } from '@/theme';

interface TextFieldProps {
  label: string;
  value: string;
  onChangeText: (text: string) => void;
  placeholder?: string;
  secureTextEntry?: boolean;
  keyboardType?: KeyboardTypeOptions;
  autoCapitalize?: 'none' | 'sentences' | 'words' | 'characters';
  multiline?: boolean;
  numberOfLines?: number;
  helperText?: string;
  errorText?: string | null;
  editable?: boolean;
  maxLength?: number;
  testID?: string;
}

export function TextField({
  label,
  value,
  onChangeText,
  placeholder,
  secureTextEntry = false,
  keyboardType = 'default',
  autoCapitalize = 'sentences',
  multiline = false,
  numberOfLines = 1,
  helperText,
  errorText,
  editable = true,
  maxLength,
  testID,
}: TextFieldProps) {
  const { colors, radii, spacing, typography } = useTheme();
  const [hideSecret, setHideSecret] = useState(secureTextEntry);

  return (
    <View style={{ gap: spacing.xs }}>
      <Text style={[typography.label, { color: colors.primary }]}>{label}</Text>
      <View
        style={[
          styles.inputWrapper,
          {
            borderColor: errorText ? colors.danger : colors.borderStrong,
            borderRadius: radii.md,
            backgroundColor: editable ? colors.surface : colors.surfaceSubtle,
            paddingHorizontal: spacing.md,
            paddingVertical: multiline ? spacing.sm : spacing.xs,
          },
        ]}
      >
        <TextInput
          testID={testID}
          accessibilityLabel={label}
          value={value}
          onChangeText={onChangeText}
          placeholder={placeholder}
          placeholderTextColor={colors.textMuted}
          secureTextEntry={secureTextEntry ? hideSecret : false}
          keyboardType={keyboardType}
          autoCapitalize={autoCapitalize}
          multiline={multiline}
          numberOfLines={numberOfLines}
          editable={editable}
          maxLength={maxLength}
          style={[
            typography.body,
            styles.input,
            {
              color: colors.textPrimary,
              minHeight: multiline ? 84 : 40,
              textAlignVertical: multiline ? 'top' : 'center',
            },
          ]}
        />
        {secureTextEntry ? (
          <Pressable
            accessibilityRole="button"
            accessibilityLabel={hideSecret ? `Show ${label}` : `Hide ${label}`}
            onPress={() => setHideSecret((prev) => !prev)}
            style={{ paddingHorizontal: spacing.xs, paddingVertical: spacing.xs }}
          >
            <Text style={[typography.caption, { color: colors.accent }]}>
              {hideSecret ? 'Show' : 'Hide'}
            </Text>
          </Pressable>
        ) : null}
      </View>
      {errorText ? (
        <Text style={[typography.caption, { color: colors.danger }]}>{errorText}</Text>
      ) : helperText ? (
        <Text style={[typography.caption, { color: colors.textMuted }]}>{helperText}</Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  inputWrapper: {
    borderWidth: 1,
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
  input: {
    flex: 1,
    paddingVertical: 6,
  },
});
