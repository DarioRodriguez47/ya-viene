import jsxA11y from "eslint-plugin-jsx-a11y";
import reactHooks from "eslint-plugin-react-hooks";
import { baseConfig } from "../../eslint.base.js";

const FEATURES = ["line", "arrivals", "operations"];

const isolate = (feature) => ({
  files: [`src/features/${feature}/**/*.{ts,tsx}`],
  rules: {
    "no-restricted-imports": [
      "error",
      {
        patterns: [
          {
            group: FEATURES.filter((other) => other !== feature).flatMap((other) => [
              `**/${other}`,
              `**/${other}/**`,
            ]),
            message: "A feature never imports another one. Compose them in app/ or move it to shared/.",
          },
        ],
      },
    ],
  },
});

export default [
  ...baseConfig,
  jsxA11y.flatConfigs.strict,
  reactHooks.configs.flat.recommended,
  ...FEATURES.map(isolate),
  {
    files: ["src/shared/**/*.{ts,tsx}"],
    rules: {
      "no-restricted-imports": [
        "error",
        { patterns: [{ group: ["**/features/**", "**/app/**"], message: "shared/ depends on nothing above it." }] },
      ],
    },
  },
];
