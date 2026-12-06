# Irie Lab Morse Trainer（モールス受信練習）

欧文・和文モールス符号の受信練習用ツールです。ブラウザ版（HTML）と Python 版があります。

## ブラウザ版

| ファイル | 内容 |
|---|---|
| `index.html` | メニュー（欧文／和文を選ぶ） |
| `european.html` | 欧文：A–Z・数字・記号 |
| `wabun.html` | 和文：イロハ・濁音・半濁音・長音・数字 |

HTML ファイルをブラウザで開くだけで使えます（インストール不要）。
GitHub Pages を有効にすると、スマートフォンからも URL で使えます。

https://irieknct2012.github.io/irie-morse-trainer/　

キー操作：Space＝再生／停止、N＝新しい問題、A＝答えを表示

### 欧文の練習メニュー

| メニュー | 出題文字 | 乱数の出し方 |
|---|---|---|
| ① 完全乱数 | A–Z | 毎回独立に一様に選ぶ（偏り・連続も自然に起こる） |
| ② 均等出題（既定） | A–Z | 全文字を一巡させる。同じ文字の連続・グループ内重複なし |
| ③ 均等出題＋数字 | A–Z、0–9 | ②と同じ |

数字（0–9）と記号（. , ? / = + -）は個別に追加できます。

### 和文の練習メニュー

| メニュー | 出題文字 | 乱数の出し方 |
|---|---|---|
| ① 完全乱数 | 清音（ア〜ン 46文字） | 毎回独立に一様に選ぶ |
| ② 均等出題（既定） | 清音 | 全文字を一巡させる。同じ文字の連続・グループ内重複なし |
| ③ 均等出題＋濁音 | 清音、濁音、半濁音 | ②と同じ |
| ④ 均等出題＋記号 | ③＋長音「ー」・区切点「、」・段落「」」・括弧「（ ）」 | ②と同じ |
| ⑤ 略数字（時刻） | 0〜9（略体） | 額標の時刻形式 0000〜2359 の4桁 |
| ⑥ 略数字（数字） | 0〜9（略体） | 均等 |

- 練習する行（ア行〜ワ行）を選べるので、覚えた行から順に練習できます。
- ヰ・ヱ、長音（ー）、区切点・段落、括弧、数字（0–9）も個別に追加できます。
- 略数字（額標の時刻で使う数字の略体：1＝・－、2＝・・－ …… 0＝－）は、⑤⑥で数字だけを練習します（かなとは混ぜません）。
- 濁音は「清音＋濁点」、半濁音は「清音＋半濁点」の2符号で送ります（表示上は1文字）。
- 最初に「ホレ」（和文開始）、最後に「ラタ」（終了）を送ります（オフにもできます）。

欧文・和文とも、本文の前に「HR HR」を送るかどうかを選べます（和文でホレも送る場合は HR HR → ホレ → 本文 → ラタ の順）。
- 符号は無線局運用規則 別表第1号によります。

答えは5文字ずつのグループで、1行に5グループずつ表示します。答えを表示すると、各文字の出現回数・同じ文字の連続回数・出なかった文字も確認できます。

## Python 版

```
pip install -r requirements.txt

# 欧文
python irie_morse_trainer.py                      # ② 均等 A–Z、20 WPM
python irie_morse_trainer.py --preset 1           # ① 完全乱数
python irie_morse_trainer.py --preset 3 --wpm 18 --char-spacing 2

# 和文
python irie_morse_trainer.py --wabun              # ② 均等 清音、15 WPM
python irie_morse_trainer.py --wabun --preset 3   # ③ 清音＋濁音・半濁音
python irie_morse_trainer.py --wabun --chars アカサ   # ア行・カ行・サ行だけ
python irie_morse_trainer.py --wabun --preset 4   # ④ ＋記号 ー 、 」 （ ）
python irie_morse_trainer.py --wabun --preset 5   # ⑤ 略数字：額標の時刻（4桁）
python irie_morse_trainer.py --wabun --preset 6   # ⑥ 略数字：数字だけ

# 共通
python irie_morse_trainer.py --hr                 # 本文の前に HR HR を送る
python irie_morse_trainer.py --reveal group       # 1グループ送るごとに表示
python irie_morse_trainer.py --wav practice.wav   # WAV と答え（.txt）を保存
```

`python irie_morse_trainer.py -h` で全オプションを表示します。

## タイミング

- 1 unit = 1.2 / WPM 秒、短点 = 1、長点 = 3、符号内間隔 = 1
- 文字間隔 = 3 × 文字間隔倍率（文字自体の速さは WPM のまま）
- 語間（グループ間）= (文字間隔 + 4) × 語間隔倍率（どちらも標準なら 7 unit）

## ライセンス

MIT License（詳細は [LICENSE](LICENSE) を参照）
