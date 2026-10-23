# Condition-based waiting

Read this when a flaky test uses a fixed delay (`setTimeout`, `sleep`, `time.sleep()`), or passes alone but fails under load, in parallel, or in CI. Adapted from [systematic-debugging](https://github.com/nkchivas/openclaw-skill-systematic-debugging) (MIT).

A fixed delay guesses how long something takes. It passes on a fast machine and fails under load. Wait for the condition you care about instead.

```typescript
// Before: guesses the timing
await new Promise(r => setTimeout(r, 50));
expect(getResult()).toBeDefined();

// After: waits for the condition
await waitFor(() => getResult() !== undefined, 'result');
expect(getResult()).toBeDefined();
```

## Helper

Use the test framework's helper if it has one (`vi.waitFor`, Testing Library `waitFor`, Playwright `expect.poll`). Otherwise:

```typescript
async function waitFor<T>(
  condition: () => T | undefined | null | false,
  description: string,
  timeoutMs = 5000,
): Promise<T> {
  const start = Date.now();
  while (true) {
    const result = condition();
    if (result) return result;
    if (Date.now() - start > timeoutMs) {
      throw new Error(`Timeout waiting for ${description} after ${timeoutMs}ms`);
    }
    await new Promise(r => setTimeout(r, 10));
  }
}
```

| Wait for | Condition |
|---|---|
| Event | `() => events.find(e => e.type === 'DONE')` |
| State | `() => machine.state === 'ready'` |
| Count | `() => items.length >= 5` |
| File | `() => fs.existsSync(path)` |

## Mistakes

- **No timeout:** loops forever. Always time out with a clear message.
- **Polling too fast** (1 ms): wastes CPU. 10 ms is enough.
- **Stale data:** reading state once before the loop. Call the getter inside the condition.

## When a fixed delay is correct

Only when the test checks timing behaviour itself (debounce, throttle, tick intervals). Wait for the trigger condition first, base the delay on a known interval, and comment why:

```typescript
await waitForEvent(manager, 'TOOL_STARTED');
await new Promise(r => setTimeout(r, 200)); // 2 ticks at the 100ms tick interval
```
