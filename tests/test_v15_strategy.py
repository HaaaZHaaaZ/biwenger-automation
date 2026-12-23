"""v15: orden real de `fitness`, tendencia de precio, horizonte de los fichajes e inversión."""
import pytest

from biwenger import stages
from biwenger import config as cfg
from biwenger.scoring import estimate_p_start, player_value, price_trend, score_player
from tests.test_league_rules import _ctx, _p, _squad


@pytest.fixture(autouse=True)
def _quiet(monkeypatch):
    monkeypatch.setattr(stages, "log_action", lambda *a, **k: None)


def _market(pid, cp, **extra):
    return {"id": pid, "name": cp["name"], "position": cp["position"], "price": cp["price"],
            "status": cp["status"], "score": score_player(cp, None)[0], "p_start": 1.0,
            "team_id": cp["teamID"], "value": player_value(cp), "trend": price_trend(cp), **extra}


def test_fitness_llega_con_el_mas_reciente_primero():
    # Misma temporada; uno viene de jugar bien lo último y el otro lo más antiguo.
    en_forma = _p(3, 30, fit=[9, 8, 2, 1, 0])
    en_baja = _p(3, 30, fit=[0, 1, 2, 8, 9])
    assert score_player(en_forma, None)[0] > score_player(en_baja, None)[0]


def test_p_start_pondera_las_ultimas_convocatorias():
    vuelve_a_jugar = {"fitness": [5, 4, None, None, None]}
    deja_de_jugar = {"fitness": [None, None, None, 4, 5]}
    assert estimate_p_start(vuelve_a_jugar, 5) > 0.6 > estimate_p_start(deja_de_jugar, 5)
    # Una lesión no cuenta contra su titularidad; un descarte técnico sí.
    assert estimate_p_start({"fitness": ["injured", 5, 5, 5, 5]}, 5) == 1.0
    assert estimate_p_start({"fitness": ["discarded", 5, 5, 5, 5]}, 5) < 0.8


def test_descartado_no_puntua():
    assert score_player(_p(3, 40, status="discarded"), None)[0] == 0.0


def test_tendencia_de_precio():
    assert price_trend({"price": 2_000_000, "priceIncrement": 50_000}) == 0.025
    assert price_trend({"price": 0, "priceIncrement": 50_000}) == 0.0
    assert price_trend({}) == 0.0


def test_suplente_prescindible_que_pierde_valor_se_vende(monkeypatch):
    sells = []
    monkeypatch.setattr(stages, "sell_player", lambda *a: sells.append(a[1]) or (True, "ok", a[2]))
    cat = _squad()
    for cp in cat.values():
        cp["points"] = max(cp["points"], 35) if cp["position"] != 1 else cp["points"]
    c = _ctx(cat)
    bench = [i for i in c.squad_ids if i not in c.core_ids() and c.pool[i]["position"] != 1]
    assert bench, "el caso necesita un suplente de campo prescindible"
    falls, stable = bench[0], bench[1:]
    cat[str(falls)]["priceIncrement"] = -30_000          # -3 %/día
    c.recompute()
    assert c.pool[falls]["value"] >= cfg.SELL_SCORE_MIN, "no se vende por valor bajo sino por precio"
    c.free_market = []
    stages.stage_sell_bench(c)
    assert sells == [falls]
    assert not set(stable) & set(sells)


def test_titular_que_pierde_valor_no_se_vende(monkeypatch):
    sells = []
    monkeypatch.setattr(stages, "sell_player", lambda *a: sells.append(a[1]) or (True, "ok", a[2]))
    cat = _squad()
    c = _ctx(cat)
    for pid in c.core_ids():
        cat[str(pid)]["priceIncrement"] = -50_000
    c.recompute()
    c.free_market = []
    stages.stage_sell_bench(c)
    assert not set(sells) & c.core_ids()


def test_oferta_por_suplente_en_venta_por_precio_se_acepta(monkeypatch):
    answers = []
    monkeypatch.setattr(stages, "answer_offer", lambda ctx, oid, st: answers.append((oid, st)) or (True, "ok"))
    c = _ctx(_squad())
    pid = next(i for i in c.squad_ids if i not in c.core_ids() and c.pool[i]["position"] != 1)
    c.my_sale_ids = {pid}
    c.offers = [{"id": 9, "status": "waiting", "amount": 960_000, "type": "purchase",
                 "to": {"id": 2}, "from": None, "requestedPlayers": [pid]}]
    stages.stage_received_offers(c)
    assert answers == [(9, "accepted")]


def _buy_ctx(monkeypatch, extra):
    bids = []
    monkeypatch.setattr(stages, "create_purchase_offer",
                        lambda ctx, pid, amount: bids.append((pid, amount)) or (True, 1000 + pid, "waiting"))
    cat = _squad()
    squad = [int(k) for k in cat if k not in ("17", "15", "14")]   # 14 jugadores: quedan 2 huecos
    cat.update(extra)
    c = _ctx(cat, squad=squad)
    c.free_market = [_market(int(k), cp) for k, cp in extra.items()]
    return c, bids


def test_fichaje_se_mide_a_medio_plazo_no_solo_por_la_proxima_jornada(monkeypatch):
    # Muy buen centrocampista, pero en duda esta jornada: la v14 lo descartaba por "no ok";
    # sano y con rival difícil debe seguir entrando por su valor de fondo.
    crack = _p(3, 80, "Crack", team=9)
    c, bids = _buy_ctx(monkeypatch, {"99": crack})
    c.diff_map, c.games_map = {9: 100}, {9: {"rival": "X", "cond": "fuera"}}
    c.recompute()
    c.free_market = [_market(99, crack)]
    stages.stage_buy(c)
    assert [b[0] for b in bids] == [99]


def test_inversion_compra_al_que_sube_si_sobra_hueco_y_saldo(monkeypatch):
    sube = _p(4, 2, "Sube", price=1_000_000)
    sube["priceIncrement"] = 30_000        # +3 %/día, no mejora el once
    plano = _p(4, 2, "Plano", price=1_000_000)
    c, bids = _buy_ctx(monkeypatch, {"98": sube, "97": plano})
    stages.stage_buy(c)
    assert [b[0] for b in bids] == [98]
    assert any(a["type"] == "invest_offer_created" for a in c.actions)


def test_inversion_respeta_hueco_libre_y_saldo(monkeypatch):
    sube = _p(4, 2, "Sube", price=1_000_000)
    sube["priceIncrement"] = 30_000
    c, bids = _buy_ctx(monkeypatch, {"98": sube})
    c.squad_ids = c.squad_ids + [15]       # 15 de 16: el último hueco se guarda para el once
    c.recompute()
    stages.stage_buy(c)
    assert bids == []
    c, bids = _buy_ctx(monkeypatch, {"98": sube})
    c.balance = 1_500_000                  # la puja pasaría del 50 % del disponible
    stages.stage_buy(c)
    assert bids == []


def test_inversion_desactivable(monkeypatch):
    monkeypatch.setattr(cfg, "INVEST", False)
    sube = _p(4, 2, "Sube", price=1_000_000)
    sube["priceIncrement"] = 30_000
    c, bids = _buy_ctx(monkeypatch, {"98": sube})
    stages.stage_buy(c)
    assert bids == []


def test_ventas_sin_limite_de_liga():
    c = _ctx(_squad())
    for unlimited in (0, -1):
        c.max_user_sales = unlimited
        assert stages._sales_slots(c) is None
    c.max_user_sales, c.my_sale_ids = 5, {1, 2}
    assert stages._sales_slots(c) == 3


def test_fichaje_sin_saldo_queda_registrado(monkeypatch):
    crack = _p(3, 80, "Crack", price=4_000_000)
    c, bids = _buy_ctx(monkeypatch, {"99": crack})
    c.balance = 4_100_000                   # alcanza el precio, no la puja con colchón
    stages.stage_buy(c)
    assert bids == []
    assert [a["type"] for a in c.actions] == ["buy_skipped_funds"]


def test_env_del_proceso_distinto_al_dotenv_se_detecta(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("BIWENGER_X_PCT=0.05\nBIWENGER_X_PASSWORD=abc\nBIWENGER_X_NEW=1\n")
    monkeypatch.setenv("BIWENGER_X_PCT", "0.08")
    monkeypatch.setenv("BIWENGER_X_PASSWORD", "otra")
    monkeypatch.delenv("BIWENGER_X_NEW", raising=False)
    monkeypatch.setattr(cfg, "ENV_CONFLICTS", {})
    cfg._load_dotenv(str(env))
    assert cfg.ENV_CONFLICTS == {"BIWENGER_X_PCT": ("0.08", "0.05")}   # nunca secretos
    import os
    assert os.environ["BIWENGER_X_NEW"] == "1"
    monkeypatch.delenv("BIWENGER_X_NEW")


def test_oferta_por_suplente_listado_para_liberar_cupo_se_acepta(monkeypatch):
    """Aunque sea del núcleo a medio plazo: si está en venta y no es titular, se vende."""
    answers = []
    monkeypatch.setattr(stages, "answer_offer", lambda ctx, oid, st: answers.append((oid, st)) or (True, "ok"))
    c = _ctx(_squad())
    pid = next(i for i in c.core_ids() if i not in c.opt_ids and c.pool[i]["position"] != 1) \
        if any(i not in c.opt_ids for i in c.core_ids()) else \
        next(i for i in c.squad_ids if i not in c.opt_ids and c.pool[i]["position"] != 1)
    monkeypatch.setattr(stages, "_is_surplus", lambda ctx, e: False)
    monkeypatch.setattr(type(c), "core_ids", lambda self: set(self.squad_ids))   # del núcleo
    c.my_sale_ids = {pid}
    price = c.catalog[str(pid)]["price"]
    c.offers = [{"id": 7, "status": "waiting", "amount": int(price * 0.94), "type": "purchase",
                 "to": {"id": 2}, "from": {"id": 99}, "requestedPlayers": [pid]}]
    stages.stage_received_offers(c)
    assert answers == [(7, "accepted")]


def test_alineacion_actual_puntua_por_hueco(monkeypatch):
    """Misma alineación que la óptima con multiposición: la mejora debe ser 0, no +0,5/+1."""
    c = _ctx(_squad())
    c.lineup_ids = list(c.opt_ids)
    c.lineup_info = {"type": c.opt_type}
    det = c.opt_detail
    assert stages._current_lineup_total(c, c.opt_type) == pytest.approx(det["total"], abs=1e-3)


@pytest.mark.parametrize("value,p_start,buys", [(4.2, 1.0, True), (1.0, 1.0, False), (4.2, 0.4, False)])
def test_inversion_solo_apura_saldo_y_ultimo_hueco_si_ademas_es_bueno(monkeypatch, value, p_start, buys):
    sube = _p(4, 2, "Sube", price=4_280_000)
    sube["priceIncrement"] = 110_000
    c, bids = _buy_ctx(monkeypatch, {"98": sube})
    c.free_market[0].update(value=value, p_start=p_start, trend=0.026)
    cap = lambda bid, price: bid
    stages._invest(c, 15, 16, 5_940_000, cap)      # 15 de 16 y puja del 75 % del disponible
    assert bool(bids) is buys
    bids.clear()
    stages._invest(c, 16, 16, 5_940_000, cap)      # sin hueco, nunca
    stages._invest(c, 15, 16, 4_500_000, cap)      # por encima del 90 %, tampoco
    assert bids == []
