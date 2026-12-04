# Experimentos complementares - Atividade 5.2

## Grupo 23

- Arthur Vidal Regis Gouveia - 123110755
- Pedro Henriques Barros Pereira - 123110565

## Objetivo

Complementar os experimentos de provisionamento horizontal
e vertical realizados anteriormente, considerando diferentes
niveis de demanda e a coleta de tempos de resposta.

## Metodologia

Foram executados 24 cenarios, combinando tres aplicacoes,
quatro politicas de provisionamento e dois niveis de demanda.

| Aplicacao | Demanda baixa | Demanda alta |
|---|---:|---:|
| CPU-bound | 1 cliente | 4 clientes |
| Memory-bound | 1 cliente | 3 clientes |
| I/O-bound | 1 cliente | 4 clientes |

Cada teste possui duracao nominal de 120 segundos.

Politicas utilizadas:

- HPA com utilizacao alvo de 50%.
- HPA com utilizacao alvo de 75%.
- VPA no modo Off.
- VPA no modo InPlaceOrRecreate.

Nos experimentos HPA, utilizamos de uma a duas replicas.
Nos experimentos VPA, utilizamos duas replicas nos dois modos.

## Resultados consolidados

- 24 cenarios validados.
- 576 amostras temporais consolidadas.
- 15.720 requisicoes realizadas.
- 15.267 requisicoes bem-sucedidas.
- 453 respostas HTTP 503.
- Nenhuma outra falha.
- Taxa geral de sucesso de 97,12%.

## Organizacao dos arquivos

- scripts/: automacao, monitoramento e analise.
- cargas/: manifestos dos Jobs de carga.
- resultados/: dados brutos e evidencias de cada experimento.
- consolidacao/: resultados agregados em CSV.
- graficos/: graficos gerados a partir dos resultados reais.

## Reproducao dos experimentos

A partir do diretorio complementar:

    ./scripts/executar-cenario.sh cpu hpa50 alta

Para executar a matriz experimental:

    ./scripts/executar-bateria.sh

Para consolidar os resultados:

    python3 scripts/consolidar.py

Para gerar os graficos, utilizando Python com Matplotlib:

    python3 scripts/gerar-graficos.py

## Limitacoes

Foi realizada uma execucao principal por combinacao experimental.

Os tempos de resposta consolidados consideram apenas
requisicoes bem-sucedidas. As falhas sao contabilizadas
separadamente.

As metricas de recursos dependem da periodicidade de
atualizacao do Metrics Server.

Amostras incompletas nao foram substituidas por valores
artificiais.

Os resultados do VPA podem ser influenciados pelo historico
de recomendacoes do Recommender.

A comparacao direta entre HPA e VPA deve considerar as
diferentes quantidades iniciais de replicas.
