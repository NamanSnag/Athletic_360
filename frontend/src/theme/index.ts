import React, { createContext, useContext } from 'react';
import { useWindowDimensions } from 'react-native';

import { colors } from './colors';
import { radii } from './radii';
import { shadows } from './shadows';
import { breakpoints, layout, spacing } from './spacing';
import { typography } from './typography';

export const theme = {
  colors,
  spacing,
  breakpoints,
  layout,
  radii,
  typography,
  shadows,
} as const;

export type AppTheme = typeof theme;

const ThemeContext = createContext<AppTheme>(theme);

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  return React.createElement(ThemeContext.Provider, { value: theme }, children);
}

export function useTheme(): AppTheme {
  return useContext(ThemeContext);
}

export function useResponsive() {
  const { width } = useWindowDimensions();
  return {
    width,
    isMobile: width < breakpoints.tablet,
    isTablet: width >= breakpoints.tablet && width < breakpoints.desktop,
    isDesktop: width >= breakpoints.desktop,
  };
}

export { breakpoints, colors, layout, radii, shadows, spacing, typography };
