# Defense in depth

Read this in Phase 5 after you fix a bug caused by invalid data. Adapted from [systematic-debugging](https://github.com/nkchivas/openclaw-skill-systematic-debugging) (MIT).

One check at one place can be bypassed by another code path, a refactor, or a mock. Validate at each layer the data passes through, so the bug becomes structurally impossible.

## Layers

| Layer | Purpose | Example |
|---|---|---|
| 1. Entry point | Reject invalid input at the API boundary | `createProject()` rejects an empty, missing, or non-directory path |
| 2. Business logic | Check the data makes sense for this operation | `initializeWorkspace()` requires `projectDir` |
| 3. Environment guard | Block dangerous operations in a specific context | In tests, refuse `git init` outside the temp dir |
| 4. Debug instrumentation | Capture context for forensics | Log directory, cwd, and stack before `git init` |

```typescript
// Layer 1
function createProject(name: string, workingDirectory: string) {
  if (!workingDirectory?.trim()) throw new Error('workingDirectory cannot be empty');
  if (!existsSync(workingDirectory)) throw new Error(`workingDirectory does not exist: ${workingDirectory}`);
  if (!statSync(workingDirectory).isDirectory()) throw new Error(`workingDirectory is not a directory: ${workingDirectory}`);
}

// Layer 3
async function gitInit(directory: string) {
  if (process.env.NODE_ENV === 'test') {
    const target = normalize(resolve(directory));
    if (!target.startsWith(normalize(resolve(tmpdir())))) {
      throw new Error(`Refusing git init outside temp dir during tests: ${directory}`);
    }
  }
}
```

At layer 1, use the schema library the project already uses (for example Zod). Layer 4 is permanent logging through the project logger. It is not the tagged `[DEBUG-...]` probes, which Phase 6 removes.

## Apply

1. Trace the data flow: where the bad value starts and where it is used.
2. List every checkpoint the data passes through.
3. Add a check at each layer that applies. Not every bug needs all four.
4. Test each layer: bypass layer 1 in a test and confirm layer 2 catches it.

Keep the change in proportion. Layers beyond the root-cause fix need to be cheap and obviously correct. If a layer needs its own design discussion, record it as a follow-up instead.
