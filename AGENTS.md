# Agent Guidelines — ai-agent-platform

## Purpose: learning first

This repository is a personal study lab (see `docs/plano-estudos.md`). The deliverable is **understanding**, not just working code. Optimize for explanation, discussion and deliberate practice over speed or scope.

- Prefer understanding a concept over finishing a task.
- Keep changes small, explicit and easy to explain.
- When in doubt, teach — do not silently produce a solution.

## Authoritative documents

`docs/plano-estudos.md` and `docs/semana1.md` are the source of truth. Follow them rigorously:

- respect the stack, repository structure, scope and acceptance criteria defined there;
- do not anticipate work from later weeks (e.g. Firestore, Prompt Registry, agents, RAG, LangChain, auth, cloud deploy — see `docs/semana1.md`, "O que não implementar ainda");
- use only synthetic/public data; never copy corporate material into the repository;
- record the technical diary at `docs/diary/week-N.md` after each session;
- if a document and an ad-hoc request conflict, stop and ask the user instead of improvising.

Communicate, explain and discuss in Portuguese, the language of the docs and of the user.

## Model routing

- **Planning and architecture — `deepseek-v4-pro` (strong):** design each step, enumerate options, trade-offs and a recommendation; decide critical architecture questions.
- **Review — `deepseek-flash`:** verify every implementation produced by another model: tests, evidence, PR guardrails and compliance with `/docs`.
- **Implementation — `hy4-flash-free` (free):** write the code for the approved step only.
- **Local `GLM`:** use freely whenever it is running.
- Implementation and review must always be separate cycles, performed by different models.

## Incremental workflow — one step at a time

Never execute a whole week or several tasks in one shot. For every small step:

1. **Plan** (`deepseek-v4-pro`): propose the minimal next step, with concrete options, trade-offs and a recommendation.
2. **Decide** (user): present the decisions to the user and wait for the answer. Do not decide silently and do not advance without an explicit choice.
3. **Implement** (free model): implement only the approved step, with the smallest useful scope.
4. **Explain and discuss**: describe what changed, why, the trade-offs and what was learned; invite questions and corrections.
5. **Review** (`deepseek-flash`): check unit tests, evidence, guardrails and doc compliance; report findings to the user.
6. **Advance**: update the diary and begin the next step only after the user confirms.

If a step cannot be completed or verified, stop and report the reason instead of moving on.

## Implementation workflow

- Every implementation must include unit tests whenever possible; tests must not make real provider calls.
- Every feature must include evidence that it works: test output, logs, command output or screenshot.
- A task is not complete without evidence; if testing is not possible, document the reason.
- Keep the LLM integration decoupled from business logic (ports/adapters, `Protocol`, dependency injection at the composition root), as required by `docs/plano-estudos.md`.

## PR guardrails

Every repository must enforce deterministic checks before a PR is considered ready:

- linter and formatter checks;
- type checking;
- typo/spell check;
- secret and sensitive-data scan to ensure no credentials or private data are exposed.

These checks must be automated with deterministic tools, not left to manual review.

## Orchestration and review

- The strong model (`deepseek-v4-pro`) coordinates planning and delegates implementation to the free model; it does not implement by itself.
- The reviewer (`deepseek-flash`) is always a different model from the one that implemented.
- The user is the decision maker at every step: planning proposals and review findings are presented for the user to choose, discuss and approve.
- Review must verify unit tests, evidence of correctness, PR guardrails and rigorous compliance with `/docs` before the work is considered complete.
