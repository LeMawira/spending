# spending
vibecoding the spending tracker again, better UI and functionality

This branch is the Python version, which runs on your own computer. The JavaScript version is on the `main` branch: [Demo](https://lemawira.github.io/spending/)

## Run it
The first time, in this folder:

```
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Then, every time:

```
.venv/bin/python app.py
```

Open http://127.0.0.1:8000. Press Ctrl+C in the terminal to stop it.

Run the tests with `.venv/bin/python -m unittest`.

## Which file does what
| File | What it does |
|---|---|
| `periods.py` | Dates, totals and the sun's position. Plain Python, so start here |
| `storage.py` | Reads and writes `spending.json`, where your expenses are kept |
| `app.py` | Receives requests from the browser and decides what to send back |
| `templates/index.html` | The page, with gaps that Python fills in |
| `static/style.css` | How the page looks |

## What happens when you click "Add expense"
1. The browser sends the amount, place and date to `/add`.
2. Flask sees `@app.post("/add")` in `app.py` and runs the `add()` function below it.
3. `add()` checks the values. If one is wrong, it sends the page back with a message.
4. Otherwise it loads `spending.json`, adds the expense to the list, and saves the file.
5. It replies with a redirect, which tells the browser to ask for `/`.
6. Flask runs `home()`. That loads the file again, works out the totals, and fills in the template.
7. The browser shows the finished page.

## Bring your expenses over from the JavaScript version
This replaces anything already in `spending.json`, so do it before adding expenses here.

1. Open the JavaScript version in the browser where you use it.
2. Open the browser's console (Cmd+Option+J in Chrome on a Mac) and run `copy(localStorage.getItem("spending"))`.
3. In a terminal in this folder, run `pbpaste > spending.json` (Mac only; otherwise paste into a new file with that name).
