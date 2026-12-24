"""Per-game pitch-log JSON payloads (lazy-loaded by the browser)."""

from pathlib import Path

from ..constants import STRIKE_ZONE_HEIGHT_RANGE_FT
from ..levels import is_mlb
from ..util.json import dumps_json


def _plate_location(p: dict) -> list[float] | None:
    """進壘位置 ``[px, pz, 好球帶上緣, 好球帶下緣]``（呎，捕手視角，本壘板中心為 x 原點）。

    ``px``/``pz`` 是球心通過本壘板「前緣」（距尖端 17 吋）的位置，與 Savant 的
    ``plate_x``/``plate_z`` 相同：以 x0…aZ 重算全庫 67,071 顆，99% 誤差在 0.02 吋內。
    不用 ``strikeZoneInfo.plateX/Z``：那一組 2022 年才有，而且量測平面依年度與層級在
    前緣、中央、尖端之間變動，垂直方向會差 1–2 吋。
    """
    location = [p.get(key) for key in ("px", "pz", "strike_zone_top", "strike_zone_bottom")]
    if None in location:
        return None     # 球場沒有追蹤設備
    low, high = STRIKE_ZONE_HEIGHT_RANGE_FT
    if not low <= location[2] - location[3] <= high:
        return None     # 好球帶上下緣是壞值，無法判斷相對位置
    return [round(value, 3) for value in location]


def summarize_pitch_for_display(
    p: dict,
    video_map: dict | None = None,
    include_video: bool = False,
) -> dict:
    """Thin projection of a pitch dict for use in the per-game expandable row."""
    pitch = {
        "inning": p.get("inning"),
        "pitch_type": p.get("pitch_type", ""),
        "pitch_name": p.get("pitch_name", ""),
        "speed": p.get("start_speed"),
        "zone": p.get("zone"),
        "result": p.get("result_desc") or p.get("result_code", ""),
        "ev": p.get("ev"),
        "la": p.get("la"),
        "ivb": p.get("ivb"),
        "hb": p.get("hb"),
        "spin": p.get("spin_rate"),
        "extension": p.get("extension"),
        "pa_event": p.get("pa_event_desc") if p.get("is_pa_final") else "",
        "pre_balls": p.get("pre_balls"),
        "pre_strikes": p.get("pre_strikes"),
    }
    # 八成的球沒有追蹤資料，沒有就不輸出這個鍵，避免檔案變大
    location = _plate_location(p)
    if location:
        pitch["location"] = location
    if include_video:
        play_id = p.get("play_id")
        if play_id:
            pitch["play_id"] = play_id
            video_url = (video_map or {}).get(play_id)
            if video_url:
                pitch["video"] = video_url
    return pitch


def write_pitch_log_files(logs_by_year: dict, out_dir: Path,
                          normalized_base_url: str, mlb_id,
                          videos_by_game: dict | None = None,
                          role_dir: str | None = None) -> None:
    """Write summarised pitch logs as external JSON and annotate each log row.

    Summarised pitch logs are lazy-loaded by the browser when a game row is
    expanded. This keeps player HTML small.  Mutates each log Obj, setting
    ``pitch_data_url``.

    ``role_dir`` 給雙角色球員的次要角色用：又投又打的同一場比賽兩個角色各有
    一份逐球，以 game_id 命名會互相覆寫，所以次要角色另放子目錄；主要角色
    維持原路徑（``None``），單一角色球員的網址不變。
    """
    pitchlog_dir = out_dir / "data" / "pitchlogs" / str(mlb_id)
    pitchlog_url_base = f"{normalized_base_url}data/pitchlogs/{mlb_id}"
    if role_dir:
        pitchlog_dir = pitchlog_dir / role_dir
        pitchlog_url_base = f"{pitchlog_url_base}/{role_dir}"
    for y_key in logs_by_year:
        for log in logs_by_year[y_key]:
            if log.pitches_json:
                mlb_game = is_mlb(log.sport_level)
                video_map = (videos_by_game or {}).get(log.game_id) if mlb_game else None
                pitch_display = [
                    summarize_pitch_for_display(
                        p,
                        video_map=video_map,
                        include_video=mlb_game,
                    )
                    for p in log.pitches_json
                ]
                if pitch_display:
                    pitchlog_dir.mkdir(parents=True, exist_ok=True)
                    pitchlog_filename = f"{log.game_id}.json"
                    (pitchlog_dir / pitchlog_filename).write_text(
                        dumps_json(pitch_display), encoding="utf-8"
                    )
                    log.pitch_data_url = f"{pitchlog_url_base}/{pitchlog_filename}"
                else:
                    log.pitch_data_url = ""
            else:
                log.pitch_data_url = ""
