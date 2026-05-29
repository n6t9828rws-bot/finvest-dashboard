# FinVest — Gerador de Relatório PDF

Gera um relatório diário de mercado em PDF (estilo jornal financeiro) com dados
do Yahoo Finance: índices brasileiros e internacionais, ações, commodities,
câmbio e Bitcoin — incluindo tabelas, gráficos históricos de 12 meses, análise
automática do dia e um glossário de indicadores.

## Requisitos

- Python 3.9+
- Acesso à internet (para consultar o Yahoo Finance)

## Instalação

```bash
pip install -r requirements.txt
```

Ou, individualmente:

```bash
pip install yfinance pandas matplotlib reportlab numpy
```

## Uso

```bash
python finvest_report.py
```

O script gera um arquivo `FinVest_Relatorio_AAAA-MM-DD.pdf` no diretório atual.

## O que o relatório contém

- **Barra de indicadores** — Ibovespa, Dólar, Brent, S&P 500, Ouro e Bitcoin.
- **Análise do dia** — texto gerado automaticamente a partir das variações.
- **Brasil** — tabela de ações e indicadores nacionais.
- **Variação das ações no dia** — gráfico de barras horizontais.
- **Mercados internacionais** — tabela de índices, commodities e cripto.
- **Notícias do dia** — manchetes por ativo (quando disponíveis).
- **Painel histórico de 12 meses** — 4 gráficos de linha.
- **Glossário** — definições dos principais indicadores.

## Observações

- Os dados dependem da disponibilidade da API pública do Yahoo Finance. Quando
  um ativo não retorna dados, o relatório exibe `n/d` no lugar e segue gerando o
  PDF normalmente.
- Conteúdo informativo. Não constitui recomendação de investimento.
