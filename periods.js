// Dates are local "YYYY-MM-DD" strings, so they sort and compare as plain text.
function toDateString(d) {
  const pad = (n, width) => String(n).padStart(width, "0");
  return `${pad(d.getFullYear(), 4)}-${pad(d.getMonth() + 1, 2)}-${pad(d.getDate(), 2)}`;
}

function parseDate(date) {
  const [y, m, d] = date.split("-").map(Number);
  return new Date(y, m - 1, d, 12); // midday, so clock changes never shift the day
}

// First and last day (inclusive) of the "day", "week" or "month" containing date.
function periodRange(kind, date) {
  const start = parseDate(date);
  const end = parseDate(date);
  if (kind === "week") {
    start.setDate(start.getDate() - ((start.getDay() + 6) % 7)); // weeks start on Monday
    end.setTime(start.getTime());
    end.setDate(end.getDate() + 6);
  } else if (kind === "month") {
    start.setDate(1);
    end.setMonth(end.getMonth() + 1, 0);
  }
  return { start: toDateString(start), end: toDateString(end) };
}

// First day of the period `count` periods after (or before, if negative) the one containing date.
function stepPeriod(kind, date, count) {
  const d = parseDate(periodRange(kind, date).start);
  if (kind === "month") d.setMonth(d.getMonth() + count);
  else d.setDate(d.getDate() + count * (kind === "week" ? 7 : 1));
  return toDateString(d);
}

function inPeriod(expenses, kind, date) {
  const { start, end } = periodRange(kind, date);
  return expenses.filter((e) => e.date >= start && e.date <= end);
}

function total(expenses) {
  return expenses.reduce((sum, e) => sum + e.amount, 0);
}

// One { date, amount } for every day of the period, including days with no spending.
function dailyTotals(expenses, kind, date) {
  const { start, end } = periodRange(kind, date);
  const days = [];
  for (let day = start; day <= end; day = stepPeriod("day", day, 1)) {
    days.push({ date: day, amount: total(inPeriod(expenses, "day", day)) });
  }
  return days;
}

// "12.5" or "12,5" becomes 1250 (hundredths). Returns null unless it is a positive amount.
function parseAmount(text) {
  const match = /^(\d{0,9})(?:[.,](\d{1,2}))?$/.exec(text.trim());
  if (!match) return null;
  const amount = Number(match[1]) * 100 + Number((match[2] || "").padEnd(2, "0"));
  return amount > 0 ? amount : null;
}

// Where the sun or moon is at an hour of the day (0 to 24, fractions allowed).
// shortcut: sunrise is always 6:00 and sunset 18:00, use real times if the app ever knows the location
function skyAt(hour) {
  const sinceRise = (hour + 6) % 12;
  const fromHorizon = Math.min(sinceRise, 12 - sinceRise); // hours from the nearest rise or set
  const body = hour >= 6 && hour < 18 ? "sun" : "moon";
  return {
    body,
    across: sinceRise / 12,
    height: Math.sin((sinceRise / 12) * Math.PI),
    warm: Math.max(0, 1 - fromHorizon / 2),
    night: body === "moon" ? Math.min(1, fromHorizon / 2) : 0,
  };
}

if (typeof module !== "undefined") {
  module.exports = { toDateString, periodRange, stepPeriod, inPeriod, total, dailyTotals, parseAmount, skyAt };
}
