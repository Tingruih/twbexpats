"""指標定義：每個數據的名稱、說明、公式的唯一來源。

代號格式為 ``<範圍>.<名稱>``，不可重複；標籤可以重複（``HB`` 是觸身球也是水平位移）。
投手與打者意義不同的同名數據分開定義（``batting.avg`` / ``pitching.avg``）。
名稱的部分就是資料列的 key；不同時由 ``tables.Col(key=...)`` 指定。
"""

from dataclasses import dataclass
from typing import Optional

from ...constants import PITCH_GROUP_TOOLTIP
from .types import (
    COUNT,
    HOME_AWAY,
    LEVEL,
    PA_EVENT,
    PERCENT,
    PITCH,
    POSITION,
    RATE1,
    RATE2,
    RATE3,
    RESULT,
    TEXT,
    VIDEO,
    YEAR,
    FieldType,
)


@dataclass(frozen=True)
class Metric:
    code: str
    label: str
    type: FieldType
    tip: Optional[str] = None
    formula: Optional[str] = None      # KaTeX


_WOBA = (
    r"\mathrm{\frac{w_{BB}\times (BB-IBB)+w_{HBP}\times HBP+w_{1B}\times 1B"
    r"+w_{2B}\times 2B+w_{3B}\times 3B+w_{HR}\times HR}{AB+BB-IBB+SF+HBP}}"
)
_BABIP = r"\mathrm{\frac{H-HR}{AB-SO-HR+SF}}"
_AVG = r"\mathrm{\frac{H}{AB}}"
_OBP = r"\mathrm{\frac{H+BB+HBP}{AB+BB+HBP+SF}}"
_SLG = r"\mathrm{\frac{TB\text{ (總壘打數)}}{AB}}"
_OPS = r"\mathrm{OBP+SLG}"
_AB = r"\mathrm{PA-BB-HBP-SF-SH-XI}"

_DEFINITIONS = (
    # ── 列的識別欄位 ──
    Metric("row.year", "年度", YEAR),
    Metric("row.level", "層級", LEVEL),
    Metric("row.team", "球隊", TEXT),
    Metric("row.date", "日期", TEXT),
    Metric("row.home_away", "主/客", HOME_AWAY),
    Metric("row.opponent", "對手", TEXT),

    # ── 投球 ──
    Metric("pitching.gp", "G", COUNT, "出賽場次"),
    Metric("pitching.record", "W-L", COUNT, "勝投/敗投"),
    Metric("pitching.gs", "GS", COUNT, "先發次數"),
    Metric("pitching.sv", "SV", COUNT, "救援成功次數"),
    Metric("pitching.hld", "HLD", COUNT, "中繼成功次數"),
    Metric("pitching.ip", "IP", RATE1, "投球局數"),
    Metric("pitching.bf", "BF", COUNT, "面對打者總數"),
    Metric("pitching.hits", "H", COUNT, "被安打數"),
    Metric("pitching.runs", "R", COUNT, "失分"),
    Metric("pitching.earned_runs", "ER", COUNT, "自責分"),
    Metric("pitching.hr", "HR", COUNT, "被全壘打數"),
    Metric("pitching.bb", "BB", COUNT, "四壞球保送數"),
    Metric("pitching.hbp", "HBP", COUNT, "觸身球數"),
    Metric("pitching.so", "SO", COUNT, "三振數"),
    Metric("pitching.era", "ERA", RATE2, "防禦率", r"\mathrm{\frac{ER\times 9}{IP}}"),
    Metric("pitching.result", "結果", RESULT, "W 勝投／L 敗投／S 救援成功／H 中繼成功／- 無紀錄"),
    Metric("pitching.whip", "WHIP", RATE2, "每局被上壘率", r"\mathrm{\frac{H+BB}{IP}}"),
    Metric("pitching.k_per_9", "K/9", RATE1, "每9局三振數", r"\mathrm{\frac{SO\times 9}{IP}}"),
    Metric("pitching.bb_per_9", "BB/9", RATE1, "每9局保送數", r"\mathrm{\frac{BB\times 9}{IP}}"),
    Metric("pitching.h_per_9", "H/9", RATE1, "每9局被安打數", r"\mathrm{\frac{H\times 9}{IP}}"),
    Metric("pitching.hr_per_9", "HR/9", RATE2, "每9局被全壘打數", r"\mathrm{\frac{HR\times 9}{IP}}"),
    Metric("pitching.k_bb_ratio", "K/BB", RATE2, "三振保送比"),
    Metric("pitching.k_pct", "K%", PERCENT, "三振率", r"\mathrm{\frac{SO}{BF}}"),
    Metric("pitching.bb_pct", "BB%", PERCENT, "保送率", r"\mathrm{\frac{BB}{BF}}"),
    Metric("pitching.avg", "AVG", RATE3, "被打擊率", _AVG),
    Metric("pitching.obp", "OBP", RATE3, "被上壘率", _OBP),
    Metric("pitching.slg", "SLG", RATE3, "被長打率", _SLG),
    Metric("pitching.ops", "OPS", RATE3, "被攻擊指數", _OPS),
    Metric("pitching.babip", "BABIP", RATE3, "場內被安打率", _BABIP),
    Metric("pitching.go_ao", "GO/AO", RATE2, "滾飛出局比"),
    Metric("pitching.pitches_per_pa", "P/PA", RATE2, "每打席用球數"),
    Metric("pitching.fip", "FIP", RATE2, "守備獨立防禦率\nFIP Constant常數與TJStats相同",
           r"\mathrm{FIP=\frac{13HR+3(BB+HBP)-2SO}{IP}+FIP Constant}"),
    Metric("pitching.xwpct", "xWPCT", RATE3, "預期勝率",
           r"\mathrm{xWPCT=\frac{1}{1+(FIP/lgERA)^{1.83}}}"),
    Metric("pitching.woba", "wOBA", RATE3, "被加權上壘率\n此數據權重與TJStats相同", _WOBA),
    Metric("pitching.avg_extension", "Avg Ext", RATE2, "平均出手延伸距離"),

    # ── 打擊 ──
    Metric("batting.gp", "G", COUNT, "出賽場次"),
    Metric("batting.pa", "PA", COUNT, "打席數", r"\mathrm{AB+BB+HBP+SF+SH+XI+OBR}"),
    Metric("batting.ab", "AB", COUNT, "打數", _AB),
    Metric("batting.runs", "R", COUNT, "得分數"),
    Metric("batting.rbi", "RBI", COUNT, "打點數"),
    Metric("batting.hits", "H", COUNT, "安打數"),
    Metric("batting.doubles", "2B", COUNT, "二壘安打數"),
    Metric("batting.triples", "3B", COUNT, "三壘安打數"),
    Metric("batting.hr", "HR", COUNT, "全壘打數"),
    Metric("batting.sb", "SB", COUNT, "盜壘成功次數"),
    Metric("batting.cs", "CS", COUNT, "盜壘失敗次數"),
    Metric("batting.bb", "BB", COUNT, "四壞保送數"),
    Metric("batting.so", "SO", COUNT, "被三振數"),
    Metric("batting.avg", "AVG", RATE3, "打擊率", _AVG),
    Metric("batting.obp", "OBP", RATE3, "上壘率", _OBP),
    Metric("batting.slg", "SLG", RATE3, "長打率", _SLG),
    Metric("batting.ops", "OPS", RATE3, "攻擊指數", _OPS),
    Metric("batting.k_pct", "K%", PERCENT, "三振率", r"\mathrm{\frac{SO}{PA}}"),
    Metric("batting.bb_pct", "BB%", PERCENT, "保送率", r"\mathrm{\frac{BB}{PA}}"),
    Metric("batting.iso", "ISO", RATE3, "純長打率", r"\mathrm{SLG-AVG}"),
    Metric("batting.babip", "BABIP", RATE3, "場內打擊率", _BABIP),
    Metric("batting.xbh", "XBH", COUNT, "長打數", r"\mathrm{2B+3B+HR}"),
    Metric("batting.ab_per_hr", "AB/HR", RATE1, "全壘打頻率"),
    Metric("batting.go_ao", "GO/AO", RATE2, "滾飛出局比\n數值越高代表為滾地球型打者"),
    # 站內慣例以小數三位顯示盜壘成功率，不用百分比
    Metric("batting.sb_pct", "SB%", RATE3, "盜壘成功率", r"\mathrm{\frac{SB}{SB+CS}}"),
    Metric("batting.pitches_per_pa", "P/PA", RATE2, "每打席看球數"),
    Metric("batting.ibb", "IBB", COUNT, "故意四壞球數"),
    Metric("batting.hbp", "HBP", COUNT, "觸身球數"),
    Metric("batting.gdp", "GIDP", COUNT, "雙殺打數"),
    Metric("batting.gidpo", "GIDPO", COUNT,
           "雙殺打機會數\n跑者在一壘且不到兩出局、有機會形成雙殺打的打席數"),
    Metric("batting.sac_flies", "SF", COUNT, "高飛犧牲打數"),
    Metric("batting.sac_bunts", "SH", COUNT, "犧牲觸擊數"),
    Metric("batting.lob", "LOB", COUNT, "殘壘數"),
    Metric("batting.roe", "ROE", COUNT, "因對方守備失誤而上壘的次數"),
    Metric("batting.wo", "WO", COUNT, "Walk-Off\n再見比賽次數"),
    Metric("batting.woba", "wOBA", RATE3, "加權上壘率\n此數據權重與TJStats相同", _WOBA),
    Metric("batting.wrc_plus", "wRC+", COUNT, "得分創造指數",
           r"\mathrm{100\times\frac{wRC/PA/PF_m}{lgR/PA}}"),
    Metric("batting.war", "WAR", RATE1, "勝利貢獻值",
           r"\frac{\mathrm{RunsAboveReplacement}}{\mathrm{RunsPerWin}}"),

    # ── 擊球品質與方向（投打共用）──
    Metric("batted_ball.xwoba", "xwOBA", RATE3, "預期加權上壘率",
           r"\frac{\sum xw_i\,\mathrm{Event}_i}{\mathrm{PA}_{\mathrm{valid}}}"),
    Metric("batted_ball.bbe", "BBE", COUNT, "擊球事件數", r"\mathrm{BBE=GB+LD+FB+PU}"),
    Metric("batted_ball.barrel_pct", "Barrel%", PERCENT,
           "Barrel 定義：\nEV 98mph時，LA 須落在26°–30°\n"
           "每增加1 mph，角度下限降1°（下限8°）、上限升1.5°（上限50°）",
           r"\mathrm{\frac{Barrels}{BBE_{ev}\text{(打進場內球數)}}}"),
    Metric("batted_ball.hard_hit_pct", "Hard-Hit%", PERCENT, "Hard-Hit定義：\nEV≥95 mph",
           r"\frac{\mathrm{HardHit}}{\mathrm{BBE}_{ev}\text{(打進場內球數)}}"),
    Metric("batted_ball.avg_ev", "Avg EV", RATE1, "平均擊球初速",
           r"\mathrm{\frac{\sum EV}{BBE_{EV}}}"),
    Metric("batted_ball.max_ev", "Max EV", RATE1, "最高擊球初速"),
    Metric("batted_ball.ev90", "EV90", RATE1, "90百分位擊球初速", "EV90=P_{90}(EV)"),
    Metric("batted_ball.avg_la", "Avg LA", RATE1, "平均擊球仰角"),
    Metric("batted_ball.swsp_pct", "SwSp%", PERCENT, "擊球仰角落在 8°～32° 的比例"),
    Metric("batted_ball.gb_pct", "GB%", PERCENT, "滾地球率", r"\mathrm{\frac{GB}{BBE}}"),
    Metric("batted_ball.ld_pct", "LD%", PERCENT, "平飛球率"),
    Metric("batted_ball.fb_pct", "FB%", PERCENT, "飛球率"),
    Metric("batted_ball.pu_pct", "PU%", PERCENT,
           "高飛球率\n此與飛球定義無重疊\n高飛球為仰角過高無威脅的飛球"),
    Metric("batted_ball.air_pct", "Air%", PERCENT, "有效飛球率", r"\mathrm{Air\%=LD\%+FB\%}"),
    Metric("batted_ball.hr_fb_pct", "HR/FB%", PERCENT, "飛球全壘打率"),
    Metric("batted_ball.pull_pct", "Pull%", PERCENT, "拉打率"),
    Metric("batted_ball.straight_pct", "Straight%", PERCENT, "中間方向擊球率"),
    Metric("batted_ball.oppo_pct", "Oppo%", PERCENT, "推打率"),
    Metric("batted_ball.pull_air_pct", "PullAir%", PERCENT,
           "拉打飛球率\nPullAir定義：\n同時符合Pull與LD,FB的擊球"),

    # ── 選球（投打共用）──
    Metric("discipline.total_pitches", "Pitches", COUNT, "總投球數"),
    Metric("discipline.strike_pct", "Strike%", PERCENT,
           "好球率\n界外球或場內擊球不論安打或出局也算Strikes",
           r"\mathrm{\frac{Strikes}{Pitches}}"),
    Metric("discipline.zone_pct", "Zone%", PERCENT, "好球帶率",
           r"\frac{\mathrm{InZone}}{\mathrm{InZone}+\mathrm{OutZone}}"),
    Metric("discipline.z_swing_pct", "Z-Swing%", PERCENT, "好球帶內揮棒率",
           r"\frac{\mathrm{InZoneSwings}}{\mathrm{InZone}}"),
    Metric("discipline.o_swing_pct", "O-Swing%", PERCENT, "壞球追打率",
           r"\frac{\mathrm{OutZoneSwings}}{\mathrm{OutZone}}"),
    Metric("discipline.z_contact_pct", "Z-Contact%", PERCENT, "好球帶擊球率",
           r"\frac{\mathrm{InZoneContact}}{\mathrm{InZoneSwings}}"),
    Metric("discipline.z_whiff_pct", "Z-Whiff%", PERCENT, "好球帶揮空率",
           r"\frac{\mathrm{InZoneWhiffs}}{\mathrm{InZoneSwings}}"),
    Metric("discipline.swing_pct", "Swing%", PERCENT, "揮棒率",
           r"\frac{\mathrm{Swings}}{\mathrm{Pitches}}"),
    Metric("discipline.whiff_pct", "Whiff%", PERCENT, "出棒揮空率",
           r"\frac{\mathrm{Whiffs}}{\mathrm{Swings}}"),
    Metric("discipline.csw_pct", "CSW%", PERCENT, "看球與揮空率",
           r"\frac{\mathrm{CalledStrikes}\text{(看球好球數)}+\mathrm{Whiffs}}{\mathrm{Pitches}}"),
    Metric("discipline.swstr_pct", "SwStr%", PERCENT, "投球揮空率",
           r"\frac{\mathrm{Whiffs}}{\mathrm{Pitches}}"),
    Metric("discipline.put_away_pct", "PutAway%", PERCENT, "兩好球後三振率",
           r"\frac{\mathrm{TwoStrikeK}}{\mathrm{TwoStrikePitches}}"),

    # ── 球種 ──
    Metric("pitch.type", "球種", PITCH, "球種名稱"),
    # constants 的換行標記是兩個字元的 \n，這裡轉成真正的換行
    Metric("pitch.group", "分類", PITCH, PITCH_GROUP_TOOLTIP.replace("\\n", "\n")),
    Metric("pitch.count", "Pitches", COUNT, "該球種/分類總球數"),
    Metric("pitch.pct", "Pitch%", PERCENT, "球種使用率",
           r"\frac{\mathrm{Pitches}_{type}}{\mathrm{Pitches}_{all}}"),
    Metric("pitch.velo", "Velo", RATE1, "平均球速"),
    Metric("pitch.ivb", "iVB", RATE1, "誘導垂直位移"),
    Metric("pitch.hb", "HB", RATE1, "水平位移"),
    Metric("pitch.spin", "Spin", COUNT, "平均轉速"),
    Metric("pitch.extension", "Ext.", RATE2, "平均出手延伸距離"),
    Metric("pitch.v_rel", "vRel", RATE2, "垂直出手點高度（離地高度）",
           r"\overline{z_0 + v_{z0}t + \tfrac{1}{2}a_z t^2},\quad t:\ y(t)=60.5-\mathrm{Ext}"),
    Metric("pitch.h_rel", "hRel", RATE2,
           "水平出手點位置（相對本壘板中心的左右偏移；右投為負、左投為正）",
           r"\overline{x_0 + v_{x0}t + \tfrac{1}{2}a_x t^2},\quad t:\ y(t)=60.5-\mathrm{Ext}"),

    # ── 守備 ──
    Metric("fielding.position", "POS", POSITION, "守備位置"),
    Metric("fielding.gp", "GP", COUNT, "該位置守備出賽場次"),
    Metric("fielding.gs", "GS", COUNT, "該位置守備先發場次"),
    Metric("fielding.innings", "INN", COUNT, "守備局數"),
    Metric("fielding.chances", "TC", COUNT, "守備機會總數", "TC=PO+A+E"),
    Metric("fielding.putouts", "PO", COUNT, "刺殺數"),
    Metric("fielding.assists", "A", COUNT, "助殺數\n傳球協助隊友完成出局的次數"),
    Metric("fielding.errors", "E", COUNT, "失誤數"),
    Metric("fielding.fielding_pct", "FLD%", RATE3, "守備率",
           r"\mathrm{FLD\%=\frac{PO+A}{TC}}"),
    Metric("fielding.dp", "DP", COUNT, "參與雙殺的次數"),
    Metric("fielding.tp", "TP", COUNT, "參與三殺的次數"),
    # RF 由 API 直接給字串（rangeFactorPerGame / rangeFactorPer9Inn），不再捨入
    Metric("fielding.range_factor_game", "RF/G", COUNT, "每場守備範圍因子",
           r"\mathrm{RF/G}=\frac{PO+A}{GP}"),
    Metric("fielding.range_factor_9", "RF/9", COUNT, "每9局守備範圍因子",
           r"\mathrm{RF/9}=\frac{(PO+A)\times 9}{INN}"),
    Metric("fielding.throwing_errors", "TE", COUNT, "傳球失誤數"),

    # ── 逐球紀錄（key 對應 render/pitch_log.py 的輸出）──
    Metric("pitch_log.number", "#", COUNT, "投球序號"),
    Metric("pitch_log.balls_strikes", "Count", COUNT, "投球前球數\nBall-Strike"),
    Metric("pitch_log.inning", "INN", COUNT, "局數"),
    Metric("pitch_log.pitch_type", "Type", PITCH, "球種"),
    Metric("pitch_log.speed", "Speed", RATE1, "球速"),
    Metric("pitch_log.zone", "Zone", COUNT, "進壘區域"),
    Metric("pitch_log.result", "Result", TEXT, "單球結果"),
    Metric("pitch_log.ev", "EV", RATE1, "擊球初速"),
    Metric("pitch_log.la", "LA", RATE1, "擊球仰角"),
    Metric("pitch_log.ivb", "iVB", RATE1, "誘導垂直位移"),
    Metric("pitch_log.hb", "HB", RATE1, "水平位移"),
    Metric("pitch_log.spin", "Spin", COUNT, "轉速"),
    Metric("pitch_log.extension", "Ext", RATE2, "出手延伸距離"),
    Metric("pitch_log.pa_event", "PA Event", PA_EVENT, "打席結果"),
    Metric("pitch_log.video", "Video", VIDEO, "逐球影片"),
)

METRICS: dict[str, Metric] = {m.code: m for m in _DEFINITIONS}

if len(METRICS) != len(_DEFINITIONS):
    _codes = [m.code for m in _DEFINITIONS]
    raise ValueError(f"指標代號重複：{sorted({c for c in _codes if _codes.count(c) > 1})}")
