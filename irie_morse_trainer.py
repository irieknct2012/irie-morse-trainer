#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Irie Lab Morse Trainer（モールス受信練習）Python版　欧文・和文対応

Copyright (c) 2026 Hiroki Irie
Released under the MIT License. See LICENSE.

必要なもの:
    pip install numpy sounddevice
  （sounddevice が無い場合は WAV ファイルを書き出すだけで動きます）

欧文の例:
    python irie_morse_trainer.py                    # ② 均等 A–Z、20 WPM、10グループ
    python irie_morse_trainer.py --preset 1         # ① 完全乱数 A–Z
    python irie_morse_trainer.py --preset 3 --wpm 18 --char-spacing 2   # ③ 均等 A–Z＋0–9
    python irie_morse_trainer.py --chars AZ,NUM,PUNCT --mode random

和文の例:
    python irie_morse_trainer.py --wabun                    # ② 均等 清音、15 WPM
    python irie_morse_trainer.py --wabun --preset 3         # ③ 均等 清音＋濁音・半濁音
    python irie_morse_trainer.py --wabun --chars アカサ      # ア行・カ行・サ行だけ
    python irie_morse_trainer.py --wabun --preset 4         # ④ ＋記号 ー 、 」 （ ）
    python irie_morse_trainer.py --wabun --preset 5         # ⑤ 略数字：額標の時刻（4桁）
    python irie_morse_trainer.py --wabun --preset 6         # ⑥ 略数字：数字だけのグループ

共通:
    --hr                本文の前に「HR HR」を送る
    --reveal group      1グループ送るごとに表示
    --wav practice.wav  再生せず WAV と答え（.txt）を保存
    -h                  全オプション

タイミング（HTML版と同じ）:
    1 unit = 1.2 / WPM 秒、短点 1、長点 3、符号内 1
    文字間 = 3 × 文字間隔倍率、語間 = (文字間 + 4) × 語間隔倍率  [unit]
和文符号は無線局運用規則 別表第1号による。濁音・半濁音は「清音＋゛/゜」の2符号で送る。
"""
import argparse
import datetime
import random
import sys
import time
import wave

import numpy as np

try:
    import sounddevice as sd
except Exception:  # 未インストール、またはオーディオデバイスなし
    sd = None

# ---------------- 符号表 ----------------
DIGITS = {
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
}
EUROPEAN = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.",
    "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..", "M": "--", "N": "-.",
    "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.", "S": "...", "T": "-", "U": "..-",
    "V": "...-", "W": ".--", "X": "-..-", "Y": "-.--", "Z": "--..",
    ".": ".-.-.-", ",": "--..--", "?": "..--..", "/": "-..-.", "=": "-...-",
    "+": ".-.-.", "-": "-....-", **DIGITS,
}
WABUN = {
    "イ": ".-", "ロ": ".-.-", "ハ": "-...", "ニ": "-.-.", "ホ": "-..", "ヘ": ".", "ト": "..-..",
    "チ": "..-.", "リ": "--.", "ヌ": "....", "ル": "-.--.", "ヲ": ".---", "ワ": "-.-", "カ": ".-..",
    "ヨ": "--", "タ": "-.", "レ": "---", "ソ": "---.", "ツ": ".--.", "ネ": "--.-", "ナ": ".-.",
    "ラ": "...", "ム": "-", "ウ": "..-", "ヰ": ".-..-", "ノ": "..--", "オ": ".-...", "ク": "...-",
    "ヤ": ".--", "マ": "-..-", "ケ": "-.--", "フ": "--..", "コ": "----", "エ": "-.---", "テ": ".-.--",
    "ア": "--.--", "サ": "-.-.-", "キ": "-.-..", "ユ": "-..--", "メ": "-...-", "ミ": "..-.-",
    "シ": "--.-.", "ヱ": ".--..", "ヒ": "--..-", "モ": "-..-.", "セ": ".---.", "ス": "---.-",
    "ン": ".-.-.", "゛": "..", "゜": "..--.", "ー": ".--.-",
    "、": ".-.-.-", "」": ".-.-..", "（": "-.--.-", "）": ".-..-.", **DIGITS,
}
# 数字の略体（略数字）。和文では 1=イ 2=ウ 3=ク 7=ハ 8=ホ 9=タ 0=ム と同じ符号になる
RYAKU = {"1": ".-", "2": "..-", "3": "...-", "4": "....-", "5": ".....",
         "6": "-....", "7": "-...", "8": "-..", "9": "-.", "0": "-"}
HORE, RATA = "-..---", "...-."   # 和文開始・終了（1符号として続けて送る）
HR = [EUROPEAN["H"], EUROPEAN["R"]]   # 「HR」（欧文の H と R）
DAKU = dict(zip("ガギグゲゴザジズゼゾダヂヅデドバビブベボ", "カキクケコサシスセソタチツテトハヒフヘホ"))
HANDAKU = dict(zip("パピプペポ", "ハヒフヘホ"))
ROWS = {"ア": "アイウエオ", "カ": "カキクケコ", "サ": "サシスセソ", "タ": "タチツテト", "ナ": "ナニヌネノ",
        "ハ": "ハヒフヘホ", "マ": "マミムメモ", "ヤ": "ヤユヨ", "ラ": "ラリルレロ", "ワ": "ワヲン"}

CHARSETS_EN = {"AZ": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "NUM": "0123456789", "PUNCT": ".,?/=+-"}
CHARSETS_JA = {"SEION": "".join(ROWS.values()), "WIWE": "ヰヱ", "DAKU": "".join(DAKU),
               "HANDAKU": "".join(HANDAKU), "CHOON": "ー",
               "KUGIRI": "、」", "KAKKO": "（）", "NUM": "0123456789", **ROWS}
PRESETS_EN = {"1": ("AZ", "random"), "2": ("AZ", "balanced"), "3": ("AZ,NUM", "balanced")}
PRESETS_JA = {"1": ("SEION", "random"), "2": ("SEION", "balanced"), "3": ("SEION,DAKU,HANDAKU", "balanced"),
              "4": ("SEION,DAKU,HANDAKU,CHOON,KUGIRI,KAKKO", "balanced"),
              "5": ("NUM", "time"),        # ⑤ 略数字：額標の時刻（4桁）
              "6": ("NUM", "balanced")}    # ⑥ 略数字：数字だけのグループ

FS = 48000
GROUPS_PER_LINE = 5


def codes_of(ch, wabun, ryaku=False):
    """1文字 → 送る符号のリスト（和文の濁音・半濁音は2符号）"""
    if ryaku and ch in RYAKU:
        return [RYAKU[ch]]
    if not wabun:
        return [EUROPEAN[ch]]
    if ch in DAKU:
        return [WABUN[DAKU[ch]], WABUN["゛"]]
    if ch in HANDAKU:
        return [WABUN[HANDAKU[ch]], WABUN["゜"]]
    return [WABUN[ch]]


# ---------------- 乱数 ----------------
def make_rng(seed):
    # seed 未指定時は OS の暗号用乱数（偏りなし）。指定時は再現可能な疑似乱数。
    return random.SystemRandom() if seed is None else random.Random(seed)


def build_pool(chars, wabun):
    table = CHARSETS_JA if wabun else CHARSETS_EN
    keys = [k.strip() for k in chars.split(",") if k.strip()]
    # 和文で「アカサ」のように行の頭文字を並べた指定も受け付ける
    if wabun and len(keys) == 1 and keys[0] not in table and all(c in ROWS for c in keys[0]):
        keys = list(keys[0])
    pool = []
    for key in keys:
        k = key if key in table else key.upper()
        if k not in table:
            sys.exit(f"--chars の指定が不正です: {key}（使えるもの: {', '.join(table)}）")
        pool.extend(c for c in table[k] if c not in pool)
    if not pool:
        sys.exit("出題文字が空です")
    return pool


def gen_random(pool, n_groups, glen, rng):
    """完全乱数：各文字を毎回独立に一様に選ぶ（偏り・連続も自然に起こる）"""
    return ["".join(rng.choice(pool) for _ in range(glen)) for _ in range(n_groups)]


def gen_time(n_groups, rng):
    """額標の時刻：時 00〜23、分 00〜59 を一様に選んだ4桁"""
    return [f"{rng.randrange(24):02d}{rng.randrange(60):02d}" for _ in range(n_groups)]


def gen_balanced(pool, n_groups, glen, rng):
    """均等：全文字を袋に入れてシャッフルし、袋が空になるまで重複なく出す。
    直前と同じ文字・グループ内の重複は避ける。"""
    out, bag, prev = [], [], None
    for _ in range(n_groups):
        s = ""
        for _ in range(glen):
            if not bag:
                bag = pool[:]
                rng.shuffle(bag)
            k = next((i for i, c in enumerate(bag) if c != prev and c not in s), None)
            if k is None:
                k = next((i for i, c in enumerate(bag) if c != prev), 0)
            c = bag.pop(k)
            s += c
            prev = c
        out.append(s)
    return out


# ---------------- 音の合成 ----------------
def synth(groups, wpm, freq, char_spacing, word_spacing, volume, wabun=False, hore=False, ryaku=False,
          hr=False, lead=0.4):
    """全体を1本の波形として合成。戻り値: (float32 波形, 各グループ終了時刻[秒])"""
    unit = 1.2 / wpm
    char_gap = 3 * char_spacing * unit
    word_gap = (3 * char_spacing + 4) * word_spacing * unit

    # 1) 発音イベントの時刻を計算（秒で積算 → 最後に標本番号へ丸めるのでずれが蓄積しない）
    events, group_ends = [], []
    t = lead

    def send(code):
        nonlocal t
        for e, sym in enumerate(code):
            d = (1 if sym == "." else 3) * unit
            events.append((t, d))
            t += d
            if e < len(code) - 1:
                t += unit

    if hr:  # HR HR
        for _ in range(2):
            send(HR[0])
            t += char_gap
            send(HR[1])
            t += word_gap
    if hore:
        send(HORE)
        t += word_gap
    for gi, grp in enumerate(groups):
        codes = [c for ch in grp for c in codes_of(ch, wabun, ryaku)]
        for ci, code in enumerate(codes):
            send(code)
            if ci < len(codes) - 1:
                t += char_gap
        group_ends.append(t)
        if gi < len(groups) - 1:
            t += word_gap
    if hore:
        t += word_gap
        send(RATA)
    total = t + 0.3

    # 2) 波形を作る（立ち上がり・立ち下がりは 5 ms の二乗余弦でクリック音を防ぐ）
    buf = np.zeros(int(round(total * FS)) + 1, dtype=np.float32)
    amp = 0.6 * (volume / 100.0) ** 2
    cache = {}
    for start, d in events:
        n = int(round(d * FS))
        if n not in cache:
            tt = np.arange(n) / FS
            w = np.sin(2 * np.pi * freq * tt)
            r = max(1, int(min(0.005, d * 0.25) * FS))
            env = np.ones(n)
            ramp = 0.5 - 0.5 * np.cos(np.pi * np.arange(r) / r)
            env[:r] = ramp
            env[-r:] = ramp[::-1]
            cache[n] = (amp * w * env).astype(np.float32)
        i0 = int(round(start * FS))
        buf[i0:i0 + n] += cache[n]
    return buf, group_ends


def write_wav(path, buf):
    pcm = (np.clip(buf, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FS)
        w.writeframes(pcm.tobytes())


# ---------------- 表示 ----------------
def format_sheet(groups):
    lines = []
    for i in range(0, len(groups), GROUPS_PER_LINE):
        lines.append(f"{i + 1:02d}: " + " ".join(groups[i:i + GROUPS_PER_LINE]))
    return "\n".join(lines)


def stats_text(groups, pool):
    s = "".join(groups)
    cnt = {c: s.count(c) for c in pool}
    adj = sum(1 for a, b in zip(s, s[1:]) if a == b)
    used = " ".join(f"{c}:{n}" for c, n in cnt.items() if n)
    missing = " ".join(c for c, n in cnt.items() if not n)
    txt = f"出現回数: {used}\n隣接同一文字: {adj} 回"
    if missing:
        txt += f"\n未出題: {missing}"
    return txt


def play(buf, group_ends, groups, reveal):
    """再生。reveal=='group' のときは1グループ送り終わるごとに表示する。"""
    sd.play(buf, FS)
    t0 = time.monotonic()
    try:
        if reveal == "group":
            for i, (g, end) in enumerate(zip(groups, group_ends)):
                if i % GROUPS_PER_LINE == 0:
                    print(("" if i == 0 else "\n") + f"{i + 1:02d}: ", end="", flush=True)
                wait = t0 + end - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                print(g, end=" ", flush=True)
            print()
        else:
            print("受信中…（Ctrl+C で停止）", flush=True)
        sd.wait()
    except KeyboardInterrupt:
        sd.stop()
        print("\n停止しました")


# ---------------- メイン ----------------
def main():
    ap = argparse.ArgumentParser(description="モールス受信練習（Irie Lab）欧文・和文")
    ap.add_argument("--wabun", action="store_true", help="和文で練習する")
    ap.add_argument("--preset", choices=["1", "2", "3", "4", "5", "6"], default="2",
                    help="欧文: 1=完全乱数A–Z, 2=均等A–Z, 3=均等A–Z＋0–9 ／ "
                         "和文: 1=完全乱数 清音, 2=均等 清音, 3=均等 清音＋濁音・半濁音, "
                         "4=均等 清音＋濁音・半濁音＋記号 ー、」（）, "
                         "5=略数字 額標の時刻（4桁）, 6=略数字 数字だけのグループ（既定 2）")
    ap.add_argument("--chars", help="出題文字の個別指定（カンマ区切り。preset より優先）。"
                                    "欧文: AZ,NUM,PUNCT ／ 和文: SEION,WIWE,DAKU,HANDAKU,CHOON,KUGIRI,KAKKO,NUM "
                                    "または行の頭文字（例: アカサ）")
    ap.add_argument("--mode", choices=["random", "balanced"], help="乱数方式。preset より優先")
    ap.add_argument("--wpm", type=float, help="速度（既定: 欧文 20、和文 15）")
    ap.add_argument("--freq", type=float, default=700, help="音程 Hz")
    ap.add_argument("--volume", type=float, default=50, help="音量 0–100")
    ap.add_argument("--char-spacing", type=float, default=1, help="文字間隔倍率（1, 1.5, 2, 3 など）")
    ap.add_argument("--word-spacing", type=float, default=1, help="語間隔倍率")
    ap.add_argument("--groups", type=int, default=10)
    ap.add_argument("--group-len", type=int, default=5)
    ap.add_argument("--hr", action="store_true", help="本文の前に「HR HR」を送る")
    ap.add_argument("--ryaku", action="store_true", help="和文で略数字（数字の略体）だけを練習する")
    ap.add_argument("--time", action="store_true", help="略数字を額標の時刻形式（4桁 0000〜2359）で出題する")
    ap.add_argument("--no-hore", action="store_true", help="和文で最初の「ホレ」・最後の「ラタ」を送らない")
    ap.add_argument("--reveal", choices=["end", "group"], default="end",
                    help="end=終了後に答え合わせ, group=1グループ送るごとに表示")
    ap.add_argument("--seed", type=int, help="乱数の種（同じ問題を再現したいとき）")
    ap.add_argument("--wav", help="再生せずに WAV を保存（答えは同名 _answer.txt）")
    a = ap.parse_args()

    wabun = a.wabun
    if a.preset in "456" and not wabun:
        sys.exit("--preset 4〜6 は和文（--wabun）専用です")
    if (a.ryaku or a.time) and not wabun:
        sys.exit("--ryaku / --time は和文（--wabun）専用です")
    chars, mode = (PRESETS_JA if wabun else PRESETS_EN)[a.preset]
    ryaku = a.preset in "56" or a.ryaku or a.time
    use_time = mode == "time" or a.time
    if ryaku:  # 略数字の練習は数字だけ（かなとは混ぜない）
        chars = "NUM"
        if mode == "time":
            mode = "balanced"
    else:
        chars = a.chars or chars
    mode = a.mode or mode
    wpm = a.wpm or (15 if wabun else 20)
    hore = wabun and not a.no_hore
    if not (5 <= wpm <= 60):
        sys.exit("--wpm は 5〜60 の範囲で指定してください")
    if a.groups < 1 or not (1 <= a.group_len <= 10):
        sys.exit("--groups は 1 以上、--group-len は 1〜10 で指定してください")

    pool = build_pool(chars, wabun)
    rng = make_rng(a.seed)
    gen = gen_balanced if mode == "balanced" else gen_random

    def make():
        if use_time:
            return gen_time(a.groups, rng)
        return gen(pool, a.groups, a.group_len, rng)

    def render(groups):
        return synth(groups, wpm, a.freq, a.char_spacing, a.word_spacing, a.volume, wabun, hore, ryaku, a.hr)

    print(f"{'和文' if wabun else '欧文'}  出題文字: {''.join(pool)}（{len(pool)}種類）  /  "
          f"方式: {'時刻（4桁）' if use_time else '均等' if mode == 'balanced' else '完全乱数'}  /  "
          f"{wpm:g} WPM, {a.freq:g} Hz, 文字間×{a.char_spacing:g}, 語間×{a.word_spacing:g}"
          + ("  /  ホレ・ラタあり" if hore else "") + ("  /  略数字" if ryaku else "") + ("  /  HR HR" if a.hr else ""))

    # WAV 出力モード（または sounddevice が無い場合）
    if a.wav or sd is None:
        groups = make()
        buf, _ = render(groups)
        path = a.wav or datetime.datetime.now().strftime("morse_%Y%m%d_%H%M%S.wav")
        write_wav(path, buf)
        txt = path.rsplit(".", 1)[0] + "_answer.txt"
        with open(txt, "w", encoding="utf-8") as f:
            f.write(format_sheet(groups) + "\n")
        if sd is None and not a.wav:
            print("※ sounddevice が無いため再生できません（pip install sounddevice）。WAV を保存しました。")
        print(f"音声: {path}（{len(buf) / FS:.0f} 秒）\n答え: {txt}")
        return

    groups = make()
    while True:
        buf, ends = render(groups)
        print(f"\n--- {a.groups}グループ × {4 if use_time else a.group_len}文字（約 {len(buf) / FS:.0f} 秒）---")
        play(buf, ends, groups, a.reveal)
        if a.reveal == "end":
            input("Enter で答えを表示 > ")
            print(format_sheet(groups))
        print(stats_text(groups, pool))
        cmd = input("\n[Enter] 次の問題 / r もう一度 / q 終了 > ").strip().lower()
        if cmd == "q":
            break
        if cmd != "r":
            groups = make()


if __name__ == "__main__":
    main()
