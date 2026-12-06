# Irie Lab Morse Trainer（欧文モールス受信練習）

欧文モールス符号の受信練習用ツールです。ブラウザ版（HTML）と Python 版があります。

## 練習メニュー

| メニュー | 出題文字 | 乱数の出し方 |
|---|---|---|
| ① 完全乱数 | A–Z | 毎回独立に一様に選ぶ（偏り・連続も自然に起こる） |
| ② 均等出題（既定） | A–Z | 全文字を一巡させる。同じ文字の連続・グループ内重複なし |
| ③ 均等出題＋数字 | A–Z、1–9 | ②と同じ |

0 と記号（. , ? / = + -）は個別に追加できます。答えは5文字ずつのグループで、1行に5グループずつ表示します。

## ブラウザ版

`index.html` をブラウザで開くだけで使えます（インストール不要）。
GitHub Pages を有効にすると、スマートフォンからも URL で使えます。

ブラウザ版へのリンクURL: https://irieknct2012.github.io/irie-morse-trainer/

キー操作：Space＝再生／停止、N＝新しい問題、A＝答えを表示

## Python 版

```
pip install -r requirements.txt
python irie_morse_trainer.py                      # ② 均等 A–Z、20 WPM
python irie_morse_trainer.py --preset 1           # ① 完全乱数
python irie_morse_trainer.py --preset 3 --wpm 18 --char-spacing 2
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
