"""Import a CSV and run bounded, read-only analytics on it."""
import csv
import io
import math
import sqlite3
import time


def identifier(name):
    return '"' + name.replace('"', '""') + '"'


def column_type(values):
    """Infer one column's type, ignoring empty fields. An empty column is text."""
    has_number = False
    for value in values:
        if value is None:
            continue
        try:
            if not math.isfinite(float(value)):
                return "TEXT"
        except ValueError:
            return "TEXT"
        has_number = True
    return "REAL" if has_number else "TEXT"


def load_csv(text):
    """Build one private database per upload. The caller closes it after the query."""
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff"), newline=""), strict=True)
    names = [name.strip() for name in reader.fieldnames or []]
    if not 1 <= len(names) <= 64 or any(not name or len(name) > 100 or "\x00" in name for name in names):
        raise ValueError("Use 1–64 named columns with headers up to 100 characters.")
    if len(set(n.casefold() for n in names)) != len(names):
        raise ValueError("Give each column a distinct header.")
    reader.fieldnames = names
    rows = []
    for row in reader:
        # DictReader puts extra fields under a None key and fills missing fields with None.
        if None in row or None in row.values():
            raise ValueError(f"CSV line {reader.line_num} has the wrong number of fields.")
        if len(rows) >= 10000:
            raise ValueError("Use a CSV with at most 10,000 rows.")
        rows.append([row[name] if row[name].strip() else None for name in names])
    if not rows:
        raise ValueError("Add at least one data row.")
    schema = {name: column_type(row[index] for row in rows)
              for index, name in enumerate(names)}
    db = sqlite3.connect(":memory:")
    try:
        columns = ", ".join(f"{identifier(name)} {kind}" for name, kind in schema.items())
        placeholders = ", ".join("?" for _ in names)
        db.execute(f"CREATE TABLE sales ({columns})")
        db.executemany(f"INSERT INTO sales VALUES ({placeholders})", rows)
        db.execute("PRAGMA query_only = ON")
    except BaseException:
        db.close()
        raise
    return db, schema, len(rows)


def read_query(db, sql):
    if not sql.lstrip().lower().startswith("select "):
        raise ValueError("Ask for a read-only SELECT query.")
    allowed_functions = {"count", "sum", "avg", "min", "max", "round", "lower", "upper",
                         "abs", "strftime", "date", "coalesce", "nullif", "length"}

    def authorize(action, first, second, database, trigger):
        allowed = (action == sqlite3.SQLITE_SELECT
                   or action == sqlite3.SQLITE_READ and first == "sales"
                   or action == sqlite3.SQLITE_FUNCTION and second in allowed_functions)
        return sqlite3.SQLITE_OK if allowed else sqlite3.SQLITE_DENY

    deadline = time.monotonic() + 1
    db.set_authorizer(authorize)
    db.set_progress_handler(lambda: time.monotonic() > deadline, 1000)
    cursor = db.execute(sql)
    rows = cursor.fetchmany(101)
    return {"columns": [c[0] for c in cursor.description], "rows": rows[:100],
            "truncated": len(rows) > 100}
