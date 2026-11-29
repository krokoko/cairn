# Test Design Techniques

An oracle decides whether an output is right; a design technique decides **which inputs** reach
it. Agents default to one happy-path example per function (AI009). Give the test-writer one
technique per input shape, derived from the specification and never from the implementation.

## Route input shape to technique

| Input or rule shape | Technique | Minimum case set | Encode as |
|---------------------|-----------|------------------|-----------|
| Ordered or numeric domain (amount, length, date, page size) | Equivalence partitioning + boundary-value analysis | One value per class; each boundary and the value either side; one invalid class per rejection rule | Parametrized table, or a property test whose generator includes the boundaries |
| Several conditions decide one action (pricing, eligibility, permissions) | Decision table | One row per rule; every condition true and false at least once; impossible combinations listed | Table-driven test or Gherkin `Scenario Outline` with `Examples` |
| Lifecycle, workflow or protocol (order status, session, connection) | State-transition testing | Every valid transition once; every invalid event rejected in every state | Stateful property test; escalate to a model checker for Class C |
| Many independent options (flags, config keys, platform x version) | Pairwise (all-pairs) | Every pair of values appears in at least one case | Generated case list checked in beside its model |
| No expected value available | Metamorphic or differential | See `oracle-patterns.md` | Property test |

## Reference-model pattern (stateful property testing)

When a stateful component has no second implementation to compare with, write one: a small
executable **reference model** (an in-memory map for a store, a list for a queue). Generate random
operation sequences, apply each to model and implementation, and compare after every step. The
model is the specification; a divergence shrinks to a minimal failing sequence. Route stateful
components here before a formal model: it needs no new language.

| Recommend when | Then |
|----------------|------|
| Stateful component (Class B, or single-process Class C) with no formal spec | Reference model + stateful property tests |
| Fuzz target that only detects crashes | Compare against the model after each operation |
| Rewrite or optimization of a stable component | The previous version is the reference |
| Schedules, partitions or failover matter | Keep the model as the test oracle and add model checking or deterministic simulation |

Reference sources, cheapest first: previous version; independent implementation; simplified
in-memory model; proved model (differential testing of the implementation against it). Add failure
injection between operations (crash, I/O error, restart). Keep the model owned and reviewed by a
human: an agent that edits model and implementation together has no oracle.

## Tools

| Technique | Python | TypeScript/JavaScript | Java/Kotlin | Go | Rust |
|-----------|--------|-----------------------|-------------|----|------|
| Parametrized tables | `pytest.mark.parametrize` | `test.each` (Jest, Vitest) | JUnit `@ParameterizedTest` | Table-driven subtests | `rstest` |
| Stateful property tests | Hypothesis `RuleBasedStateMachine` (`@rule`, `@invariant`, `@precondition`) | fast-check `fc.commands` + `fc.modelRun` | ScalaCheck `Commands` (Scala) | rapid `T.Repeat` + `StateMachineActions` | `proptest-state-machine` |

HTTP APIs: Schemathesis `as_state_machine()` runs stateful sequences over linked operations.
Pairwise generation is language-neutral: PICT reads a plain model of `parameter: values` lines and
prints the case list.

## Assessment signals

| Signal | Reading |
|--------|---------|
| No parametrized or table-driven tests in a module with numeric or enum inputs | Boundary and class coverage is accidental: AI009 risk |
| Rule with three or more conditions covered by a handful of scenarios | Decision table missing: list the uncovered rules as verification debt |
| State field (`status`, `state`, `phase`) tested only along the forward path | Invalid transitions untested: recommend a stateful property test |
| CI matrix or flag set larger than the combinations tested | Recommend a pairwise model over ad hoc picks or the full cross-product |

## Rules for the test-writing agent

1. Derive cases from the requirement or contract. Cases read off the implementation mirror its bugs (AI005).
2. Write the case table before the test body and keep it in the test file as data.
3. State the coverage criterion reached (classes, rules, transitions, pairs) so a reviewer can
   check the table without reading the code.
4. A technique only picks inputs. Each case still needs a strong oracle (see `oracle-patterns.md`).
