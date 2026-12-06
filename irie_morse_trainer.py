#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Irie Lab Morse Trainer（欧文・受信練習）Python版

Copyright (c) 2026 Hiroki Irie
Released under the MIT License. See LICENSE.

必要なもの:
    pip install numpy sounddevice
  （sounddevice が無い場合は WAV ファイルを書き出すだけで動きます）

使い方の例:
    python irie_morse_trainer.py                    # ② 均等 A–Z、20 WPM、10グループ
    python irie_morse_trainer.py --preset 1         # ① 完全乱数 A–Z
    python irie_morse_trainer.py --preset 3 --wpm 18 --char-spacing 2
    python irie_morse_trainer.py --reveal group     # 1グループ送るごとに表示
    python irie_morse_trainer.py --wav practice.wav # 再生せず WAV と答えのテキストを保存
    python irie_morse_trainer.py --chars AZ,19,0,PUNCT --mode random   # 個別指定

タイミング（HTML版と同じ）:
    1 unit = 1.2 / WPM 秒、短点 1、長点 3、符号内 1
    文字間 = 3 × 文字間隔倍率、語間 = (文字間 + 4) × 語間隔倍率  [unit]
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

MORSE = {
    "A": ".-", "B": "-...", "C": "-.-.", "D": "-..", "E": ".", "F": "..-.", "G": "--.",
    "H": "....", "I": "..", "J": ".---", "K": "-.-", "L": ".-..", "M": "--", "N": "-.",
    "O": "---", "P": ".--.", "Q": "--.-", "R": ".-.", "S": "...", "T": "-", "U": "..-",
    "V": "...-", "W": ".--", "X": "-..-", "Y": "-.--", "Z": "--..",
    "0": "-----", "1": ".----", "2": "..---", "3": "...--", "4": "....-",
    "5": ".....", "6": "-....", "7": "--...", "8": "---..", "9": "----.",
    ".": ".-.-.-", ",": "--..--", "?": "..--..", "/": "-..-.", "=": "-...-",
    "+": ".-.-.", "-": "-....-",
}
CHARSETS = {"AZ": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "19": "123456789", "0": "0", "PUNCT": ".,?/=+-"}
PRESETS = {
    "1": ("AZ", "random"),      # ① 完全乱数 A–Z
    "2": ("AZ", "balanced"),    # ② 均等 A–Z
    "3": ("AZ,19", "balanced"), # ③ 均等 A–Z＋1–9
}
FS = 48000
GROUPS_PER_LINE = 5


# ---------------- 乱数 ----------------
def make_rng(seed):
    # seed 未指定時は OS の暗号用乱数（偏りなし）。指定時は再現可能な疑似乱数。
    return random.SystemRandom() if seed is None else random.Random(seed)


def build_pool(chars):
    pool = []
    for key in chars.upper().split(","):
        key = key.strip()
        if key not in CHARSETS:
            sys.exit(f"--chars の指定が不正です: {key}（AZ, 19, 0, PUNCT から選択）")
        pool.extend(c for c in CHARSETS[key] if c not in pool)
    return pool


def gen_random(pool, n_groups, glen, rng):
    """完全乱数：各文字を毎回独立に一様に選ぶ（連続・偏りも自然に起こる）"""
    return ["".join(rng.choice(pool) for _ in range(glen)) for _ in range(n_groups)]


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
def synth(groups, wpm, freq, char_spacing, word_spacing, volume, lead=0.4):
    """全体を1本の波形として合成。戻り値: (float32 波形, 各グループ終了時刻[秒])"""
    unit = 1.2 / wpm
    char_gap = 3 * char_spacing * unit
    word_gap = (3 * char_spacing + 4) * word_spacing * unit

    # 1) 発音イベントの時刻を計算（秒で積算 → 最後に標本番号へ丸めるのでずれが蓄積しない）
    events, group_ends, t = [], [], lead
    for gi, grp in enumerate(groups):
        for ci, ch in enumerate(grp):
            code = MORSE[ch]
            for e, sym in enumerate(code):
                d = (1 if sym == "." else 3) * unit
                events.append((t, d))
                t += d
                if e < len(code) - 1:
                    t += unit
            if ci < len(grp) - 1:
                t += char_gap
        group_ends.append(t)
        if gi < len(groups) - 1:
            t += word_gap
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
    pcm = np.clip(buf, -1, 1)
    pcm = (pcm * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(FS)
        w.writeframes(pcm.tobytes())


# ---------------- 表示 ----------------
def format_sheet(groups):
    lines = []
    for i in range(0, len(groups), GROUPS_PER_LINE):
        row = groups[i:i + GROUPS_PER_LINE]
        lines.append(f"{i + 1:02d}: " + " ".join(row))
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
                    print(f"{'' if i == 0 else chr(10)}{i + 1:02d}: ", end="", flush=True)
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
    ap = argparse.ArgumentParser(description="欧文モールス受信練習（Irie Lab）")
    ap.add_argument("--preset", choices=["1", "2", "3"], default="2",
                    help="1=完全乱数A–Z, 2=均等A–Z（既定）, 3=均等A–Z＋1–9")
    ap.add_argument("--chars", help="出題文字を個別指定（AZ,19,0,PUNCT をカンマ区切り）。preset より優先")
    ap.add_argument("--mode", choices=["random", "balanced"], help="乱数方式。preset より優先")
    ap.add_argument("--wpm", type=float, default=20)
    ap.add_argument("--freq", type=float, default=700, help="音程 Hz")
    ap.add_argument("--volume", type=float, default=50, help="音量 0–100")
    ap.add_argument("--char-spacing", type=float, default=1, help="文字間隔倍率（1, 1.5, 2, 3 など）")
    ap.add_argument("--word-spacing", type=float, default=1, help="語間隔倍率")
    ap.add_argument("--groups", type=int, default=10)
    ap.add_argument("--group-len", type=int, default=5)
    ap.add_argument("--reveal", choices=["end", "group"], default="end",
                    help="end=終了後に答え合わせ, group=1グループ送るごとに表示")
    ap.add_argument("--seed", type=int, help="乱数の種（同じ問題を再現したいとき）")
    ap.add_argument("--wav", help="再生せずに WAV を保存（答えは同名 .txt）")
    a = ap.parse_args()

    chars, mode = PRESETS[a.preset]
    chars = a.chars or chars
    mode = a.mode or mode
    if not (5 <= a.wpm <= 60):
        sys.exit("--wpm は 5〜60 の範囲で指定してください")
    if a.groups < 1 or not (1 <= a.group_len <= 10):
        sys.exit("--groups は 1 以上、--group-len は 1〜10 で指定してください")

    pool = build_pool(chars)
    rng = make_rng(a.seed)
    gen = gen_balanced if mode == "balanced" else gen_random

    def make():
        return gen(pool, a.groups, a.group_len, rng)

    print(f"出題文字: {''.join(pool)}  /  方式: {'均等' if mode == 'balanced' else '完全乱数'}  /  "
          f"{a.wpm:g} WPM, {a.freq:g} Hz, 文字間×{a.char_spacing:g}, 語間×{a.word_spacing:g}")

    # WAV 出力モード（または sounddevice が無い場合）
    if a.wav or sd is None:
        groups = make()
        buf, _ = synth(groups, a.wpm, a.freq, a.char_spacing, a.word_spacing, a.volume)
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
        buf, ends = synth(groups, a.wpm, a.freq, a.char_spacing, a.word_spacing, a.volume)
        print(f"\n--- {a.groups}グループ × {a.group_len}文字（約 {len(buf) / FS:.0f} 秒）---")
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
