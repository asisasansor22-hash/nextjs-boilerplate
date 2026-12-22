"""Canlı görüntüden türetilen maç özeti. Buradaki her değer canlı veriden hesaplanır."""

from __future__ import annotations

import re
from dataclasses import dataclass

from analysis.cs_analysis import cs_per_minute
from services.live_client import Player, Snapshot


@dataclass(frozen=True)
class MatchSummary:
    kda_text: str
    kda_ratio: float
    cs: int
    cs_per_min: float
    team_kills: int
    enemy_kills: int
    kill_participation: float | None
    lane_opponent: Player | None
    objectives: dict[str, tuple[int, int]]  # ad -> (biz, rakip)


def format_time(seconds: float) -> str:
    minutes, secs = divmod(int(max(0, seconds)), 60)
    return f"{minutes:02d}:{secs:02d}"


def find_lane_opponent(snap: Snapshot) -> Player | None:
    if not snap.me.position:
        return None
    return next((p for p in snap.enemies if p.position == snap.me.position), None)


def _objectives(snap: Snapshot) -> dict[str, tuple[int, int]]:
    teams: dict[str, str] = {}
    for player in [snap.me, *snap.allies, *snap.enemies]:
        for alias in player.aliases:
            teams[alias] = player.team
    labels = {"DragonKill": "Ejder", "BaronKill": "Baron", "HeraldKill": "Alamet"}
    counts = {name: [0, 0] for name in ("Kule", *labels.values())}
    for event in snap.events:
        kind = event.get("EventName")
        if kind in labels:
            team = teams.get(str(event.get("KillerName", "")))
            if team:
                counts[labels[kind]][0 if team == snap.me.team else 1] += 1
        elif kind == "TurretKilled":
            # Kule adı sahibini söyler; yıkan rakip takımdır.
            match = re.match(r"Turret_T(1|2|Order|Chaos)_", str(event.get("TurretKilled", "")))
            if match:
                owner = "ORDER" if match[1] in ("1", "Order") else "CHAOS"
                counts["Kule"][1 if owner == snap.me.team else 0] += 1
    return {name: (ours, theirs) for name, (ours, theirs) in counts.items()}


def summarize(snap: Snapshot) -> MatchSummary:
    me = snap.me
    team_kills = me.kills + sum(p.kills for p in snap.allies)
    return MatchSummary(
        kda_text=f"{me.kills}/{me.deaths}/{me.assists}",
        kda_ratio=(me.kills + me.assists) / max(1, me.deaths),
        cs=me.cs,
        cs_per_min=cs_per_minute(me.cs, snap.game_time),
        team_kills=team_kills,
        enemy_kills=sum(p.kills for p in snap.enemies),
        kill_participation=(me.kills + me.assists) / team_kills if team_kills else None,
        lane_opponent=find_lane_opponent(snap),
        objectives=_objectives(snap),
    )
