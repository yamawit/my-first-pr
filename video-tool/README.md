# 動画の自動生成ツール

台本データ（`episodes/*.json`）から、読み上げ音声とテロップ入りの縦型ショート動画（1080×1920・30fps）を作ります。

## 使い方

1. VOICEVOX を起動しておく
2. このフォルダで次を実行する

```bash
python make_video.py episodes/01-tokyo.json
```

3. `out/01-tokyo.mp4` ができる

## 台本（video-scripts）から台本データを作る

```bash
python md_to_episodes.py
```

`video-scripts/batch*.md` を読んで、`episodes/` に全話の JSON を書き出します（手作りの `01-tokyo.json` は上書きしません）。台本を直したら、これを実行し直してから動画を作り直してください。

- テロップは、助詞や句読点の位置で自動で折り返します
- 読み間違えやすい表記は、`md_to_episodes.py` の `READINGS` で読み方を置きかえます

全話をまとめて動画にするには:

```bash
for f in episodes/*.json; do python make_video.py "$f"; done
```

## 空撮映像を入れる

`bg/<エピソードID>/` に、Google Earth Studio で書き出したファイルを置いてから実行し直すだけです。

- 連番画像（ZIP を解凍した中身の `.jpeg` など）でも、`.mp4` でもOK
- 例：`bg/01-tokyo/tokyo_000.jpeg, tokyo_001.jpeg, ...`
- 何も無いときは、仮の背景（夜景のイラスト）になります
- 画面の下端 140px は Earth Studio のクレジット表示のために空けてあります

## 速さと BGM

- 動画全体を 1.3 倍速にしています（声・セリフの間・空撮をまとめて速くする）。`make_video.py` の `TEMPO` で変えられます
- `bgm/` に音楽ファイル（mp3 など）を1つ置くと、声の下に小さく流れます。最初にフェードイン、最後の 1.5 秒でフェードアウトします
- 今使っているのは OpenTracks（旧 DOVA-SYNDROME）の「Morning」by しゃろう（トラック2・ループ版）です
- `bgm/` は Git に入れません（ライセンスで音源ファイルの再配布が禁止されているため）。別のパソコンで作るときは、サイトからダウンロードし直してください
- 大きさは `BGM_VOLUME`（声に対して 0.12）で変えられます

## 台本データの書き方

```json
{
  "id": "01-tokyo",          // 出力ファイル名と bg フォルダ名
  "number": 1,               // 画面上部の「#01」
  "prefecture": "東京都",
  "speaker": 3,              // VOICEVOX の話者ID（3 = ずんだもん ノーマル）
  "speed": 1.15,             // 話す速さ（ここに TEMPO がさらに掛かる）
  "tempo": 1.3,              // 省略可。この話だけ動画全体の速さを変える
  "bgm": "Morning_2.mp3",    // 省略可。bgm/ の中の曲を指定（省略時は bgm/ の最初の曲）
  "bgm_volume": 0.12,        // 省略可。BGM の大きさ
  "segments": [
    {
      "say": "読み上げる文",     // 読み間違えそうな語はひらがなで書く
      "telop": "画面の文字\n改行もOK",
      "style": "price",        // 省略可。価格用の黄色い大きな文字
      "note": "※補足"          // 省略可。テロップの下に小さく出す
    }
  ]
}
```

## 必要なもの

- VOICEVOX（起動しておく）
- ffmpeg
- Python 3 と `requests`、`Pillow`（`pip install requests Pillow`）
