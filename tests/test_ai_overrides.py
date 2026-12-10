import json
from datetime import datetime, timedelta, timezone

from biwenger import ai_overrides
from biwenger.scoring import score_player, player_value

CP = {"id": 1, "name": "X", "position": 3, "status": "ok", "points": 60, "playedHome": 6,
      "playedAway": 6, "fitness": [6, 5, 7, 4, 8], "price": 5_000_000, "teamID": 1}


def _write(tmp_path, monkeypatch, gen, players):
    p = tmp_path / "ai.json"
    p.write_text(json.dumps({"generated_at": gen, "players": players}))
    monkeypatch.setenv("BIWENGER_AI_OVERRIDES", str(p))


def test_factor_baja_la_proxima_jornada_pero_no_el_valor(tmp_path, monkeypatch):
    _write(tmp_path, monkeypatch, datetime.now(timezone.utc).isoformat(),
           {"1": {"factor": 0, "reason": "lesión de última hora"}})
    players, warn = ai_overrides.load()
    assert warn is None
    cp = dict(CP); base = score_player(cp, None)[0]; val = player_value(cp)
    notes = ai_overrides.apply({"1": cp}, players)
    assert base > 0 and score_player(cp, None)[0] == 0
    assert player_value(cp) == val
    assert "lesión" in notes[0]


def test_factor_se_limita(tmp_path, monkeypatch):
    _write(tmp_path, monkeypatch, datetime.now(timezone.utc).isoformat(), {"1": {"factor": 5}})
    assert ai_overrides.load()[0][1]["factor"] == ai_overrides.FACTOR_MAX


def test_archivo_caducado_o_roto_se_ignora(tmp_path, monkeypatch):
    old = (datetime.now(timezone.utc) - timedelta(hours=20)).isoformat()
    _write(tmp_path, monkeypatch, old, {"1": {"factor": 0}})
    players, warn = ai_overrides.load()
    assert players == {} and "caducada" in warn
    (tmp_path / "ai.json").write_text("{roto")
    players, warn = ai_overrides.load()
    assert players == {} and "ilegible" in warn


def test_sin_archivo_no_pasa_nada(tmp_path, monkeypatch):
    monkeypatch.setenv("BIWENGER_AI_OVERRIDES", str(tmp_path / "no.json"))
    assert ai_overrides.load() == ({}, None)
