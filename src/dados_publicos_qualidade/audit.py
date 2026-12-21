"""Motor de auditoria: checks versionados -> score por dimensão.

Entrada: configuração declarativa (dict) descrevendo tabelas, campos
obrigatórios, formatos, chave primária, referências entre tabelas e
prazo de atualização. Saída: relatório estruturado com score 0-100 por
dimensão, contagens e exemplos dos problemas (limitados).

Score de uma dimensão = 100 * (1 - problemas / oportunidades), onde
oportunidades é o total de verificações daquela dimensão. Dimensão sem
nenhuma verificação aplicável sai como None (não entra na média) — o
relatório diz o que não foi verificado, em vez de fingir nota cheia.
"""
import json
from collections import Counter
from datetime import date
from pathlib import Path

from .loaders import load_table
from .validators import VALIDATORS, is_empty, parse_date

_CATALOG = json.loads((Path(__file__).parent / "checks.json").read_text(encoding="utf-8"))
CHECKS = {c["id"]: c for c in _CATALOG["checks"]}
DIMENSIONS = _CATALOG["dimensoes"]
MAX_EXAMPLES = 5


class _Dimension:
    def __init__(self):
        self.problems = 0
        self.opportunities = 0
        self.findings = {}  # check_id -> {count, examples[]}

    def add(self, check_id, example=None):
        self.problems += 1
        slot = self.findings.setdefault(check_id, {"count": 0, "examples": []})
        slot["count"] += 1
        if example and len(slot["examples"]) < MAX_EXAMPLES:
            slot["examples"].append(example)

    @property
    def score(self):
        if self.opportunities == 0:
            return None
        return round(100 * (1 - self.problems / self.opportunities), 1)


def _label(record, key_fields, index):
    if key_fields:
        parts = [str(record.get(f, "?")) for f in key_fields]
        return f"linha {index + 1} ({'='.join([key_fields[0], parts[0]]) if len(parts) == 1 else ', '.join(parts)})"
    return f"linha {index + 1}"


def audit(config, base_dir=".", reference=None):
    """Executa a auditoria. `reference` (date) ancora atualidade e datas
    futuras; padrão: hoje. Devolve dict pronto para report.render()."""
    reference = reference or date.today()
    base = Path(base_dir)
    dims = {name: _Dimension() for name in DIMENSIONS}
    tables, loaded = [], {}

    for spec in config.get("tabelas", []):
        path = base / spec["arquivo"]
        records, fields = load_table(path)
        loaded[spec["nome"]] = (spec, records)
        tables.append({
            "nome": spec["nome"], "arquivo": spec["arquivo"],
            "registros": len(records), "campos": fields,
        })

    for spec, records in loaded.values():
        key_fields = spec.get("chave") or []
        _completeness(dims["completude"], spec, records, key_fields)
        _uniqueness(dims["unicidade"], spec, records, key_fields)
        _validity(dims["validade"], spec, records, key_fields, reference)
        _consistency(dims["consistencia"], spec, records, key_fields)
        _freshness(dims["atualidade"], spec, records, reference)

    for spec, records in loaded.values():
        for ref in spec.get("referencias", []):
            target_spec, target_records = loaded[ref["tabela"]]
            _orphans(dims["integridade"], spec, records, ref, target_records)

    dimensions = {}
    for name, dim in dims.items():
        dimensions[name] = {
            "descricao": DIMENSIONS[name],
            "score": dim.score,
            "problemas": dim.problems,
            "verificacoes": dim.opportunities,
            "achados": [
                {"check": cid, "descricao": CHECKS[cid]["descricao"],
                 "correcao": CHECKS[cid]["correcao"],
                 "ocorrencias": slot["count"], "exemplos": slot["examples"]}
                for cid, slot in sorted(dim.findings.items())
            ],
        }
    scores = [d["score"] for d in dimensions.values() if d["score"] is not None]
    return {
        "conjunto": config.get("conjunto", "(sem nome)"),
        "fonte": config.get("fonte", ""),
        "coletado_em": config.get("coletado_em", ""),
        "auditado_em": reference.isoformat(),
        "checks_versao": _CATALOG["versao"],
        "tabelas": tables,
        "dimensoes": dimensions,
        "score_geral": round(sum(scores) / len(scores), 1) if scores else None,
    }


def _completeness(dim, spec, records, key_fields):
    for field in spec.get("obrigatorios", []):
        for i, record in enumerate(records):
            dim.opportunities += 1
            if is_empty(record.get(field)):
                dim.add("campo-obrigatorio-vazio",
                        f"{spec['nome']}.{_label(record, key_fields, i)}: campo '{field}' vazio")


def _uniqueness(dim, spec, records, key_fields):
    if key_fields:
        seen = Counter()
        for record in records:
            seen[tuple(str(record.get(f, "")).strip() for f in key_fields)] += 1
        dim.opportunities += len(records)
        for key, count in seen.items():
            if count > 1 and any(key):
                for _ in range(count - 1):
                    dim.add("chave-duplicada",
                            f"{spec['nome']}: chave {', '.join(key)} aparece {count} vezes")
    fingerprints = Counter(
        tuple(sorted((k, str(v).strip()) for k, v in r.items())) for r in records
    )
    dim.opportunities += len(records)
    for _fp, count in fingerprints.items():
        if count > 1:
            for _ in range(count - 1):
                dim.add("linha-identica-duplicada",
                        f"{spec['nome']}: linha idêntica repetida {count} vezes")


def _validity(dim, spec, records, key_fields, reference):
    for field, fmt in (spec.get("formatos") or {}).items():
        validator = VALIDATORS[fmt]
        for i, record in enumerate(records):
            value = record.get(field)
            if is_empty(value):
                continue  # vazio é completude, não validade
            dim.opportunities += 1
            ok, reason = validator(value, ref=reference)
            if not ok:
                dim.add("formato-invalido",
                        f"{spec['nome']}.{_label(record, key_fields, i)}: "
                        f"'{field}' = {value!r} ({reason})")


def _consistency(dim, spec, records, key_fields):
    for rule in spec.get("regras", []):
        if rule.get("tipo") != "data_ordem":
            continue
        for i, record in enumerate(records):
            start, end = parse_date(record.get(rule["inicio"])), parse_date(record.get(rule["fim"]))
            if start is None or end is None:
                continue
            dim.opportunities += 1
            if end < start:
                dim.add("datas-invertidas",
                        f"{spec['nome']}.{_label(record, key_fields, i)}: "
                        f"{rule['fim']} ({end}) anterior a {rule['inicio']} ({start})")


def _freshness(dim, spec, records, reference):
    field, max_days = spec.get("campo_atualizacao"), spec.get("atualidade_max_dias")
    if not field or not max_days:
        return
    dates = [d for d in (parse_date(r.get(field)) for r in records) if d]
    dim.opportunities += 1
    if not dates:
        dim.add("base-desatualizada",
                f"{spec['nome']}: nenhum valor legível em '{field}' para medir atualidade")
        return
    age = (reference - max(dates)).days
    if age > max_days:
        dim.add("base-desatualizada",
                f"{spec['nome']}: registro mais recente em {max(dates)} "
                f"({age} dias antes da auditoria; prazo esperado: {max_days})")


def _norm_key(value):
    """Chave conformada: ignora máscara/pontuação/caixa (CNPJ com ou sem
    máscara é a mesma chave — método GovHub de cruzamento declarado)."""
    return "".join(ch for ch in str(value).upper() if ch.isalnum())


def _orphans(dim, spec, records, ref, target_records):
    target_values = {_norm_key(r.get(ref["campo_destino"], "")) for r in target_records}
    for i, record in enumerate(records):
        value = record.get(ref["campo"])
        if is_empty(value):
            continue
        dim.opportunities += 1
        if _norm_key(value) not in target_values:
            dim.add("chave-orfa",
                    f"{spec['nome']}.linha {i + 1}: {ref['campo']} = {value!r} "
                    f"não existe em {ref['tabela']}.{ref['campo_destino']}")
