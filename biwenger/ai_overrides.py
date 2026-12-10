"""Ajustes de la revisión IA (Claude): noticias de lesiones, rotaciones y alineaciones probables.

Archivo JSON (BIWENGER_AI_OVERRIDES, por defecto <DATA_DIR>/ai_overrides.json):
  {"generated_at": "2026-12-10T08:00:00Z",
   "players": {"<id>": {"name": "X", "factor": 0.0-1.3, "no_buy": true, "reason": "..."}}}

- `factor` multiplica solo los puntos esperados de la PRÓXIMA jornada (alineación y fichajes).
  No toca el valor de fondo, así que nunca dispara ventas por sí solo.
- `no_buy` saca al jugador de los candidatos del mercado.
- Caduca a las MAX_AGE_H horas: con un archivo viejo el bot juega solo con sus reglas.
"""
import json
import os
from datetime import datetime, timezone

MAX_AGE_H = 14
FACTOR_MIN, FACTOR_MAX = 0.0, 1.3


def _path():
    import biwenger.config as cfg
    return os.environ.get("BIWENGER_AI_OVERRIDES") or os.path.join(cfg.DATA_DIR, "ai_overrides.json")


def load(now=None):
    """Devuelve (players, aviso). players = {pid:int -> dict}; vacío si no hay archivo válido."""
    p = _path()
    if not os.path.exists(p):
        return {}, None
    try:
        data = json.load(open(p, encoding="utf-8"))
        gen = datetime.fromisoformat(str(data["generated_at"]).replace("Z", "+00:00"))
        if gen.tzinfo is None:
            gen = gen.replace(tzinfo=timezone.utc)
        age = ((now or datetime.now(timezone.utc)) - gen).total_seconds() / 3600
        if age > MAX_AGE_H or age < -1:
            return {}, f"revisión IA caducada ({age:.0f} h): se ignora"
        out = {}
        for k, v in (data.get("players") or {}).items():
            f = float(v.get("factor", 1.0))
            out[int(k)] = {**v, "factor": min(max(f, FACTOR_MIN), FACTOR_MAX),
                           "no_buy": bool(v.get("no_buy", False))}
        return out, None
    except Exception as e:  # un archivo roto nunca debe parar el bot
        return {}, f"revisión IA ilegible ({type(e).__name__}): se ignora"


def apply(catalog, players):
    """Marca el catálogo con los ajustes. Devuelve las líneas para el informe."""
    lines = []
    for pid, o in players.items():
        cp = catalog.get(str(pid))
        if not cp:
            continue
        cp["_ai_factor"] = o["factor"]
        cp["_ai_no_buy"] = o["no_buy"]
        tag = []
        if o["factor"] != 1.0:
            tag.append(f"×{o['factor']:.2f}")
        if o["no_buy"]:
            tag.append("no fichar")
        lines.append(f"{cp.get('name', pid)} ({', '.join(tag) or 'sin cambio'}): {o.get('reason', '')}".strip())
    return lines
