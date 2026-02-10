# Elderly Care Assistant - AI Coding Guidelines

## Project Overview

**Elderly Care Assistant** is a multi-modal elderly health monitoring and AI chat system combining:
- **Web Dashboard** (`app_dashboard.py`) - Gradio-based UI with real-time health metrics visualization
- **AI Chat Backend** (`coze_service.py`) - Coze SDK integration for conversational AI
- **Health Data Service** (`health_service.py`) - Health metric simulation and normalization
- **Realtime Voice** (`realtime_voice_handler.py`) - WebSocket-based speech I/O (Volcengine/Doubao API)

The system targets elderly users with gentle, accessible voice interactions and real-time health monitoring.

## Architecture & Data Flow

### Primary Application Flow: `app_dashboard.py`
```
User UI (Gradio)
  ↓
  ├─ Health Metrics Display (real-time cards with status: normal/abnormal)
  │   └─ health_service.get_current_metrics() → HTML rendering
  │
  └─ Chat Interface + Voice
      ├─ coze_service.chat_stream() → AI responses (text)
      └─ [Optional] realtime_voice_handler → ASR/TTS via WebSocket
```

### Key Service Boundaries

1. **CozeService** (`coze_service.py`)
   - Wrapper around official `cozepy` SDK
   - Manages conversation context with `conversation_contexts` dict
   - Returns **generators** for streaming responses (not batched)
   - Optional voice handler integration (lazy-loaded)

2. **HealthService** (`health_service.py`)
   - Currently generates **mock data** (not live sources)
   - Normalizes metrics with status classifications (normal/abnormal)
   - Health ranges: HR [60-100], O2 [95-100], BP systolic [90-140], sugar [3.9-6.1]

3. **RealtimeVoiceHandler** (`realtime_voice_handler.py`)
   - **Async-only** WebSocket client for Volcengine/Doubao realtime API
   - Binary protocol: custom header format + gzip-compressed JSON payloads
   - Handles: ASR (speech→text), TTS (text→speech synthesis)
   - Separate Python 3.7+ environment setup in `python3.7/`

## Critical Conventions & Patterns

### Configuration Management
- **Environment Variables via `.env`**: All API keys loaded through `config.py` + `python-dotenv`
- **Required Keys**: `COZE_API_KEY`, `COZE_BOT_ID`, `COZE_USER_ID` must exist or defaults fail silently
- **Audio Settings**: Fixed 16kHz mono PCM (hardcoded in `config.py`)
- **Gradio Server**: Default localhost:7860, controlled by `GRADIO_*` env vars

### Streaming vs Batch Responses
- **CozeService.chat_stream()**: Returns `Generator[str, None, None]` - yields incremental text chunks
- **CozeService.chat()**: Non-streaming - concatenates stream result (slower, simpler)
- Gradio UI uses streaming for progressive display
- History context: only keeps last `MAX_HISTORY_LENGTH` (default 10) messages

### Message History Format
Chat history is **list of dicts** with `role` (user/assistant) + `content` fields:
```python
chat_history = [
    {"role": "user", "content": "How are you?"},
    {"role": "assistant", "content": "I'm doing well..."}
]
```
Pass to `chat_stream(message, chat_history=chat_history)` for context awareness.

### Health Metrics Structure
Metrics returned by `health_service.get_current_metrics()` are dicts with:
- `title`, `subtitle`, `value`, `unit`, `decimals`, `status` (abnormal/normal)
- Rendered as HTML cards with color-coded backgrounds (red=abnormal, green=normal)
- Demo data: mock values generated each call, not persistent storage

### Error Handling Pattern
Services yield/return error strings with emoji prefix (`❌ ...`) instead of raising exceptions:
```python
yield f"❌ Error message: {str(e)}"
```
UI displays these directly; no try-catch needed in most flows.

## Developer Workflows

### Local Development Setup
```bash
# Install dependencies
pip install -r requirements.txt

# Configure environment
# Copy .env.example to .env and fill in API keys:
#   COZE_API_KEY=pat_...
#   COZE_BOT_ID=...

# Run dashboard
python app_dashboard.py
# Access at http://127.0.0.1:7860
```

### Voice Testing (Python 3.7 Subfolder)
Separate realtime voice uses legacy Python 3.7 environment:
```bash
cd python3.7
# Configure config.py with Volcengine credentials
python main.py --format=pcm              # Microphone input
python main.py --audio=whoareyou.wav     # File input
python main.py --mod=text --recv_timeout=120  # Text-only mode
```

### Testing Patterns
- **test_voice_orchestrator_with_wav.py**: Tests voice handler with WAV file playback
- **test_auto_tts.py**: Tests TTS synthesis pipeline
- No formal test framework; scripts validate isolated components

## Integration Points & Dependencies

### External APIs
- **Coze** (`cozepy` SDK): Chat completions with bot context
- **Volcengine/Doubao**: Realtime speech via WebSocket (custom binary protocol)
- **Gradio**: UI rendering + event handling

### Data Files
- **healthydata.csv / health_data.xlsx**: Mock health data source (currently unused in dashboard)
- **whoareyou.wav**: Test audio file for voice handler

### Cross-Component Communication
- `app_dashboard.py` imports `coze_service` + `health_service` as singletons
- No inter-service dependencies (health ↔ coze are independent)
- Voice handler is optional (lazy import, handles missing gracefully)

## Code Style & Patterns

### Naming Conventions
- English comments in code (with occasional Chinese for UI text)
- Service classes: `*Service` (CozeService, HealthService)
- HTML generation functions: `get_*_html()`
- Async functions: explicit `async def`, use `asyncio.run()`

### Type Hints
- Used moderately (not strict enforcement)
- Generator returns: `Generator[str, None, None]`
- Optional fields: `Optional[Dict]`

### Gradio-Specific Patterns
- HTML components for styled metrics display
- `gr.State()` for persistent conversation tracking
- Event listeners: `on_change`, `on_click` callbacks
- Streaming output via generator-yielding functions

## Deployment Considerations

- **Gradio Share**: Optional public link via `GRADIO_SHARE=true`
- **Hosted on ModelScope**: README references ModelScope deployment (Gradio/Streamlit compatible)
- **API Key Security**: Hardcoded defaults in `config.py` → **use .env in production**
- **Audio Processing**: 16kHz mono required; voice handler handles PCM encoding

## Pitfalls to Avoid

1. **Hardcoded API Keys**: Config has defaults; override with `.env` before production
2. **Python Version Mismatch**: Main app ≈3.8+, voice components tested on 3.7
3. **Async Context**: RealtimeVoiceHandler is async-only; don't call from sync contexts without wrapper
4. **Memory Leaks**: Long-running voice sessions must close WebSocket explicitly (call `handler.close()`)
5. **History Explosion**: Chat history grows unbounded; truncate via `MAX_HISTORY_LENGTH` constant

## Quick Reference: Key Files

| File | Purpose | Key Class/Function |
|------|---------|-------------------|
| `app_dashboard.py` | Main Gradio app | `HealthDashboard` class |
| `coze_service.py` | AI chat backend | `CozeService.chat_stream()` |
| `health_service.py` | Health metrics | `HealthService.get_current_metrics()` |
| `realtime_voice_handler.py` | Voice I/O | `RealtimeVoiceHandler` (async) |
| `config.py` | Settings + env loading | API keys, audio config |
| `python3.7/main.py` | Legacy voice CLI | Volcengine realtime test |
| `python3.7/protocol.py` | Binary protocol helpers | Header generation, message parsing |
