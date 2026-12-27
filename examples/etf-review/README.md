[All skills](../../README.md) · **English** · [简体中文](README.zh-CN.md)

# Can your ETF parser tell a missing code from zero?

A dashboard shows **USD 0 in net inflows** after an HTTP 200 response. Did the funds actually report zero? Review three abbreviated, synthetic responses for US spot BTC ETF history. You can check the answers by hand or [install the review skill](../../README.md#review-an-etf-response-offline) and paste the block below. The review needs no API key.

## Try the three cases

```text
$sosovalue-api Review only these synthetic responses offline.
Success requires HTTP 200 and an explicit numeric code of 0.
GET /openapi/v1/etfs/summary-history?symbol=BTC&country_code=US&limit=5
A  HTTP 200  {"data":[]}
B  HTTP 200  {"code":0,"data":[]}
C  HTTP 200  {"code":400001,"data":null}

For each case, cite the evidence, say what the dashboard can display
and suggest one parser assertion. Do not access the network, run code
or edit files. Answer in English.
```

| JSON sample | What the response tells you | Parser assertion |
| --- | --- | --- |
| [A · Missing code](missing-code.json) | Business status is unknown. The empty array cannot establish success. | Reject a missing, null, boolean or string `code`. |
| [B · Empty result](empty-data.json) | The request succeeded with zero rows. | Display “No records.” Do not show USD 0 or report an authentication error. |
| [C · Business error](business-error.json) | The nonzero `code` indicates failure despite HTTP 200. | Report `400001` and stop before interpreting `data`. |

Case C deliberately pairs HTTP 200 with `400001` to exercise the business error path. Use this combination only as a test fixture.

## Where Go loses the distinction

Consider this fragment inside a function that returns an error.

```go
type Response struct {
	Code int `json:"code"`
}

var r Response
if err := json.Unmarshal(body, &r); err != nil {
	return err
}
if r.Code == 0 {
	// A and B both reach this branch.
}
```

In A, `json.Unmarshal` leaves the fresh integer at its zero value. In B, it writes an explicit zero. Both pass the same check. If you reuse a struct across requests, a missing field can even retain the previous response's value.

Use a fresh response for every call. In this example, the contract expects an integer code. A `*int` stays `nil` for an omitted or null field. Check decoding errors before inspecting it. With `encoding/json` and `fmt`, you can delay decoding the array until both status checks pass.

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

An empty array yields a non-nil slice of length zero. Missing, null or malformed `data` cannot produce a valid result. The caller still needs to validate each row before calculating flows.

## Which day actually reported zero?

Read the [response contract](https://sosovalue.com/developer/docs?utm_source=github&utm_medium=referral&utm_campaign=developer_skills&utm_content=sample_contract#response) and the [v1 ETF field definitions](https://sosovalue.com/developer/docs/reference/etf-summary-history?utm_source=github&utm_medium=referral&utm_campaign=developer_skills&utm_content=sample_etf). In this separate synthetic example, `total_net_inflow` measures the day's net flow across funds in USD.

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

| Trading day | What to display |
| --- | --- |
| June 18 | **USD 1,250,000 net outflow**. The value is negative. |
| June 17 | **USD 0 net inflow**. The source explicitly reported zero. |
| June 16 | **Unavailable**. Verify the missing field before calculating a total. |

Keep the original decimal precision when decoding financial values. Leave the three-day total unknown until the missing day is resolved.

## Try live data separately

To make your own request, follow the [API quick start](https://sosovalue.com/developer/docs?utm_source=github&utm_medium=referral&utm_campaign=developer_skills&utm_content=sample_live#request) with a personal key. Its first request demonstrates authentication. Use the ETF path and parameters above to compare the response shape, then try the [Python market monitor](https://github.com/sosovalue-open/sosovalue-api-examples/blob/main/market-monitor/README.md#connect-to-the-open-api) for a dashboard. Keep credentials and raw responses out of chat and public issues. The [offline skill](../../skills/sosovalue-api/SKILL.md) only reviews the inputs you designate.
