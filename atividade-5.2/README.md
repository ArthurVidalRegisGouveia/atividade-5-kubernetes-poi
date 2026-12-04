# Atividade 5.2 — Provisionamento horizontal e vertical

Nesta atividade, utilizamos a infraestrutura da [Atividade 5.1](../documentacao/Atividade-5.1-Infraestrutura-Kubernetes.md) para comparar HPA e VPA nas aplicações CPU-bound, Memory-bound e I/O-bound.

## Políticas

| Aplicação | Métrica HPA | Alvos HPA | Modos VPA |
| --- | --- | --- | --- |
| CPU | CPU | 50% e 75% | Off e InPlaceOrRecreate |
| Memória | Memória | 50% e 75% | Off e InPlaceOrRecreate |
| I/O | CPU | 50% e 75% | Off e InPlaceOrRecreate |

O HPA utiliza de uma a duas réplicas. O VPA recomenda recursos no modo Off e pode ajustá-los automaticamente no modo InPlaceOrRecreate. Nos testes complementares, ambos os modos VPA partiram de duas réplicas.

## Experimentos e resultados

| Rodada | Cenários | Dados | Gráficos |
| --- | ---: | --- | --- |
| Inicial | 12 | [Resumo CSV](consolidacao/resumo-experimentos.csv) | [9 gráficos](consolidacao/graficos/) |
| Complementar | 24 | [Resumo CSV](complementar/consolidacao/resumo-complementar.csv) · [Séries temporais](complementar/consolidacao/series-complementares.csv) | [16 gráficos](complementar/graficos/) |

A rodada complementar compara demanda baixa e alta, registra latência HTTP e mantém a mesma quantidade inicial de réplicas nos dois modos VPA. Foram 15.720 requisições, 15.267 sucessos e 453 respostas HTTP 503, todas na aplicação I/O sob demanda alta.

- [Análise e conclusões das duas rodadas](../documentacao/Atividade-5.2-Autoscaling-HPA-VPA.md).
- [Metodologia e execução automatizada da rodada complementar](complementar/README.md).

## Arquivos

- [hpa/](hpa/) e [vpa/](vpa/): manifestos das 12 políticas.
- [cargas/](cargas/): cargas e monitores da rodada inicial; há também manifestos de carga CPU em [hpa/](hpa/).
- [resultados/](resultados/): registros da rodada inicial.
- [consolidacao/](consolidacao/): resultados agregados e gráficos iniciais.
- [complementar/](complementar/): scripts, cargas, resultados individuais, CSVs e gráficos complementares.

Ao final, removemos as políticas experimentais e restauramos os Deployments para uma réplica e os recursos originais. A [evidência final](complementar/consolidacao/evidencia-final-2026-12-04.txt) registra a disponibilidade das três APIs.
