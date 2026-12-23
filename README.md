# ⚽ Biwenger Auto-Trader v15.1.1

> Automatización inteligente del juego Biwenger vía API REST — login, mercado, alineación, ofertas y más.

![Python](https://img.shields.io/badge/python-3.9+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Status](https://img.shields.io/badge/status-production-brightgreen.svg)
![Version](https://img.shields.io/badge/version-15.1.1-blue.svg)

---

## 📑 Tabla de contenidos

- [Novedades v15.0.0](#-novedades-v1500-2026-11-10)
- [Novedades v14.2.1](#-novedades-v1421-2026-11-02)
- [Novedades v14.2.0](#-novedades-v1420-2026-11-01)
- [Novedades v14.1.0](#-novedades-v1410-2026-11-01)
- [Novedades v14.0.1](#-novedades-v1401)
- [Novedades v14.0](#-novedades-v140)
- [Novedades v13.5](#-novedades-v135)
- [Características](#-características)
- [Instalación](#-instalación)
- [Uso](#-uso)
- [Tests y verificación](#-tests-y-verificación)
- [Documentación detallada](#-documentación-detallada)
- [Estructura del proyecto](#-estructura-del-proyecto)
- [Seguridad operativa](#-seguridad-operativa)
- [Automatización con cron](#-automatización-con-cron)
- [Diseñado para agentes de IA](#-diseñado-para-agentes-de-ia)
- [Pendiente](#-pendiente)
- [Licencia](#-licencia)

---

## 🆕 Novedades v15.0.0 (2026-11-10)

- **Corregido el orden de `fitness`** (el más reciente va primero): la forma y la probabilidad de jugar pesaban al revés.
- **Bloqueo real de 7 días** tras comprar (`owner.lockedUntil`): se acabaron las ventas rechazadas con 403.
- **Tendencia de precio**: vende suplentes prescindibles que pierden valor, desempata fichajes y **invierte** el saldo parado en jugadores al alza cuando sobra hueco.
- **Fichajes medidos a medio plazo** (próxima jornada 40 % + valor de fondo 60 %).
- Colchón de saldo del 1 % (antes 5 %) y plantilla mínima de 13.

Detalle y cifras en `CHANGELOG.md` y `docs/scoring.md`.

## 🆕 Novedades v15.0.1 (2026-12-10)

- **Corregido el script de cron sin IA**: el bot ahora usa `scripts/cron_biwenger.sh` con modo `--no-agent` para evitar depender del modelo IA, proteger credenciales y recibir informes directos de Telegram.
- **Mejora de alineación corregida**: se usaba el ajuste de multiposición correctamente para calcular la puntuación del once actual y evitar cambios por ruido (antes la mejora salía 0,5-1 pt inflada, ahora sale exacta).
- **Ofertas rechazadas corregidas**: un suplente sano en venta ahora se vende con oferta ≥ 90 %, evitando que el bot rechace pujas propias que superan su precio de venta.

## 🆕 Novedades v14.2.1 (2026-11-02)

- **Limpieza del ML**: eliminados `biwenger/models.py`, `biwenger/features.py`, `scripts/train_models.py`, `scripts/backfill_features.py` y sus tests; fuera `pandas`, `numpy`, `scikit-learn` y `joblib` de `requirements.txt`. El scorer no los usaba desde v14.2.0.
- **Etapa obsoleta eliminada**: `stage_process_own_sale_offers` (filtraba nuestras propias pujas, no ofertas de compradores; ya estaba fuera del flujo). Las ofertas por jugadores en venta las procesa `stage_received_offers`.
- **Registro**: el resumen de "Ofertas recibidas" usa el mismo filtro que la etapa real (antes ocultaba las de otros usuarios) y se quita una línea duplicada.
- **`X-Version` por defecto 632** (la que usa la API hoy).
- **Tests**: `test_ctx_defaults` ya no depende del `.env` local. 94 tests pasando.

## 🆕 Novedades v14.2.0 (2026-11-01)

- **Reglas reales de la liga**: se leen de la API el sistema de puntuación, capitán/ariete, multiposición, cupo y ventas simultáneas. Con capitán desactivado ya no se reenvía la alineación en cada pasada.
- **Multiposición**: el once se reparte en huecos con `altPositions` cuando la liga lo permite, con reintento en posición real si la API lo rechaza. Añadida la formación 3-6-1.
- **Scorer nuevo**: media regularizada por posición, forma ponderada, reparto casa/fuera real y rival de la jornada correcta para los 20 equipos. Backtest: +0,51 puntos por jornada (3 jornadas). Deja de usar los modelos ML, que nunca llegaron a estar entrenados.
- **Ventas por valor de fondo**: una duda puntual ya no pone en venta a un buen jugador. Se conserva el portero de reserva.
- **Compras por mejora real del once**, y salida del bloqueo 16/16 poniendo a la venta al peor suplente.
- **Robustez**: una escritura reservada para la alineación y fin del bloqueo indefinido por `unknown_state`. El estado ya no marca `dry_run` en pasadas reales.

## 🆕 Novedades v14.1.0 (2026-11-01)

> ⚠️ **Superado en v14.2.0:** el scorer ya **no** usa los modelos ML descritos aquí (nunca llegaron a entrenarse). `biwenger/models.py` y `scripts/train_models.py` quedan sin uso.

- **Modelos ML por posición**: Nuevo módulo `biwenger/models.py` con `ModelManager` para modelos `LinearRegression` + `IsotonicRegression` por posición (GK/DEF/MID/FWD). Entrenamiento vía `biwenger/scripts/train_models.py` usando feature store SQLite (`biwenger_features.db`).
- **Scorer mejorado**: `score_player()` ahora usa predicciones ML cuando hay modelos disponibles, con fallback silencioso a heurística legacy.
- **Umbrales optimizados**: `BUY_MARGIN=0.03` (era 0.05), `CUSHION_PCT=0.05` (era 0.08), `ACCEPT_MACHINE_MIN=0.90` (era 0.92), `MAX_SELLS=6` (era 4). Mayor agresividad en compras y desbloqueo de cupo.
- **Ventas de suplentes con alineación cerrada**: Si `SELL_BENCH_WHEN_LINEUP_READY=True` y la alineación tiene 11 titulares, se venden suplentes con score < 1.5 (era 2.0) sin esperar a que el partido esté lejos.
- **Validación en cuentas de prueba**: Nuevo script `biwenger/scripts/validate_strategy.py` para ejecutar dry-run completo en cuentas de prueba antes de aplicar cambios a la principal.
- **Dependencias ML**: `scikit-learn`, `joblib` añadidas a `requirements.txt` y `requirements-lock.txt`.

## 🆕 Novedades v14.0.1 (2026-10-26)

- **Fix capitán/ariete**: Campos `captain` y `striker` ahora se persisten correctamente en state.json. Se configuró `BIWENGER_CAPTAIN_KEY=captain` y `BIWENGER_STRIKER_KEY=striker` en `.env`.
- **Fix probe()**: Corregido conflicto de nombres entre módulo `api` y función `api()` que impedía ejecutar `--probe`.
- **Fix stage_lineup**: Ahora actualiza capitán/ariete incluso cuando la alineación no cambia (ganancia < 5%).
- **Filtrado de ofertas**: `stage_process_own_sale_offers` ahora filtra por `ctx.my_sale_ids` para evitar errores 403 procesando ofertas de jugadores no vendidos.
- **Snapshot de estado**: Nueva función `_log_current_state()` que imprime alineación, ventas activas, pujas y ofertas antes de procesar cada etapa.
- **MAX_WRITES aumentado**: De 8 a 15 writes por ejecución para permitir alineación completa + ofertas + ventas.

## 🆕 Novedades v14.0

- **Modularización completa**: `biwenger_daily.py` (1.787 líneas) dividido en paquete `biwenger/` con 8 módulos especializados (config, model, utils, api, writes, scoring, stages, cli) + `version.py`.
- **Tests**: 75 tests pasando (TDD obligatorio por módulo). Incluye tests de concurrencia y persistencia de estado incierto.
- **Versión centralizada**: `biwenger/version.py` es la única fuente de verdad. Cambiar `__version__` actualiza toda la aplicación.
- **Auditoría de seguridad**: independiente, con informe en `SECURITY_AUDIT.md`. Incluye manejo de HTTP 5xx, lock de instancia, estado incierto, y dependencias con hashes.
- **Entry point preservado**: `biwenger_daily.py` sigue siendo el entry point del cron, re-exportando todo desde `biwenger/`.
- **Compatibilidad total**: tests que parchean globals (`_CTX`, `_SESSION`, `api`) siguen funcionando vía accessors en runtime.

## 🆕 Novedades v13.5

- **Ofertas en ventas propias.** Nueva etapa `stage_process_own_sale_offers()` que procesa ofertas de compradores externos sobre jugadores que ya tenemos en venta. Antes se ignoraban, dejando dinero en la mesa y cupo bloqueado.
- **Mismos umbrales** que ofertas recibidas: ≥125% acepta directo, ≥110% acepta normal, ≥90% si el jugador está lesionado.
- **Recompute automático** tras aceptar: actualiza saldo, squad y alineación sin esperar a la siguiente corrida.

## 🆕 Novedades v13.4

- **Informe detallado de ejecución.** Al final de cada run el script imprime por stdout un informe completo: estado de cuenta, plantilla puntuada por posiciones (GK/DEF/MID/FWD), acciones (ofertas recibidas, ventas, compras, alineación), resumen (acciones/writes/peticiones) e incidencias. Diseñado para entrega directa por Telegram (el cron lo envía).
- **Cambio de alineación visible.** Cuando se cambia la alineación, el informe indica quién **sale** y quién **entra**.

---

## ✨ Características

| Módulo | Capacidad |
|--------|-----------|
| **Login** | Bearer token + sesión persistente con `requests.Session()` |
| **Alineación** | 7 formaciones evaluadas, scorer con p_start, localía, dificultad del rival |
| **Free Market** | Pujas dinámicas según competencia estimada (baja/media/alta) |
| **Ventas** | Venta automática de suplentes con score < 2.0 o lesionados, previa validación de reemplazo |
| **Desbloqueo de cupo** | Acepta ofertas de la máquina (≥90%) sobre suplentes en venta para liberar plantilla bloqueada (16/16) |
| **Ofertas recibidas** | Consulta `?status=waiting` · Acepta ≥110% mercado, ≥125% sin reemplazo, o si el jugador está lesionado ≥90% |
| **Capitán & Ariete** | Activables por variable de entorno, con scoring y selección automática |
| **Logs** | Doble salida: `biwenger_log.json` (estructurado) + `biwenger_log.txt` (legible) |
| **Cron** | Ejecución programable 2× al día con jitter aleatorio |
| **Safe modes** | Dry-run por defecto; `--live` para escribir; `--probe` (descubre campos API) |

---

## 🚀 Instalación

```bash
git clone https://github.com/HaaaZHaaaZ/biwenger-automation.git
cd biwenger-automation
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt   # solo para tests
cp .env.example .env
# Edita .env con tus credenciales
```

---

## ▶️ Uso

```bash
# Dry-run (por defecto): analiza y registra, NO escribe
python3 biwenger_daily.py

# Ejecución real (única forma de escribir)
python3 biwenger_daily.py --live

# Dry-run explícito
python3 biwenger_daily.py --dry-run

# Descubrir campos de capitán/ariete
python3 biwenger_daily.py --probe
```

**Códigos de salida:** `0` OK · `1` Error · `3` Credenciales faltantes · `5` X-Version obsoleta · `6` Rate limit

> ⚠️ Sin `--live` no se emite ninguna escritura, aunque `BIWENGER_DRY_RUN=false` en el entorno.

---

## ✅ Tests y verificación

```bash
# Ejecutar la suite completa
.venv/bin/python -m pytest -v

# Verificación de cierre (compilación + grep de escrituras + pytest)
./verify.sh; echo "exit=$?"
```

`verify.sh` devuelve exit code ≠ 0 si falla la compilación, el grep detecta escrituras fuera de `guarded_write`, o falla algún test. La salida completa queda en `VERIFY_OUTPUT.txt`.

**94 tests** cubren: seguridad (abort, read_only, dry_run, límites), timeouts, HTTP 429, concurrencia, persistencia de estado incierto, config, model, scoring, utils.

---

## 📚 Documentación detallada

- [Variables de entorno](docs/environment.md) — credenciales, estrategia de compra/venta, ofertas, alineación, saldo, técnicas.
- [Scorer y límites](docs/scoring.md) — fórmula de puntuación y límites del sistema (peticiones, sesiones, rate limit).
- [Tutorial Hermes Agent](docs/hermes-tutorial.md) — cómo orquestar este script con un agente de IA.

---

## 🏗️ Estructura del proyecto

```
biwenger-automation/
├── biwenger_daily.py      # Entry point (re-exporta desde biwenger/)
├── biwenger/              # Paquete modular
│   ├── __init__.py        # Re-exports
│   ├── version.py         # Única fuente de verdad de versión
│   ├── config.py          # Constantes y env helpers
│   ├── model.py           # Ctx, excepciones, globals
│   ├── utils.py           # Logging, headers, unknown state, lock
│   ├── api.py             # HTTP client + GET endpoints
│   ├── writes.py          # guarded_write + operaciones de escritura
│   ├── scoring.py         # Scoring, lineup, mercado
│   ├── stages.py          # 6 etapas del pipeline
│   ├── cli.py             # probe, save_outputs, run, main
│   └── scripts/validate_strategy.py  # Validación en cuentas de prueba
├── .env.example           # Plantilla de credenciales
├── .env                   # ⚠️ Tus credenciales (NO se sube)
├── .gitignore             # Archivos ignorados
├── requirements.txt       # Dependencias de ejecución
├── requirements-dev.txt   # Dependencias de test (pytest)
├── requirements-lock.txt  # Dependencias fijadas con hashes
├── verify.sh              # Verificación de cierre
├── README.md              # Documentación
├── SECURITY_AUDIT.md      # Auditoría de seguridad
├── CHANGELOG.md           # Historial de cambios
├── tests/                 # Suite pytest (94 tests)
│   ├── conftest.py
│   ├── test_abort.py
│   ├── test_config.py
│   ├── test_concurrency.py
│   ├── test_guarded.py
│   ├── test_model.py
│   ├── test_safety.py
│   ├── test_scoring.py
│   ├── test_utils.py
│   ├── test_write_modes.py
│   └── test_choose_captain_striker.py
└── docs/                  # Documentación detallada
    ├── environment.md
    ├── scoring.md
    └── hermes-tutorial.md
```

---

## 🔒 Seguridad operativa

- **Dry-run por defecto:** el bot no escribe nada salvo que se pase `--live`.
- **Lockfile de instancia única:** `BIWENGER_LOCKFILE_PATH` evita ejecuciones solapadas (flock no bloqueante; si hay otra viva, sale sin operar).
- **guarded_write:** todas las escrituras pasan por un único guard (`abort` → `read_only` → `dry_run` → `MAX_WRITES`).
- **Unknown state:** si una escritura da timeout, se crea `BIWENGER_UNKNOWN_STATE_PATH`; mientras exista, el bot opera en modo solo lectura hasta que el usuario lo borre a mano.
- **Presupuesto global de espera:** `BIWENGER_WAIT_BUDGET_SECONDS` (default 90s). Al agotarse, aborta la ejecución.
- **Retry-After > 60s:** no se reintenta ni se recorta; se aborta la operación y se registra.
- **Reintentos solo en GET:** las escrituras (POST/PUT/DELETE) no se reintentan tras error de red, para no duplicar ofertas/ventas.

- `.env` y `*.env` están en `.gitignore` — **nunca se suben credenciales al repositorio**
- Las credenciales se leen desde variables de entorno o archivo `.env` exclusivamente
- El script usa una sesión `requests.Session()` aislada

---

## 🔄 Automatización con cron

```bash
# Ejecutar 2 veces al día (9:00 y 21:00) en modo real
0 9,21 * * * cd /opt/data/biwenger-automation && source .venv/bin/activate && python3 biwenger_daily.py --live
```

> Sin `--live` el cron solo simularía. El flag es obligatorio para que el bot escriba.

---

## 🤖 Diseñado para agentes de IA

Este proyecto está pensado para ser **operado por un agente de IA**. El script es determinista y autónomo: lee el estado de la cuenta, decide y ejecuta (vender, comprar, alinear) sin preguntar, y registra cada acción en `biwenger_log.json` / `biwenger_log.txt`.

Principios: sin interacción humana, idempotente, límites estrictos (10 peticiones/sesión, 2 sesiones/día), modo seguro por defecto (dry-run, `--probe`), estado persistente y logs estructurados.

Ver [Tutorial Hermes Agent](docs/hermes-tutorial.md) para la guía completa de implementación.

---

## ⏳ Pendiente

Fuera del alcance de v13.3, documentado como deuda técnica:

- `log_action` en JSONL append con `RotatingFileHandler` (hoy: JSON + lock + escritura atómica).
- Reintento único o estado explícito `rate_limited` en `api()` para 429 en escrituras con `Retry-After ≤ 60s`.
- Registro de `unknown_outcome` ante 5xx o respuesta ilegible tras enviar una escritura.
**Resueltos en v14.2.1:**
- ✅ Código ML sin uso eliminado; `test_ctx_defaults` independiente del `.env` local; etapa obsoleta `stage_process_own_sale_offers` eliminada.

**Resueltos en v14.2.0:**
- ✅ `resolve_unknown_state`: la pasada de solo lectura resuelve el estado incierto y la siguiente vuelve a escribir (ya no hay que borrar el fichero a mano).

**Resueltos en v14.0:**
- ✅ Modularización completa (8 módulos + version.py)
- ✅ 75 tests pasando (incluye concurrencia y estado incierto)
- ✅ Auditoría de seguridad independiente (SECURITY_AUDIT.md)
- ✅ Versión centralizada (biwenger/version.py)
- ✅ Dependencias fijadas con hashes (requirements-lock.txt)
- ✅ Manejo de HTTP 5xx en escrituras (unknown_state + abort)

---

## 📝 Licencia

MIT — haz lo que quieras con el código, pero **no responsabilizamos de pérdidas en tu liga fantasy**.
