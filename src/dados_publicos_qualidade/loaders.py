"""Leitura de CSV e JSON de conjuntos públicos, sem dependências.

CSV: detecta delimitador (; , ou tab — bases federais usam muito ';')
e tenta UTF-8 (com ou sem BOM) antes de cair para latin-1, codificação
ainda comum em downloads oficiais. JSON: lista de objetos ou objeto com
uma chave-lista ('registros', 'dados', 'items'...).
"""
import csv
import io
import json


def load_table(path):
    """Devolve (registros, campos) — registros é lista de dicts."""
    with open(path, "rb") as fh:
        raw = fh.read()
    if str(path).lower().endswith(".json"):
        return _load_json(raw)
    return _load_csv(raw)


def _decode(raw):
    for encoding in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("latin-1", errors="replace")


def _load_csv(raw):
    text = _decode(raw)
    sample = text[:8192]
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=";,\t|")
        delimiter = dialect.delimiter
    except csv.Error:
        delimiter = ";" if sample.count(";") >= sample.count(",") else ","
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    fields = [f.strip() for f in (reader.fieldnames or []) if f]
    records = []
    for row in reader:
        records.append({(k.strip() if k else k): v for k, v in row.items() if k})
    return records, fields


def _load_json(raw):
    data = json.loads(_decode(raw))
    if isinstance(data, dict):
        for key in ("registros", "dados", "items", "results", "data"):
            if isinstance(data.get(key), list):
                data = data[key]
                break
        else:
            data = [data]
    records = [r if isinstance(r, dict) else {"valor": r} for r in data]
    fields = []
    for record in records:
        for key in record:
            if key not in fields:
                fields.append(key)
    return records, fields
