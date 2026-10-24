# CP4 — Análise v4

## Resumo executivo

A v4 guarda o `report.json` e os HTML que estavam em `data/processed/clustering/` antes da reexecução do CP9. O objetivo é não perder essa saída. Ela não escolhe outro k.

## Cobertura e métricas

A partição continua k = 2. Os Silhouettes do K-Means coincidem com a reexecução seguinte (v5) até a precisão impressa no relatório: soja 0,724, milho 0,708, café 0,568, arábica 0,490, canephora 0,811, cana-de-açúcar 0,767. A diferença observável na curva de inércia é ruído de ponto flutuante.

## Achados

Nada nesta versão muda a leitura da v3. O arquivo existe para a reexecução não apagar a saída que estava em disco.

## Limitações

- k e Silhouette saem da mesma matriz. A partição é descritiva.
- A identidade municipal é o par nome e UF. O extrato não traz código de município.
- Esta versão não tem `estimator_sha256`.

## Artefatos

- [results-v4/report.json](results-v4/report.json) | [results-v4/plots/](results-v4/plots/)
- Análise de referência da partição: [analysis-v3.md](analysis-v3.md)
