# Root cause tracing

Read this in Phase 4 when the error appears deep in the call stack, or when it is unclear where a bad value came from. Adapted from [systematic-debugging](https://github.com/nkchivas/openclaw-skill-systematic-debugging) (MIT).

The error usually shows up far from its cause. A fix where the error appears treats the symptom. Trace backward through the call chain to the original trigger, and fix it there.

## Process

1. **Observe the symptom.**
   ```
   Error: git init failed in /Users/jesse/project/packages/core
   ```
2. **Find the immediate cause.** Which line directly causes it?
   ```typescript
   await execFileAsync('git', ['init'], { cwd: projectDir });
   ```
3. **Ask what called it.**
   ```
   WorktreeManager.createSessionWorktree(projectDir, sessionId)
     → called by Session.initializeWorkspace()
     → called by Session.create()
     → called by test at Project.create()
   ```
4. **Keep tracing up. What value was passed?** `projectDir = ''`. An empty `cwd` resolves to `process.cwd()`, which is the source directory.
5. **Find the original trigger.** Where did the empty string come from?
   ```typescript
   const context = setupCoreTest(); // Returns { tempDir: '' }
   Project.create('name', context.tempDir); // Accessed before beforeEach!
   ```

Stop when one level up is no longer the source. If you reach a dead end, fix at the deepest point you could reach and record why you stopped.

## Add a stack trace when you cannot trace by reading

Log before the dangerous operation, not after it fails. Tag the log per Phase 4.

```typescript
async function gitInit(directory: string) {
  console.error('[DEBUG-a4f2] git init', {
    directory,
    cwd: process.cwd(),
    nodeEnv: process.env.NODE_ENV,
    stack: new Error().stack,
  });
  await execFileAsync('git', ['init'], { cwd: directory });
}
```

```bash
npm test 2>&1 | grep '\[DEBUG-a4f2\]'
```

- In tests, use `console.error()`. A logger may be suppressed.
- Include context: directory, cwd, env vars, timestamps.
- In the stack, look for test file names and the line that triggers the call.

## Find which test causes pollution

If a file or state appears during the test run and you do not know which test makes it, run `scripts/find-polluter.sh`:

```bash
bash scripts/find-polluter.sh '.git' './src/*.test.ts'
TEST_CMD="pnpm vitest run" bash scripts/find-polluter.sh 'tmp/leak.db' './test/*.spec.ts'
```

It runs test files one at a time and stops at the first one that creates the target.

## Example

- **Symptom:** `.git` created in `packages/core/` (source code).
- **Chain:** `git init` in `process.cwd()` ← empty `cwd` ← WorktreeManager got empty `projectDir` ← `Session.create()` passed `''` ← test read `context.tempDir` before `beforeEach`.
- **Root cause:** top-level code read a value that `beforeEach` sets later.
- **Fix:** `tempDir` became a getter that throws if read before `beforeEach`. Then validation went into each layer, per `references/defense-in-depth.md`.
