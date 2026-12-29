module.exports = {
  preset: "jest-expo",
  // Not testMatch: its globs skip checkouts under a dot folder, such as .worktrees, and pass with no tests.
  testRegex: "/src/.*\\.test\\.tsx?$",
  // With a cold cache the first render compiles React Native on demand, which takes over 5 s.
  testTimeout: 30_000,
};
