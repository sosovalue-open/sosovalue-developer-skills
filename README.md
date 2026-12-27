![SoSoValue Developer Skills — offline API reviews, market data and Go](docs/banner.svg)

**English** · [简体中文](README.zh-CN.md) · [SoSoValue](https://sosovalue.com/) · [Contributing](CONTRIBUTING.md) · [MIT](LICENSE)

# SoSoValue Agent Skills for Market Data, Go and Web3

**Would your client accept HTTP 200 if the response had no `code` field?** Try a [read-only review](skills/sosovalue-api/SKILL.md) of a synthetic ETF response. The skill needs no API key, makes no network requests and leaves your files untouched.

[Review a Go pull request](#go-code-review) · [Check candle data](#check-minute-candles) · [Audit Web3 accounting](skills/web3-audit/SKILL.md) · [Browse all 15 skills](#skill-catalog)

## Review an ETF response offline

Install just `sosovalue-api` from your project root. The [Skills CLI](https://github.com/vercel-labs/skills) needs Node.js, npm and network access for installation. Check for an existing skill with the same name and confirm the destination.

```sh
npx skills@1.12.1 add sosovalue-open/sosovalue-developer-skills --skill sosovalue-api --agent codex
```

Start a new Codex session and paste this prompt. It includes the whole sample.

```text
$sosovalue-api Review only this synthetic ETF response offline.
Success requires HTTP 200 and an explicit numeric code of 0.
HTTP 200
{"data":[]}
Explain the difference between a missing code and an empty array.
Suggest three parser assertions. Do not run code, access the network
or change files. Answer in English.
```

**Expected finding** — `code` is missing, so the client cannot confirm success. In Go, a new `int` field starts at zero and can hide the omission. An empty `data` array says nothing about the day's net inflow.

[Compare three responses and the Go fix](examples/etf-review/README.md) · [Check the v1 ETF fields](https://sosovalue.com/developer/docs/reference/etf-summary-history?utm_source=github&utm_medium=referral&utm_campaign=developer_skills&utm_content=readme_en)

For live data, run the [Python market monitor](https://github.com/sosovalue-open/sosovalue-api-examples/blob/main/market-monitor/README.md#connect-to-the-open-api) separately with your own key. Keep the key out of chat.

<details>
<summary>Install from a local clone or use Claude Code</summary>

On macOS or Linux, link the skill to your [personal Codex skills directory](https://developers.openai.com/codex/skills/). If you already cloned this repository, run the last two lines from its root. Keep the source directory in place.

```sh
git clone https://github.com/sosovalue-open/sosovalue-developer-skills.git
cd sosovalue-developer-skills
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD/skills/sosovalue-api" "$HOME/.agents/skills/"
```

To install one skill in a project, copy its entire folder into `.agents/skills/` for Codex or `.claude/skills/` for [Claude Code](https://code.claude.com/docs/en/skills). Keep the folder name and reopen the session.

| Source folder | Codex | Claude Code |
| --- | --- | --- |
| `skills/sosovalue-api/` | `$sosovalue-api` | `/sosovalue-api` |
| `skills/go-review/` | `$go-review` | `/go-review` |

</details>

## Check minute candles

Run the [Python 3 checker](skills/market-data-quality/scripts/audit_candles.py) on [five synthetic bars](examples/candles.csv) from this repository's root. **Expect `issues=5` and exit code `1`**. The check completed with five findings. Exit `0` means no issues detected and `2` means the check could not finish.

```sh
python3 skills/market-data-quality/scripts/audit_candles.py examples/candles.csv --interval 60
```

The checker flags a duplicate, a conflicting version, a close above the high, a one-minute gap and negative volume. **Does the gap before record 5 prove data loss?** Counting the header as record 1, the timestamps jump from 00:00 to 00:02 UTC. Check the trading session and whether the feed emits bars for minutes with no trades.

For stocks, [check the v3 candle fields](https://sosovalue.com/developer/docs/reference/v3-candles?utm_source=github&utm_medium=referral&utm_campaign=developer_skills&utm_content=candle_result). `trade_date` identifies the trading day on the exchange's calendar. `bar_start_at` marks the interval start in UTC for intraday bars. Daily bars use midnight UTC as a date marker.

1. Select one instrument and trading session. Use `interval=1m` and `order=asc`. The default order is descending.
2. Convert the JSON to CSV with the header `open_time,open,high,low,close,volume`. Map `bar_start_at` to `open_time` in UTC (`YYYY-MM-DDTHH:MM:SSZ`) and preserve the decimal strings.

> `$market-data-quality` Which records violate a constraint, and which need confirmation from the source? Cite record numbers, preserve the input and list the checks needed before aggregating.

## Go code review

Install the [Go review skill](skills/go-review/SKILL.md) on its own in your Go project. Start a new Codex session after installation. The skill instructions are in Chinese, and you can ask for findings in English.

```sh
npx skills@1.12.1 add sosovalue-open/sosovalue-developer-skills --skill go-review --agent codex
```

```text
$go-review Review my Go changes without editing files. Trace message
redelivery and cancellation. Show the sequence of events, code locations,
observable impact and the test that would verify each fix. Answer in English.
```

### Count a trade once

Trade A contributes 3 units and trade B contributes 4. The feed delivers A again in the same time bucket. Will the service report 7 units or 10? Run the [regression test](examples/replay/volume_test.go) from this repository's root with Go 1.22 or later.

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

## Skill catalog

Each of these 15 [Agent Skills](https://agentskills.io/specification) installs independently. Use any name below with `--skill` in the install command.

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
| [`go-http-api`](skills/go-http-api/SKILL.md) | Build an HTTP endpoint | Route, handler, and storage changes with cursor pagination and boundary tests |
| [`go-review`](skills/go-review/SKILL.md) | Review a diff, staged changes, or a service | Ranked findings with code locations and regression checks |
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

[Suggest a case](https://github.com/sosovalue-open/sosovalue-developer-skills/issues/new?template=case.yml) with a minimal synthetic or sanitized input and an observable expected outcome. See the [contribution guide](CONTRIBUTING.md) and [automated checks](.github/workflows/check.yml).

Review scripts before running them and follow your project's permissions. Financial reviews use authorized code and isolated samples only. They do not sign, broadcast, transfer funds or adjust live balances. Keep credentials, customer data and raw logs out of public issues.
