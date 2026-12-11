import test from "node:test";
import assert from "node:assert/strict";

// Pure verification freshness and offline logic check
function isCacheFresh(syncedAt, maxDays = 30, nowMs = Date.now()) {
  if (!syncedAt) return false;
  const parsed = Date.parse(syncedAt);
  if (Number.isNaN(parsed)) return false;
  const ageDays = (nowMs - parsed) / (1000 * 60 * 60 * 24);
  return ageDays <= maxDays;
}

test("offline cache freshness blocks stale caches beyond 30 days", () => {
  const now = Date.parse("2026-12-10T00:00:00Z");
  assert.equal(isCacheFresh("2026-12-01T00:00:00Z", 30, now), true);
  assert.equal(isCacheFresh("2026-10-15T00:00:00Z", 30, now), false);
  assert.equal(isCacheFresh(null, 30, now), false);
});
