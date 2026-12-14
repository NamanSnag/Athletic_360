import { Ionicons } from '@expo/vector-icons';
import React, { useMemo, useState } from 'react';
import {
  FlatList,
  Modal,
  Pressable,
  StyleSheet,
  Text,
  TextInput,
  View,
} from 'react-native';

import { useTheme } from '@/theme';

export interface SelectOption {
  value: string;
  label: string;
  subtitle?: string;
}

interface SelectFieldProps {
  label: string;
  value: string | null;
  options: SelectOption[];
  placeholder?: string;
  onChange: (value: string) => void;
  helperText?: string;
  disabled?: boolean;
  searchable?: boolean;
  emptyMessage?: string;
  testID?: string;
}

export function SelectField({
  label,
  value,
  options,
  placeholder = 'Select an option',
  onChange,
  helperText,
  disabled = false,
  searchable = true,
  emptyMessage = 'No matching options available.',
  testID,
}: SelectFieldProps) {
  const { colors, radii, spacing, typography, shadows } = useTheme();
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');

  const selected = useMemo(
    () => options.find((opt) => opt.value === value) ?? null,
    [options, value],
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return options;
    return options.filter(
      (opt) =>
        opt.label.toLowerCase().includes(q) ||
        (opt.subtitle && opt.subtitle.toLowerCase().includes(q)),
    );
  }, [options, query]);

  return (
    <View style={{ gap: spacing.xs }}>
      <Text style={[typography.label, { color: colors.primary }]}>{label}</Text>
      <Pressable
        testID={testID}
        accessibilityRole="button"
        accessibilityLabel={label}
        disabled={disabled}
        onPress={() => {
          setQuery('');
          setOpen(true);
        }}
        style={[
          styles.trigger,
          {
            borderColor: colors.borderStrong,
            borderRadius: radii.md,
            backgroundColor: disabled ? colors.surfaceSubtle : colors.surface,
            paddingHorizontal: spacing.md,
            paddingVertical: spacing.sm + 2,
            opacity: disabled ? 0.6 : 1,
          },
        ]}
      >
        <View style={{ flex: 1 }}>
          <Text
            style={[
              typography.body,
              { color: selected ? colors.textPrimary : colors.textMuted },
            ]}
          >
            {selected ? selected.label : placeholder}
          </Text>
          {selected?.subtitle ? (
            <Text style={[typography.caption, { color: colors.textSecondary }]}>
              {selected.subtitle}
            </Text>
          ) : null}
        </View>
        <Ionicons name="chevron-down" size={18} color={colors.textSecondary} />
      </Pressable>
      {helperText ? (
        <Text style={[typography.caption, { color: colors.textMuted }]}>{helperText}</Text>
      ) : null}

      <Modal
        visible={open}
        transparent
        animationType="fade"
        onRequestClose={() => setOpen(false)}
      >
        <View style={styles.backdrop}>
          <View
            style={[
              styles.modalCard,
              shadows.elevated,
              {
                backgroundColor: colors.surface,
                borderColor: colors.border,
                borderRadius: radii.lg,
                padding: spacing.lg,
                gap: spacing.md,
              },
            ]}
          >
            <View style={styles.modalHeader}>
              <Text style={[typography.h3, { color: colors.primary }]}>{label}</Text>
              <Pressable
                accessibilityRole="button"
                accessibilityLabel="Close dropdown"
                onPress={() => setOpen(false)}
              >
                <Ionicons name="close" size={22} color={colors.textSecondary} />
              </Pressable>
            </View>

            {searchable ? (
              <TextInput
                value={query}
                onChangeText={setQuery}
                placeholder="Search..."
                placeholderTextColor={colors.textMuted}
                style={[
                  typography.body,
                  styles.searchInput,
                  {
                    borderColor: colors.borderStrong,
                    borderRadius: radii.md,
                    paddingHorizontal: spacing.md,
                    paddingVertical: spacing.sm,
                    color: colors.textPrimary,
                  },
                ]}
              />
            ) : null}

            {filtered.length === 0 ? (
              <Text style={[typography.bodySmall, { color: colors.textMuted, paddingVertical: spacing.md }]}>
                {emptyMessage}
              </Text>
            ) : (
              <FlatList
                data={filtered}
                keyExtractor={(item) => item.value}
                style={{ maxHeight: 320 }}
                renderItem={({ item }) => {
                  const active = item.value === value;
                  return (
                    <Pressable
                      accessibilityRole="button"
                      onPress={() => {
                        onChange(item.value);
                        setOpen(false);
                      }}
                      style={[
                        styles.optionRow,
                        {
                          backgroundColor: active ? colors.primarySoft : 'transparent',
                          borderRadius: radii.md,
                          paddingHorizontal: spacing.md,
                          paddingVertical: spacing.sm + 2,
                        },
                      ]}
                    >
                      <View style={{ flex: 1 }}>
                        <Text
                          style={[
                            typography.body,
                            {
                              color: colors.textPrimary,
                              fontWeight: active ? '600' : '400',
                            },
                          ]}
                        >
                          {item.label}
                        </Text>
                        {item.subtitle ? (
                          <Text style={[typography.caption, { color: colors.textSecondary }]}>
                            {item.subtitle}
                          </Text>
                        ) : null}
                      </View>
                      {active ? (
                        <Ionicons name="checkmark" size={18} color={colors.accent} />
                      ) : null}
                    </Pressable>
                  );
                }}
              />
            )}
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  trigger: {
    borderWidth: 1,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: 8,
    minHeight: 46,
  },
  backdrop: {
    flex: 1,
    backgroundColor: 'rgba(15, 23, 42, 0.45)',
    justifyContent: 'center',
    alignItems: 'center',
    padding: 20,
  },
  modalCard: {
    width: '100%',
    maxWidth: 480,
    borderWidth: 1,
  },
  modalHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
  },
  searchInput: {
    borderWidth: 1,
  },
  optionRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
  },
});
