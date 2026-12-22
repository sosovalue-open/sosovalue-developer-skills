![SoSoValue Developer Skills — Go, Market data, Web3](docs/banner.svg)

[简体中文](README.md) · **English** · [SoSoValue](https://sosovalue.com/) · [Developer docs](https://sosovalue.com/developer/docs) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE)

**Three deliveries. Two trades. Why does the service report 10 units of volume when only 7 traded?**

SoSoValue Developer Skills is a collection of 15 independent [Agent Skills](https://agentskills.io/specification) for Go services, market data pipelines and Web3 accounting. Each skill helps a coding agent trace a specific behavior, test its explanation and identify what the evidence leaves open.

[Explore trade replay](examples/replay/) · [Check candle data](skills/market-data-quality/SKILL.md) · [Review a SoSoValue API integration offline](skills/sosovalue-api/SKILL.md)

## Install one skill

From your project root, install the Go review skill with the [Skills CLI](https://github.com/vercel-labs/skills). You need Node.js and npm. Check for a skill with the same name first and review the destination.

```sh
npx skills@1.12.1 add sosovalue-open/sosovalue-developer-skills --skill go-review --agent codex
```

Try this prompt in Codex. To install a different skill, substitute any name from the catalog for `go-review`.

```text
$go-review Review my Go changes without editing files. Trace message
redelivery and cancellation. Show the sequence of events, code locations,
observable impact and the test that would verify each fix. Answer in English.
```

<details>
<summary>Use a local clone or another coding agent</summary>

On macOS or Linux, link a single skill to your [personal Codex skills directory](https://developers.openai.com/codex/skills/). If you already cloned the repository, run only the last two lines from its root. Keep the source folder in place and compare any existing copy before replacing it.

```sh
git clone https://github.com/sosovalue-open/sosovalue-developer-skills.git
cd sosovalue-developer-skills
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD/skills/go-review" "$HOME/.agents/skills/"
```

For one project, copy the entire `skills/<name>/` folder into that project's `.agents/skills/`. For [Claude Code](https://code.claude.com/docs/en/skills), copy it into `.claude/skills/` and invoke `/go-review`. Other clients may use different discovery paths. Keep the scripts and references alongside the skill. Reopen your session if needed.

</details>

## Try two offline examples

Run these commands from the root of this repository. Both examples use synthetic data and need no account, API key or external service.

### 01 · Count a trade once

In a single time bucket, trade A contributes 3 units and B contributes 4. A arrives again. Run the [regression test](examples/replay/volume_test.go) with Go 1.22 or later.

```sh
(cd examples/replay && go test -v -count=1 -run '^TestReplay$' .)
```

```text
trade=A units=3 applied=true naive=3 volume=3
trade=B units=4 applied=true naive=7 volume=7
trade=A units=3 applied=false naive=10 volume=7
```

Adding every delivery gives 10. [`Bucket.Apply`](examples/replay/volume.go#L23-L47) checks the trade ID and updates volume in one critical section, keeping the total at 7. Reusing an ID with a different quantity returns a conflict. The example covers **one process, market, pair and time bucket**. The record of seen trades lives in memory.

> `$mq-idempotency` If the consumer commits but loses the ACK and another process receives A, will volume still be 7? Explain what this example guarantees and what persistent evidence you would need.

### 02 · Can these minute bars form a daily candle?

Run the [Python 3 checker](skills/market-data-quality/scripts/audit_candles.py) on [five candle records](examples/candles.csv).

```sh
python3 skills/market-data-quality/scripts/audit_candles.py examples/candles.csv --interval 60
```

Expect `issues=5` and exit code `1`. There is a duplicate, a conflicting revision candidate, a time gap, a close above the high and a negative volume. Whether the gap means missing data depends on the trading calendar and how the feed handles quiet intervals.

> `$market-data-quality` Which records violate a constraint, and which need confirmation from the source? Cite record numbers, preserve the input and list the checks needed before aggregating.

## Skill catalog

### SoSoValue and financial data

| Skill | When to use it | What you get |
| --- | --- | --- |
| [`sosovalue-api`](skills/sosovalue-api/SKILL.md) | Review ETF flow or equity data integrations offline | Version and field mapping, precision risks, rate limits and suggested assertions |
| [`market-data-quality`](skills/market-data-quality/SKILL.md) | Validate candles before aggregation | Row-level findings, time gaps, revision checks and a CSV tool |
| [`web3-audit`](skills/web3-audit/SKILL.md) | Review deposits, withdrawals and settlement | Per-asset balances, journal entries, finality and recovery |

> **Read-only scope of `sosovalue-api`**
> This skill reviews only designated non-sensitive source code, contracts or sanitized samples. It replies in chat without reading API keys, connecting to services, executing code or tests, or changing files. For enforcement, use a read-only sandbox and separately restrict network access and external tools in the host.

### Go backend engineering

| Skill | When to use it | What you get |
| --- | --- | --- |
| [`go-http-api`](skills/go-http-api/SKILL.md) | Build an HTTP endpoint | A vertical slice with cursor pagination and boundary tests |
| [`go-review`](skills/go-review/SKILL.md) | Review a diff, index or service | Ranked findings with code locations and regression checks |
| [`go-testing`](skills/go-testing/SKILL.md) | Write a regression test | Table-driven cases with controlled inputs and side-effect assertions |
| [`go-concurrency`](skills/go-concurrency/SKILL.md) | Investigate a stuck worker | Wait dependencies, cancellation paths and a controlled schedule |
| [`go-pprof`](skills/go-pprof/SKILL.md) | Investigate a performance change | Repeatable benchmarks, profiles and cost attribution |

### Storage and messaging

| Skill | When to use it | What you get |
| --- | --- | --- |
| [`mysql-review`](skills/mysql-review/SKILL.md) | Inspect SQL latency or contention | Plan evidence, index trade-offs and transaction interleavings |
| [`redis-cache`](skills/redis-cache/SKILL.md) | Trace a stale cache read | Refill timelines, staleness bounds and fallback checks |
| [`mq-idempotency`](skills/mq-idempotency/SKILL.md) | Check message redelivery | Failure windows between commit and ACK, with net effects |

### Developer workflow

| Skill | When to use it | What you get |
| --- | --- | --- |
| [`repo-overview`](skills/repo-overview/SKILL.md) | Onboard to a service | A source-linked handover with call paths, operations and a link checker |
| [`api-compatibility`](skills/api-compatibility/SKILL.md) | Evolve an HTTP or Protobuf contract | Compatibility across client versions, rollout and rollback |
| [`ci-triage`](skills/ci-triage/SKILL.md) | Triage failing CI | First actionable failure, reproduction and focused checks |
| [`pr-summary`](skills/pr-summary/SKILL.md) | Draft a pull request | Behavior changes, test evidence and rollback considerations |

## Contribute and use responsibly

Start with a reproducible engineering problem, a sanitized input and an observable expected outcome. See the [contribution guide](CONTRIBUTING.md) and [automated checks](.github/workflows/check.yml).

Skill instructions and picker prompts are written in Chinese. Ask your agent to respond in your preferred language. Review scripts before running them and follow your project's permissions. Financial reviews use authorized code and isolated samples only. They do not sign, broadcast, transfer funds or adjust live balances. Keep credentials, customer data and raw logs out of public issues.

[SoSoValue Developer Center](https://sosovalue.com/developer) · [API reference](https://sosovalue.com/developer/docs/reference) · [MIT License](LICENSE)
