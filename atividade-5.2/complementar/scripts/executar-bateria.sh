#!/bin/bash

set -Eeuo pipefail

BASE="$HOME/atividade-5.2/complementar"
NS="poi-atividade5"

cd "$BASE"

LOG="$BASE/bateria-$(date +%Y%m%d-%H%M%S).log"

exec > >(tee -a "$LOG") 2>&1

# Impede duas baterias simultaneas.
exec 9>"$BASE/bateria.lock"

if ! flock -n 9; then
    echo "Ja existe uma bateria em execucao."
    exit 1
fi

concluido() {
    local app="$1"
    local politica="$2"
    local demanda="$3"
    local dir

    for dir in resultados/"$app-$politica-$demanda"-*; do
        [ -d "$dir" ] || continue

        if [ -f "$dir/codigo-final.txt" ] &&
           [ "$(cat "$dir/codigo-final.txt")" = "0" ] &&
           [ -s "$dir/resumo.json" ] &&
           [ -s "$dir/metricas.csv" ] &&
           [ -s "$dir/requisicoes.csv" ] &&
           [ -s "$dir/autoscaler-final.yaml" ]; then

            return 0
        fi
    done

    return 1
}

TOTAL=24
CONTADOR=0

echo "===== INICIO DA BATERIA ====="
date -u

for APP in cpu memory io; do

    for POLITICA in hpa50 hpa75 vpa-off vpa-auto; do

        for DEMANDA in baixa alta; do

            CONTADOR=$((CONTADOR + 1))

            echo
            echo "========================================"
            echo "CENARIO $CONTADOR/$TOTAL"
            echo "$APP | $POLITICA | $DEMANDA"
            echo "========================================"

            if concluido "$APP" "$POLITICA" "$DEMANDA"; then
                echo "Cenario ja concluido. Pulando."
                continue
            fi

            if ! "$BASE/scripts/executar-cenario.sh" \
                "$APP" "$POLITICA" "$DEMANDA"; then

                echo "ERRO: falha no cenario."
                echo "Bateria interrompida para verificacao."
                exit 1
            fi

            echo "===== VERIFICACAO DO CLUSTER ====="

            kubectl get deployments -n "$NS"

            ATIVOS=$(kubectl get hpa,vpa -n "$NS" -o name)

            if [ -n "$ATIVOS" ]; then
                echo "ERRO: autoscalers ainda ativos."
                exit 1
            fi

            echo "===== INTERVALO ENTRE CENARIOS ====="

            sleep 30

        done

    done

done

echo
echo "===== BATERIA CONCLUIDA ====="

date -u

echo "Todos os 24 cenarios foram executados ou recuperados."

