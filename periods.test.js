const test = require("node:test");
const assert = require("node:assert/strict");
const { toDateString, periodRange, stepPeriod, inPeriod, total, dailyTotals, parseAmount, skyAt } = require("./periods.js");

test("periods start and end on the right days", () => {
  assert.deepEqual(periodRange("day", "2026-12-15"), { start: "2026-12-15", end: "2026-12-15" });
  // 13 Dec 2026 is a Sunday, 14 Dec a Monday
  assert.deepEqual(periodRange("week", "2026-12-13"), { start: "2026-12-07", end: "2026-12-13" });
  assert.deepEqual(periodRange("week", "2026-12-14"), { start: "2026-12-14", end: "2026-12-20" });
  // across a month and a year
  assert.deepEqual(periodRange("week", "2027-01-01"), { start: "2026-12-28", end: "2027-01-03" });
  assert.deepEqual(periodRange("month", "2028-02-10"), { start: "2028-02-01", end: "2028-02-29" });
  assert.deepEqual(periodRange("month", "2026-01-31"), { start: "2026-01-01", end: "2026-01-31" });
});

test("stepping moves exactly one period", () => {
  assert.equal(stepPeriod("month", "2026-03-31", -1), "2026-02-01");
  assert.equal(stepPeriod("month", "2026-12-31", 1), "2027-01-01");
  assert.equal(stepPeriod("week", "2027-01-01", -1), "2026-12-21");
  assert.equal(stepPeriod("day", "2027-01-01", -1), "2026-12-31");
});

test("totals are exact and only count their own period", () => {
  const expenses = [
    { amount: 10, date: "2026-11-30" },
    { amount: 20, date: "2026-12-01" },
    { amount: 1250, date: "2026-12-15" },
  ];
  const sum = (kind, date) => total(inPeriod(expenses, kind, date));
  assert.equal(sum("day", "2026-12-15"), 1250);
  assert.equal(sum("week", "2026-12-01"), 30);
  assert.equal(sum("month", "2026-12-15"), 1270);
  assert.equal(total([]), 0);
});

test("amounts parse to hundredths, and bad ones are rejected", () => {
  assert.equal(parseAmount("12.50"), 1250);
  assert.equal(parseAmount(" 12,5 "), 1250);
  assert.equal(parseAmount(".05"), 5);
  assert.equal(parseAmount("1.10"), 110);
  for (const bad of ["", "0", "0.00", "-5", "1.234", "1,250", "abc", "1e3", "."]) {
    assert.equal(parseAmount(bad), null, bad);
  }
});

test("today uses the local date, even just after midnight", () => {
  assert.equal(toDateString(new Date(2026, 11, 15, 0, 5)), "2026-12-15");
  assert.equal(toDateString(new Date(2026, 11, 15, 23, 55)), "2026-12-15");
});

test("daily totals cover every day and add up to the period total", () => {
  const expenses = [
    { amount: 100, date: "2028-01-31" },
    { amount: 250, date: "2028-02-01" },
    { amount: 5, date: "2028-02-29" },
    { amount: 10, date: "2028-02-29" },
  ];
  const days = dailyTotals(expenses, "month", "2028-02-10");
  assert.equal(days.length, 29);
  assert.deepEqual(days[0], { date: "2028-02-01", amount: 250 });
  assert.deepEqual(days[1], { date: "2028-02-02", amount: 0 });
  assert.deepEqual(days[28], { date: "2028-02-29", amount: 15 });
  assert.equal(total(days), total(inPeriod(expenses, "month", "2028-02-10")));
});

test("the sun crosses by day and the moon by night", () => {
  assert.deepEqual(skyAt(6), { body: "sun", across: 0, height: 0, warm: 1, night: 0 });
  assert.deepEqual(skyAt(12), { body: "sun", across: 0.5, height: 1, warm: 0, night: 0 });
  assert.deepEqual(skyAt(18), { body: "moon", across: 0, height: 0, warm: 1, night: 0 });
  assert.deepEqual(skyAt(0), { body: "moon", across: 0.5, height: 1, warm: 0, night: 1 });
  assert.equal(skyAt(3).across, 0.75);
  for (const [hour, body] of [[5 + 59 / 60, "moon"], [17 + 59 / 60, "sun"]]) {
    const sky = skyAt(hour);
    assert.equal(sky.body, body);
    assert.ok(sky.across > 0.99 && sky.night < 0.01 && sky.warm > 0.99);
  }
});
