# Aplicações utilizadas nas atividades 5.1 e 5.2

As três APIs FastAPI possuem perfis de consumo distintos. Os códigos abaixo são cópias dos arquivos da [Atividade 2](https://github.com/ArthurVidalRegisGouveia/atividade-2-poi). No Kubernetes utilizamos as imagens publicadas com a tag `atividade4`.

| Perfil | Código | Imagem Docker Hub | Deployment |
| --- | --- | --- | --- |
| CPU-bound | [cpu_bound/main.py](cpu_bound/main.py) | [poi-cpu](https://hub.docker.com/r/arthuurvidaal/poi-cpu) | [YAML](../kubernetes/cpu-deployment.yaml) |
| Memory-bound | [memory_bound/main.py](memory_bound/main.py) | [poi-memory](https://hub.docker.com/r/arthuurvidaal/poi-memory) | [YAML](../kubernetes/memory-deployment.yaml) |
| I/O-bound | [io_bound/main.py](io_bound/main.py) | [poi-io](https://hub.docker.com/r/arthuurvidaal/poi-io) | [YAML](../kubernetes/io-deployment.yaml) |

## Endpoints e comportamento

| Aplicação | Operação | Configuração do Deployment |
| --- | --- | --- |
| CPU | `GET /primos?limite=100000`: conta números primos até o limite informado | Limite máximo de 1.000.000 |
| Memória | `GET /memoria?tamanho_mb=64`: aloca, escreve e verifica uma região de memória | Até 64 MiB por requisição, quatro operações simultâneas por processo e retenção de 1 segundo |
| I/O | `GET /arquivo?tamanho_mb=4&operacoes=3`: escreve e lê arquivos temporários, verificando seu conteúdo | Até 32 MiB por operação, cinco operações por requisição, duas requisições simultâneas por processo e `fsync` habilitado |

O parâmetro `tamanho_mb` representa MiB (1.048.576 bytes). O I/O utiliza um volume `emptyDir`, que acompanha o ciclo de vida do Pod. As APIs Memory e I/O podem responder HTTP 503 ao atingir seus limites internos de concorrência; isso não significa necessariamente falha do Kubernetes.

Todos os serviços disponibilizam `GET /health`, também utilizado pelas probes de readiness e liveness.

## Testes funcionais

```bash
curl 'http://150.165.85.77:18001/primos?limite=10000'
curl 'http://150.165.85.77:18002/memoria?tamanho_mb=10'
curl 'http://150.165.85.77:18003/arquivo?tamanho_mb=1&operacoes=1'
```

Nos testes da atividade 5.1, a primeira operação retornou 1.229 primos, a segunda retornou verificação 2561 e a terceira confirmou leitura e escrita de 1.048.576 bytes cada, com verificação OK.

Para conferir a infraestrutura, consulte [Atividade 5.1](../documentacao/Atividade-5.1-Infraestrutura-Kubernetes.md). Para cargas e resultados de autoscaling, consulte [Atividade 5.2](../atividade-5.2/README.md).
