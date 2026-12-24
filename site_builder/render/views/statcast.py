"""逐年逐層級的 Statcast 資料，以及跨層級年度的合計。"""

from ...league_constant.batting import publishes_constants
from ...levels import COMBINED_LEVEL, is_mlb, level_rank
from ...positions import PITCHER
from ...stats.advanced.xwpct import compute_xwpct
from ...stats.core.aggregate import aggregate_stats
from ...stats.core.annotate import annotate_row
from ...stats.core.innings import ip_to_outs
from ...stats.role_statcast import compute_statcast

# Per-pitch-type / chart payloads that the previous weighted-average combiner
# wrote unconditionally, whether or not they meant anything for the player's
# role.  ``compute_*_statcast()`` only emits the keys its role actually has, so
# the pooled "_combined" dict is padded back out to the same key set, so a view
# reading either role's key always gets a container it can iterate.
_COMBINED_EMPTY_DEFAULTS = {
    "pitch_arsenal": list,
    "pitch_outcomes": list,
    "vs_pitch_types": list,
    "vs_pitch_groups": list,
    "pitch_usage_by_count": dict,
    "pitch_group_usage_by_count": dict,
    "pitcher_bat_side_splits": dict,
    "batter_pitch_hand_splits": dict,
    "pitch_plinko": dict,
    "pitch_movement": dict,
}


def _statcast_row_qualifies(role: str, s) -> bool:
    """Whether a season_stats row belongs in the Statcast section at all.

    Real Statcast data always qualifies.  A batter row without it still does
    when it carries a computed wRC+ (see ``annotate_wrc_plus``), so the
    Statcast Overview can surface that value instead of dropping the year.
    """
    if s.get("statcast"):
        return True
    if role == PITCHER or not publishes_constants(s.sport_level, s.year):
        return False
    field = "wrc_plus_calc" if is_mlb(s.sport_level) else "wrc_plus"
    return s.get(field) is not None


def _first_not_none(rows, field):
    """First non-None value of *field* across *rows* (None when there is none)."""
    for row in rows:
        value = row.get(field)
        if value is not None:
            return value
    return None


def _merge_level_rows(rows, role: str):
    """Collapse one (year, level) group's season_stats rows into a single row.

    A player traded inside the same level gets one season_stats row per club,
    and every one of them stores the *same* whole-season Statcast aggregate —
    so the Statcast half needs no merging at all.  The season_stats-derived
    columns do:

    - counting stats are re-summed and their rates recomputed (``aggregate_stats``
      + ``annotate_row``);
    - FIP is IP-weighted.  FIP = numerator/IP + C, so an IP-weighted mean is
      exactly "sum the numerator, IP-weight C" — identical to recomputing from
      pooled pitches when the clubs share a league, and off only by the spread
      in C when they don't;
    - xWPCT is re-derived from the merged FIP rather than averaged, against
      the group's lg_era.  lg_era is one number for the whole level, so every
      row in the group carries the same value and it is simply picked up from
      whichever row has it (same treatment as war/xfip below) — IP-weighting
      a constant would be meaningless, and re-resolving it from
      league_constant would be a second lookup for a number already stored;
    - whole-season values (WAR, xFIP, API wRC+, xwOBA) are identical on every
      MLB row of the year (``sync/advanced.py`` writes the season-total
      sabermetrics to each club's row), so any non-null one is taken.
    """
    if len(rows) == 1:
        return rows[0]

    merged = aggregate_stats(rows, role)
    merged["year"] = rows[0].year
    merged["sport_level"] = rows[0].sport_level
    merged["level_order"] = rows[0].level_order
    merged["team_name"] = " / ".join(r.team_name for r in rows if r.team_name)
    annotate_row(merged, role)

    lg_era = _first_not_none(rows, "lg_era")
    merged["lg_era"] = lg_era

    fip_weighted = 0.0
    total_outs = 0
    for row in rows:
        fip = row.get("fip")
        outs = ip_to_outs(row.get("ip"))
        if fip is not None and outs:
            fip_weighted += fip * outs
            total_outs += outs
    if total_outs:
        # 各列存的是未捨入 FIP（sync/advanced.py），加權結果同樣不捨入，由模板顯示時捨入
        fip = fip_weighted / total_outs
        merged["fip"] = fip
        merged["xwpct"] = compute_xwpct(fip, lg_era)

    for field in ("war", "xfip", "expected", "saber"):
        merged[field] = _first_not_none(rows, field)

    # wRC+：API 的整季合計值（只有 MLB 有，該年每一隊的列都相同）直接取用；
    # 自算值取 annotate_wrc_plus() 以合併後打擊數據重算的 group 值——把各隊的
    # wRC+ 平均是錯的，wOBA 是比率，必須先加總計數再重算。
    if is_mlb(rows[0].sport_level):
        merged["wrc_plus"] = _first_not_none(rows, "wrc_plus")
        merged["wrc_plus_calc"] = _first_not_none(rows, "wrc_plus_calc_group")
    else:
        merged["wrc_plus"] = _first_not_none(rows, "wrc_plus_group")

    return merged


def _pooled_year_pitches(logs) -> dict[int, list[dict]]:
    """``{year: [pitch, ...]}`` pooled across every level played that year.

    Reuses the pitch dicts ``load_player_bundle`` already parsed into memory for
    the pitch-log pages, so pooling costs no extra DB read and no extra JSON
    parse — only the aggregation pass itself.
    """
    by_year: dict[int, list[dict]] = {}
    for log in logs:
        if not log.date or not log.pitches_json or log.is_postseason:
            continue
        by_year.setdefault(log.date.year, []).extend(log.pitches_json)
    return by_year


def build_statcast_entries(role: str, stats, logs) -> dict[int, list]:
    """Season Statcast entries keyed by year.

    ``role`` 是「這個檢視」的角色，不是球員的主要守位：雙角色球員的
    次要角色檢視也走這裡（見 ``role_data.build_role_data``）。

    Each entry is ``{sport_level, team_name, sc, stat}``.  Level rows are
    deduplicated by (year, tier) — mid-season trades inside one level would
    otherwise print the same season aggregate once per club (and emit duplicate
    DOM ids) — and merged by :func:`_merge_level_rows`.

    A year spanning 2+ levels also gets a ``_combined`` entry whose ``sc`` is
    that year's raw pitches pooled across every level, run through the *same*
    ``stats.role_statcast.compute_statcast()`` the per-level rows use (sync).  Never a weighted average
    of already-aggregated values: each column has its own denominator, so one
    shared weight cannot be right for all of them, and a percentile like EV90
    cannot be recovered by any weighting at all.  A single-level year gets no
    combined entry.

    The ``_combined`` sentinel and its position at the head of the year's list
    are the contract the arsenal / plinko / movement blocks read; ``rows.statcast_rows``
    moves it to the end of the year for the summary tables.
    """
    rows_by_year_tier: dict[int, dict[str, list]] = {}
    for s in stats:
        rows_by_year_tier.setdefault(s.year, {}).setdefault(s.sport_level, []).append(s)

    pooled: dict[int, list[dict]] | None = None
    statcast_by_year: dict[int, list] = {}

    for year, by_tier in rows_by_year_tier.items():
        entries = []
        for rows in by_tier.values():
            if not any(_statcast_row_qualifies(role, r) for r in rows):
                continue
            sc = dict(_first_not_none(rows, "statcast") or {})
            merged = _merge_level_rows(rows, role)
            entries.append({
                "sport_level": merged.sport_level,
                "team_name": merged.team_name,
                "sc": sc,
                "stat": merged,
            })
        if not entries:
            continue
        entries.sort(key=lambda e: level_rank(e["sport_level"]))

        if len(entries) > 1:
            if pooled is None:
                pooled = _pooled_year_pitches(logs)
            combined_sc = compute_statcast(role, pooled.get(year, []))
            for key, empty in _COMBINED_EMPTY_DEFAULTS.items():
                combined_sc.setdefault(key, empty())
            entries.insert(0, {
                "sport_level": COMBINED_LEVEL,
                "team_name": "合計",
                "sc": combined_sc,
                "stat": None,
            })
        statcast_by_year[year] = entries

    return statcast_by_year
