# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/); versiones [SemVer](https://semver.org/lang/es/).

## [15.2.0] - 2026-12-23

### Cambiado
- **Inversión con calidad.** Un jugador que sube ≥ 2 %/día y además tiene valor ≥ 3,8 y es titular puede usar hasta el 90 % del disponible y el último hueco (`INVEST_GOOD_VALUE`, `INVEST_GOOD_PCT`). El resto mantiene los límites de antes (50 % y un hueco libre).

## [15.1.1] - 2026-12-23

### Arreglado
- **Multiposición de pago.** Alinear a alguien fuera de su posición cuesta 2 créditos Biwenger. Con 0 créditos, Biwenger rechazó 10 alineaciones (16–21 dic); el bot guardaba la alternativa, pero seguía valorando once, ventas y fichajes con una ventaja que no podía usar y reenviaba la misma alineación. Ahora la multiposición está desactivada salvo `BIWENGER_SPEND_CREDITS=true`.

## [15.1.0] - 2026-12-10

### Añadido
- **Revisión IA antes de cada ejecución** (`biwenger/ai_overrides.py`). Claude busca noticias de las últimas 48 h (lesiones, sanciones, rotaciones, alineaciones probables) sobre la plantilla y los mejores del mercado y deja un `ai_overrides.json`: `factor` (0–1,3) sobre los puntos de la próxima jornada y `no_buy`. No toca el valor de fondo, así que nunca provoca ventas por sí solo; caduca a las 14 h y un archivo roto se ignora. El informe lista los ajustes aplicados.
- `BIWENGER_DUMP_PLAYERS`: vuelca plantilla y mercado (rival, estado, puntos esperados) para la revisión.

### Cambiado
- La ejecución programada pasa de Hermes a Claude (contenedor `biwenger-cron`, 09:00 y 19:00 hora de Madrid).

## [15.0.1] - 2026-12-10

Revisión de las ejecuciones del 10-nov al 9-dic (58 pasadas, sin errores de API).

### Arreglado
- **Mejora de alineación inflada.** La alineación actual se puntuaba sin el ajuste de multiposición (defensa de medio +0,5) y la óptima con él: la mejora salía 0,5–1 pt (≈1–2 %) más alta. Con un umbral del 0,5 %, el bot cambiaba la alineación por ruido y el informe decía "ya era óptima (+2,1 %)". Ahora ambas se puntúan por hueco.
- **Ofertas rechazadas por un suplente que el propio bot puso en venta.** El bot listó a Belocian para liberar cupo (2-dic) y luego rechazó ofertas del 94–103 % porque no era "prescindible" (una de ellas por encima de su precio de venta). Un suplente sano ya en venta se vende con oferta ≥ 90 %; se sigue protegiendo al buen jugador fuera del once por una duda.

## [15.0.0] - 2026-11-10

Revisión de la estrategia con datos reales de la liga (9.º de 10; los líderes doblan el valor de equipo).

### Arreglado
- **`fitness` se leía al revés.** La API lo da con el partido más reciente primero (comprobado: `fitness[0]` de cada once suma los puntos reales de la jornada de los 10 equipos de la liga). La forma reciente y la probabilidad de jugar daban el triple de peso al partido más antiguo. Error de la probabilidad de jugar (Brier) 0,130 → 0,115 sobre 455 jugadores.
- **Bloqueo tras comprar: 7 días, no 24 h.** Se usa `owner.lockedUntil` de la API; antes se intentaban ventas que la API rechazaba con 403 ("Debes esperar N días").
- Estado `discarded` (descartado por el entrenador): puntúa 0 y cuenta como "no jugó".
- Los entrenadores del catálogo (posición 5) ya no entran como candidatos de compra.
- `marketMaxUserSales = -1` (sin límite) se leía como "0 huecos de venta": en esas ligas el bot no vendía nunca.
- **Configuración pisada en silencio.** El cron heredaba `BIWENGER_CUSHION_PCT=0.08` del `.env` global del agente (el del proyecto decía 0.05): colchón de 3,57 M€ con 5,59 M€ de saldo, y el 2026-11-10 se dejó pasar un fichaje de +1,39 pts/jornada sin dejar rastro. Ahora cada ejecución imprime la estrategia efectiva y avisa (consola e informe) de cada variable del entorno que pisa a `biwenger/.env`.
- Un fichaje que no se puja por falta de saldo disponible queda en el log (`buy_skipped_funds`) y en el informe; antes el informe decía "sin cupo o sin mejoras".

### Añadido
- **Tendencia de precio** (`priceIncrement / price`). Medido con el histórico de 75 jugadores: quien sube >2 %/día vale de mediana +12 % a los 7 días (+40 % si sube >4 %); quien baja >0,5 %/día, −7 %.
  - Venta de suplentes prescindibles (no titulares ni ahora ni a medio plazo) cuyo precio baja ≥0,5 %/día.
  - Desempate de fichajes: +0,10 pts por cada +1 %/día (tope ±0,30).
  - **Inversión**: con hueco de sobra (se guarda 1 para el once) y saldo disponible, una puja por ejecución por el jugador libre que más sube (≥2 %/día, máx. 50 % del disponible). Se vende solo cuando el precio se da la vuelta. `BIWENGER_INVEST=false` lo desactiva.
- **Fichajes a medio plazo**: la mejora del once mezcla la próxima jornada (40 %) y el valor de fondo (60 %); un fichaje se conserva varias jornadas.
- Aviso en el informe cuando quedan ≤12,5 h para el cierre de la jornada.
- Tests de la estrategia nueva (`tests/test_v15_strategy.py`).
- `docs/operacion-cron.md`: guía de operación para el agente que lanza el cron.

### Cambiado
- Colchón de saldo por defecto 1 % del valor de equipo (mínimo 500.000 €); antes 5 %. La liga no tiene salarios.
- Plantilla mínima por ventas 13 (antes 12).

## [14.2.1] - 2026-11-02

### Arreglado
- El resumen de "Ofertas recibidas" del registro usa el mismo filtro que `stage_received_offers` (antes ocultaba ofertas de otros usuarios); eliminada una línea duplicada de pujas propias.
- `tests/conftest.py` fija `BIWENGER_DRY_RUN=true`: `test_ctx_defaults` ya no falla según el `.env` local.

### Cambiado
- `X-Version` por defecto 632 (antes 631; la API actual usa 632).

### Eliminado
- Código ML sin uso: `biwenger/models.py`, `biwenger/features.py`, `biwenger/scripts/train_models.py`, `scripts/backfill_features.py`, `tests/test_models.py`, `tests/test_features.py` y el test de scoring con modelos.
- Dependencias `pandas`, `numpy`, `scikit-learn` y `joblib` de `requirements.txt`.
- `stage_process_own_sale_offers` y sus tests: filtraba nuestras propias pujas, no ofertas de compradores, y ya estaba fuera del flujo desde 14.2.0.

## [14.2.0] - 2026-11-02

### Añadido
- Lectura de las reglas reales de la liga desde la API: sistema de puntuación, capitán/ariete, multiposición, cupo y ventas simultáneas.
- Multiposición: el once se reparte en huecos con `altPositions` cuando la liga lo permite, con reintento en posición real si la API lo rechaza.
- Formación 3-6-1.
- Tests de reglas de liga (`tests/test_league_rules.py`).

### Cambiado
- Scorer nuevo: media regularizada por posición, forma ponderada, reparto casa/fuera real y rival de la jornada correcta para los 20 equipos (backtest: +0,51 pts/jornada en 3 jornadas).
- Ventas por valor de fondo: una duda puntual ya no pone en venta a un buen jugador; se conserva el portero de reserva.
- Compras por mejora real del once (mínimo +0,30 pts/jornada); con el cupo lleno se pone a la venta al peor suplente.
- Ofertas recibidas: se procesa primero la mejor.
- Se reserva siempre una escritura para la alineación.
- Con capitán/ariete desactivados en la liga ya no se reenvía la alineación en cada pasada.

### Arreglado
- El estado incierto (`unknown_state`) se resuelve en la pasada de solo lectura; ya no bloquea indefinidamente.
- `dry_run` ya no se marca en las pasadas reales.
- Se respeta `BIWENGER_LEAGUE_ID`.

### Eliminado
- El scorer deja de usar los modelos ML (nunca llegaron a estar entrenados).

## [14.1.0] - 2026-11-01

### Añadido
- Módulo `biwenger/models.py` (modelos por posición) y `scripts/train_models.py` — sin uso desde 14.2.0.
- Script `biwenger/scripts/validate_strategy.py` para validar en cuentas de prueba.

### Cambiado
- Umbrales: `BUY_MARGIN=0.03`, `CUSHION_PCT=0.05`, `ACCEPT_MACHINE_MIN=0.90`, `MAX_SELLS=6`.
- Venta de suplentes con alineación cerrada (score < 1.5).

Versiones anteriores: ver la sección "Novedades" del README.
