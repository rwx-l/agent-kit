# Feedback loops

Read this at the start of Phase 1. Spend most of your debugging effort here. Be creative and do not give up early.

## Ways to build a loop

Try these in order. Take the first one that reaches the bug.

1. **Failing test** at any seam that reaches the bug: unit, integration, e2e.
2. **Curl or HTTP script** against a running dev server (`bash init.sh` as a background task, if the project has it).
3. **CLI call** with a fixture input. Diff stdout against a known-good snapshot.
4. **Headless browser script** (Playwright) that drives the UI and asserts on DOM, console, or network. Use the `playwright-cli` skill if installed.
5. **Replay a captured trace.** Save a real request, payload, or event log to disk. Replay it through the code path in isolation.
6. **Throwaway harness.** Start the smallest subset of the system (one service, mocked dependencies) that runs the bug path with one function call.
7. **Property or fuzz loop.** For "sometimes wrong output" bugs, run 1000 random inputs and look for the failure.
8. **Bisection harness.** If the bug appeared between two known states (commit, dataset, version), script "build at state X, check" and run `git bisect run <script>`.
9. **Differential loop.** Run the same input through the old and new version (or two configs) and diff the outputs.
10. **HITL script.** Last resort. Copy `scripts/hitl-loop.template.sh` so a human-driven loop is still structured. The captured output comes back to you.

## Tighten the loop

Treat the loop as a product. Once you have one, ask:

- **Faster?** Cache setup, skip unrelated init, narrow the test scope.
- **Sharper?** Assert on the specific symptom, not "did not crash".
- **More deterministic?** Pin time, seed the RNG, isolate the filesystem, freeze the network.

A 30-second flaky loop is barely better than none. A 2-second deterministic loop is tight.

## Flaky bugs

The goal is a higher reproduction rate, not a clean repro. Run the trigger 100 times, run in parallel, add load, narrow timing windows, inject sleeps. A 50% repro rate is debuggable. A 1% rate is not. Keep raising the rate until you can work with it.

## Examples of a valid Phase 1 command

```bash
pnpm vitest run src/orders/total.test.ts -t "applies discount once"
curl -s -H "Authorization: Bearer $API_TOKEN" localhost:3000/api/orders/42 | jq -e '.total == 90'
for i in $(seq 100); do pnpm vitest run flaky.test.ts >/dev/null || echo FAIL; done | wc -l
git bisect run ./scripts/check-regression.sh
```
