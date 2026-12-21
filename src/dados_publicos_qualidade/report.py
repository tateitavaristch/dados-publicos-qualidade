"""Relatório datado em Markdown: score por dimensão + exemplos.

Linguagem de qualidade de registro, nunca de acusação: o relatório
descreve o dado como publicado, mostra exemplos reproduzíveis e o
caminho de correção. Não emite juízo sobre o órgão publicador.
"""


def _score_text(score):
    return "não verificado" if score is None else f"{score:.1f}/100"


def render(result):
    lines = [
        f"# Qualidade de dados — {result['conjunto']}",
        "",
        f"Auditoria em **{result['auditado_em']}** · checks v{result['checks_versao']}"
        + (f" · fonte: {result['fonte']}" if result["fonte"] else "")
        + (f" · coleta: {result['coletado_em']}" if result["coletado_em"] else ""),
        "",
        f"**Score geral: {_score_text(result['score_geral'])}** "
        "(média das dimensões verificadas; dimensão sem verificação "
        "aplicável fica fora da média e aparece como 'não verificado').",
        "",
        "## Tabelas auditadas",
        "",
        "| Tabela | Arquivo | Registros | Campos |",
        "|---|---|---|---|",
    ]
    for table in result["tabelas"]:
        lines.append(
            f"| {table['nome']} | `{table['arquivo']}` | {table['registros']} "
            f"| {', '.join(table['campos'])} |"
        )
    lines += ["", "## Score por dimensão", "",
              "| Dimensão | Score | Problemas | Verificações |",
              "|---|---|---|---|"]
    for name, dim in result["dimensoes"].items():
        lines.append(
            f"| {name} — {dim['descricao']} | {_score_text(dim['score'])} "
            f"| {dim['problemas']} | {dim['verificacoes']} |"
        )
    lines += ["", "## Achados e exemplos"]
    any_finding = False
    for name, dim in result["dimensoes"].items():
        for finding in dim["achados"]:
            any_finding = True
            lines += [
                "",
                f"### `{finding['check']}` ({name}) — {finding['ocorrencias']} ocorrência(s)",
                "",
                finding["descricao"],
                "",
                f"**Caminho de correção:** {finding['correcao']}",
                "",
                "Exemplos:",
            ]
            lines += [f"- {example}" for example in finding["exemplos"]]
    if not any_finding:
        lines += ["", "Nenhum problema encontrado nas verificações aplicadas."]
    lines += [
        "",
        "---",
        "",
        "Relatório de qualidade de registro: descreve o dado como "
        "publicado na data da coleta, com exemplos reproduzíveis a "
        "partir dos arquivos auditados. Erro de dado não é juízo sobre "
        "o órgão publicador — bases grandes têm defasagens e correções "
        "em curso; o caminho é reportar com evidência e acompanhar a "
        "próxima coleta.",
        "",
    ]
    return "\n".join(lines)
