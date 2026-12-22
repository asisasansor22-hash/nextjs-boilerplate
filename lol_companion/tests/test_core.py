import json
import random
import ssl
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import fake_ddragon
import pytest

from analysis.cooldown import CooldownTimer, effective_cooldown
from analysis.cs_analysis import CsTracker, cs_per_minute, farm_feedback
from analysis.last_hit import LEVELS, LastHitGame
from analysis.match_analysis import format_time, summarize
from database.storage import Storage
from services import counter_service, knowledge
from services.build_service import BuildService, archetype, profile_team
from services.champion_data import DataUnavailable, parse_item_stats
from services.demo import DemoSource
from services.live_client import GameLoading, GameNotRunning, LiveClient, parse_snapshot


@pytest.fixture
def dragon(tmp_path, monkeypatch):
    return fake_ddragon.load(tmp_path / "dd", monkeypatch)


@pytest.fixture
def data(dragon):
    return dragon.sync()


# --- canlı veri ---

def test_parse_and_summary():
    snap = parse_snapshot(DemoSource().fetch())
    assert snap.me.champion_key == "Ahri" and snap.me.cs == 54
    assert len(snap.allies) == 4 and len(snap.enemies) == 5
    assert snap.me.spells == ("SummonerFlash", "SummonerDot")
    summary = summarize(snap)
    assert summary.lane_opponent.champion_key == "Zed"
    assert summary.kill_participation == pytest.approx(7 / 9)
    assert summary.objectives["Ejder"] == (1, 0) and summary.objectives["Kule"] == (1, 0)


@pytest.mark.parametrize("payload", [
    None, [], {}, {"activePlayer": {"error": "Spectator mode"}, "allPlayers": []},
    {"activePlayer": {"riotId": "A#1"}, "allPlayers": [{"riotId": "B#1"}]}])
def test_incomplete_payload_is_loading(payload):
    with pytest.raises(GameLoading):
        parse_snapshot(payload)


def test_missing_fields_do_not_crash():
    snap = parse_snapshot({"activePlayer": {"summonerName": "A"}, "allPlayers": [
        {"summonerName": "A", "team": "ORDER", "scores": None, "items": None, "position": "NONE"}]})
    summary = summarize(snap)
    assert (summary.cs, summary.kill_participation, summary.lane_opponent) == (0, None, None)


def test_exact_riot_id_wins_over_same_game_name():
    snap = parse_snapshot({"activePlayer": {"riotId": "A#2", "riotIdGameName": "A"}, "allPlayers": [
        {"riotId": "A#1", "riotIdGameName": "A", "championName": "X"},
        {"riotId": "A#2", "riotIdGameName": "A", "championName": "Y"}]})
    assert snap.me.champion_name == "Y"


def test_live_client_against_self_signed_https(tmp_path):
    """Oyunun yaptığı gibi kendinden imzalı sertifikayla gerçek HTTPS isteği."""
    cert, key = tmp_path / "c.pem", tmp_path / "k.pem"
    try:
        subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", str(key),
                        "-out", str(cert), "-days", "1", "-subj", "/CN=test"],
                       check=True, capture_output=True)
    except (OSError, subprocess.CalledProcessError):
        pytest.skip("openssl yok")
    replies = [(404, {"errorCode": "RESOURCE_NOT_FOUND"}), (200, DemoSource().fetch())]

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            code, body = replies.pop(0)
            self.send_response(code if self.path == "/liveclientdata/allgamedata" else 500)
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())

        def log_message(self, *args):
            pass

    server = HTTPServer(("127.0.0.1", 0), Handler)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key)
    server.socket = context.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    client = LiveClient(f"https://127.0.0.1:{server.server_port}/liveclientdata")
    with pytest.raises(GameLoading):
        client.fetch()
    assert parse_snapshot(client.fetch()).me.cs == 54
    server.shutdown()
    server.server_close()
    with pytest.raises(GameNotRunning):
        client.fetch()


# --- CS, sayaç, veritabanı ---

def test_cs_tracker():
    tracker = CsTracker([(55, 3), (115, 10), (175, 18), (300, 30)])
    # 4. ve 5. dakika arasında örnek yok: uydurulmaz.
    assert tracker.per_minute() == [3, 7, 8, None, None]
    assert CsTracker([(400, 40)]).per_minute() == [None] * 6
    assert cs_per_minute(70, 600) == 7 and cs_per_minute(5, 0) == 0
    assert "10 CS geri" in farm_feedback(60, 600, 7)
    assert format_time(605.9) == "10:05"


def test_cooldown():
    now = [0.0]
    timer = CooldownTimer(lambda: now[0])
    assert effective_cooldown(10, 100) == 5
    assert not timer.running and not timer.just_ready
    timer.start(4)
    now[0] = 1
    assert timer.remaining == 3 and timer.fraction == 0.75
    now[0] = 4.5
    assert timer.just_ready and not timer.running
    now[0] = 10
    assert not timer.active


def test_storage_resume_and_result(tmp_path):
    db = Storage(tmp_path / "a.db")
    db.set_setting("geometry", [1, 2, 3, 4])
    assert db.get_setting("geometry") == [1, 2, 3, 4] and db.get_setting("yok", 5) == 5
    first = db.open_match("A#1", "Ahri", "MIDDLE", "CLASSIC", 100, now=10_000)
    db.record(first, 600, 60, 500, 9, 1, 2, 3)
    assert db.open_match("A#1", "Ahri", "MIDDLE", "CLASSIC", 700, now=10_610) == first
    db.record(first, 1500, 200, 0, 15, 5, 2, 3, "Win")
    assert db.open_match("A#1", "Ahri", "MIDDLE", "CLASSIC", 5, now=11_600) != first
    assert db.samples(first) == [(600, 60), (1500, 200)]
    assert db.recent_matches()[0]["result"] == "Win"


# --- Data Dragon ---

def test_offline_uses_cache_then_fails(dragon, tmp_path, monkeypatch):
    dragon.sync()

    def offline(_self, _path):
        raise OSError("ağ yok")

    monkeypatch.setattr(type(dragon), "_download", offline)
    cached = dragon.sync()
    assert cached.from_cache and cached.version == fake_ddragon.VERSION
    with pytest.raises(DataUnavailable):
        type(dragon)(tmp_path / "bos").sync()


def test_lookup_and_paths(data, dragon):
    assert data.find_champion("monkeyking").id == "MonkeyKing"
    assert data.find_champion("Yok") is None
    with pytest.raises(ValueError):
        dragon.image(data.version, "item", "../../x.png")


def test_item_stat_parsing():
    text = ("<mainText><stats><attention>80</attention> Attack Damage<br><attention>12%</attention> "
            "Magic Penetration<br><attention>18</attention> Lethality</stats></mainText>")
    assert parse_item_stats(text, {}) == {"ad": 80, "mpenpct": 12, "lethality": 18}
    assert parse_item_stats("", {"FlatArmorMod": 40})["armor"] == 40


# --- öneriler ---

def test_every_champion_and_role_gets_consistent_build(data):
    service = BuildService(data)
    everyone = list(data.champions.values())
    for champ in everyone:
        for role in ("TOP", "JUNGLE", "MIDDLE", "BOTTOM", "UTILITY", ""):
            build = service.recommend(champ, role, everyone[:5])
            picks = (*build.core, *build.later)
            assert len(build.core) == 3 and len({i.id for i in picks}) == len(picks)
            assert not {226655, 3190, 3057} & {i.id for i in picks}
            assert sum(3057 in i.components for i in picks) <= 1
            page = build.runes
            assert len(page.primary_runes) == 3 and len(page.secondary_runes) == 2
            assert not set(page.primary_runes) & set(page.secondary_runes)


def test_situational_reacts_to_enemy(data):
    service, c = BuildService(data), data.champions
    titles = {a.title: a for a in service.recommend(
        c["Ahri"], "MIDDLE", [c["Zed"], c["Garen"], c["Soraka"], c["Ornn"]]).situational}
    assert [i.id for i in titles["İyileşme azaltma"].items] == [3165]
    assert 3135 in {i.id for i in titles["Direnç delme"].items}
    assert 3157 in {i.id for i in titles["Zırh"].items}
    assert service.recommend(c["Ahri"], "MIDDLE").situational == ()
    # Hasar türü uymayan eşya önerilmez.
    antiheal = {name: [i.id for a in service.recommend(c[name], "", [c["Soraka"]]).situational
                       if a.title == "İyileşme azaltma" for i in a.items]
                for name in ("Ornn", "Jinx", "Ahri")}
    assert antiheal == {"Ornn": [3075], "Jinx": [3033], "Ahri": [3165]}


def test_rune_rules_reference_valid_rows(data):
    """Kural tablosundaki rün adları doğru satırda ve ikincil iki rün farklı satırda olmalı."""
    for arche, (tree, keys, rows, second, second_keys) in knowledge.RUNE_PAGES.items():
        slots = [{r.key for r in slot} for slot in data.runes[tree].slots]
        for wanted, available in zip((keys, *rows), slots):
            assert set(wanted.split()) & available, (arche, wanted)
        found = [i for k in second_keys.split()
                 for i, slot in enumerate(data.runes[second].slots) if k in {r.key for r in slot}]
        assert len(set(found)) == 2, arche


def test_every_archetype_has_rules():
    names = set(knowledge.ARCHETYPE_LABELS)
    for table in (knowledge.STAT_WEIGHTS, knowledge.SIGNATURE_ITEMS, knowledge.BOOTS,
                  knowledge.STARTERS, knowledge.RUNE_PAGES):
        assert set(table) == names
    assert set(knowledge.ARCHETYPE_OVERRIDES.values()) <= names


def test_counter_is_antisymmetric(data):
    service, c = BuildService(data), data.champions
    for a in c.values():
        for b in c.values():
            assert counter_service.analyze(service, a, b).score == -counter_service.analyze(
                service, b, a).score
    assert archetype(c["Jinx"]) == "marksman_crit"
    assert profile_team([]).size == 0


def _play(level, attack):
    game = LastHitGame(level, 60, random.Random(1))
    for _ in range(20_000):
        if game.finished:
            return game
        game.advance(0.02)
        if attack:
            target = next((i for i, m in enumerate(game.minions) if game.killable(m)), None)
            if target is not None:
                game.attack(target)
    raise AssertionError("oyun bitmedi")


def test_last_hit_game(tmp_path):
    for level in LEVELS:
        good, idle = _play(level, True), _play(level, False)
        assert good.hits + good.missed == idle.missed == 30
        assert good.accuracy > 0.8 and idle.accuracy == 0 and idle.average_reaction is None
    assert [_play(level, False).show_marks for level in LEVELS] == [True, False, False]

    game = LastHitGame(LEVELS[0], 60, random.Random(1))
    before = game.minions[0].hp
    assert not game.attack(0) and game.minions[0].hp == before - 60 and game.early == 1
    assert not game.attack(1) and game.early == 1  # bekleme süresi dolmadan vurulmaz

    db = Storage(tmp_path / "t.db")
    assert db.best_training("Kolay") is None
    db.add_training("Kolay", 0.5, None)
    db.add_training("Kolay", 0.8, 0.4)
    assert db.best_training("Kolay") == 0.8
