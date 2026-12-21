import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
from dados_publicos_qualidade.audit import audit
from dados_publicos_qualidade.loaders import load_table
from dados_publicos_qualidade.report import render
from dados_publicos_qualidade.validators import (
    parse_number, valid_cnpj, valid_date, valid_uf, valid_url, valid_value,
)

REF = date(2026, 12, 21)
EXAMPLES = Path(__file__).parents[1] / "examples"


class TestValidators(unittest.TestCase):
    def test_cnpj_valido_com_e_sem_mascara(self):
        self.assertTrue(valid_cnpj("11.222.333/0001-81")[0])
        self.assertTrue(valid_cnpj("11222333000181")[0])

    def test_cnpj_digito_verificador_errado(self):
        ok, motivo = valid_cnpj("11222333000182")
        self.assertFalse(ok)
        self.assertIn("verificador", motivo)

    def test_cnpj_repetido_e_curto(self):
        self.assertFalse(valid_cnpj("11111111111111")[0])
        self.assertFalse(valid_cnpj("123")[0])

    def test_datas_iso_brasileira_e_inexistente(self):
        self.assertTrue(valid_date("2026-12-01", reference=REF)[0])
        self.assertTrue(valid_date("01/12/2026", reference=REF)[0])
        self.assertFalse(valid_date("32/13/2026", reference=REF)[0])
        self.assertFalse(valid_date("2030-01-01", reference=REF)[0])

    def test_valor_brasileiro_negativo_e_zero(self):
        self.assertEqual(parse_number("1.234,56"), 1234.56)
        self.assertEqual(parse_number("R$ 10,00"), 10.0)
        self.assertFalse(valid_value("-5,00")[0])
        self.assertFalse(valid_value("0,00", allow_zero=False)[0])
        self.assertTrue(valid_value("0,00")[0])

    def test_uf_e_url(self):
        self.assertTrue(valid_uf("df")[0])
        self.assertFalse(valid_uf("XX")[0])
        self.assertTrue(valid_url("https://exemplo.gov.br/edital/1")[0])
        self.assertFalse(valid_url("edital-sem-url")[0])


class TestLoaders(unittest.TestCase):
    def test_csv_ponto_e_virgula_e_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "t.csv"
            csv_path.write_text("a;b\n1;2\n", encoding="utf-8")
            records, fields = load_table(csv_path)
            self.assertEqual((fields, records[0]["b"]), (["a", "b"], "2"))
            json_path = Path(tmp) / "t.json"
            json_path.write_text(json.dumps({"registros": [{"a": 1}]}), encoding="utf-8")
            records, _ = load_table(json_path)
            self.assertEqual(records, [{"a": 1}])


def run_audit(tmp, files, config):
    for name, content in files.items():
        (Path(tmp) / name).write_text(content, encoding="utf-8")
    return audit(config, base_dir=tmp, reference=REF)


class TestAudit(unittest.TestCase):
    def test_conjunto_limpo_score_100(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_audit(
                tmp,
                {"t.csv": "id;cnpj;valor\n1;11222333000181;10,00\n2;44555666000181;20,00\n"},
                {"conjunto": "limpo", "tabelas": [{
                    "nome": "t", "arquivo": "t.csv", "chave": ["id"],
                    "obrigatorios": ["id", "cnpj", "valor"],
                    "formatos": {"cnpj": "cnpj", "valor": "valor_positivo"}}]},
            )
        self.assertEqual(result["score_geral"], 100.0)
        self.assertIsNone(result["dimensoes"]["integridade"]["score"])  # não verificado

    def test_exemplo_sintetico_encontra_os_problemas_plantados(self):
        config = json.loads((EXAMPLES / "config-exemplo.json").read_text(encoding="utf-8"))
        result = audit(config, base_dir=EXAMPLES, reference=REF)
        checks = {a["check"] for d in result["dimensoes"].values() for a in d["achados"]}
        self.assertEqual(checks, {
            "campo-obrigatorio-vazio", "chave-duplicada", "linha-identica-duplicada",
            "formato-invalido", "datas-invertidas", "chave-orfa", "base-desatualizada",
        })
        self.assertLess(result["score_geral"], 100)
        for dim in result["dimensoes"].values():
            self.assertIsNotNone(dim["score"])

    def test_orfa_compara_cnpj_com_e_sem_mascara(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_audit(
                tmp,
                {"f.csv": "cnpj\n11.222.333/0001-81\n",
                 "c.csv": "id;cnpj\n1;11222333000181\n2;44555666000181\n"},
                {"tabelas": [
                    {"nome": "f", "arquivo": "f.csv", "chave": ["cnpj"]},
                    {"nome": "c", "arquivo": "c.csv", "chave": ["id"],
                     "referencias": [{"campo": "cnpj", "tabela": "f",
                                       "campo_destino": "cnpj"}]}]},
            )
        orfas = result["dimensoes"]["integridade"]["achados"]
        self.assertEqual(orfas[0]["ocorrencias"], 1)  # só o segundo contrato

    def test_vazio_conta_completude_nao_validade(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_audit(
                tmp, {"t.csv": "id;cnpj\n1;\n"},
                {"tabelas": [{"nome": "t", "arquivo": "t.csv", "chave": ["id"],
                              "obrigatorios": ["cnpj"],
                              "formatos": {"cnpj": "cnpj"}}]},
            )
        self.assertEqual(result["dimensoes"]["completude"]["problemas"], 1)
        self.assertEqual(result["dimensoes"]["validade"]["verificacoes"], 0)

    def test_relatorio_datado_com_score_e_exemplos(self):
        config = json.loads((EXAMPLES / "config-exemplo.json").read_text(encoding="utf-8"))
        text = render(audit(config, base_dir=EXAMPLES, reference=REF))
        self.assertIn("2026-12-21", text)
        self.assertIn("Score por dimensão", text)
        self.assertIn("chave-orfa", text)
        self.assertIn("não é juízo sobre", text)


if __name__ == "__main__":
    unittest.main()
