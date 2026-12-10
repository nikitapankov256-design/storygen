"""Тематический генератор автомобильных Reels: первый проверочный сценарий."""
from __future__ import annotations

import argparse
import asyncio
import os

from script import Scene, Script
from tts import DEFAULT_VOICE, synthesize
from render import build


def make_script(topic: str) -> Script:
    # Технически осторожный сценарий: перечисляет возможные причины,
    # не ставит диагноз по одному симптому.
    scenes = [
        Scene(
            text="Машину тянет в сторону, и многие сразу думают, что сбился сход-развал. Но причин может быть несколько. Давай разберём, что проверить сначала.",
            heading="МАШИНУ ТЯНЕТ В СТОРОНУ?",
            caption="Не спеши винить сход-развал",
            background="0x101827", accent="0x55d6be", animation="zoom",
        ),
        Scene(
            text="Первое — давление и состояние шин. Разное давление слева и справа, повреждение шины или неравномерный износ могут влиять на прямолинейное движение.",
            heading="1. ПРОВЕРЬ ШИНЫ",
            caption="Давление • износ • повреждения",
            background="0x151d2b", accent="0xffc857", animation="slide",
        ),
        Scene(
            text="Второе — углы установки колёс. Нарушенный развал или схождение, а также разница углов слева и справа могут вызывать увод автомобиля.",
            heading="2. УГЛЫ УСТАНОВКИ",
            caption="Нужна проверка на стенде",
            background="0x101827", accent="0x55d6be", animation="fade",
        ),
        Scene(
            text="Третье — тормоза и подвеска. Подклинивающий суппорт, люфт в шарнирах или изношенные детали тоже могут быть причиной. По одному симптому точный диагноз не поставить.",
            heading="3. ТОРМОЗА И ПОДВЕСКА",
            caption="Проверь люфты и подклинивание",
            background="0x151d2b", accent="0xffc857", animation="slide",
        ),
        Scene(
            text="Начни с давления и осмотра шин. Если увод появился резко, есть вибрация, запах перегрева или машину сильно тянет — не продолжай поездку, пока не проверишь безопасность. Сохрани ролик и подпишись.",
            heading="СНАЧАЛА — БЕЗОПАСНОСТЬ",
            caption="Сохрани, чтобы не потерять",
            background="0x101827", accent="0x55d6be", animation="zoom",
        ),
    ]
    return Script(title=topic, scenes=scenes)


async def voice_all(sc: Script, workdir: str, voice: str) -> None:
    os.makedirs(workdir, exist_ok=True)
    for i, scene in enumerate(sc.scenes, 1):
        path = os.path.join(workdir, f"tts_{i:03d}.mp3")
        result = await synthesize(scene.text, path, voice=voice)
        scene.audio_path = result.path
        scene.duration = result.duration
        print(f"scene={i} duration={result.duration:.2f}s attempts={result.attempts}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--topic", default="Почему машину тянет в сторону")
    parser.add_argument("--out", default="car-reel.mp4")
    parser.add_argument("--workdir", default=".car-reel-work")
    parser.add_argument("--voice", default=DEFAULT_VOICE)
    args = parser.parse_args()

    sc = make_script(args.topic)
    print(f"TOPIC: {sc.title}", flush=True)
    asyncio.run(voice_all(sc, args.workdir, args.voice))
    sc.save(os.path.join(args.workdir, "script.json"))
    print(f"VOICE_DURATION: {sc.duration:.2f}s", flush=True)
    build(sc, args.out, args.workdir, with_subtitles=True)
    print(f"VIDEO_READY: {args.out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
