"""python -m pytest tests  (needs pytest, wyoming, aiohttp). The real program, over a real connection, with a stand-in for Whisper."""
import asyncio
import pathlib
import socket
import sys

import pytest
from aiohttp import web
from wyoming.asr import Transcribe, Transcript
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.client import AsyncTcpClient

SERVER = pathlib.Path(__file__).parent.parent / "server.py"


def port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


async def talk(*languages, args=()):
    got, texts = [], []

    async def whisper(request):
        got.append((await request.post()).get("language"))
        return web.json_response({"text": " Pause my music. "})
    app = web.Application()
    app.router.add_post("/v1/audio/transcriptions", whisper)
    run, w, b = web.AppRunner(app), port(), port()
    await run.setup()
    await web.TCPSite(run, "127.0.0.1", w).start()
    p = await asyncio.create_subprocess_exec(sys.executable, str(SERVER), "--whisper-url", f"http://127.0.0.1:{w}", "--uri", f"tcp://127.0.0.1:{b}", *args, stderr=asyncio.subprocess.DEVNULL)
    try:
        for _ in range(100):
            try:
                (await asyncio.open_connection("127.0.0.1", b))[1].close()
                break
            except OSError:
                await asyncio.sleep(0.05)
        async with AsyncTcpClient("127.0.0.1", b) as c:
            for x in languages:
                for e in ([] if x == "no Transcribe" else [Transcribe(language=x)]) + [AudioStart(16000, 2, 1), AudioChunk(16000, 2, 1, b"\0" * 3200), AudioStop()]:
                    await c.write_event(e.event())
                texts.append(Transcript.from_event(await asyncio.wait_for(c.read_event(), 5)).text)
    finally:
        p.terminate()
        await p.wait()
        await run.cleanup()
    assert texts == ["Pause my music."] * len(languages)
    return got


@pytest.mark.parametrize("asked,sent", [("en", "en"), ("en-US", "en"), ("en_GB", "en"), (None, "en"), ("", "en"), ("nl", "nl"), ("no Transcribe", "en")])
def test_the_language_reaches_whisper(asked, sent):
    assert asyncio.run(talk(asked)) == [sent]


def test_one_question_does_not_change_the_next():
    assert asyncio.run(talk("nl", None)) == ["nl", "en"]


def test_another_default():
    assert asyncio.run(talk(None, args=("--language", "de"))) == ["de"]
