// Package replay 演示同一市场、同一交易对、同一时间桶内的成交量去重。
package replay

import (
	"errors"
	"math"
	"sync"
)

var (
	ErrInvalidTrade = errors.New("missing trade ID or non-positive units")
	ErrConflict     = errors.New("trade ID reused with different units")
	ErrOverflow     = errors.New("volume exceeds int64")
)

// Bucket 只保存一个时间桶。零值可用，首次使用后禁止复制。
type Bucket struct {
	mu    sync.Mutex
	seen  map[string]int64
	units int64
}

// Apply 以成交 ID 而非投递 ID 去重。只有首次计入成交量时才返回 true。
func (b *Bucket) Apply(tradeID string, units int64) (bool, error) {
	if tradeID == "" || units <= 0 {
		return false, ErrInvalidTrade
	}

	// 去重判断和累加必须对其他调用同时可见，失败也不能提前占用 ID。
	b.mu.Lock()
	defer b.mu.Unlock()
	if previous, ok := b.seen[tradeID]; ok {
		if previous != units {
			return false, ErrConflict
		}
		return false, nil
	}
	if units > math.MaxInt64-b.units {
		return false, ErrOverflow
	}
	if b.seen == nil {
		b.seen = make(map[string]int64)
	}
	b.seen[tradeID] = units
	b.units += units
	return true, nil
}

// Volume 返回已计入的最小单位总数。
func (b *Bucket) Volume() int64 {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.units
}
