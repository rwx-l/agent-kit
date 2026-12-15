# ADR-0001: Keep offline skill evaluation separate from installed skills

Status: Proposed

## Context

A correction can reveal a weakness in a shared instruction. Replaying the
original example helps check a fix, but a rewrite tailored to that example
can make other tasks worse. We want to know whether a change helps on new
tasks while keeping each skill usable on its own.

[Microsoft SkillOpt](https://github.com/microsoft/SkillOpt/blob/588fa9cdd4cdae4746518a45e32cf505ca7ffd51/README.md)
can propose small edits to instructions and compare them on tasks held
back from the editing process. Its value for Agent Kit is untested.

## Decision

Keep offline evaluation optional for maintainers and independent of the
skills that projects install. Defer adopting SkillOpt until we have
recurring failures, representative cases with observable outcomes, and
a reason to automate comparisons. Until then, compare the current and
proposed instructions on the reported case and a contrasting case.

A future trial would use curated, non-sensitive examples. Compare both
versions under the same model and settings on cases reserved for review.
Check whether the agent selects the right skill separately from how well
it performs when given the skill. Review individual regressions alongside
the overall score. Treat generated edits as proposals for source review.

## Consequences

Projects can install and use skills without an optimizer, a background
service or access to session history. Manual comparisons cost maintainer
time and offer limited evidence about performance across projects.

Revisit SkillOpt when those limits matter. Its benefit would need to
justify the cost of model calls, maintaining examples and reviewing
results. [SkillOpt-Sleep](https://github.com/microsoft/SkillOpt/blob/588fa9cdd4cdae4746518a45e32cf505ca7ffd51/docs/sleep/README.md)
can replay past sessions and send excerpts to a model provider. Using
session history would require a separate decision about consent and data
handling.
