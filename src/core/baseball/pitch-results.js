// 單球結果中文對照（值來自 MLB API playEvents[].details.description）
//
// 涵蓋範圍依據 /api/v1/pitchCodes 的 39 個官方代碼逐一比對。sync/extract.py 只收
// isPitch=true 的事件，因此下面第一組（實測驗證）已是 Result 欄實際會出現的
// 全部字串；第二、三組為官方代碼存在但實測未出現的情況，先備妥避免漏譯。
export const RESULT_ZH = {
    // 一、已實測驗證：本站 DB 15,506 場（2002–2026，含 MiLB）+ 抽樣 420 場
    // MLB（2008–2025）出現過的全部 isPitch 描述，共 16 種
    'Ball':                      '壞球',                 // B
    'Ball In Dirt':              '落地壞球',             // *B
    'Intent Ball':               '故意壞球',             // I
    'Pitchout':                  '防盜壘外投球',         // P
    'Called Strike':             '未揮棒好球',           // C
    'Swinging Strike':           '揮空',                 // S
    'Swinging Strike (Blocked)': '揮空（觸地）',         // W
    'Foul':                      '界外',                 // F
    'Foul Tip':                  '擦棒被捕',             // T、O（觸擊擦棒也回傳此值）
    'Foul Bunt':                 '觸擊界外',             // L
    'Foul Pitchout':             '外投球界外',           // R
    'Missed Bunt':               '觸擊落空',             // M
    'In play, out(s)':           '擊出（出局）',         // X、Y
    'In play, no out':           '擊出（未出局）',       // D、J
    'In play, run(s)':           '擊出（得分）',         // E、Z
    'Hit By Pitch':              '觸身球',               // H

    // 二、官方代碼存在但實測未出現（Q/K/A/V），描述字串依同組代碼的命名規則推得
    'Swinging Pitchout':         '外投球揮空',           // Q
    'Unknown Strike':            '好球（未分類）',       // K
    'Automatic Strike':          '自動好球',             // A
    'Automatic Ball':            '自動壞球',             // V

    // 三、自動好壞球（違規判定）：實測皆為 isPitch=false / type=no_pitch，
    // 目前不會進入逐球資料；此處備妥，日後若放寬過濾條件即可直接對應
    'Automatic Ball - Intentional':                   '自動壞球（故意四壞）',     // VB
    'Automatic Ball - Pitcher Pitch Timer Violation': '自動壞球（投手違反計時）', // VP
    'Automatic Ball - Catcher Pitch Timer Violation': '自動壞球（捕手違反計時）', // VC
    'Automatic Ball - Shift Violation':               '自動壞球（違反佈陣限制）', // VS
    'Automatic Strike - Batter Pitch Timer Violation': '自動好球（打者違反計時）', // AC
    'Automatic Strike - Batter Timeout Violation':     '自動好球（打者違規暫停）', // AB
};
