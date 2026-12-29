/** The same values as apps/web/src/shared/tokens.css, in React Native units. */
export const color = {
  cielo: "#DCE9F2",
  nube: "#FFFFFF",
  asfalto: "#1E2D3A",
  asfaltoSuave: "#47596A",
  trole: "#17694A",
  ecovia: "#B3142B",
  letrero: "#FFD400",
  lineaGris: "#A9BFD0",
} as const;

export const systemColor = { trolebus: color.trole, ecovia: color.ecovia } as const;

export const font = {
  letrero: "SofiaSansExtraCondensed_800ExtraBold",
  texto: "SofiaSans_400Regular",
  fuerte: "SofiaSans_600SemiBold",
} as const;

export const size = { s: 14, m: 16, l: 20, xl: 28, "2xl": 40, "3xl": 60 } as const;

export const space = { 1: 4, 2: 8, 3: 12, 4: 16, 5: 24, 6: 32, 7: 48 } as const;

export const TOUCH_TARGET = 48;
