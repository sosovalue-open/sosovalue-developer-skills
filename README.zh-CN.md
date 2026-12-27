![SoSoValue 开发者技能库，涵盖离线 API 审查、行情数据和 Go](docs/banner.svg)

[English](README.md) · **简体中文** · [SoSoValue](https://sosovalue.com/zh) · [参与贡献](CONTRIBUTING.md) · [MIT](LICENSE)

# 面向行情数据、Go 后端与 Web3 账务的 SoSoValue 技能库

**HTTP 返回 200，正文没有 `code`，你的客户端会把它当作成功吗？** 用一段合成的 ETF 响应试试[只读审查](skills/sosovalue-api/SKILL.md)。审查无需 API Key，不联网，也不修改文件。

[审查 Go 代码](#go-代码审查) · [检查分钟线](#检查分钟线) · [复核 Web3 账务](skills/web3-audit/SKILL.md) · [浏览全部 15 个技能](#技能目录)

## 离线审查 ETF 响应

在你的项目根目录用 [Skills CLI](https://github.com/vercel-labs/skills) 单独安装 `sosovalue-api`。安装需要 Node.js、npm 和网络。先检查是否已有同名技能，安装时确认目标目录。

```sh
npx skills@1.12.1 add sosovalue-open/sosovalue-developer-skills --skill sosovalue-api --agent codex
```

新开一个 Codex 会话，直接粘贴以下提示和完整样本。

```text
$sosovalue-api 仅离线审查这段合成的 ETF 响应。
契约要求 HTTP 200 且 code 显式为数字 0。
HTTP 200
{"data":[]}
说明缺失 code 与空数组的区别，给出三条解析断言。
不联网、不执行代码、不改文件。
```

**预期发现**　响应缺少 `code`，无法确认业务成功。Go 新建结构体里的 `int` 字段默认为 0，容易掩盖缺失。仅凭空的 `data` 数组也无法推算当日净流入。

[对照三组响应和 Go 修正示例](examples/etf-review/README.zh-CN.md) · [核对 v1 ETF 响应字段](https://sosovalue.com/zh/developer/docs/reference/etf-summary-history?utm_source=github&utm_medium=referral&utm_campaign=developer_skills&utm_content=readme_zh)

需要真实数据时，可自行使用 API Key 运行 [Python 市场监控示例](https://github.com/sosovalue-open/sosovalue-api-examples/blob/main/market-monitor/README.zh-CN.md#接入开放平台)。请勿把密钥粘贴到对话中。

<details>
<summary>从本地克隆安装，或使用 Claude Code</summary>

在 macOS 或 Linux 上，可以将技能链接到 [Codex 个人技能目录](https://developers.openai.com/codex/skills/)。已有克隆时，在仓库根目录运行最后两行即可。请保留源目录。

```sh
git clone https://github.com/sosovalue-open/sosovalue-developer-skills.git
cd sosovalue-developer-skills
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD/skills/sosovalue-api" "$HOME/.agents/skills/"
```

按项目安装时，将下表中的完整文件夹复制到项目的 `.agents/skills/`（Codex）或 `.claude/skills/`（[Claude Code](https://code.claude.com/docs/en/skills)）下。保留文件夹名称，然后重开会话。

| 源目录 | Codex | Claude Code |
| --- | --- | --- |
| `skills/sosovalue-api/` | `$sosovalue-api` | `/sosovalue-api` |
| `skills/go-review/` | `$go-review` | `/go-review` |

</details>

## 检查分钟线

在本仓库根目录用 [Python 3 检查器](skills/market-data-quality/scripts/audit_candles.py) 核对 [5 条合成分钟线](examples/candles.csv)。**预期输出 `issues=5`，退出码为 `1`**，表示已完成检查，发现 5 个候选问题。退出码 `0` 表示未发现异常，`2` 表示检查未完整执行。

```sh
python3 skills/market-data-quality/scripts/audit_candles.py examples/candles.csv --interval 60
```

检查器会指出重复、记录冲突、收盘价超过最高价、时间空档和负成交量。**第 5 行之前的空档能直接判定为丢数吗？** 把表头算作第 1 行，时间从 UTC 00:00 跳到了 00:02。先核对交易时段，再确认数据源是否为无成交的分钟生成 K 线。

接入股票行情时，先[核对 v3 K 线字段](https://sosovalue.com/zh/developer/docs/reference/v3-candles?utm_source=github&utm_medium=referral&utm_campaign=developer_skills&utm_content=candle_result)。`trade_date` 是交易所当地交易日。分钟线的 `bar_start_at` 是时间桶的 UTC 起点，日线则用该日期的 UTC 零点作标记。

1. 选择同一标的、同一交易时段，用 `interval=1m` 获取分钟线。接口默认降序，指定 `order=asc` 按时间升序返回。
2. 检查器只读 CSV。将 JSON 转成表头为 `open_time,open,high,low,close,volume` 的 CSV，保留十进制字符串。用 `bar_start_at` 填写 `open_time`，时间统一为 UTC（`YYYY-MM-DDTHH:MM:SSZ`）。

> `$market-data-quality` 请按记录号说明哪些问题可以直接判定，哪些需要核对上游修订。保留原始样本，给出汇总前的验证步骤。

## Go 代码审查

在你的 Go 项目中单独安装 [Go 审查技能](skills/go-review/SKILL.md)，然后新开会话粘贴提示。

```sh
npx skills@1.12.1 add sosovalue-open/sosovalue-developer-skills --skill go-review --agent codex
```

```text
$go-review 只读审查当前 Go 变更。跟踪重复投递和取消路径，
给出具体触发顺序、源码位置、实际影响和能验证修复的测试。
```

### 同一笔成交只计一次

成交 A 的数量为 3，成交 B 的数量为 4。同一时间桶内又收到一次 A，服务会算出 7 还是 10？在本仓库根目录用 Go 1.22 或更高版本运行 [回归测试](examples/replay/volume_test.go)。

```sh
(cd examples/replay && go test -v -count=1 -run '^TestReplay$' .)
```

```text
trade=A units=3 applied=true naive=3 volume=3
trade=B units=4 applied=true naive=7 volume=7
trade=A units=3 applied=false naive=10 volume=7
```

直接累加得到 10。[`Bucket.Apply`](examples/replay/volume.go#L23-L47) 在同一临界区内检查成交 ID 并累加，结果保持为 7。同一 ID 携带不同数量时返回冲突。示例限定在**单进程、同一市场、交易对和时间桶**，不持久化去重记录。

> `$mq-idempotency` 如果消费已提交但 ACK 丢失，换一个进程重新投递 A，还能得到 7 吗？请指出这个示例能保证什么，以及要补哪些持久化证据。

## 技能目录

这 15 个 [Agent Skills](https://agentskills.io/specification) 均可独立安装。把上方命令中 `--skill` 后的名称换成下表任一技能名即可。

### SoSoValue 与金融数据

| 技能 | 适用任务 | 交付内容 |
| --- | --- | --- |
| [`sosovalue-api`](skills/sosovalue-api/SKILL.md) | 离线审查 ETF 资金流或股票行情接入 | 版本与字段映射、精度风险、限流处理和建议断言 |
| [`market-data-quality`](skills/market-data-quality/SKILL.md) | 检查一分钟 K 线能否汇总 | 异常记录号、缺口和修订依据，附 CSV 检查器 |
| [`web3-audit`](skills/web3-audit/SKILL.md) | 复核充值、提现与结算 | 按资产核对余额、分录、最终确认和补偿 |

> **`sosovalue-api` 的只读范围**
> 仅根据指定的非敏感源码、契约或脱敏样本在对话中给出建议。不读取 API 密钥、不联网、不运行代码或测试、不修改文件。需要强制隔离时，请在宿主中启用只读沙箱，并单独限制网络和外部工具。

### Go 后端开发

| 技能 | 适用任务 | 交付内容 |
| --- | --- | --- |
| [`go-http-api`](skills/go-http-api/SKILL.md) | 新增或改造 HTTP 接口 | 从路由到存储的实现、游标分页和边界测试 |
| [`go-review`](skills/go-review/SKILL.md) | 审查 PR、暂存区或服务 | 按影响排序的发现、源码证据和回归断言 |
| [`go-testing`](skills/go-testing/SKILL.md) | 补回归用例或处理偶发失败 | 表驱动测试、受控依赖和副作用断言 |
| [`go-concurrency`](skills/go-concurrency/SKILL.md) | 定位 goroutine 泄漏和停机卡顿 | 等待关系、取消路径和可控的并发时序 |
| [`go-pprof`](skills/go-pprof/SKILL.md) | 查 CPU、内存或锁竞争 | 可复测基准、采样命令和热点归因 |

### 存储与消息

| 技能 | 适用任务 | 交付内容 |
| --- | --- | --- |
| [`mysql-review`](skills/mysql-review/SKILL.md) | 排查慢查询和事务冲突 | 执行计划、索引取舍和并发反例 |
| [`redis-cache`](skills/redis-cache/SKILL.md) | 追查缓存删除后仍读到旧值 | 回填时序、陈旧窗口和降级验证 |
| [`mq-idempotency`](skills/mq-idempotency/SKILL.md) | 核查重复投递和消费恢复 | 提交与 ACK 之间的故障窗口及净变化 |

### 日常开发协作

| 技能 | 适用任务 | 交付内容 |
| --- | --- | --- |
| [`repo-overview`](skills/repo-overview/SKILL.md) | 接手服务或更新交接文档 | 包含调用链、运维和源码链接的交接文档与校验脚本 |
| [`api-compatibility`](skills/api-compatibility/SKILL.md) | 评估 HTTP 或 Protobuf 变更 | 新旧客户端、混合部署与回滚的兼容矩阵 |
| [`ci-triage`](skills/ci-triage/SKILL.md) | 诊断流水线失败 | 首个有效错误、复现条件和最小验证范围 |
| [`pr-summary`](skills/pr-summary/SKILL.md) | 从 Git 差异起草 PR | 行为变化、测试证据和回退注意事项 |

## 贡献与使用边界

欢迎[提交案例](https://github.com/sosovalue-open/sosovalue-developer-skills/issues/new?template=case.yml)，附上最小合成或脱敏输入和可验证的预期结果。详见 [贡献指南](CONTRIBUTING.md) 和 [本地检查](.github/workflows/check.yml)。

技能说明和界面提示以中文编写，可要求助手使用其他语言回答。安装前请阅读相关脚本，按项目权限使用。资金审查只使用已授权的代码和隔离样本，不执行真实签名、广播、转账或补账。请勿在公开 issue 中提交密钥、客户数据或原始日志。
