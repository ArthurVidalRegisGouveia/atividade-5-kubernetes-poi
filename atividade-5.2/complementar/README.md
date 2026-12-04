# Experimentos complementares — Atividade 5.2

Complementamos os [12 testes iniciais](../README.md) com 24 cenários para comparar diferentes intensidades de demanda e medir a latência das requisições.

## Metodologia

| Aplicação | Endpoint de carga | Demanda baixa | Demanda alta |
| --- | --- | ---: | ---: |
| CPU | `/primos?limite=100000` | 1 cliente | 4 clientes |
| Memória | `/memoria?tamanho_mb=64` | 1 cliente | 3 clientes |
| I/O | `/arquivo?tamanho_mb=4&operacoes=3` | 1 cliente | 4 clientes |

Cada combinação foi executada com as políticas HPA 50%, HPA 75%, VPA Off e VPA InPlaceOrRecreate, com 120 segundos nominais de carga. Os clientes enviam requisições sequenciais em paralelo, pelo Service interno do Kubernetes. O HPA parte de uma réplica e pode chegar a duas; ambos os modos VPA partem de duas réplicas.

## Resultados

- 24 cenários validados e 576 instantes de coleta consolidados.
- 15.720 requisições: 15.267 sucessos e 453 respostas HTTP 503 (97,12% de sucesso).
- Os erros 503 ocorreram na aplicação I/O sob demanda alta; não houve outras falhas.

| Artefato | Conteúdo |
| --- | --- |
| [Resumo consolidado](consolidacao/resumo-complementar.csv) | Vazão, latência, respostas HTTP, CPU, memória, requests e réplicas |
| [Séries temporais](consolidacao/series-complementares.csv) | Evolução agregada durante repouso, carga e recuperação |
| [Gráficos](graficos/) | 10 comparativos e 6 séries temporais |
| [Resultados individuais](resultados/) | Requisições, métricas por Pod, recomendações, eventos e logs |
| [Cargas](cargas/) | Manifestos JSON dos Jobs |
| [Scripts](scripts/) | Automação, monitoramento e análise |
| [Evidência final](consolidacao/evidencia-final-2026-12-04.txt) | Restauração do cluster e acesso público |

A análise dos resultados está na [documentação técnica da atividade](../../documentacao/Atividade-5.2-Autoscaling-HPA-VPA.md).

## Reprodução

Os scripts foram preparados para execução na VM Kubernetes, com a estrutura `~/atividade-5.2/`. É necessário ter Bash, Python 3, kubectl, flock, Metrics Server e VPA operacionais. Matplotlib é necessário para os gráficos; tmux é recomendado para manter a sessão durante desconexões SSH.

Se os arquivos ainda não estiverem no diretório de trabalho, a partir da raiz do repositório:

```bash
mkdir -p ~/atividade-5.2
cp -rn atividade-5.2/. ~/atividade-5.2/
cd ~/atividade-5.2/complementar
kubectl get deployments -n poi-atividade5
kubectl get hpa,vpa -n poi-atividade5
kubectl top pods -n poi-atividade5
```

Antes de iniciar, confirme que não há outros testes ou autoscalers ativos nesse namespace. Os scripts alteram os Deployments e realizam rollouts; execute apenas na infraestrutura experimental.

Executar um cenário:

```bash
bash scripts/executar-cenario.sh cpu hpa50 alta
```

Executar a matriz sequencialmente (preferencialmente dentro do tmux):

```bash
bash scripts/executar-bateria.sh
```

A bateria ignora combinações que já possuem resultados válidos. Para uma nova rodada completa, preserve os dados anteriores em um diretório separado antes de iniciar. Não execute dois cenários simultaneamente.

Consolidar e gerar gráficos a partir dos dados coletados:

```bash
python3 scripts/consolidar.py
python3 scripts/gerar-graficos.py
```

Utilize um ambiente Python com Matplotlib instalado para o segundo comando. O executor tenta restaurar a aplicação após cada cenário; ao final, confira as réplicas e os recursos e, se necessário, recupere os encaminhamentos conforme o [guia systemd](../../systemd/README.md).

## Limitações

- Uma execução por combinação, sem estimativa de variabilidade estatística.
- Latência calculada apenas para requisições bem-sucedidas; falhas são contabilizadas separadamente.
- A demanda representa concorrência, não taxa de chegada fixa.
- O Metrics Server pode repetir amostras entre consultas; lacunas de coleta não são preenchidas artificialmente.
- Recomendações do VPA podem depender do histórico do Recommender. HPA e VPA partem de quantidades diferentes de réplicas, o que limita a comparação direta entre mecanismos.
