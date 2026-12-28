"""The web app. Flask receives each request from the browser and calls the matching function here."""

import secrets
import time
from datetime import date, datetime

from babel.dates import format_date, format_interval
from babel.numbers import format_currency, get_currency_name, list_currencies
from flask import Flask, flash, get_flashed_messages, redirect, render_template, request, session, url_for

import storage
from periods import (daily_totals, in_period, parse_amount, parse_date, period_range, sky_at,
                     step_period, total)

LOCALE = "en_GB"  # decides how dates and money are written
EARLIEST = date(2000, 1, 1)

app = Flask(__name__)
# Flask signs its cookie with this key. The cookie remembers the last deleted expense, for Undo.
app.secret_key = secrets.token_hex()
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["TRUSTED_HOSTS"] = ["127.0.0.1", "localhost"]


# ---------- Safety: runs before every request ----------

@app.before_request
def refuse_other_websites():
    """Stop another website you have open from sending forms to this app."""
    origin = request.headers.get("Origin")  # the site the form was on, filled in by the browser
    if request.method == "POST" and origin and origin != request.host_url.rstrip("/"):
        return "This request came from another website, so it was refused.", 403


# ---------- Turning values into text ----------

def money(amount, currency):
    """1250 becomes "€12.50"."""
    # currency_digits=False always shows 2 decimals, even for currencies that rarely use them
    return format_currency(amount / 100, currency, locale=LOCALE, currency_digits=False)


def short_date(day):
    return format_date(day, "EEE d MMM", locale=LOCALE)


def period_name(kind, day):
    start, end = period_range(kind, day)
    if kind == "month":
        return format_date(start, "MMMM y", locale=LOCALE)
    if kind == "week":
        return format_interval(start, end, "yMMMd", locale=LOCALE)
    return format_date(start, "EEE d MMM y", locale=LOCALE)


# ---------- Working out what to show ----------

def chosen_period():
    """Read the period from the address, such as /?kind=week&date=2026-12-15."""
    today = date.today()
    kind = request.args.get("kind")
    if kind not in ("day", "week", "month"):
        kind = "month"
    try:
        viewed = parse_date(request.args.get("date", ""))
    except ValueError:
        viewed = today
    return kind, max(EARLIEST, min(viewed, today))


def neighbour(kind, viewed, count):
    """The date to view after pressing Previous (count = -1) or Next (count = 1)."""
    day = step_period(kind, viewed, count)
    start, end = period_range(kind, day)
    today = date.today()
    return today if start <= today <= end else day


def group_by_date(expenses):
    """[{date, expenses, total}, ...] with the newest first."""
    newest_first = sorted(expenses, key=lambda e: (e["date"], e["id"]), reverse=True)
    groups = {}
    for expense in newest_first:
        groups.setdefault(expense["date"], []).append(expense)
    return [{"date": parse_date(day), "expenses": group, "total": total(group)}
            for day, group in groups.items()]


def skyline(data, kind, viewed):
    """The bars of the chart, and the sentence above them."""
    today = date.today()
    scale = "month" if kind == "month" else "week"  # a single day is shown within its week
    days = [d for d in daily_totals(data["expenses"], scale, viewed) if d["date"] <= today]
    highest = max(days, key=lambda d: d["amount"])
    chosen = viewed if kind == "day" else today

    bars = []
    for i, day in enumerate(days):
        is_today = day["date"] == today
        today_is_near = days[-1]["date"] == today and len(days) - 1 - i <= 3
        if is_today:
            label = "Today"
        elif scale == "week":
            label = format_date(day["date"], "EEE", locale=LOCALE)
        # Past 10 days there is only room to label one day a week, keeping clear of "Today"
        elif len(days) <= 10 or (i % 7 == 0 and not today_is_near):
            label = i + 1
        else:
            label = ""
        bars.append({
            "label": label,
            "percent": day["amount"] / highest["amount"] * 100 if day["amount"] else 0,
            "tooltip": f"{short_date(day['date'])}: {money(day['amount'], data['currency'])}",
            "is_today": is_today,
            "is_chosen": day["date"] == chosen,
        })

    if highest["amount"]:
        name = "Week’s highest" if kind == "day" else "Highest day"
        summary = f"{name}: {short_date(highest['date'])}, {money(highest['amount'], data['currency'])}"
    elif not data["expenses"]:
        summary = "Nothing spent yet. Add your first expense below."
    else:
        summary = "Nothing recorded for this period."
    return bars, summary


# ---------- Building the page ----------

def current_sky():
    now = datetime.now()
    return sky_at(now.hour + now.minute / 60)


def show_problem(message):
    """The page with only an error message on it."""
    return render_template("index.html", sky=current_sky(), problem=message), 500


def show_page(data, errors=None, typed=None, problem=""):
    """Work out every value the page needs, then let the template turn them into HTML.

    errors and typed are only given when the "New expense" form has to be shown again.
    """
    if data["currency"] == "" or "change_currency" in request.args:
        currencies = [(code, f"{get_currency_name(code, locale=LOCALE)} ({code})")
                      for code in list_currencies(LOCALE)]
        currencies.sort(key=lambda pair: pair[1].casefold())
        return render_template("index.html", sky=current_sky(), currencies=currencies,
                               current_currency=data["currency"])

    today = date.today()
    kind, viewed = chosen_period()
    shown = in_period(data["expenses"], kind, viewed)
    bars, summary = skyline(data, kind, viewed)
    start, end = period_range(kind, viewed)

    totals = []
    for name, label in [("day", "Today"), ("week", "This week"), ("month", "This month")]:
        amount = total(in_period(data["expenses"], name, today))
        totals.append({"kind": name, "label": label, "amount": money(amount, data["currency"])})

    messages = get_flashed_messages(with_categories=True)
    return render_template(
        "index.html",
        ready=True,
        sky=current_sky(),
        problem=problem,
        messages=[text for category, text in messages],
        just_deleted=any(category == "deleted" for category, text in messages),
        deleted=session.get("deleted"),
        kind=kind,
        viewed=viewed,
        totals=totals,
        period_name=period_name(kind, viewed),
        period_total=money(total(shown), data["currency"]),
        previous=neighbour(kind, viewed, -1) if start > EARLIEST else None,
        next=neighbour(kind, viewed, 1) if end < today else None,
        bars=bars,
        summary=summary,
        groups=group_by_date(shown),
        form_open=bool(errors or problem),
        errors=errors or {},
        typed=typed or {"date": today.isoformat()},
        earliest=EARLIEST,
        today=today,
        # The template calls these two itself, once for every expense
        money=lambda amount: money(amount, data["currency"]),
        short_date=short_date,
    )


def back_to_period():
    """Send the browser back to the period it was looking at."""
    kind, viewed = chosen_period()
    return redirect(url_for("home", kind=kind, date=viewed))


# ---------- Routes: which address runs which function ----------

@app.get("/")
def home():
    return show_page(storage.load())


@app.post("/add")
def add():
    typed = {name: request.form.get(name, "").strip() for name in ("amount", "place", "date")}
    errors = {}

    amount = parse_amount(typed["amount"])
    if amount is None:
        errors["amount"] = "Enter an amount above 0, like 12.50, without thousands separators."
    if typed["place"] == "":
        errors["place"] = "Enter where you spent it."
    elif len(typed["place"]) > 80:
        errors["place"] = "Use 80 characters or fewer."
    try:
        day = parse_date(typed["date"])
        if day < EARLIEST:
            errors["date"] = "Enter a valid date from 2000 onwards."
        elif day > date.today():
            errors["date"] = "Choose today or an earlier date."
    except ValueError:
        errors["date"] = "Enter a valid date from 2000 onwards."

    if errors:
        return show_page(storage.load(), errors, typed), 400

    with storage.lock:
        data = storage.load()
        # The time in milliseconds, or one more than the highest id if that is somehow larger
        new_id = max([int(time.time() * 1000)] + [e["id"] + 1 for e in data["expenses"]])
        data["expenses"].append({"id": new_id, "amount": amount, "place": typed["place"], "date": typed["date"]})
        try:
            storage.save(data)
        except OSError:
            # Show the form again, so what was typed is not lost
            return show_page(storage.load(), typed=typed, problem=NOT_SAVED), 500

    session.pop("deleted", None)
    flash(f"Added {typed['place']}, {money(amount, data['currency'])}")
    kind, _ = chosen_period()
    # Redirecting means that reloading the page does not add the expense a second time
    return redirect(url_for("home", kind=kind, date=typed["date"]))


@app.post("/delete/<int:expense_id>")
def delete(expense_id):
    with storage.lock:
        data = storage.load()
        for expense in data["expenses"]:
            if expense["id"] == expense_id:
                data["expenses"].remove(expense)
                storage.save(data)
                session["deleted"] = expense
                flash(f"Deleted {expense['place']}", "deleted")
                break
    return back_to_period()


@app.post("/undo")
def undo():
    expense = session.get("deleted")
    if expense:
        with storage.lock:
            data = storage.load()
            if all(e["id"] != expense["id"] for e in data["expenses"]):
                data["expenses"].append(expense)
                storage.save(data)
        session.pop("deleted")
        flash(f"Restored {expense['place']}")
    return back_to_period()


@app.post("/currency")
def set_currency():
    currency = request.form.get("currency", "")
    if currency in list_currencies(LOCALE):
        with storage.lock:
            data = storage.load()
            data["currency"] = currency
            storage.save(data)
    return redirect(url_for("home"))


# ---------- When something goes wrong with spending.json ----------

NOT_SAVED = "That change was not saved. Check that your disk has free space, then try again."


@app.errorhandler(storage.UnreadableData)
def unreadable_data(error):
    return show_problem("spending.json could not be read, so nothing can be shown or added right now. "
                        f"The file has not been changed. Reason: {error}")


@app.errorhandler(OSError)
def not_saved(error):
    return show_problem(NOT_SAVED)


if __name__ == "__main__":
    # 127.0.0.1 means only this computer can open the app
    app.run(host="127.0.0.1", port=8000)
