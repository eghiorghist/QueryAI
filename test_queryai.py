import sqlite3
import unittest
from pathlib import Path
from database import load_csv, read_query
from questions import builtin_sql


class QueryTests(unittest.TestCase):
    def setUp(self):
        sample = Path(__file__).with_name("sample.csv").read_text()
        self.db, self.schema, self.count = load_csv(sample)
        self.addCleanup(self.db.close)

    def test_sample_questions(self):
        for question, first in [
            ("How many rows are there?", (9,)),
            ("What is the total revenue?", (19850,)),
            ("Which product made the most money?", ("Laptops", 12000)),
            ("Show total revenue by product", ("Laptops", 12000)),
            ("Show total units by product", ("Keyboards", 45)),
            ("Which product had the lowest total revenue?", ("Keyboards", 2250)),
            ("What is the average units?", (88 / 9,)),
        ]:
            with self.subTest(question=question):
                result = read_query(self.db, builtin_sql(question, self.schema))
                self.assertEqual(result["rows"][0], first)

    def test_custom_headers(self):
        db, schema, _ = load_csv('Team,"Hours worked"\nIT,4\nIT,3\nHR,2')
        self.addCleanup(db.close)
        result = read_query(db, builtin_sql("Show total Hours worked by Team", schema))
        self.assertEqual(result["rows"], [("IT", 7), ("HR", 2)])

    def test_invalid_csv(self):
        for text in ["a,A\n1,2", "a,b\n1", "a,b\n1,2,3", "only_header"]:
            with self.assertRaises(ValueError):
                load_csv(text)

    def test_quoted_fields_and_empty_cells(self):
        db, schema, count = load_csv('\ufeff Team , Hours ,Notes\n"Sales, East",2,\n\nIT,,')
        self.addCleanup(db.close)
        self.assertEqual(count, 2)
        self.assertEqual(schema, {"Team": "TEXT", "Hours": "REAL", "Notes": "TEXT"})
        self.assertEqual(read_query(db, "SELECT * FROM sales ORDER BY Team")["rows"],
                         [("IT", None, None), ("Sales, East", 2, None)])

    def test_query_limits(self):
        for sql in ["DELETE FROM sales", "SELECT * FROM sqlite_master", "SELECT randomblob(999999)"]:
            with self.assertRaises((ValueError, sqlite3.Error)):
                read_query(self.db, sql)


if __name__ == "__main__":
    unittest.main()
