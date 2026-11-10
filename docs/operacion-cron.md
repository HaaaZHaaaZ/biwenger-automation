# Operación del cron — guía para el agente (v15)

Qué hace el script, cómo lanzarlo bien y qué hacer con cada aviso. La fuente de verdad es el código (`biwenger/`).

## 1. Comando del cron

```bash
cd /opt/data/proyectos/biwenger-automation && source /opt/data/.venv_biwenger/bin/activate && python3 biwenger_daily.py --live
```

- **Sin variables delante.** Toda la configuración vive en **un solo sitio: `biwenger/.env`**. No pongas `BIWENGER_*` ni en el comando, ni en el prompt del cron, ni en el `.env` global del agente (`/opt/data/.env`): el entorno del proceso gana al fichero y cambia la estrategia sin que nadie lo vea. (El 2026-11-10 un `BIWENGER_CUSHION_PCT=0.08` heredado bloqueó un fichaje con 5,6 M€ en caja.)
- Sin `--live` es simulación: analiza y no escribe. Úsala para probar cualquier cambio.
- El informe sale por stdout al final: se envía **tal cual**.

## 2. Qué mirar en cada ejecución

Al arrancar el script imprime:

```
Modo: LIVE
Estrategia: colchón 1 % (mín. €500,000) · compras 2 · ventas 4 · plantilla mín. 13 · inversión sí
```

Si debajo aparece `⚠️ Config: BIWENGER_X=... (entorno) pisa ... (biwenger/.env)`, hay una variable heredada: quítala del entorno (normalmente de `/opt/data/.env`) y deja el valor bueno en `biwenger/.env`.

Lectura del informe, sección "Acciones":

| Línea | Significado | Qué hacer |
|-------|-------------|-----------|
| `Ventas de suplentes: X` | X puesto en venta (lesión, valor bajo o `precio_baja`) | Nada. La oferta de la máquina llega en la siguiente pasada y se acepta sola. |
| `Compras: X (€...)` | Puja enviada; se resuelve al cierre del mercado (~07:00) | Nada. |
| `Compras: X [inversión: precio al alza]` | Compra por tendencia de precio, no para el once | Nada. Se vende sola cuando el precio baje y pasen 7 días. |
| `Compras: X NO pujado: solo hay €...` | Mejoraba el once y no había saldo disponible | Avisar a Brayan si se repite: falta caja o sobra colchón. |
| `Alineación: ⏸ Sin cambios (already_optimal)` | El once enviado ya es el mejor | Nada. |
| `Alineación: 🔒 Bloqueada` | Menos de 11 jugadores válidos | **Avisar a Brayan ya**: hay riesgo de once incompleto. |

Incidencias (última parte del informe):

| Incidencia | Qué hacer |
|------------|-----------|
| `Quedan N h para el cierre de la jornada` | Es la última alineación antes del primer partido. Si el informe trae errores, relanza a mano. |
| `SALDO NEGATIVO` | Empezar la jornada en negativo son 0 puntos. Avisar a Brayan; el script ya deja de comprar y acepta ofertas ≥90 % por suplentes. |
| `Cupo 16/16` | Normal mientras hay pujas abiertas o ventas sin completar. |
| `Config: ... pisa ...` | Ver punto 2. |

## 3. Errores

| Salida | Causa | Acción |
|--------|-------|--------|
| `401: token o credenciales inválidos` | Contraseña mal en `biwenger/.env` | Avisar a Brayan. No reintentar. |
| `429 (rate limit)` | Demasiadas peticiones | No reintentar: el script se pausa solo 4 h. |
| `'Old version'` | Cabecera `X-Version` antigua | Subir `BIWENGER_VERSION` en `biwenger/.env`. |
| `MODO LECTURA: unknown_state presente` | La pasada anterior tuvo una escritura de resultado incierto | Nada: esta pasada solo lee y la siguiente vuelve a escribir. |
| `Sell not allowed` (403) | Jugador con bloqueo de compra (7 días) | No debería salir desde la v15; si sale, avisar. |

## 4. Reglas que el agente no debe saltarse

1. No lanzar `--live` fuera del horario salvo que una incidencia lo pida: gasta peticiones.
2. No cambiar umbrales en la cuenta principal sin avisar a Brayan. Probar antes en simulación.
3. No editar a mano la alineación ni las ventas entre ejecuciones: el script decide con el estado que encuentra.
4. Tras cambiar código: `python -m pytest -q` (deben pasar todos) y una simulación sin `--live`.

## 5. Probar en una cuenta de prueba

```bash
cd /opt/data/proyectos/biwenger-automation && source /opt/data/.venv_biwenger/bin/activate
TP=$(grep '^BIWENGER_TEST_PASSWORD=' /opt/data/.env | cut -d= -f2-)
BIWENGER_EMAIL=<cuenta de prueba> BIWENGER_PASSWORD="$TP" \
BIWENGER_LEAGUE_ID=<liga> BIWENGER_USER_ID=<usuario> \
BIWENGER_DATA_DIR=/tmp/bw_prueba python3 biwenger_daily.py        # añade --live solo si quieres escribir
```

`BIWENGER_DATA_DIR` aparte evita mezclar el estado y el log con los de la cuenta principal. Aquí sí se pasan variables delante: es una prueba puntual, y el aviso `Config: ... pisa ...` lo recordará.

## 6. Horario

La alineación se bloquea con el primer partido de la jornada (`lineupRoundChanges = 0`). Una ejecución que coincide con la hora del primer partido llega tarde: la última alineación útil es la de la pasada anterior. Conviene que haya una pasada 1–3 h antes del primer partido de cada jornada.
