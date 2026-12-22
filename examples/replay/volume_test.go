package replay

import (
	"errors"
	"math"
	"testing"
)

func TestReplay(t *testing.T) {
	var bucket Bucket
	var naive int64
	for _, step := range []struct {
		id      string
		units   int64
		applied bool
		volume  int64
	}{
		{"A", 3, true, 3},
		{"B", 4, true, 7},
		{"A", 3, false, 7},
	} {
		naive += step.units
		applied, err := bucket.Apply(step.id, step.units)
		volume := bucket.Volume()
		t.Logf("trade=%s units=%d applied=%t naive=%d volume=%d", step.id, step.units, applied, naive, volume)
		if err != nil || applied != step.applied || volume != step.volume {
			t.Fatalf("unexpected result for %+v, err=%v", step, err)
		}
	}
}

func TestRejectedTradeDoesNotChangeVolume(t *testing.T) {
	var bucket Bucket
	for _, step := range []struct {
		id      string
		units   int64
		wantErr error
		volume  int64
	}{
		{"", 1, ErrInvalidTrade, 0},
		{"A", 0, ErrInvalidTrade, 0},
		{"A", -1, ErrInvalidTrade, 0},
		{"A", math.MaxInt64 - 1, nil, math.MaxInt64 - 1},
		{"A", 1, ErrConflict, math.MaxInt64 - 1},
		{"B", 2, ErrOverflow, math.MaxInt64 - 1},
		{"B", 1, nil, math.MaxInt64},
	} {
		applied, err := bucket.Apply(step.id, step.units)
		if !errors.Is(err, step.wantErr) || applied != (step.wantErr == nil) || bucket.Volume() != step.volume {
			t.Fatalf("step %+v got applied=%t err=%v volume=%d", step, applied, err, bucket.Volume())
		}
	}
}

func TestConcurrentReplay(t *testing.T) {
	const deliveries = 32
	var bucket Bucket
	start := make(chan struct{})
	results := make(chan bool, deliveries)
	for i := 0; i < deliveries; i++ {
		go func() {
			<-start
			applied, err := bucket.Apply("A", 3)
			if err != nil {
				t.Errorf("unexpected apply error: %v", err)
			}
			results <- applied
		}()
	}
	close(start)
	applied := 0
	for i := 0; i < deliveries; i++ {
		if <-results {
			applied++
		}
	}
	if applied != 1 || bucket.Volume() != 3 {
		t.Fatalf("applied=%d volume=%d, want 1 and 3", applied, bucket.Volume())
	}
}

func BenchmarkDuplicate(b *testing.B) {
	var bucket Bucket
	if _, err := bucket.Apply("A", 3); err != nil {
		b.Fatal(err)
	}
	b.ReportAllocs()
	b.ResetTimer()
	for i := 0; i < b.N; i++ {
		if applied, err := bucket.Apply("A", 3); err != nil || applied {
			b.Fatalf("applied=%t err=%v", applied, err)
		}
	}
}
