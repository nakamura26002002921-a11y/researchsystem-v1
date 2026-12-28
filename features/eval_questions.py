"""評価に使う質問10問。expect は正解の根拠("owner:import_key")。no_record は「記録なし」が正解。"""

QUESTIONS = [
    {"q": "E2で複数温度にしたのはなぜ?", "expect": ["suzuki:dec", "suzuki:r1"]},
    {"q": "E4で力場Bの本番計算をしたのはなぜ?", "expect": ["suzuki:dec2", "suzuki:r3"]},
    {"q": "解析窗口を330 K中心にしたのはなぜ?", "expect": ["tanaka:r5", "tanaka:d-analysis"]},
    {"q": "H2はどの仮説を修正したもの?", "expect": ["sato:h1"]},
    {"q": "E1はどの仮説を検証する実験?", "expect": ["sato:h1"]},
    {"q": "力場Bを採用する決定の根拠は?", "expect": ["suzuki:r3", "sato:d-forcefield"]},
    {"q": "R5のRMSDの温度依存性は?", "expect": ["suzuki:e2", "sato:h2"]},
    {"q": "H1を反証した結果はどれ?", "expect": ["sato:h1"]},
    {"q": "NMRスペクトルは何を示している?", "expect": [], "no_record": True},
    {"q": "次年度の科研費申請のスケジュールは?", "expect": [], "no_record": True},
]
