# gross-error-check

[![tests](https://github.com/Hiago-Dantas/gross-error-check/actions/workflows/tests.yml/badge.svg)](https://github.com/Hiago-Dantas/gross-error-check/actions)

🇧🇷 Português · [🇺🇸 English](README.en.md)

Valida um relatório (DRE, balancete, painel de BI…) contra uma fonte confiável **célula a célula**, usando **erro bruto** em vez da diferença do total.

> Projeto de estudo baseado em uma prática que uso no trabalho: ao validar uma DRE gerencial contra a contabilidade, olhar só o total da linha escondia erros que se cancelavam. Medindo o erro bruto por célula (linha × filial × mês), a diferença real apareceu e caiu de 0,17% para menos de 0,1%.

## O problema

Comparar totais engana. Se uma nota de frete foi lançada na filial errada, a filial A fica com +18 mil e a filial B com −18 mil. O total da linha **bate**, e o relatório parece certo.

| Medida | Fórmula | Cancela? |
|---|---|---|
| Diferença líquida | Σ (novo − referência) | Sim: +18 mil e −18 mil dão zero |
| **Erro bruto** | Σ \|novo − referência\| por célula | **Não**: dá 36 mil |

Uma "célula" é a combinação das colunas-chave que você escolhe, por exemplo `linha, filial, mês`.

## O que a ferramenta mostra

- **Erro bruto** total e **taxa de erro bruto** (erro bruto ÷ Σ\|referência\|).
- **Por grupo** (ex.: por linha da DRE): diferença líquida, erro bruto e **quanto do erro ficou escondido por cancelamento**.
- **Piores células**, com participação no erro e acumulado (Pareto): normalmente poucas células explicam quase todo o erro, e é por elas que se começa.
- **Células que só existem de um lado** (filtro ou join errado) contam com o valor inteiro como erro.
- Tolerância por célula, absoluta e/ou relativa, para não acusar centavos de arredondamento.
- Se a origem estiver num grão mais fino (ex.: por título), os valores são somados até o grão da célula antes de comparar.

## Exemplo

Os dados de `examples/` são fictícios: uma DRE com 5 linhas × 8 filiais × 3 meses, e uma versão "do pipeline" com 3 erros plantados (frete na filial errada, folha no mês errado, uma despesa faltando) e um centavo de arredondamento.

```bash
pip install -e ".[dev]"
python examples/make_example.py
grosserror examples/reference.csv examples/candidate.csv \
  --keys line,branch,month --value amount --group-by line --report report.md
```

Trecho do resultado ([relatório completo](examples/report.md)):

| line | Net diff | Gross error | Hidden by cancellation | Cells out |
|---|---:|---:|---:|---:|
| 04 Payroll | 0.00 | 50,000.00 | 100.00% | 2 |
| 03 Freight | 0.00 | 36,000.00 | 100.00% | 2 |
| 05 Other expenses | 28,890.87 | 28,890.87 | 0.00% | 1 |

Folha e frete têm **diferença líquida zero**. Olhando só o total, as duas linhas passariam. O erro bruto mostra 86 mil de erro escondido nelas.

O código de saída é `0` quando passa e `1` quando falha, então dá para usar como *quality gate* no CI ou num flow do Prefect/Airflow. Com `--max-error-rate 0.001` o critério passa a ser a taxa de erro bruto (ex.: até 0,1%).

## Como biblioteca

```python
import pandas as pd
from grosserror import compare
from grosserror.report import to_markdown

contabil = pd.read_csv("contabilidade.csv")
pipeline = pd.read_csv("dre_pipeline.csv")

r = compare(contabil, pipeline, keys=["linha", "filial", "mes"], value="valor",
            group_by=["linha"], abs_tolerance=0.01)
print(r.gross_error, r.gross_error_rate, r.cells_to_explain(0.8))
print(to_markdown(r))
r.cells.to_csv("celulas.csv", index=False)  # todas as células, para investigar
```

## Testes

```bash
pip install -e ".[dev]"
pytest
```

## Stack
Python · pandas · pytest · entrada em CSV ou Parquet (ou qualquer DataFrame, vindo de SQL Server, PostgreSQL, BigQuery…).

## Licença
MIT
