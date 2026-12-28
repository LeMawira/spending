import json
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

import storage
from app import app

TODAY = date.today().isoformat()


class AppTests(unittest.TestCase):
    def setUp(self):
        # Use a temporary file, so the tests never touch your real spending.json
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "spending.json"
        change = patch.object(storage, "DATA_FILE", self.file)
        change.start()
        self.addCleanup(change.stop)
        storage.save({"currency": "EUR", "expenses": []})
        self.browser = app.test_client()  # a pretend browser

    def add(self, amount="12.50", place="Café", day=TODAY, **options):
        return self.browser.post("/add", data={"amount": amount, "place": place, "date": day}, **options)

    def test_first_visit_asks_for_a_currency(self):
        self.file.unlink()
        self.assertIn("Which currency", self.browser.get("/").text)
        self.browser.post("/currency", data={"currency": "not real"})
        self.assertFalse(self.file.exists())
        self.browser.post("/currency", data={"currency": "KES"})
        self.assertEqual(storage.load()["currency"], "KES")

    def test_adding_saves_and_shows_the_expense(self):
        page = self.add(follow_redirects=True).text
        self.assertIn("Café", page)
        self.assertIn("€12.50", page)
        self.assertNotIn("<script", page)
        saved = storage.load()["expenses"][0]
        self.assertEqual((saved["amount"], saved["place"], saved["date"]), (1250, "Café", TODAY))

    def test_invalid_input_is_explained_and_not_saved(self):
        tomorrow = (date.today() + timedelta(days=1)).isoformat()
        for values, message in [
            ({"amount": "0"}, "Enter an amount above 0"),
            ({"place": " "}, "Enter where you spent it"),
            ({"place": "x" * 81}, "80 characters"),
            ({"day": tomorrow}, "Choose today or an earlier date"),
            ({"day": "1999-12-31"}, "from 2000 onwards"),
            ({"day": ""}, "from 2000 onwards"),
        ]:
            response = self.add(**values)
            self.assertEqual(response.status_code, 400)
            self.assertIn(message, response.text)
        self.assertIn('value="7.77"', self.add(amount="7.77", place="").text)  # keeps what was typed
        self.assertEqual(storage.load()["expenses"], [])

    def test_text_is_never_treated_as_html(self):
        self.assertIn("&lt;b&gt;", self.add(place="<b>", follow_redirects=True).text)

    def test_delete_then_undo_restores_the_same_expense(self):
        self.add()
        before = storage.load()["expenses"]
        page = self.browser.post(f"/delete/{before[0]['id']}", follow_redirects=True).text
        self.assertIn("Deleted Café, €12.50", page)
        self.assertEqual(storage.load()["expenses"], [])
        self.browser.post("/undo")
        self.browser.post("/undo")  # a second press changes nothing
        self.assertEqual(storage.load()["expenses"], before)

    def test_other_websites_are_refused(self):
        self.assertEqual(self.add(headers={"Origin": "https://evil.example"}).status_code, 403)
        self.assertEqual(self.browser.get("/", headers={"Host": "evil.example"}).status_code, 400)
        self.assertEqual(self.add(headers={"Origin": "http://localhost"}).status_code, 302)

    def test_unreadable_file_is_reported_and_left_alone(self):
        for broken in ["not json", "[]", '{"currency": "EUR", "expenses": [{"id": 1}]}']:
            self.file.write_text(broken)
            self.assertIn("could not be read", self.browser.get("/").text)
            self.assertEqual(self.add().status_code, 500)
            self.assertEqual(self.file.read_text(), broken)

    def test_failed_save_keeps_what_was_typed(self):
        with patch.object(storage, "save", side_effect=OSError):
            page = self.add(amount="7.77").text
        self.assertIn("was not saved", page)
        self.assertIn('value="7.77"', page)

    def test_data_copied_from_the_javascript_version_works(self):
        self.file.write_text(json.dumps({"currency": "EUR", "expenses": [
            {"id": 1, "amount": 1000, "place": "Shop", "date": "2026-11-30"},
            {"id": 2, "amount": 250, "place": "Bus", "date": "2026-11-02"},
        ]}))
        page = self.browser.get("/?kind=month&date=2026-11-15").text
        self.assertIn("November 2026", page)
        self.assertIn('id="period-total" style="--chars: 6">€12.50<', page)

    def test_strange_addresses_still_show_a_page(self):
        for query in ["kind=year", "date=nonsense", "date=0001-01-01", "date=9999-12-31", "kind=week&date=2000-01-01"]:
            self.assertEqual(self.browser.get(f"/?{query}").status_code, 200)


if __name__ == "__main__":
    unittest.main()
