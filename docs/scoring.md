# Scorer y límites del sistema — Biwenger Auto-Trader

## Scorer (v14.2.0, corregido en v15.0.0)

```
base  = 0,7·media_temporada + 0,3·forma_reciente
base  = (partidos·base + 4·media_posición) / (partidos + 4)
score = base × local × rival × mult_estado × p_jugar^1,5
```

- **`fitness` llega con el partido más reciente primero** (`fitness[0]` = último). Pesos 3 · 2 · 1,5 · 1,2 · 1.
- **p_jugar**: últimos 5 partidos ponderados; las bajas no cuentan en contra (un `discarded` sí).
- **Rival**: `difficulty.rating` de la jornada objetivo, con sensibilidad por posición.
- **Valor de fondo** (`player_value`): base × p_jugar^1,5, sin estado ni rival. Decide las ventas.
- Los parámetros están en `biwenger/config.py`.

**Multiplicadores de estado:**

| Estado | Multiplicador |
|--------|:------------:|
| `ok` | 1.00 |
| `warned` | 0.85 |
| `doubt` | 0.55 |
| `injured/suspended/sanctioned/discarded` | 0.00 |

## Estrategia de mercado (v15.0.0)

Los puntos salen del once, y el once sale del valor de equipo: en la liga, los líderes tienen el doble de valor que nosotros. Por eso el mercado se decide con tres números por jugador:

| Número | Qué es | Para qué |
|--------|--------|----------|
| `score` | puntos esperados en la **próxima jornada** | alineación |
| `valor` | valor de fondo, sin rival ni estado | ventas y fichajes a medio plazo |
| `trend` | `priceIncrement / price` (variación diaria del precio) | ventas, desempates e inversión |

**Por qué la tendencia.** Histórico de precios de 75 jugadores (6.128 observaciones, 2026-11-10):

| Variación de hoy | Precio a 7 días (mediana) |
|------------------|:-------------------------:|
| baja más de 2 % | −11 % |
| baja 0,5–2 % | −7 % |
| estable (±0,5 %) | −1 % |
| sube 0,5–2 % | +5 % |
| sube 2–4 % | +12 % |
| sube más de 4 % | +40 % |

**Reglas:**

1. **Fichaje para el once**: `mejora = 0,4·mejora_próxima_jornada + 0,6·mejora_de_fondo`, simulando el once completo con y sin el jugador. Se puja si `mejora > 0,1` y `mejora + bonus_tendencia ≥ 0,30` (bonus = 10 × trend, tope ±0,30).
2. **Venta por precio**: suplente que no es titular ni en la próxima jornada ni a medio plazo (`Ctx.core_ids()`) y con `trend ≤ −0,5 %/día`. Respeta bloqueo de 7 días, portero de reserva, plantilla mínima (13) y el límite de ventas de la liga.
3. **Inversión**: tras las pujas del once, si quedan más de `INVEST_FREE_SLOTS` (1) huecos, una puja por el jugador libre con mayor `trend ≥ 2 %/día` y precio ≥ 300.000 €, sin pasar del 50 % del saldo disponible. Puja a ×1,04 (×1,10 si sube ≥4 %/día). Se vende por la regla 2 cuando el precio se da la vuelta.
4. **Saldo**: nunca se compromete más que `saldo − pujas abiertas − colchón`; con saldo negativo no se compra (empezar la jornada en negativo son 0 puntos).

## Límites del sistema

| Recurso | Límite |
|---------|--------|
| Peticiones por sesión | ~8 en una pasada normal |
| Sesiones por día | **2** (9:00 / 21:00 UTC) |
| Reintentos tras error | **1** |
| Timeout por petición | **30s** |
| Espera tras 429 | **4 horas** |
