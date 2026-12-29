module.exports = {
  preset: "jest-expo",
  // Not testMatch: its globs skip checkouts under a dot folder, such as .worktrees, and pass with no tests.
  testRegex: "/src/.*\\.test\\.tsx?$",
};
