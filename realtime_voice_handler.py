"""
RealtimeVoiceHandler - Unified async handler for Doubao/Volcengine Realtime Dialogue
Handles ASR/TTS events over WebSocket with normalized event format
"""
import asyncio
import gzip
import json
import uuid
from typing import Dict, Any, Optional
import websockets


class RealtimeVoiceHandler:
    """
    Async handler for Volcengine Realtime Dialogue WebSocket API
    
    Features:
    - Connection lifecycle management (connect, close)
    - Audio input streaming (PCM16LE 16kHz mono)
    - Event normalization (ASR, TTS, session events)
    - Configurable input modes
    """
    
    # Protocol constants
    PROTOCOL_VERSION = 0b0001
    DEFAULT_HEADER_SIZE = 0b0001
    
    # Message types
    CLIENT_FULL_REQUEST = 0b0001
    CLIENT_AUDIO_ONLY_REQUEST = 0b0010
    SERVER_FULL_RESPONSE = 0b1001
    SERVER_ACK = 0b1011
    SERVER_ERROR_RESPONSE = 0b1111
    
    # Message flags
    NO_SEQUENCE = 0b0000
    POS_SEQUENCE = 0b0001
    NEG_SEQUENCE = 0b0010
    NEG_SEQUENCE_1 = 0b0011
    MSG_WITH_EVENT = 0b0100
    
    # Serialization/Compression
    NO_SERIALIZATION = 0b0000
    JSON = 0b0001
    GZIP = 0b0001
    
    # Event codes
    EVENT_ASR_END = 459  # ASR final result
    EVENT_TTS_END = 359  # TTS synthesis complete
    EVENT_SESSION_END_152 = 152  # Session end event 1
    EVENT_SESSION_END_153 = 153  # Session end event 2
    
    def __init__(
        self,
        app_id: str,
        access_token: str,
        base_url: str = "wss://openspeech.bytedance.com/api/v3/realtime/dialogue",
        input_mod: str = "audio",
        session_id: Optional[str] = None,
        bot_config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize the handler
        
        Args:
            app_id: Volcengine App ID
            access_token: Access token for authentication
            base_url: WebSocket endpoint URL
            input_mod: Input mode - "audio", "text", or "audio_file"
            session_id: Optional session ID (will be generated if not provided)
            bot_config: Optional bot configuration overrides
        """
        self.app_id = app_id
        self.access_token = access_token
        self.base_url = base_url
        self.input_mod = input_mod
        self.session_id = session_id or str(uuid.uuid4())
        self.bot_config = bot_config or {}
        
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.logid: str = ""
        
    async def connect(self) -> None:
        """
        Establish WebSocket connection and start session
        
        Steps:
        1. Open WebSocket connection with auth headers
        2. Send StartConnection request
        3. Send StartSession request with input_mod configuration
        """
        # Build auth headers
        headers = {
            "X-Api-App-ID": self.app_id,
            "X-Api-Access-Key": self.access_token,
            "X-Api-Resource-Id": "volc.speech.dialog",
            "X-Api-App-Key": "PlgvMymc7f3tQnJ6",
            "X-Api-Connect-Id": str(uuid.uuid4()),
        }
        
        print(f"[RealtimeVoiceHandler] Connecting to {self.base_url}")
        self.ws = await websockets.connect(
            self.base_url,
            additional_headers=headers,
            ping_interval=None
        )
        
        # Extract logid from response headers
        try:
            self.logid = self.ws.response_headers.get("X-Tt-Logid", "")
            print(f"[RealtimeVoiceHandler] Connected, logid: {self.logid}")
        except AttributeError:
            self.logid = ""
        
        # Step 1: StartConnection request
        await self._send_start_connection()
        response = await self.ws.recv()
        parsed = self._parse_response(response)
        print(f"[RealtimeVoiceHandler] StartConnection response: {parsed}")
        
        # Step 2: StartSession request with input_mod
        await self._send_start_session()
        response = await self.ws.recv()
        parsed = self._parse_response(response)
        print(f"[RealtimeVoiceHandler] StartSession response: {parsed}")
        
    async def send_audio_frame(self, pcm16le_bytes: bytes) -> None:
        """
        Send one audio frame (PCM16LE 16kHz mono)
        
        Args:
            pcm16le_bytes: Raw PCM audio bytes
                          Default: 3200 samples = 6400 bytes (~200ms at 16kHz)
        """
        if not self.ws:
            raise RuntimeError("Not connected. Call connect() first.")
        
        # Build audio-only request (message type 200)
        request = bytearray(self._generate_header(
            message_type=self.CLIENT_AUDIO_ONLY_REQUEST,
            serial_method=self.NO_SERIALIZATION
        ))
        request.extend(int(200).to_bytes(4, 'big'))  # message_id = 200
        
        # Add session ID
        request.extend(len(self.session_id).to_bytes(4, 'big'))
        request.extend(str.encode(self.session_id))
        
        # Add compressed audio payload
        payload_bytes = gzip.compress(pcm16le_bytes)
        request.extend(len(payload_bytes).to_bytes(4, 'big'))
        request.extend(payload_bytes)
        
        await self.ws.send(request)
    
    async def send_tts_text(self, text: str, is_start: bool = True, is_end: bool = True) -> None:
        """
        Send text for TTS synthesis
        
        For complete single-shot TTS, call with default params (start=True, end=True).
        For streaming TTS, make multiple calls:
          1. send_tts_text(text_part1, is_start=True, is_end=False)
          2. send_tts_text(text_part2, is_start=False, is_end=False)
          3. send_tts_text("", is_start=False, is_end=True)
        
        Args:
            text: Text to synthesize into speech
            is_start: Whether this is the start of TTS text stream
            is_end: Whether this is the end of TTS text stream
        """
        if not self.ws:
            raise RuntimeError("Not connected. Call connect() first.")
        
        # If this is a complete single-shot TTS request (start=True, end=True),
        # send it in two messages as the API expects for proper flow control
        if is_start and is_end and text:
            # Send start message with content
            await self._send_tts_message(text, is_start=True, is_end=False)
            # Send end message
            await self._send_tts_message("", is_start=False, is_end=True)
        else:
            # Send as-is for streaming mode
            await self._send_tts_message(text, is_start=is_start, is_end=is_end)
    
    async def _send_tts_message(self, text: str, is_start: bool, is_end: bool) -> None:
        """
        Internal method to send a single TTS message
        
        Args:
            text: Text content
            is_start: Start flag
            is_end: End flag
        """
        # Build TTS text request payload (message_id 500 format)
        payload = {
            "start": is_start,
            "end": is_end,
            "content": text
        }
        
        # Serialize and compress
        payload_bytes = str.encode(json.dumps(payload))
        payload_bytes = gzip.compress(payload_bytes)
        
        # Build full request (message_id 500 for TTS text)
        request = bytearray(self._generate_header())
        request.extend(int(500).to_bytes(4, 'big'))  # message_id = 500 (ChatTTSText)
        
        # Add session ID
        request.extend(len(self.session_id).to_bytes(4, 'big'))
        request.extend(str.encode(self.session_id))
        
        # Add payload
        request.extend(len(payload_bytes).to_bytes(4, 'big'))
        request.extend(payload_bytes)
        
        await self.ws.send(request)
    
    async def finish_audio_input(self) -> None:
        """
        Signal end of audio input stream
        Sends a finish audio message to trigger ASR finalization
        """
        if not self.ws:
            raise RuntimeError("Not connected. Call connect() first.")
        
        # Send FinishAudio message (message_id = 201)
        request = bytearray(self._generate_header())
        request.extend(int(201).to_bytes(4, 'big'))  # message_id = 201 (FinishAudio)
        
        # Add session ID
        request.extend(len(self.session_id).to_bytes(4, 'big'))
        request.extend(str.encode(self.session_id))
        
        # Empty payload
        payload_bytes = gzip.compress(b'{}')
        request.extend(len(payload_bytes).to_bytes(4, 'big'))
        request.extend(payload_bytes)
        
        await self.ws.send(request)
        print(f"[RealtimeVoiceHandler] Audio input finished (message_id=201 sent)")
        
    async def receive_raw(self) -> Dict[str, Any]:
        """
        Receive and parse one raw server response
        
        Returns:
            dict with keys: message_type, event?, session_id, payload_msg, payload_size
        """
        if not self.ws:
            raise RuntimeError("Not connected. Call connect() first.")
        
        response = await self.ws.recv()
        return self._parse_response(response)
    
    def normalize_event(self, resp: Dict[str, Any]) -> Dict[str, Any]:
        """
        Normalize raw server response into unified event format
        
        Args:
            resp: Raw parsed response from receive_raw()
            
        Returns:
            Normalized event dict with mandatory fields:
            - type: Event type (tts_audio, tts_end, asr_final, asr_partial, session_end, error)
            - session_id: Session identifier
            Optional fields:
            - text: ASR transcription text
            - audio: TTS audio bytes (raw, no re-encoding)
            - raw: Original raw response for debugging
        """
        normalized = {
            "session_id": resp.get("session_id", ""),
            "raw": resp
        }
        
        message_type = resp.get("message_type")
        event_code = resp.get("event")
        payload_msg = resp.get("payload_msg")
        
        # Handle errors
        if message_type == "SERVER_ERROR_RESPONSE" or resp.get("code"):
            normalized["type"] = "error"
            normalized["message"] = str(payload_msg)
            return normalized
        
        # TTS audio chunk (SERVER_ACK with bytes payload)
        if message_type == "SERVER_ACK" and isinstance(payload_msg, bytes):
            normalized["type"] = "tts_audio"
            normalized["audio"] = payload_msg
            return normalized
        
        # Event-based responses (FULL_RESPONSE with event code)
        if message_type == "SERVER_FULL_RESPONSE" and event_code:
            
            # TTS synthesis complete (event 359)
            if event_code == self.EVENT_TTS_END:
                normalized["type"] = "tts_end"
                return normalized
            
            # TTS start/control events (event 350, 351, etc.)
            if 350 <= event_code < 359:
                # These are TTS control/status events, treat as informational
                normalized["type"] = "tts_status"
                normalized["event_code"] = event_code
                normalized["payload"] = payload_msg
                return normalized
            
            # ASR final result (event 459)
            if event_code == self.EVENT_ASR_END:
                normalized["type"] = "asr_final"
                # Extract text from payload
                if isinstance(payload_msg, dict):
                    # Try multiple possible fields
                    asr_text = payload_msg.get("content", "")
                    if not asr_text and "results" in payload_msg:
                        # Try results array format
                        results = payload_msg.get("results", [])
                        if results and len(results) > 0:
                            asr_text = results[0].get("text", "")
                    normalized["text"] = asr_text
                else:
                    normalized["text"] = ""
                return normalized
            
            # Session end events
            if event_code in [self.EVENT_SESSION_END_152, self.EVENT_SESSION_END_153]:
                normalized["type"] = "session_end"
                return normalized
            
            # ASR partial result (optional - if available)
            # Event code ~450-458 are typically partial results
            # Event code 451 with is_soft_finished=True means final result
            if 450 <= event_code < 459:
                # Check if this is actually a final result (soft finish)
                is_final = False
                if isinstance(payload_msg, dict):
                    results = payload_msg.get("results", [])
                    if results and len(results) > 0:
                        is_soft_finished = results[0].get("is_soft_finished", False)
                        if is_soft_finished:
                            is_final = True
                
                # Determine event type
                if is_final:
                    normalized["type"] = "asr_final"
                else:
                    normalized["type"] = "asr_partial"
                
                # Extract text from payload
                if isinstance(payload_msg, dict):
                    # Try multiple possible fields
                    asr_text = payload_msg.get("content", "")
                    if not asr_text and "results" in payload_msg:
                        # Try results array format
                        results = payload_msg.get("results", [])
                        if results and len(results) > 0:
                            asr_text = results[0].get("text", "")
                    normalized["text"] = asr_text
                else:
                    normalized["text"] = ""
                return normalized
        
        # Unknown/unhandled event - log for debugging
        normalized["type"] = "unknown"
        normalized["event_code"] = event_code
        normalized["message_type"] = message_type
        print(f"[RealtimeVoiceHandler] Unknown event: code={event_code}, type={message_type}")
        return normalized
    
    async def close(self) -> None:
        """
        Close connection in proper order:
        1. Finish session
        2. Finish connection
        3. Close WebSocket
        """
        if not self.ws:
            return
        
        try:
            # Step 1: Finish session
            await self._send_finish_session()
            
            # Step 2: Finish connection
            await self._send_finish_connection()
            response = await self.ws.recv()
            parsed = self._parse_response(response)
            print(f"[RealtimeVoiceHandler] FinishConnection response: {parsed}")
            
        except Exception as e:
            print(f"[RealtimeVoiceHandler] Error during close: {e}")
        finally:
            # Step 3: Close socket
            await self.ws.close()
            print(f"[RealtimeVoiceHandler] Connection closed")
            self.ws = None
    
    # ==================== Private methods ====================
    
    def _generate_header(
        self,
        version: int = PROTOCOL_VERSION,
        message_type: int = CLIENT_FULL_REQUEST,
        message_type_specific_flags: int = MSG_WITH_EVENT,
        serial_method: int = JSON,
        compression_type: int = GZIP,
        reserved_data: int = 0x00,
        extension_header: bytes = bytes()
    ) -> bytearray:
        """Generate protocol header"""
        header = bytearray()
        header_size = int(len(extension_header) / 4) + 1
        header.append((version << 4) | header_size)
        header.append((message_type << 4) | message_type_specific_flags)
        header.append((serial_method << 4) | compression_type)
        header.append(reserved_data)
        header.extend(extension_header)
        return header
    
    def _parse_response(self, res: bytes) -> Dict[str, Any]:
        """Parse binary server response into dict"""
        if isinstance(res, str):
            return {}
        
        # Parse header
        protocol_version = res[0] >> 4
        header_size = res[0] & 0x0f
        message_type = res[1] >> 4
        message_type_specific_flags = res[1] & 0x0f
        serialization_method = res[2] >> 4
        message_compression = res[2] & 0x0f
        reserved = res[3]
        header_extensions = res[4:header_size * 4]
        payload = res[header_size * 4:]
        
        result = {}
        payload_msg = None
        payload_size = 0
        start = 0
        
        if message_type == self.SERVER_FULL_RESPONSE or message_type == self.SERVER_ACK:
            result['message_type'] = 'SERVER_FULL_RESPONSE'
            if message_type == self.SERVER_ACK:
                result['message_type'] = 'SERVER_ACK'
            
            # Parse sequence number
            if message_type_specific_flags & self.NEG_SEQUENCE > 0:
                result['seq'] = int.from_bytes(payload[:4], "big", signed=False)
                start += 4
            
            # Parse event code
            if message_type_specific_flags & self.MSG_WITH_EVENT > 0:
                result['event'] = int.from_bytes(payload[:4], "big", signed=False)
                start += 4
            
            payload = payload[start:]
            
            # Parse session ID
            session_id_size = int.from_bytes(payload[:4], "big", signed=True)
            session_id = payload[4:session_id_size + 4]
            result['session_id'] = str(session_id, 'utf-8')
            payload = payload[4 + session_id_size:]
            
            # Parse payload
            payload_size = int.from_bytes(payload[:4], "big", signed=False)
            payload_msg = payload[4:]
            
        elif message_type == self.SERVER_ERROR_RESPONSE:
            code = int.from_bytes(payload[:4], "big", signed=False)
            result['code'] = code
            payload_size = int.from_bytes(payload[4:8], "big", signed=False)
            payload_msg = payload[8:]
        
        if payload_msg is None:
            return result
        
        # Decompress if needed
        if message_compression == self.GZIP:
            payload_msg = gzip.decompress(payload_msg)
        
        # Deserialize if needed
        if serialization_method == self.JSON:
            payload_msg = json.loads(str(payload_msg, "utf-8"))
        elif serialization_method != self.NO_SERIALIZATION:
            payload_msg = str(payload_msg, "utf-8")
        
        result['payload_msg'] = payload_msg
        result['payload_size'] = payload_size
        return result
    
    async def _send_start_connection(self) -> None:
        """Send StartConnection request (message_id=1)"""
        request = bytearray(self._generate_header())
        request.extend(int(1).to_bytes(4, 'big'))
        payload_bytes = str.encode("{}")
        payload_bytes = gzip.compress(payload_bytes)
        request.extend(len(payload_bytes).to_bytes(4, 'big'))
        request.extend(payload_bytes)
        await self.ws.send(request)
    
    async def _send_start_session(self) -> None:
        """Send StartSession request (message_id=100) with input_mod config"""
        # Build session config
        session_config = {
            "asr": {
                "extra": {
                    "end_smooth_window_ms": 1500,
                },
            },
            "tts": {
                "speaker": "zh_male_yunzhou_jupiter_bigtts",
                "audio_config": {
                    "channel": 1,
                    "format": "pcm",
                    "sample_rate": 24000
                },
            },
            "dialog": {
                "bot_name": "豆包",
                "system_role": "你是一个智能助手",
                "speaking_style": "你的说话风格简洁明了，语速适中，语调自然。",
                "extra": {
                    "strict_audit": False,
                    "recv_timeout": 10,
                    "input_mod": self.input_mod,  # Critical: set input mode
                }
            }
        }
        
        # Merge with custom bot config
        if self.bot_config:
            self._deep_update(session_config, self.bot_config)
        
        # Encode and compress
        payload_bytes = str.encode(json.dumps(session_config))
        payload_bytes = gzip.compress(payload_bytes)
        
        # Build request
        request = bytearray(self._generate_header())
        request.extend(int(100).to_bytes(4, 'big'))  # message_id = 100
        request.extend(len(self.session_id).to_bytes(4, 'big'))
        request.extend(str.encode(self.session_id))
        request.extend(len(payload_bytes).to_bytes(4, 'big'))
        request.extend(payload_bytes)
        await self.ws.send(request)
    
    async def _send_finish_session(self) -> None:
        """Send FinishSession request (message_id=102)"""
        request = bytearray(self._generate_header())
        request.extend(int(102).to_bytes(4, 'big'))
        payload_bytes = str.encode("{}")
        payload_bytes = gzip.compress(payload_bytes)
        request.extend(len(self.session_id).to_bytes(4, 'big'))
        request.extend(str.encode(self.session_id))
        request.extend(len(payload_bytes).to_bytes(4, 'big'))
        request.extend(payload_bytes)
        await self.ws.send(request)
    
    async def _send_finish_connection(self) -> None:
        """Send FinishConnection request (message_id=2)"""
        request = bytearray(self._generate_header())
        request.extend(int(2).to_bytes(4, 'big'))
        payload_bytes = str.encode("{}")
        payload_bytes = gzip.compress(payload_bytes)
        request.extend(len(payload_bytes).to_bytes(4, 'big'))
        request.extend(payload_bytes)
        await self.ws.send(request)
    
    def _deep_update(self, base: dict, update: dict) -> None:
        """Deep merge update dict into base dict"""
        for key, value in update.items():
            if isinstance(value, dict) and key in base and isinstance(base[key], dict):
                self._deep_update(base[key], value)
            else:
                base[key] = value


# ==================== Demo/Example ====================

async def demo_realtime_voice():
    """
    Minimal runnable demo:
    1. Read/simulate audio frames
    2. Connect to service
    3. Send audio frames
    4. Receive and normalize events
    5. Print ASR results, save TTS audio to file
    """
    import wave
    import struct
    
    # Configuration (replace with your credentials)
    APP_ID = "8939362752"
    ACCESS_TOKEN = "jp-ndUgdU0CFkH9mFSDV1oA8Jd8Hz94Q"
    
    # Initialize handler
    handler = RealtimeVoiceHandler(
        app_id=APP_ID,
        access_token=ACCESS_TOKEN,
        input_mod="audio"
    )
    
    try:
        # Step 1: Connect
        print("=" * 60)
        print("DEMO: Connecting to Doubao Realtime Dialogue")
        print("=" * 60)
        await handler.connect()
        
        # Step 2: Simulate or read audio input
        # Option A: Generate silent audio (for testing)
        print("\n[DEMO] Generating test audio (2 seconds of silence)")
        sample_rate = 16000
        duration_sec = 2.0
        num_samples = int(sample_rate * duration_sec)
        
        # Generate silent PCM16LE audio
        silence_samples = [0] * num_samples
        pcm_data = struct.pack(f"<{num_samples}h", *silence_samples)
        
        # Option B: Read from WAV file (uncomment to use)
        # with wave.open("input.wav", "rb") as wav:
        #     pcm_data = wav.readframes(wav.getnframes())
        
        # Step 3: Send audio in chunks (3200 samples = 6400 bytes per frame)
        frame_size = 3200 * 2  # 3200 samples * 2 bytes = 6400 bytes
        total_frames = len(pcm_data) // frame_size
        
        print(f"[DEMO] Sending {total_frames} audio frames...")
        
        # Send audio frames
        send_task = asyncio.create_task(send_audio_frames(handler, pcm_data, frame_size))
        
        # Step 4: Receive and process events
        output_audio = bytearray()
        asr_results = []
        
        print("\n[DEMO] Receiving events...\n")
        
        event_count = 0
        max_events = 100  # Limit for demo
        
        while event_count < max_events:
            try:
                # Receive raw response
                raw_resp = await asyncio.wait_for(handler.receive_raw(), timeout=5.0)
                
                # Normalize event
                event = handler.normalize_event(raw_resp)
                event_count += 1
                
                event_type = event.get("type")
                
                # Handle different event types
                if event_type == "tts_audio":
                    audio_chunk = event.get("audio", b"")
                    output_audio.extend(audio_chunk)
                    print(f"✓ TTS audio chunk received: {len(audio_chunk)} bytes")
                
                elif event_type == "tts_end":
                    print("✓ TTS synthesis complete")
                
                elif event_type == "asr_final":
                    text = event.get("text", "")
                    asr_results.append(text)
                    print(f"✓ ASR final: '{text}'")
                
                elif event_type == "asr_partial":
                    text = event.get("text", "")
                    print(f"  ASR partial: '{text}'")
                
                elif event_type == "session_end":
                    print("✓ Session ended")
                    break
                
                elif event_type == "error":
                    error_msg = event.get("message", "Unknown error")
                    print(f"✗ Error: {error_msg}")
                    break
                
                elif event_type == "unknown":
                    print(f"? Unknown event: {raw_resp.get('event', 'N/A')}")
                
            except asyncio.TimeoutError:
                print("[DEMO] No more events (timeout)")
                break
            except Exception as e:
                print(f"[DEMO] Error receiving event: {e}")
                break
        
        # Wait for send task to complete
        await send_task
        
        # Step 5: Save TTS audio output to file
        if output_audio:
            output_file = "output_tts.pcm"
            with open(output_file, "wb") as f:
                f.write(output_audio)
            print(f"\n[DEMO] Saved TTS audio: {output_file} ({len(output_audio)} bytes)")
            print(f"       Play with: ffplay -f s16le -ar 24000 -ac 1 {output_file}")
        
        # Print summary
        print("\n" + "=" * 60)
        print("DEMO SUMMARY")
        print("=" * 60)
        print(f"ASR results: {len(asr_results)}")
        for i, text in enumerate(asr_results, 1):
            print(f"  {i}. {text}")
        print(f"TTS output: {len(output_audio)} bytes")
        print("=" * 60)
        
    finally:
        # Close connection
        print("\n[DEMO] Closing connection...")
        await handler.close()
        print("[DEMO] Done!")


async def send_audio_frames(handler: RealtimeVoiceHandler, pcm_data: bytes, frame_size: int):
    """Helper: Send audio frames with delay"""
    offset = 0
    frame_num = 0
    
    while offset < len(pcm_data):
        frame = pcm_data[offset:offset + frame_size]
        if len(frame) < frame_size:
            # Pad last frame with silence if needed
            frame += b'\x00' * (frame_size - len(frame))
        
        await handler.send_audio_frame(frame)
        frame_num += 1
        
        offset += frame_size
        
        # Simulate real-time audio streaming (~200ms delay per frame)
        await asyncio.sleep(0.2)


if __name__ == "__main__":
    # Run the demo
    asyncio.run(demo_realtime_voice())
