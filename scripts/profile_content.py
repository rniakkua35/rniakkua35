"""プロフィール README の画像に載せる文言。

ここを書き換えて `python scripts/update_profile.py` を実行すると、docs/assets/readme/ の画像が作り直される。
Zenn の記事数や言語の割合、YouTube の動画など、毎日変わる値は update_profile.py が取得して埋める。
"""

# ターミナル画像（neofetch 風）の左側に出すロゴ。docs/assets/logo.svg の線の形を文字の濃さに置き換えたもの
ASCII_LOGO = r"""
                                         .=*#=.
                                         #@@@@%
                                         @@@@@@
                                         @@@@@@
                                         @@@@@@
       :-======:     .-=:        :==:    @@@@@@
    :*%@@@@@@@@@@*- -@@@@%.     *@@@@*   @@@@@@
  :#@@@@@@@@@@@@@@@*=@@@@@#    =@@@@@%   @@@@@@
 :%@@@@@%*===*%@@@@+ #@@@@@+  :@@@@@@:   @@@@@@
.%@@@@@+.      :=-.  .%@@@@@-.%@@@@@=    @@@@@@
-@@@@@*               -@@@@@%#@@@@@*     @@@@@@
-@@@@@*                +@@@@@@@@@@%.     @@@@@@
.%@@@@@=       .::.    .#@@@@@@@@@:      @@@@@@
 -@@@@@@%+=:-=#@@@@-    :%@@@@@@@=       @@@@@@
  :%@@@@@@@@@@@@@@@*     -@@@@@@#        @@@@@@
    -*@@@@@@@@@@@%=.      *@@@@%.        *@@@@#
      .:=+###*=-.          :==-.          -==-.
""".strip("\n").split("\n")

# ターミナル画像の右側。上から順に並ぶ（統計は update_profile.py がこの下に足す）
PROFILE = [
    ("Focus", "Cloud × AI Agent"),
    ("Uptime", None),  # GitHub を始めてからの期間。自動で計算する
    ("Now", "インフラ構築 · API 開発 · IaC"),
    ("Cloud", "AWS · Google Cloud · Azure"),
    ("IaC", "Terraform · GitHub Actions · Docker"),
    ("Agent", "Claude Code · Claude API · MCP"),
    ("Edge", "Cloudflare Workers · Firebase"),
    ("Off", "サッカー · ランニング · 応用言語学"),
]

# tree ~/stack の画像。1行に入りきらない分は折り返す
STACK = [
    ("aws", ["EC2", "S3", "Lambda", "API Gateway", "DynamoDB", "Aurora"]),
    ("google-cloud", ["Compute Engine", "Cloud Run", "Cloud Storage", "Artifact Registry", "Secret Manager",
                      "IAM / OIDC"]),
    ("azure", ["Azure VM", "Azure Monitor", "Azure OpenAI Service", "Azure CLI"]),
    ("edge", ["Cloudflare Workers", "Firebase Hosting", "Firebase Auth", "GitHub Pages"]),
    ("lang", ["Python (FastAPI)", "TypeScript", "JavaScript", "React + Vite", "HTML / CSS"]),
    ("ai-agent", ["Claude Code", "Claude API", "MCP", "Claude Design", "Claude Cowork", "OpenAI API", "Gemini"]),
    ("iac-ops", ["Terraform", "GitHub Actions", "Docker", "GA4", "draw.io"]),
    ("server", ["Rocky Linux / RHEL", "Windows Server", "OpenSSH", "Postfix", "Squid"]),
]

# YouTube チャンネルのカードと、最新の動画（長尺）のカード。動画の一覧とサムネイルは update_profile.py が
# チャンネルの RSS（API キーはいらない）から毎日取ってくる
YOUTUBE = {
    "channel_id": "UC8wq14qVVnP9eQsoUM9zqUg",
    "handle": "@tameshimu",
    "kind": "youtube channel",
    "name": "ためしみゅ",
    "desc": "身近な「なぜ？」を、問いに合わせたシミュレーションで一から計算して確かめる科学チャンネル。"
            "論文や実験がある話は、本物の実験の結果とも比べます",
    "tags": ["Python", "NumPy", "FFmpeg", "Cloud TTS"],
    "url": "https://www.youtube.com/@tameshimu/videos",
    "cta": "▶ youtube",
    "latest": 3,  # 並べる動画の数（ショートは数だけ出す）
}

# 作品カード。featured は横長のカードになる。url はカード全体のリンク先（README 側で使う）
WORKS = [
    {
        "slug": "garmin-personal-mcp",
        "kind": "mcp server",
        "name": "garmin-personal-mcp",
        "desc": "Garmin Connect の公式 Personal API（読み取り専用）で、HRV・睡眠・Body Battery・"
                "VO2max などを Claude から読めるようにするローカル MCP サーバー。"
                "通信はこの PC と Garmin の間だけ",
        "tags": ["Python", "MCP", "Claude Code"],
        "url": "https://github.com/rniakkua35/garmin-personal-mcp",
        "cta": "↗ github",
        "featured": True,
        "tools": ["get_recovery_status", "get_hrv", "get_sleep", "get_body_battery",
                  "get_stress", "get_vo2max", "list_activities"],
    },
    {
        "slug": "neko-ikusei",
        "kind": "game",
        "name": "ねこにわ",
        "desc": "3匹の猫を庭でおせわする、スマホ向けの育成ゲーム。時間は現実の時刻で進みます",
        "tags": ["JavaScript", "Cloudflare Workers"],
        "url": "https://neko-ikusei.cvl-lab.workers.dev",
        "cta": "▶ play",
    },
    {
        "slug": "shinnn-ikusei",
        "kind": "game",
        "name": "SHINNN育成計画",
        "desc": "FC木内の SHINNN を、2年間（48ターン）の練習で全国制覇のエースに育てる育成シミュレーション",
        "tags": ["JavaScript", "Cloudflare Workers"],
        "url": "https://shinnn-ikusei.cvl-lab.workers.dev",
        "cta": "▶ play",
    },
    {
        "slug": "ecosystem-sim",
        "kind": "simulation",
        "name": "生態系シミュレーション",
        "desc": "草・ウサギ・キツネが暮らす草原。3つのつまみで、ウサギとキツネをできるだけ長く共存させる",
        "tags": ["JavaScript", "Cloudflare Workers"],
        "url": "https://ecosystem-sim.cvl-lab.workers.dev",
        "cta": "▶ play",
    },
    {
        "slug": "designsystem-demo",
        "kind": "design system",
        "name": "designsystem-demo",
        "desc": "Claude Design で作ったデザインシステムのデモ。架空の事務所のプレゼン資料ガイドライン",
        "tags": ["HTML", "Claude Design"],
        "url": "https://rniakkua35.github.io/designsystem-demo/",
        "cta": "↗ view",
    },
]
