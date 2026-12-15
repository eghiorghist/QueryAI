# QueryAI

**Work in progress** | Python, SQLite and JavaScript

I'm learning how to turn questions about spreadsheet data into SQL that someone can inspect. This project uses AI-assisted development. The built-in mode matches questions to SQL templates. It runs without a language model.

### Sample result

Ask **Show total revenue by product** using the included fictional data.

| Product | Revenue |
| --- | ---: |
| Laptops | 12,000 |
| Monitors | 5,600 |
| Keyboards | 2,250 |


Ask a question about a CSV and inspect the SQLite query that produced the answer.
Runs on localhost using Python 3.10+ and its standard library.

## Run

On Windows, double-click **Open QueryAI.cmd**. It opens <http://queryai.localhost>
in your browser using local port 80. Opening the shortcut again reuses the running
server. Close the original launcher window to stop that session.

Open a terminal in this folder and run `py app.py` on Windows or
`python3 app.py` on macOS/Linux. Open <http://127.0.0.1:8765>.
Press Ctrl+C in that terminal to stop. Set `QUERYAI_PORT` to use a different port.

The app starts with nine fictional sales records. Try **Show total revenue by product**,
or import your own UTF-8 CSV with a header row. The selected dataset stays in the
browser tab. Python builds an in-memory database for each request. Reload to reset.
The upload limit is 1 MB, 10,000 rows and 64 columns. Empty fields become NULL.
Columns containing only finite numbers are treated as numeric, including numeric IDs.

## Follow the code

1. Open **sample.csv**. Laptops appear three times, with revenue of 3200, 4000 and 4800.
2. Open **database.py**. In `load_csv`, the CSV reader separates rows into fields.
   `executemany` inserts those fields into a table called `sales` using placeholders.
3. Open **questions.py**. The built-in classifier compares question words with
   labeled examples using cosine similarity. It chooses a SQL template for counts,
   totals, averages, or category breakdowns and rankings. Use the suggested prompts
   as a guide. Other wording can match the wrong intent, so inspect the SQL.
4. Open **app.py**. The POST handler loads the data, asks for a query and calls
   `read_query`. The browser receives the SQL, column names and rows as JSON.
5. Open **index.html**. The form submits the question and renders the result.

### Walk through a query

```sql
SELECT product, SUM(revenue) AS total
FROM sales
GROUP BY product
ORDER BY SUM(revenue) DESC;
```

`GROUP BY` puts the three laptop records in one group. `SUM` adds their revenue
to get 12000. `DESC` sorts the totals from largest to smallest.
Monitors come second at 5600 and keyboards third at 2250.

**Try it:** Ask “Show total units by product.” Predict which product will finish
first, then compare the chart and SQL. Keyboards sold 45 units across three months.

## Optional local language model

If Ollama is already running with a model on your computer, set
`$env:QUERYAI_MODEL = 'your-installed-model-name'` in PowerShell before starting
the app. Select **Local Ollama**. This engine sends the question and column schema
to the local model. Inspect generated queries for correctness. SQLite runs them
with a read-only authorizer, execution budget and 100-row display limit.
The built-in engine works offline without model installation.

## Checks

Run `py -m unittest -v` from this folder.
