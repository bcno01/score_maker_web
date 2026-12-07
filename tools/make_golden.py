"""テスト用のサンプルファイルと、デスクトップ版(Python)の出力を tests/fixtures に作る

使い方: python tools/make_golden.py
"""
import json
import random
import sys
import zipfile
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT.parent / "score_maker"))
sys.dont_write_bytecode = True

import mido  # noqa: E402

from loaders import load_file  # noqa: E402
from model import Note, Song, Track  # noqa: E402
from score_builder import ScoreSettings, build_musicxml  # noqa: E402

OUT = ROOT / "tests" / "fixtures"

# (開始拍, 長さ拍, 音高, 歌詞)
SEQ = [(0, .5, 67, "さ"), (.5, .5, 69, "く"), (1, 1, 71, "ら"), (2, 1, 74, "さ"), (3, .5, 73, "く"), (3.5, 1, 72, "ら"),
       (4.5, .5, 71, "-"), (5, 1 / 3, 69, "き"), (5 + 1 / 3, 1 / 3, 67, "ら"), (5 + 2 / 3, 1 / 3, 66, "り"),
       (6, 1.75, 67, "きゃ"), (7.75, .25, 62, "っ"), (8, 6, 78, "の"), (14.25, .75, 60, "ば"), (15, 1, 59, "す")]
PRE = 4  # 曲頭の空白1小節


def T(beats):
    return round(beats * 480)


def write_samples():
    mid = mido.MidiFile(ticks_per_beat=480, charset="latin1")
    meta, melody, chords = mido.MidiTrack(), mido.MidiTrack(), mido.MidiTrack()
    mid.tracks += [meta, melody, chords]
    meta.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(128)))
    meta.append(mido.MetaMessage("time_signature", numerator=4, denominator=4))
    melody.append(mido.MetaMessage("track_name", name="メロディ".encode("cp932").decode("latin-1")))
    chords.append(mido.MetaMessage("track_name", name="Bass chords"))

    def write(track, notes, channel):
        events = []
        for start, duration, pitch in notes:
            events += [(T(start), 1, pitch), (T(start + duration), 0, pitch)]
        last = 0
        for tick, on, pitch in sorted(events):
            track.append(mido.Message("note_on" if on else "note_off", note=pitch, velocity=80,
                                      time=tick - last, channel=channel))
            last = tick

    write(melody, [(s + PRE, d, p) for s, d, p, _ in SEQ], 0)
    write(chords, [(PRE + 4 * i, 4, p) for i in range(4) for p in (43, 47, 50)], 1)
    mid.save(OUT / "a.mid")

    def blick(beats):
        return int(round(beats * 705600000))

    svp = {"version": 119,
           "time": {"meter": [{"index": 0, "numerator": 4, "denominator": 4}], "tempo": [{"position": 0, "bpm": 128}]},
           "library": [],
           "tracks": [{"name": "歌", "groups": [],
                       "mainGroup": {"notes": [{"onset": blick(s), "duration": blick(d), "pitch": p, "lyrics": l}
                                               for s, d, p, l in SEQ]},
                       "mainRef": {"blickOffset": blick(PRE), "pitchOffset": 0, "isInstrumental": False}}]}
    (OUT / "a.svp").write_bytes(json.dumps(svp, ensure_ascii=False).encode("utf-8") + b"\0")

    # グループの範囲で前の1音と後ろの3音が隠れているトラックと、ミュートしたグループ
    group = {"uuid": "g-crop", "notes": [{"onset": blick(s), "duration": blick(d), "pitch": p, "lyrics": l}
                                         for s, d, p, l in SEQ]}
    muted = {"uuid": "g-mute", "notes": [{"onset": 0, "duration": blick(1), "pitch": 40, "lyrics": "x"}]}
    svp_b = dict(svp, library=[group, muted], tracks=[{
        "name": "範囲つき", "mainGroup": {"notes": []},
        "mainRef": {"blickOffset": 0, "isInstrumental": False},
        "groups": [
            {"groupID": "g-crop", "blickOffset": blick(PRE), "pitchOffset": 0, "isInstrumental": False,
             "blickAbsoluteBegin": blick(PRE + 0.5), "blickAbsoluteEnd": blick(PRE + 13)},
            {"groupID": "g-mute", "blickOffset": 0, "pitchOffset": 0, "isInstrumental": False, "mute": True,
             "blickAbsoluteBegin": 0, "blickAbsoluteEnd": -1},
        ]}])
    (OUT / "b.svp").write_bytes(json.dumps(svp_b, ensure_ascii=False).encode("utf-8"))

    notes = "".join(f"<note><t>{T(s)}</t><dur>{T(d)}</dur><n>{p}</n><y><![CDATA[{l}]]></y></note>"
                    for s, d, p, l in SEQ)
    (OUT / "a.vsqx").write_text(
        '<?xml version="1.0" encoding="UTF-8"?><vsq4 xmlns="http://www.yamaha.co.jp/vocaloid/schema/vsq4/">'
        "<masterTrack><seqName>テスト</seqName><resolution>480</resolution><preMeasure>1</preMeasure>"
        "<timeSig><m>0</m><nu>4</nu><de>4</de></timeSig><tempo><t>0</t><v>12800</v></tempo></masterTrack>"
        f"<vsTrack><name>歌</name><vsPart><t>1920</t>{notes}</vsPart></vsTrack></vsq4>", encoding="utf-8")

    vpr = {"title": "テスト",
           "masterTrack": {"tempo": {"events": [{"pos": 0, "value": 12800}]},
                           "timeSig": {"events": [{"bar": 0, "numer": 4, "denom": 4}]}},
           "tracks": [{"name": "歌", "parts": [{"pos": T(PRE), "notes": [
               {"pos": T(s), "duration": T(d), "number": p, "lyric": l} for s, d, p, l in SEQ]}]}]}
    with zipfile.ZipFile(OUT / "a.vpr", "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("Project/sequence.json", json.dumps(vpr, ensure_ascii=False))

    ust = ["[#VERSION]", "UST Version1.2", "[#SETTING]", "Tempo=128.00", "ProjectName=テスト"]
    current, index = 0, 0
    for s, d, p, l in SEQ:
        if T(s) > current:
            ust += [f"[#{index:04}]", f"Length={T(s) - current}", "Lyric=R", "NoteNum=60"]
            index += 1
        lyric = f"a {l}_C4" if index == 1 else l
        ust += [f"[#{index:04}]", f"Length={T(s + d) - T(s)}", f"Lyric={lyric}", f"NoteNum={p}"]
        index += 1
        current = T(s + d)
    ust.append("[#TRACKEND]")
    (OUT / "a.ust").write_bytes("\r\n".join(ust).encode("cp932"))

    notes = "".join(f'<Note Clock="{T(s + PRE) * 2}" PitchStep="{p % 12}" PitchOctave="{p // 12 - 1}" '
                    f'Duration="{T(d) * 2}" Lyric="{l}"/>' for s, d, p, l in SEQ)
    (OUT / "a.ccs").write_text(
        '<?xml version="1.0" encoding="utf-8"?><Scenario><Sequence><Scene><Units>'
        '<Unit Category="SingerSong" Group="g1"><Song><Tempo><Sound Clock="0" Tempo="128"/></Tempo>'
        '<Beat><Time Clock="0" Beats="4" BeatType="4"/></Beat>'
        f'<Score><Key Clock="0" Fifths="1" Mode="0"/>{notes}</Score></Song></Unit></Units>'
        '<Groups><Group Id="g1" Name="歌"/></Groups></Scene></Sequence></Scenario>', encoding="utf-8")


def camel(name):
    head, *rest = name.split("_")
    return head + "".join(w.title() for w in rest)


def as_js_song(song):
    return {
        "title": song.title, "ppq": song.ppq, "keyFifths": song.key_fifths,
        "tempos": song.tempos, "timeSigs": song.time_sigs,
        "tracks": [{"name": t.name, "isDrum": t.is_drum, "notes": [asdict(n) for n in t.notes]} for t in song.tracks],
    }


def random_case(trial):
    notes, tick = [], random.choice([0, 1000, 5000])
    ppq = random.choice([96, 120, 480, 960])
    snapped = trial % 3 == 0  # 打ち込みデータ（32分音符の位置にそろった音）
    if snapped:
        tick = 0
    for _ in range(random.randint(1, 50)):
        length = random.randint(1, 16) * ppq // 8 if snapped else random.randint(1, 2500)
        notes.append(Note(max(0, tick - random.choice([0, 0, 100])), tick + length, random.randint(30, 100),
                          random.choice(["あ", "-", "", "<&>", "うぉ"])))
        tick += length + random.choice([0, 0, ppq // 8, ppq] if snapped else [0, 0, 13, 700, 9000])
    if snapped:
        notes = [Note(n.start, n.end, n.pitch, n.lyric) for n in notes if n.start % (ppq // 8) == 0]
    song = Song(
        "x", ppq, [Track("a", notes), Track("b", notes[::2] or notes)],
        time_sigs=[(0, *random.choice([(4, 4), (3, 4), (6, 8), (7, 8), (5, 16), (2, 2), (12, 8)]))],
        tempos=[(0, 90.5), (tick // 2, random.choice([91.0, 133.33, 180.0]))],
    ).finalize()
    settings = ScoreSettings(
        title="t<&>", composer=random.choice(["", "c"]), lyricist=random.choice(["", "l"]), track_indices=[0, 1],
        melody=bool(trial % 2), grid=random.choice([0, 0, 8, 16, 32]), triplets=bool(trial % 3),
        melisma=random.choice(["mark", "slur"]), clef=random.choice(["auto", "treble", "treble8", "bass"]),
        key_fifths=random.choice([None, -7, -3, 0, 4, 7]), trim_leading=bool(trial % 5),
        measure_numbers=random.choice(["score", "file"]),
    )
    return song, settings


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    write_samples()
    files = {name: as_js_song(load_file(str(OUT / name)))
             for name in ("a.mid", "a.svp", "b.svp", "a.vsqx", "a.vpr", "a.ust", "a.ccs")}
    random.seed(7)
    cases = []
    for trial in range(80):
        song, settings = random_case(trial)
        cases.append({
            "song": as_js_song(song),
            "settings": {camel(k): v for k, v in asdict(settings).items()},
            "xml": build_musicxml(song, settings),
        })
    (OUT / "golden.json").write_text(json.dumps({"files": files, "cases": cases}, ensure_ascii=False),
                                     encoding="utf-8")
    print("wrote", len(files), "files and", len(cases), "cases")


if __name__ == "__main__":
    main()
