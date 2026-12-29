# LabGraph 利用者ハンドブック(下書き)

この手順は、架空データを使うDocker Compose版の操作例です。実データ・実在の個人情報・秘密情報は入力しません。

## 1. 起動と最初の管理者

リポジトリのある端末で、初期パスワードを `.env` に設定します。値はこの文書やシェル履歴に書きません。

```bash
[ -f .env ] || cp .env.example .env  # 既存の .env は上書きしない
# .env の LABGRAPH_INITIAL_PASSWORD_SATO/SUZUKI/TANAKA を設定
docker compose up -d
```

ブラウザで `http://127.0.0.1:8080/` を開き、`sato` でログインします。初期3利用者のうち最初の管理者を決めます。

```bash
docker compose exec app python labgraph.py admin-bootstrap --name sato
```

## 2. 利用者と分野を追加する

管理者だけが次を実行できます。パスワードを求められたら、表示されない入力欄へ2回入力します。

```bash
docker compose exec app python labgraph.py user-add --user sato --name nakamura
docker compose exec app python labgraph.py user-password --user sato --name nakamura
docker compose exec app python labgraph.py seed-domains --user sato
docker compose exec app python labgraph.py user-password --user sato --name aoki
docker compose exec app python labgraph.py user-password --user sato --name ito
docker compose exec app python labgraph.py user-password --user sato --name ueno
docker compose exec app python labgraph.py user-password --user sato --name mori
```

分野データの所属は、aoki=ゲーム開発、ito=数学研究、ueno=歴史ゼミ、mori=数学研究と歴史ゼミです。

## 3. ブラウザで記録・タスク・議論を使う

1. 利用者のユーザー名と管理者から受け取ったパスワードでログインする。
2. 検索欄に短い語を入れ、記録を開く。「由来」で人作成かAI提案由来かを確認する。
3. 記録詳細の「議論」欄でタイトルと本文を入力し、対象についてコメントを追加する。
4. 「タスク」を開き、担当者・期限・公開範囲・初期状態を指定して作成する。担当者またはownerが状態を変更できる。
5. 「AIに質問」でワークフローを選び、質問例をクリックする。AIの提案は本人が内容を確認してから承認する。

記録が見えない場合、存在しない場合と同じ「指定された記録が見つかりません。」になります。権限外の記録IDを別の利用者へ渡さないでください。

## 4. バックアップと復元

管理者が新しいファイルへバックアップします。既存ファイルは上書きされません。

```bash
docker compose exec app python labgraph.py backup --user sato --out /app/data/backup-20261229.db
docker compose exec app python labgraph.py restore --from /app/data/backup-20261229.db --db /app/data/restored-20261229.db
```

復元先を使う場合は、停止中の構成で `LABGRAPH_DB` を復元先へ切り替えてから起動します。復元したDBのセッションは空なので、全員が再ログインします。

## 検証状況

この環境では `docker --version` の存在だけを確認し、共有環境を変更する `docker compose up` は実行していません。したがって、上記Docker手順、実ブラウザ操作、実機での復元切り替えは未検証です。ローカルの自動テスト結果は `docs/PROGRESS.md` を参照してください。
