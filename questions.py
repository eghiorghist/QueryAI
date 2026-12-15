"""An example-based intent classifier and an optional local language model."""
from collections import Counter
import json
import math
import os
import re
import urllib.request
from database import identifier


EXAMPLES = {
    "sum": ["what is the total", "total revenue", "sum of all values"],
    "count": ["how many rows are there", "count the records", "number of transactions"],
    "average": ["what is the average", "mean value", "average revenue"],
    "top": ["which product made the most money", "which group had the highest total",
            "top product by revenue", "which month generated the most revenue"],
    "bottom": ["which group had the lowest total", "which product made the least money",
               "bottom product by revenue"],
    "group": ["show total revenue by product", "breakdown by group", "total for each category"],
}


def tokens(text):
    return Counter(re.findall(r"\w+", text.casefold()))


def similarity(left, right):
    """Compare word counts while accounting for differences in question length."""
    dot_product = sum(count * right[word] for word, count in left.items())
    left_length = math.sqrt(sum(count ** 2 for count in left.values()))
    right_length = math.sqrt(sum(count ** 2 for count in right.values()))
    if not left_length or not right_length:
        return 0
    return dot_product / (left_length * right_length)


def builtin_sql(question, schema):
    words = tokens(question)
    scores = {intent: max(similarity(words, tokens(example)) for example in examples)
              for intent, examples in EXAMPLES.items()}
    intent = max(scores, key=scores.get)
    if scores[intent] < .44 or re.search(r"\b(where|excluding|except|only|during|before|after|greater|less than|in (january|february|march)|top \d+|bottom \d+)\b|[<>=]", question, re.I):
        raise ValueError("Try a suggested question. For custom filters, choose local Ollama.")
    if intent == "count":
        return "SELECT COUNT(*) AS records FROM sales"
    def mentioned(name):
        return re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", question, re.I)
    def choose(kind):
        options = [n for n, t in schema.items() if t == kind]
        matches = [n for n in options if mentioned(n)]
        if len(matches) == 1:
            return identifier(matches[0])
        if kind == "REAL" and not matches and "money" in words and "revenue" in options:
            return identifier("revenue")
        if len(options) == 1:
            return identifier(options[0])
        raise ValueError("Include one " + ("numeric" if kind == "REAL" else "category") + " column name in your question.")
    value = choose("REAL")
    if intent in {"average", "sum"}:
        fn = "AVG" if intent == "average" else "SUM"
        return f"SELECT {fn}({value}) AS {intent} FROM sales"
    group = choose("TEXT")
    direction = "ASC" if intent == "bottom" else "DESC"
    limit = "" if intent == "group" else " LIMIT 1"
    return (f"SELECT {group}, SUM({value}) AS total FROM sales "
            f"GROUP BY {group} ORDER BY SUM({value}) {direction}, {group}{limit}")


def ollama_sql(question, schema):
    model = os.environ.get("QUERYAI_MODEL", "").strip()
    if not model:
        raise ValueError("Set QUERYAI_MODEL to an installed Ollama model and restart the app.")
    prompt = ("Return JSON with a sql field containing one SQLite SELECT statement on sales. "
              "Use only the listed columns. Schema: " + json.dumps(schema) + "\nQuestion: " + question)
    body = json.dumps({"model": model, "prompt": prompt, "format": "json", "stream": False}).encode()
    request = urllib.request.Request("http://127.0.0.1:11434/api/generate", body,
                                     {"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=90) as response:
        sql = json.loads(json.load(response)["response"])["sql"]
    if not isinstance(sql, str):
        raise ValueError("The model returned an invalid SQL field.")
    return sql.strip()
