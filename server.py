#!/usr/bin/env python3
"""
Wyoming protocol bridge for faster-whisper (OpenAI-compatible STT API).

Wraps an existing faster-whisper server (e.g., http://192.168.2.25:8030)
as a Wyoming STT provider that Home Assistant can discover and use.

Usage:
    python server.py --whisper-url http://192.168.2.25:8030 --uri tcp://0.0.0.0:10300
"""

import argparse
import asyncio
import io
import logging
import wave
from functools import partial

import aiohttp
from wyoming.asr import Transcribe, Transcript
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.event import Event
from wyoming.info import AsrModel, AsrProgram, Attribution, Describe, Info
from wyoming.server import AsyncEventHandler, AsyncServer

_LOGGER = logging.getLogger(__name__)


class WhisperBridgeHandler(AsyncEventHandler):
    """Handle Wyoming STT events by forwarding audio to faster-whisper."""

    def __init__(
        self,
        wyoming_info: Info,
        whisper_url: str,
        model: str,
        language: str = "en",
        *args,
        **kwargs,
    ) -> None:
        super().__init__(*args, **kwargs)
        self.wyoming_info = wyoming_info
        self.whisper_url = whisper_url
        self.model = model
        self.default_language = self.language = language
        self.audio_buffer = bytearray()
        self.audio_rate = 16000
        self.audio_width = 2
        self.audio_channels = 1

    async def handle_event(self, event: Event) -> bool:
        if Describe.is_type(event.type):
            await self.write_event(self.wyoming_info.event())
            return True

        if AudioStart.is_type(event.type):
            start = AudioStart.from_event(event)
            self.audio_rate = start.rate
            self.audio_width = start.width
            self.audio_channels = start.channels
            self.audio_buffer = bytearray()
            return True

        if AudioChunk.is_type(event.type):
            chunk = AudioChunk.from_event(event)
            self.audio_buffer.extend(chunk.audio)
            return True

        if AudioStop.is_type(event.type):
            _LOGGER.info("Received %d bytes of audio, transcribing...", len(self.audio_buffer))
            text = await self._transcribe()
            _LOGGER.info("Transcript: %s", text)
            await self.write_event(Transcript(text=text).event())
            self.audio_buffer = bytearray()
            return True

        if Transcribe.is_type(event.type):
            # Transcription is wanted, audio follows. Home Assistant says in which language; without it Whisper guesses, and music became "Музыка".
            wanted = (Transcribe.from_event(event).language or "").replace("_", "-").split("-")[0].lower()
            self.language = wanted if wanted.isalpha() else self.default_language
            return True

        return True

    async def _transcribe(self) -> str:
        """Send audio buffer to faster-whisper and return transcript."""
        # Build WAV in memory
        wav_io = io.BytesIO()
        with wave.open(wav_io, "wb") as wav:
            wav.setnchannels(self.audio_channels)
            wav.setsampwidth(self.audio_width)
            wav.setframerate(self.audio_rate)
            wav.writeframes(self.audio_buffer)
        wav_bytes = wav_io.getvalue()

        try:
            async with aiohttp.ClientSession() as session:
                form = aiohttp.FormData()
                form.add_field(
                    "file",
                    wav_bytes,
                    filename="audio.wav",
                    content_type="audio/wav",
                )
                form.add_field("model", self.model)
                form.add_field("language", self.language)

                async with session.post(
                    f"{self.whisper_url}/v1/audio/transcriptions",
                    data=form,
                    timeout=aiohttp.ClientTimeout(total=30),
                ) as resp:
                    if resp.status == 200:
                        result = await resp.json()
                        return result.get("text", "").strip()
                    else:
                        body = await resp.text()
                        _LOGGER.error("Whisper API error %d: %s", resp.status, body)
                        return ""
        except Exception:
            _LOGGER.exception("Failed to transcribe audio")
            return ""


async def main() -> None:
    parser = argparse.ArgumentParser(description="Wyoming bridge for faster-whisper")
    parser.add_argument("--whisper-url", required=True, help="faster-whisper API URL")
    parser.add_argument("--model", default="Systran/faster-whisper-large-v3", help="Model name")
    parser.add_argument("--language", default="en", help="Language if the client doesn't name one")
    parser.add_argument("--uri", default="tcp://0.0.0.0:10300", help="Wyoming server URI")
    parser.add_argument("--debug", action="store_true", help="Enable debug logging")
    args = parser.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.debug else logging.INFO)

    wyoming_info = Info(
        asr=[
            AsrProgram(
                name="faster-whisper-bridge",
                description="Bridge to faster-whisper STT server",
                installed=True,
                version="1.0.0",
                attribution=Attribution(name="Systran", url="https://github.com/SYSTRAN/faster-whisper"),
                models=[
                    AsrModel(
                        name=args.model,
                        description="Faster Whisper Large v3",
                        installed=True,
                        version="3.0",
                        languages=["en"],
                        attribution=Attribution(name="Systran", url="https://github.com/SYSTRAN/faster-whisper"),
                    )
                ],
            )
        ]
    )

    server = AsyncServer.from_uri(args.uri)
    _LOGGER.info("Starting Wyoming whisper bridge on %s → %s", args.uri, args.whisper_url)

    await server.run(
        partial(
            WhisperBridgeHandler,
            wyoming_info,
            args.whisper_url,
            args.model,
            args.language,
        )
    )


if __name__ == "__main__":
    asyncio.run(main())
