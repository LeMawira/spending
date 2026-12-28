"""Reading and writing spending.json, the file that holds everything you have entered."""

import json
import os
import threading
from pathlib import Path

from periods import parse_date

DATA_FILE = Path(__file__).with_name("spending.json")

# Flask can answer two requests at once. Holding this lock makes "load, change, save" happen
# one request at a time, so neither can overwrite the other's change.
lock = threading.Lock()


class UnreadableData(Exception):
    """Our own error, raised when spending.json exists but cannot be understood."""


def load():
    if not DATA_FILE.exists():
        return {"currency": "", "expenses": []}
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        check(data)
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise UnreadableData(str(error)) from error
    return data


def check(data):
    """Raise an error if the data does not have the shape the app expects."""
    if type(data["currency"]) is not str or type(data["expenses"]) is not list:
        raise ValueError("currency must be text and expenses must be a list")
    for expense in data["expenses"]:
        if type(expense["id"]) is not int or type(expense["amount"]) is not int:
            raise ValueError("id and amount must be whole numbers")
        if type(expense["place"]) is not str:
            raise ValueError("place must be text")
        parse_date(expense["date"])


def save(data):
    # Write a second file, then swap it in. If the computer stops halfway, the old file is still whole.
    temporary = DATA_FILE.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(temporary, DATA_FILE)
