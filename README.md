# Atividades 5.1 e 5.2 — Kubernetes e autoscaling

**Grupo 23 — UFCG / Provisionamento e Operação de Infraestruturas**

- Arthur Vidal Regis Gouveia — 123110755
- Pedro Henriques Barros Pereira — 123110565

Utilizamos três APIs FastAPI em um cluster Kubernetes (Minikube) em uma VM Ubuntu 24.04 do OpenStack LSD, com acesso externo pelo Octavia. Na atividade 5.2, avaliamos o provisionamento horizontal (HPA) e vertical (VPA) nessa mesma infraestrutura.

## Atividades

| Atividade | Documentação |
| --- | --- |
| 5.1 — Infraestrutura Kubernetes | [Ambiente, implantação e validação](documentacao/Atividade-5.1-Infraestrutura-Kubernetes.md) |
| 5.2 — Provisionamento horizontal e vertical | [Políticas, testes e resultados](atividade-5.2/README.md) · [Análise técnica](documentacao/Atividade-5.2-Autoscaling-HPA-VPA.md) |

## Aplicações

| Aplicação | Verificação de saúde | Teste funcional |
| --- | --- | --- |
| CPU-bound | [/health](http://150.165.85.77:18001/health) | [/primos](http://150.165.85.77:18001/primos?limite=10000) |
| Memory-bound | [/health](http://150.165.85.77:18002/health) | [/memoria](http://150.165.85.77:18002/memoria?tamanho_mb=10) |
| I/O-bound | [/health](http://150.165.85.77:18003/health) | [/arquivo](http://150.165.85.77:18003/arquivo?tamanho_mb=1&operacoes=1) |

Os endereços dependem da disponibilidade da infraestrutura acadêmica. A [evidência final](atividade-5.2/complementar/consolidacao/evidencia-final-2026-12-04.txt) registra HTTP 200 nas três APIs após os experimentos; não é uma verificação em tempo real.

## Organização do repositório

- [`aplicacoes/`](aplicacoes/README.md) — código-fonte, endpoints e imagens Docker.
- [`kubernetes/`](kubernetes/) — Namespace, Deployments e Services.
- [`scripts/`](scripts/) — instalação, inicialização e validação da infraestrutura.
- [`systemd/`](systemd/README.md) — inicialização automática e encaminhamentos.
- [`evidencias/`](evidencias/) — capturas da atividade 5.1.
- [`atividade-5.2/`](atividade-5.2/README.md) — manifestos HPA/VPA, cargas, dados e gráficos.
- [`documentacao/`](documentacao/) — documentação técnica das duas atividades.

## Verificação rápida

Na VM, a partir da raiz do repositório:

```bash
minikube status
kubectl get nodes
kubectl get deployments,pods,services -n poi-atividade5
bash scripts/validar-cluster.sh
bash scripts/testar-aplicacoes.sh
```

Ao final dos experimentos, as aplicações foram restauradas para uma réplica cada, com os recursos originais e sem políticas HPA/VPA ativas. A atividade 5.2 reúne 12 cenários iniciais e 24 complementares, incluindo dois níveis de demanda e medição de latência.
