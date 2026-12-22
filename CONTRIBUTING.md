# 贡献指南 · Contributing

欢迎提交真实开发场景的最小复现、验证方法和改进。可以使用中文或英文。公开材料只放合成数据、已脱敏日志和有权贡献的内容。

We welcome small, reproducible engineering examples and improvements in English or Chinese. Use synthetic or sanitized inputs and include only material you have permission to share.

## 新增或修改技能

1. 先查看 [现有目录](README.md)。同一个任务的变体优先完善现有技能。新技能应有清晰的触发条件、输入、判断依据与交付示例。
2. 使用 `skills/<name>/SKILL.md`，遵循 [Agent Skills 规范](https://agentskills.io/specification)。目录与 `name` 一致。用 `agents/openai.yaml` 提供可识别的名称、简短说明和包含 `$技能名` 的调用示例。
3. 保证单独安装该目录后仍可用。大段专项材料放入 `references/`，模板放入 `assets/`。脚本注明依赖、输入、退出码和副作用，为正常与异常路径添加离线测试。
4. 同步 [中文首页](README.md) 和 [English catalog](README.en.md)。在 PR 中说明真实任务、最小输入、预期与实际结果、已运行的检查和已知限制。提交需使用可验证签名。

Keep each skill self-contained under `skills/<name>/`, include a matching Codex prompt and update both catalogs. Describe one realistic task, a minimal fixture, expected behavior, test evidence and known limits in your PR. Use verified signatures for commits.

## 本地验证 · Local checks

在仓库根目录运行。需要 Python 3.9+、支持竞态检测的 Go 1.22+ 环境和 C 编译器。PyYAML 只用于校验目录元数据。两个技能脚本只依赖 Python 标准库。

Run from the repository root with Python 3.9+, Go 1.22+ on a race-detector platform and a C compiler. Only the catalog tests need PyYAML. Both skill scripts use the Python standard library.

```sh
(
  set -e
  python3 -m venv .venv
  .venv/bin/python -m pip install --only-binary=:all: PyYAML==6.0.3
  .venv/bin/python -m unittest discover -s tests -v
  cd examples/replay
  gofmt -l .
  go vet ./...
  go test -race -count=1 ./...
)
```

`gofmt -l .` 应无输出。修改技能后还要实际试用一次，验证正常请求能交付结果，相近但无关的请求不会触发多余操作。

Expect no output from `gofmt -l .`. Try the skill on a real task and on a nearby request that should stay out of scope. Check the output and any file changes before submitting.
