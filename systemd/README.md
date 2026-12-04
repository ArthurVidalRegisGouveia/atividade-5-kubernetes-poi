# Inicialização e encaminhamentos com systemd

As unidades abaixo são cópias das configurações utilizadas na VM, não modelos genéricos.

| Unidade | Função |
| --- | --- |
| [poi-minikube.service](poi-minikube.service) | Inicia o Minikube e aguarda o nó Ready |
| [poi-cpu-forward.service](poi-cpu-forward.service) | Encaminha o Service CPU para a porta 8001 da VM |
| [poi-memory-forward.service](poi-memory-forward.service) | Encaminha o Service Memory para a porta 8002 da VM |
| [poi-io-forward.service](poi-io-forward.service) | Encaminha o Service I/O para a porta 8003 da VM |

A unidade do Minikube solicita 3 vCPUs, 6144 MiB de RAM e disco de 12 GiB, usando Docker e containerd. Os encaminhamentos escutam no IP privado `10.5.10.123` da VM; o Octavia disponibiliza as portas públicas 18001, 18002 e 18003.

## Conferir o estado

Na VM:

```bash
minikube status
systemctl is-enabled poi-minikube.service poi-{cpu,memory,io}-forward.service
systemctl is-active poi-minikube.service poi-{cpu,memory,io}-forward.service
```

Os quatro serviços foram verificados após reinicialização controlada. Consulte a [evidência](../evidencias/05-systemd.png).

## Recuperar o acesso após rollouts

Os encaminhamentos usam `Restart=always`, mas um port-forward pode ficar associado a um Pod substituído. Se a API pública retornar 502, confira primeiro o Deployment e os logs do encaminhamento correspondente:

```bash
kubectl get deployments,pods -n poi-atividade5
sudo journalctl -u poi-cpu-forward.service -n 30 --no-pager
sudo systemctl restart poi-cpu-forward.service
curl --max-time 10 'http://150.165.85.77:18001/health'
```

Substitua CPU por memory ou io e utilize a porta pública correspondente se necessário. Evite reiniciar o cluster se apenas o encaminhamento estiver com problema. Depois da bateria experimental, reiniciamos os três encaminhamentos e [confirmamos HTTP 200](../atividade-5.2/complementar/consolidacao/evidencia-final-2026-12-04.txt).

## Observações

As unidades estão em `/etc/systemd/system/` na VM. Os forwards não possuem dependência explícita da unidade do Minikube; as tentativas de reinicialização mitigam parcialmente essa condição. Para conferir o conteúdo instalado, utilize `sudo systemctl cat NOME.service`.

Os arquivos são específicos do usuário, IP e caminhos da VM. Revise esses parâmetros antes de reutilizá-los em outro ambiente. A publicação no GitHub não altera os serviços em execução.
