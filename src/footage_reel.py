"""Create a vertical automotive Reel using openly licensed real footage."""
from __future__ import annotations

import argparse
import asyncio
import os
import subprocess

from script import Scene, Script
from tts import DEFAULT_VOICE, synthesize

SOURCE_URL = "https://commons.wikimedia.org/wiki/Special:Redirect/file/Auto_mechanic_2.webm"
SOURCE_CREDIT = "Video: DaSupremo, Wikimedia Commons, CC BY-SA 4.0 (edited)."


def make_script() -> Script:
    scenes = [
        Scene(text="Двигатель трясёт на холостых? Не спеши менять свечи и катушки. Сначала нужно понять, почему мотор работает неровно."),
        Scene(text="Одна из причин — система зажигания: свечи, катушки или провода. Но похожие симптомы бывают и при подсосе воздуха."),
        Scene(text="Ещё проверь подачу топлива и показания датчиков. Неровная работа сама по себе не указывает на одну конкретную деталь."),
        Scene(text="Начни со считывания ошибок и проверки пропусков воспламенения. Затем проверяй свечи, катушки и впуск — по результатам диагностики."),
        Scene(text="Если Check Engine мигает или двигатель сильно трясёт, не нагружай мотор и обратись в сервис. Сохрани памятку, чтобы не менять детали наугад."),
    ]
    return Script(title="Двигатель троит на холостых: что проверить", scenes=scenes)


async def voice_all(sc: Script, workdir: str, voice: str) -> None:
    os.makedirs(workdir, exist_ok=True)
    for i, scene in enumerate(sc.scenes, 1):
        path = os.path.join(workdir, f"tts_{i:03d}.mp3")
        result = await synthesize(scene.text, path, voice=voice)
        scene.audio_path = result.path
        scene.duration = result.duration
        print(f"scene={i} duration={result.duration:.2f}s", flush=True)


def run(cmd: list[str]) -> None:
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        raise RuntimeError((p.stderr or "ffmpeg failed")[-3000:])


def write_srt(sc: Script, path: str) -> None:
    def ts(sec: float) -> str:
        h = int(sec // 3600); m = int((sec % 3600) // 60); s = sec % 60
        return f"{h:02d}:{m:02d}:{s:06.3f}".replace(".", ",")
    blocks = []
    cursor = 0.0
    for i, scene in enumerate(sc.scenes, 1):
        blocks.append(f"{i}\n{ts(cursor)} --> {ts(cursor + scene.duration)}\n{scene.text}\n")
        cursor += scene.duration
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(blocks))


def build(sc: Script, footage: str, out: str, workdir: str) -> None:
    audio = os.path.join(workdir, "narration.m4a")
    inputs: list[str] = []
    for scene in sc.scenes:
        inputs += ["-i", scene.audio_path]
    n = len(sc.scenes)
    graph = "".join(f"[{i}:a]" for i in range(n)) + f"concat=n={n}:v=0:a=1,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=44100[a]"
    run(["ffmpeg", "-hide_banner", "-v", "error", *inputs, "-filter_complex", graph,
         "-map", "[a]", "-c:a", "aac", "-b:a", "160k", "-y", audio])
    srt = os.path.join(workdir, "captions.srt")
    write_srt(sc, srt)
    # The source clip is portrait 1080x1920. Scale/crop defensively, loop to narration length.
    vf = f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,subtitles={srt}:force_style='FontName=DejaVu Sans,FontSize=26,Outline=2,Shadow=1,MarginV=190,Alignment=2'"
    run(["ffmpeg", "-hide_banner", "-v", "error", "-stream_loop", "-1", "-i", footage,
         "-i", audio, "-vf", vf, "-map", "0:v:0", "-map", "1:a:0", "-t", f"{sc.duration:.3f}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", "-y", out])


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--footage", required=True)
    p.add_argument("--out", default="car-reel.mp4")
    p.add_argument("--workdir", default=".footage-reel-work")
    p.add_argument("--voice", default=DEFAULT_VOICE)
    a = p.parse_args()
    if not os.path.isfile(a.footage) or os.path.getsize(a.footage) < 100000:
        raise RuntimeError("Licensed source footage is missing or unexpectedly small")
    os.makedirs(a.workdir, exist_ok=True)
    sc = make_script()
    asyncio.run(voice_all(sc, a.workdir, a.voice))
    sc.save(os.path.join(a.workdir, "script.json"))
    build(sc, a.footage, a.out, a.workdir)
    print(f"VIDEO_READY: {a.out}", flush=True)
    print(f"SOURCE_CREDIT: {SOURCE_CREDIT}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
