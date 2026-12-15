# QueryAI

I'm learning how to turn plain-English questions about CSV files into SQL.
This branch starts with a small Python reader so I can build and test each step.

## Run the CSV preview

Use Python 3.10 or newer. The reader uses only the standard library.

On Windows run `py app.py`. On macOS or Linux run `python3 app.py`.

The sample contains fictional sales data. The preview should print

```text
Columns: month, product, revenue, units
Rows: 9
January Laptops 3200 4
January Monitors 1800 9
January Keyboards 600 12
```

Python's DictReader uses the header row as keys. For example, the first
record has "Laptops" under "product" and "3200" under "revenue".
The values are strings, so the next step is to convert numbers before
storing the rows in SQLite.

## Roadmap

- [x] Read a CSV and preview its rows.
- [ ] Import the sample into an in-memory SQLite database.
- [ ] Group revenue by product and check totals against the source rows.
- [ ] Map common questions to SQL and show the query with the answer.
- [ ] Add a browser interface and explore a local AI model.

## Project history

I used AI assistance to explore a larger prototype in the first commit.
I'm rebuilding it in small steps to understand and explain each part.
