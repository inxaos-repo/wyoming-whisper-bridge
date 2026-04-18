# Wyoming Whisper Bridge

A [Wyoming protocol](https://github.com/rhasspy/wyoming) bridge that wraps an existing [faster-whisper](https://github.com/SYSTRAN/faster-whisper) server (OpenAI-compatible API) as a Speech-to-Text provider for Home Assistant voice pipelines.

## Why?

If you already have faster-whisper running (standalone, in a container, on a GPU box), this bridge exposes it to Home Assistant via the Wyoming protocol — no need to run a second instance.

## Quick Start

### Docker (recommended)

```bash
docker run -d --name wyoming-whisper-bridge \
  --restart unless-stopped \
  -p 10300:10300 \
  ghcr.io/inxaos-repo/wyoming-whisper-bridge:main \
  --whisper-url http://YOUR_WHISPER_HOST:8030 \
  --uri tcp://0.0.0.0:10300
```

### Python

```bash
pip install -r requirements.txt
python server.py --whisper-url http://localhost:8030 --uri tcp://0.0.0.0:10300
```

## Home Assistant Setup

1. **Settings → Integrations → Add Integration → Wyoming Protocol**
2. Host: `<bridge-host>`, Port: `10300`
3. Create/edit a Voice Pipeline and select the new STT engine

## Options

| Flag | Default | Description |
|------|---------|-------------|
| `--whisper-url` | required | URL of faster-whisper API |
| `--model` | `Systran/faster-whisper-large-v3` | Model name to report |
| `--uri` | `tcp://0.0.0.0:10300` | Wyoming server bind address |
| `--debug` | off | Enable debug logging |

## License

MIT
