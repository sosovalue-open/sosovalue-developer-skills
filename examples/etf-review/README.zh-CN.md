[返回技能库](../../README.zh-CN.md) · [English](README.md) · **简体中文**

# ETF 解析器能区分缺失的业务码和零值吗？

接口返回 HTTP 200，面板就显示**净流入 0 美元**。数据源真的报告了零吗？以下三组精简的合成响应模拟美国现货 BTC ETF 汇总历史。你可以直接对照结论，也可以[安装审查技能](../../README.zh-CN.md#离线审查-etf-响应)后粘贴整段提示。审查无需 API Key。

## 试审三组响应

```text
$sosovalue-api 仅离线审查以下合成响应。
成功条件为 HTTP 200 且 code 显式为数字 0。
GET /openapi/v1/etfs/summary-history?symbol=BTC&country_code=US&limit=5
A  HTTP 200  {"data":[]}
B  HTTP 200  {"code":0,"data":[]}
C  HTTP 200  {"code":400001,"data":null}

请按 A、B、C 分别指出证据，说明面板能展示什么，各给一条解析断言。
不联网、不执行代码、不修改文件。
```

| JSON 样本 | 判断依据 | 解析断言 |
| --- | --- | --- |
| [A · 缺失业务码](missing-code.json) | 无法确认业务成功，空数组不能替代状态判断。 | `code` 缺失、为 null、布尔值或字符串时都不能通过。 |
| [B · 空结果](empty-data.json) | 请求成功，返回零条记录。 | 显示“暂无记录”，不填 0 美元，也不报鉴权失败。 |
| [C · 业务错误](business-error.json) | HTTP 200，但 `code` 非零，业务失败。 | 记录错误码 `400001`，停止解析 `data`。 |

C 故意将业务错误与 HTTP 200 组合，验证客户端会检查两层状态。不能据此推断线上错误码 `400001` 对应的 HTTP 状态。

## Go 在哪里丢失了区别

先看一个返回 `error` 的函数片段。

```go
type Response struct {
	Code int `json:"code"`
}

var r Response
if err := json.Unmarshal(body, &r); err != nil {
	return err
}
if r.Code == 0 {
	// A 和 B 都会进入这个分支。
}
```

解析 A 时，`json.Unmarshal` 会让新建结构体的整数字段保持零值。解析 B 时，解码器明确写入 0。两者都会通过判断。如果跨请求复用结构体，缺失的字段还可能保留上次响应的值。

每次解析都新建结构体。本例约定业务码为整数，使用 `*int` 可以让缺失或 null 保持为 `nil`。先检查解码错误，再判断指针和值。下面用 `encoding/json` 和 `fmt` 实现，两层状态都通过后才解码数组。

```go
func decodeRows(status int, body []byte) ([]json.RawMessage, error) {
	if status != 200 {
		return nil, fmt.Errorf("HTTP %d", status)
	}
	var r struct {
		Code *int            `json:"code"`
		Data json.RawMessage `json:"data"`
	}
	if err := json.Unmarshal(body, &r); err != nil {
		return nil, fmt.Errorf("decode response: %w", err)
	}
	if r.Code == nil {
		return nil, fmt.Errorf("missing or null code")
	}
	if *r.Code != 0 {
		return nil, fmt.Errorf("business code %d", *r.Code)
	}
	var rows []json.RawMessage
	if err := json.Unmarshal(r.Data, &rows); err != nil {
		return nil, fmt.Errorf("decode data: %w", err)
	}
	if rows == nil {
		return nil, fmt.Errorf("expected an array in data")
	}
	return rows, nil
}
```

空数组会得到长度为零的非 nil 切片。`data` 缺失、为 null 或类型错误都无法通过检查。计算资金流之前，调用方还需要逐条校验记录。

## 哪一天的净流入确实为零？

对照[响应结构](https://sosovalue.com/zh/developer/docs?utm_source=github&utm_medium=referral&utm_campaign=developer_skills&utm_content=sample_contract#response)和 [v1 ETF 字段定义](https://sosovalue.com/zh/developer/docs/reference/etf-summary-history?utm_source=github&utm_medium=referral&utm_campaign=developer_skills&utm_content=sample_etf)。下面是另一组合成数据，`total_net_inflow` 表示各基金当日净流入合计，单位为美元。

```json
{
  "code": 0,
  "data": [
    {"date": "2025-06-18", "total_net_inflow": -1250000},
    {"date": "2025-06-17", "total_net_inflow": 0},
    {"date": "2025-06-16"}
  ]
}
```

| 交易日 | 面板应展示的内容 |
| --- | --- |
| 6 月 18 日 | **净流出 1,250,000 美元**。负号表示净流出。 |
| 6 月 17 日 | **净流入 0 美元**。数据源明确给出了零值。 |
| 6 月 16 日 | **暂无数据**。字段缺失，需要向数据源核实。 |

解析金额时保留原始十进制精度。在核实缺失的那一天之前，三日净流入合计也应标为未知。

## 自行验证真实数据

需要发起请求时，可用个人密钥按[快速开始](https://sosovalue.com/zh/developer/docs?utm_source=github&utm_medium=referral&utm_campaign=developer_skills&utm_content=sample_live#request)验证鉴权，再用上面的 ETF 路径和参数对照响应结构。需要完整面板时，可以运行 [Python 市场监控示例](https://github.com/sosovalue-open/sosovalue-api-examples/blob/main/market-monitor/README.zh-CN.md#接入开放平台)。请勿把凭据或原始响应放入对话或公开 Issue。[离线技能](../../skills/sosovalue-api/SKILL.md)只审查你指定的输入。
