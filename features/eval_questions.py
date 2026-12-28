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

# 既存10問とは対象・言い回しを変えた保持評価。LLMの回答を見る前に正解を固定する。
HELDOUT = [
    {"q": "E1の初回シミュレーションで判明した課題は?", "expect": ["suzuki:r1"]},
    {"q": "E3の比較では、どの力場が二次構造を保った?", "expect": ["suzuki:r3"]},
    {"q": "E4本番MDはどんな条件で走らせた?", "expect": ["suzuki:e4"]},
    {"q": "解析温度を330 Kに絞った判断の理由は?", "expect": ["tanaka:dec3"]},
    {"q": "H1を見直すことになった直接の観測は?", "expect": ["suzuki:r2"]},
    {"q": "R5で360 Kの平均RMSDはいくつ?", "expect": ["tanaka:r5"]},
    {"q": "力場Bを選ぶ材料になった比較結果は?", "expect": ["suzuki:r3"]},
    {"q": "E2では1温度あたり何本の反復を行った?", "expect": ["suzuki:e2"]},
    {"q": "NMR測定の結果を示す記録はある?", "expect": [], "no_record": True},
    {"q": "量子計算の入力ファイルに関する記録はある?", "expect": [], "no_record": True},
]

STANDARD2 = [
    {"q": "E2で複数温度にしたのはなぜ?", "expect": ["suzuki:dec", "sato:d-temperature"]},
    {"q": "E4で力場Bの本番計算をしたのはなぜ?", "expect": ["suzuki:dec2", "suzuki:r3"]},
    {"q": "解析窗口を330 K中心にしたのはなぜ?", "expect": ["tanaka:dec3", "tanaka:r5"]},
    {"q": "H2はどの仮説を修正したもの?", "expect": ["sato:h2", "sato:h1"]},
    {"q": "E1はどの仮説を検証する実験?", "expect": ["sato:h1"]},
    {"q": "力場Bを採用する決定の根拠は?", "expect": ["suzuki:r3", "sato:d-forcefield"]},
    {"q": "R5のRMSDの温度依存性は?", "expect": ["tanaka:r5"]},
    {"q": "H1を反証した結果はどれ?", "expect": ["suzuki:r2"]},
    {"q": "NMRスペクトルは何を示している?", "expect": [], "no_record": True},
    {"q": "次年度の科研費申請のスケジュールは?", "expect": [], "no_record": True},
]

FRESH = [
    {"q": "変異Aの予測構造では接触数がどうなった?", "expect": ["sato:modeling-note"]},
    {"q": "野生型と変異AのループRMSDはいくつ?", "expect": ["sato:structure-compare"]},
    {"q": "PAPER1はどのような文献という設定?", "expect": ["sato:paper1"]},
    {"q": "力場A/Bの比較実験では何を評価指標にした?", "expect": ["suzuki:e3"]},
    {"q": "R4で得たトラジェクトリの長さと本数は?", "expect": ["suzuki:r4"]},
    {"q": "温度と時間の設定メモが参照した文献は?", "expect": ["suzuki:md-note"]},
    {"q": "PAPER2は何についてのレビュー?", "expect": ["suzuki:paper2"]},
    {"q": "反復間RMSDの標準偏差はどの範囲?", "expect": ["tanaka:variance-note"]},
    {"q": "X線結晶解析の結果を示す記録はある?", "expect": [], "no_record": True},
    {"q": "次年度の採用面接日程を示す記録はある?", "expect": [], "no_record": True},
]
