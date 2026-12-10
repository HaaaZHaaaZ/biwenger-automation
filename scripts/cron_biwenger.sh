#!/usr/bin/env bash
# Cron sin IA (Hermes --no-agent): ejecuta el bot UNA vez y su salida va tal cual a Telegram.
set -o pipefail
cd "${BW_DIR:-/opt/data/proyectos/biwenger-automation}" || { echo "❌ Biwenger: no existe el repo"; exit 1; }
source /opt/data/.venv_biwenger/bin/activate
out=$(timeout 900 python3 biwenger_daily.py ${BIWENGER_CRON_FLAGS---live} 2>&1); rc=$?
if [ $rc -ne 0 ]; then
  echo "❌ Biwenger Auto-Trader falló (código $rc). Últimas líneas:"
  echo "$out" | tail -25
  exit $rc
fi
# Solo el informe final (de "Ejecución Biwenger Auto-Trader" a "Resumen:"), excluyendo "To stop or manage this job".
rep=$(echo "$out" | awk '/^Ejecución Biwenger Auto-Trader/{f=1} f{print} f&&/^Resumen:/{exit}')
[ -n "$rep" ] && echo "$rep" | grep -v "To stop or manage this job" || echo "$out" | grep -v "To stop or manage this job"
