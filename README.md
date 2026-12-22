![SoSoValue Developer Skills — Go, Market data, Web3](docs/banner.svg)

**简体中文** · [English](README.en.md) · [SoSoValue](https://sosovalue.com/) · [开发者文档](https://sosovalue.com/developer/docs) · [参与贡献](CONTRIBUTING.md) · [MIT](LICENSE)

**三次消息投递，两笔真实成交。成交量应该是 7，为什么服务算出了 10？**

SoSoValue Developer Skills 收录 15 个可独立安装的 [Agent Skills](https://agentskills.io/specification)。从 Go 接口开发、数据库调优到行情校验与资金对账，每个技能都告诉编码助手该追踪哪些代码、如何验证判断，以及哪些结论仍需证据。

[查看成交重放示例](examples/replay/) · [试用 K 线检查器](skills/market-data-quality/SKILL.md) · [只读审查 SoSoValue API 接入](skills/sosovalue-api/SKILL.md)

## 安装一个技能

在你的项目根目录用 [Skills CLI](https://github.com/vercel-labs/skills) 安装 Go 代码审查技能，需要 Node.js 和 npm。先检查是否已有同名技能，安装时确认目标目录。

```sh
npx skills@1.12.1 add sosovalue-open/sosovalue-developer-skills --skill go-review --agent codex
```

在 Codex 中输入以下提示。将安装命令中的 `go-review` 换成下方任意技能名即可按需安装。

```text
$go-review 只读审查当前 Go 变更。跟踪重复投递和取消路径，
给出具体触发顺序、源码位置、实际影响和能验证修复的测试。
```

<details>
<summary>直接使用本地克隆，或安装到其他编码助手</summary>

在 macOS 或 Linux 上，可以将单个技能链接到 [Codex 个人技能目录](https://developers.openai.com/codex/skills/)。已有克隆时直接在仓库根目录运行最后两行。保留源目录，遇到同名文件先比较内容。

```sh
git clone https://github.com/sosovalue-open/sosovalue-developer-skills.git
cd sosovalue-developer-skills
mkdir -p "$HOME/.agents/skills"
ln -s "$PWD/skills/go-review" "$HOME/.agents/skills/"
```

单个项目可把完整的 `skills/<name>/` 目录复制到该项目的 `.agents/skills/`。使用 [Claude Code](https://code.claude.com/docs/en/skills) 时复制到 `.claude/skills/`，通过 `/go-review` 调用。其他工具按其技能发现规则安装，保留引用资料和脚本。未发现新技能时重新打开会话。

</details>

## 先试两个离线案例

以下命令在本仓库根目录执行。所有数据均为合成样本，无需账户、API 密钥或外部服务。

### 01 · 同一笔成交只计一次

同一时间桶先收到成交 A 的 3 个单位、成交 B 的 4 个单位，随后再次收到 A。用 Go 1.22 或更高版本运行 [回归测试](examples/replay/volume_test.go)。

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

### 02 · 一份有问题的分钟线能汇总成日线吗？

用 Python 3 运行 [离线检查器](skills/market-data-quality/scripts/audit_candles.py)，核对 [5 条分钟线样本](examples/candles.csv)。

```sh
python3 skills/market-data-quality/scripts/audit_candles.py examples/candles.csv --interval 60
```

预期输出 `issues=5`，退出码为 `1`。同一时点出现重复和冲突，随后有一个空档、一条收盘价超过最高价的记录和一条负成交量。时间空档是否代表丢数，取决于交易日历和无成交时的出线规则。

> `$market-data-quality` 请按记录号说明哪些问题可以直接判定，哪些需要核对上游修订。保留原始样本，给出汇总前的验证步骤。

## 技能目录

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

从一个能复现的开发问题开始，附上脱敏输入和可检验的预期结果。详见 [贡献指南](CONTRIBUTING.md) 和 [本地检查](.github/workflows/check.yml)。

技能说明和界面提示以中文编写，可要求助手使用其他语言回答。安装前请阅读相关脚本，按项目权限使用。资金审查只使用已授权的代码和隔离样本，不执行真实签名、广播、转账或补账。请勿在公开 issue 中提交密钥、客户数据或未脱敏日志。

[SoSoValue 开发者中心](https://sosovalue.com/developer) · [API 端点目录](https://sosovalue.com/developer/docs/reference) · [MIT License](LICENSE)
