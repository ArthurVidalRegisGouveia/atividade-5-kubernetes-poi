# Atividade 5.1 — Infraestrutura Kubernetes

**Grupo:** 23  
**Alunos:** Arthur Vidal Regis Gouveia (123110755) e Pedro Henriques Barros Pereira (123110565)

[Voltar ao índice do repositório](../README.md)

## Configuração da VM e ambiente da Cloud

Foi criada no OpenStack LSD, projeto `Provisionamento`, a VM `vm-arthur-pedro-k8s` com Ubuntu 24.04, flavor `general.large` (4 vCPUs e 8 GiB RAM), rede `provider` e security group `sg-arthur-pedro-poi`.

| Item | Configuração |
| --- | --- |
| IP privado | `10.5.10.123` |
| Estado observado | `ACTIVE` |
| IP público do Octavia | `150.165.85.77` |
| Acesso SSH pelo Octavia | Porta `22022` |

O balanceador compartilhado `poi-atividades` encaminha as portas públicas 18001, 18002 e 18003 às portas 8001, 8002 e 8003 da VM. Os membros HTTP antigos foram desabilitados. Durante a validação, o estado global do balanceador compartilhado apresentou `operating_status=ERROR`, sem causa determinada. Os acessos HTTP deste grupo funcionaram nos testes registrados.

## Deploy e configuração do cluster Kubernetes

Na VM foram instalados Docker, `kubectl` e Minikube. O cluster utiliza driver Docker, 3 vCPUs e 6144 MiB de RAM; o nó Kubernetes v1.37.0 ficou `Ready`.

```bash
bash scripts/instalar-dependencias.sh
bash scripts/iniciar-minikube.sh
minikube status
kubectl get nodes -o wide
```

Como os NodePorts do Minikube não ficam diretamente expostos no IP da VM, os três Services são acessados por `kubectl port-forward` supervisionado por unidades `systemd`. A unidade `poi-minikube.service` inicializa o cluster após o Docker. As quatro unidades foram verificadas como `enabled` e `active` após reinicialização controlada.

## Deploy das Aplicações

Foram aplicados sete manifestos: um Namespace `poi-atividade5`, três Deployments (uma réplica cada) e três Services `NodePort`.

| Aplicação | Imagem | Deployment | Service | NodePort | URL pública |
| --- | --- | --- | --- | --- | --- |
| CPU | `arthuurvidaal/poi-cpu:atividade4` | [YAML](../kubernetes/cpu-deployment.yaml) | [YAML](../kubernetes/cpu-service.yaml) | 30081 | http://150.165.85.77:18001/health |
| Memória | `arthuurvidaal/poi-memory:atividade4` | [YAML](../kubernetes/memory-deployment.yaml) | [YAML](../kubernetes/memory-service.yaml) | 30082 | http://150.165.85.77:18002/health |
| I/O | `arthuurvidaal/poi-io:atividade4` | [YAML](../kubernetes/io-deployment.yaml) | [YAML](../kubernetes/io-service.yaml) | 30083 | http://150.165.85.77:18003/health |

```bash
kubectl apply -f kubernetes/
kubectl get deployments,pods,services -n poi-atividade5
bash scripts/validar-cluster.sh
bash scripts/testar-aplicacoes.sh
```

### Recursos e funcionamento dos Pods

| Aplicação | CPU request | Memória request | CPU limit | Memória limit |
| --- | ---: | ---: | ---: | ---: |
| CPU | 500m | 256Mi | 1 | 512Mi |
| Memória | 100m | 256Mi | 1 | 512Mi |
| I/O | 100m | 128Mi | 1 | 512Mi |

Cada Deployment mantém uma réplica da aplicação por padrão. Os três Pods de aplicação não representam todos os Pods do cluster: existem também componentes do Kubernetes e Jobs de testes. Requests orientam o agendamento e limits definem restrições de consumo. As probes HTTP em `/health` verificam prontidão e saúde dos contêineres. O I/O utiliza um volume `emptyDir` para arquivos temporários.

### Resultados

- Três Pods `1/1 Running`; três Deployments com rollout concluído.
- CPU: `/primos?limite=10000` → **1229** números primos.
- Memória: `/memoria?tamanho_mb=10` → `verificacao=2561`.
- I/O: `/arquivo?tamanho_mb=1&operacoes=1` → 1.048.576 bytes escritos e lidos; `verificacao=ok`.
- Octavia: **9/9 testes públicos `/health` bem-sucedidos**.
- Pós-reboot: Minikube `Ready` e quatro serviços `systemd` habilitados e ativos.



## Código-fonte e artefatos complementares

Os [códigos-fonte e exemplos de uso das APIs](../aplicacoes/README.md) estão no diretório `aplicacoes/`. As quatro unidades systemd foram obtidas com `sudo systemctl cat`. Consulte o [guia de inicialização e recuperação](../systemd/README.md) para detalhes, incluindo o tratamento de erros HTTP 502 após rollouts.

As [oito capturas de evidências](../evidencias/) estão publicadas no GitHub e documentam VM, Minikube, workloads, rollouts, inicialização, testes e membros do balanceador.

## Continuidade na atividade 5.2

A infraestrutura foi reutilizada nos testes HPA e VPA. Após os experimentos, os três Deployments voltaram à configuração original e as APIs retornaram HTTP 200 nos testes registrados na [evidência final](../atividade-5.2/complementar/consolidacao/evidencia-final-2026-12-04.txt). Veja [Atividade 5.2](../atividade-5.2/README.md) para políticas e resultados.
