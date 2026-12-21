"""CLI: auditar um conjunto descrito por arquivo de configuração JSON."""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

from .audit import audit
from .report import render


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="dados-publicos-qualidade",
        description="Audita qualidade de conjuntos de dados públicos (CSV/JSON): "
                    "completude, duplicidades, formatos, consistência, "
                    "chaves órfãs e atualidade, com score por dimensão.",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    cmd = sub.add_parser("auditar", help="audita o conjunto descrito no config JSON")
    cmd.add_argument("config", help="arquivo JSON de configuração (ver examples/config-exemplo.json)")
    cmd.add_argument("--formato", choices=["md", "json"], default="md")
    cmd.add_argument("--data-referencia", default=None,
                     help="AAAA-MM-DD; ancora atualidade e datas futuras (padrão: hoje)")
    cmd.add_argument("--saida", default=None, help="grava o relatório neste arquivo")
    args = parser.parse_args(argv)

    config_path = Path(args.config)
    config = json.loads(config_path.read_text(encoding="utf-8"))
    reference = date.fromisoformat(args.data_referencia) if args.data_referencia else None
    result = audit(config, base_dir=config_path.parent, reference=reference)
    output = (json.dumps(result, ensure_ascii=False, indent=1)
              if args.formato == "json" else render(result))
    if args.saida:
        Path(args.saida).write_text(output + "\n", encoding="utf-8")
        print(f"relatório -> {args.saida} (score geral: {result['score_geral']})")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
