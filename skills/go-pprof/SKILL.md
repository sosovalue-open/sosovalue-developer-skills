---
name: go-pprof
description: "用 Go benchmark、pprof 和已有运行时指标诊断 CPU、内存、锁竞争或延迟回归。适用于分析本地 profile、建立可复现基准和验证性能改动。"
---

# Go 性能分析

先确定要改善的指标、负载与比较版本。优先读取脱敏的已有 profile 或在隔离环境运行可信基准。不要自行开放调试端口、抓取线上数据或将样本上传到第三方。

## 选对证据

| 症状 | 首选证据 | 特别核对 |
|---|---|---|
| CPU 增长 | CPU profile 的 top、cum 和源码行 | 调用次数变化还是单次工作量增加 |
| 每请求分配多 | `-benchmem` 与 `alloc_space`、`alloc_objects` | 总分配量与对象数是否由不同路径主导 |
| 常驻内存上涨 | 同负载、相近 GC 阶段的 `inuse_space`，结合运行时指标 | 存活对象、缓存上限和进程 RSS 的差异 |
| CPU 低但延迟高 | goroutine 栈、block、mutex 或调度 trace | 网络、连接池、持锁者与等待方，确认采样已开启 |

## 可复现的比较

先读基准和初始化代码。区分命中、未命中、冲突与批量大小，避免把准备数据计入热路径。核对结果被使用，检查工作量随迭代次数增长的问题。固定 Go 版本、硬件、并行度、输入和构建参数。用实际基准名替换 `BenchmarkDuplicate`。

```sh
set -e
out=$(mktemp -d)
go test -run '^$' -bench '^BenchmarkDuplicate$' -benchmem -count=5 . > "$out/base.txt"
go test -run '^$' -bench '^BenchmarkDuplicate$' -benchtime=3s \
  -cpuprofile "$out/cpu.out" -o "$out/bench.test" .
go tool pprof -top "$out/bench.test" "$out/cpu.out"
go tool pprof -top -cum "$out/bench.test" "$out/cpu.out"
```

另一次运行按需采集内存或锁样本，避免不同采样方式互相干扰。每份样本保留对应二进制与版本。先确认样本量、符号解析和基准确实执行。遇到零样本或无匹配用例，先调整采集。

用同一参数重复测量新旧版本，已有 `benchstat` 时用它比较，否则列样本范围和波动。给出指标、热点到源码的证据、单项改动的成本与正确性验证。微基准不能推断线上 P99，未做对照时只列假设。参考 [Go Diagnostics](https://go.dev/doc/diagnostics)。
