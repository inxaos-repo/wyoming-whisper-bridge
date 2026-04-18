# CLAUDE.md — wyoming-whisper-bridge

## What This Is
A Wyoming protocol bridge that wraps an existing faster-whisper server (OpenAI-compatible STT API) for Home Assistant voice pipelines.

## Architecture
- Single Python file (server.py) — no framework, minimal dependencies
- Receives audio via Wyoming protocol, forwards to faster-whisper HTTP API, returns transcript
- Runs as a Docker container on the same host as faster-whisper for minimal latency

## Key Files
- `server.py` — The entire bridge (WhisperBridgeHandler class)
- `Dockerfile` — python:3.12-slim based, GHCR-labeled
- `.github/workflows/build.yml` — Builds + pushes to GHCR on push to main or tag

## Dependencies
- `wyoming>=1.5.0` — Wyoming protocol library (AsyncServer, event types)
- `aiohttp>=3.9.0` — HTTP client for faster-whisper API

## Production Deployment
- Runs on Ix (192.168.2.25) with `--network host`
- Port 10300 (Wyoming STT)
- Upstream: faster-whisper at 127.0.0.1:8030
- Managed by Ansible role `inference-stack` in homelab-infra repo

## Pitfalls
- Wyoming Info classes (AsrModel, AsrProgram) require `version` parameter — omitting it causes TypeError
- Audio buffer must be converted to WAV format before sending to whisper API
- Use `aiohttp.FormData` for multipart upload (not JSON)

