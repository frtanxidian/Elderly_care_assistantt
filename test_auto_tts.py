"""
简化测试：不手动调用 Agent，让 Doubao 自动处理 ASR → LLM → TTS
"""
import asyncio
import wave
from typing import AsyncIterator
from realtime_voice_handler import RealtimeVoiceHandler
import config


async def read_wav_frames(wav_path: str) -> AsyncIterator[bytes]:
    """读取 WAV 文件并生成帧"""
    with wave.open(wav_path, "rb") as wav:
        pcm_data = wav.readframes(wav.getnframes())
    
    frame_size = 6400
    offset = 0
    while offset < len(pcm_data):
        frame = pcm_data[offset:offset + frame_size]
        if len(frame) < frame_size:
            frame += b'\x00' * (frame_size - len(frame))
        yield frame
        offset += frame_size
        await asyncio.sleep(0.2)


async def test_auto_tts():
    """
    测试自动TTS流程：
    1. 发送音频
    2. 等待 ASR
    3. 系统自动调用 LLM 和 TTS
    """
    print("=" * 70)
    print("测试：Doubao 自动ASR→LLM→TTS 流程")
    print("=" * 70)
    print()
    
    handler = RealtimeVoiceHandler(
        app_id=config.VOLCANO_APP_ID,
        access_token=config.VOLCANO_ACCESS_TOKEN,
        input_mod="audio",
        session_id="auto_test_001"
    )
    
    try:
        # 连接
        print("[1] 连接...")
        await handler.connect()
        print("✓ 已连接\n")
        
        # 发送音频
        print("[2] 发送音频...")
        audio_iter = read_wav_frames("python3.7/whoareyou.wav")
        
        async def send_audio():
            count = 0
            async for frame in audio_iter:
                await handler.send_audio_frame(frame)
                count += 1
                if count % 5 == 0:
                    print(f"  已发送 {count} 帧")
            # 发送完成信号
            await handler.finish_audio_input()
            print(f"✓ 音频发送完成: {count} 帧\n")
        
        send_task = asyncio.create_task(send_audio())
        
        # 接收事件
        print("[3] 接收事件...")
        print()
        
        asr_text = ""
        tts_audio = bytearray()
        event_count = 0
        max_events = 100
        
        while event_count < max_events:
            try:
                resp = await asyncio.wait_for(handler.receive_raw(), timeout=10.0)
                event = handler.normalize_event(resp)
                event_count += 1
                
                event_type = event.get("type")
                
                if event_type == "asr_partial":
                    text = event.get("text", "")
                    if text:
                        print(f"  🎤 ASR 部分: {text}")
                
                elif event_type == "asr_final":
                    text = event.get("text", "")
                    asr_text = text
                    print(f"\n✅ ASR 最终: {text}\n")
                    print("  [等待 LLM 和 TTS 响应...]\n")
                
                elif event_type == "tts_audio":
                    audio = event.get("audio", b"")
                    tts_audio.extend(audio)
                    if len(tts_audio) % 50000 < len(audio):
                        print(f"  🔊 TTS 音频: {len(tts_audio)} 字节")
                
                elif event_type == "tts_end":
                    print(f"\n✅ TTS 完成: {len(tts_audio)} 字节\n")
                    break
                
                elif event_type == "session_end":
                    print("\n✅ 会话结束\n")
                    break
                
                elif event_type == "error":
                    print(f"\n❌ 错误: {event.get('message')}\n")
                    break
                
                elif event_type == "unknown":
                    raw = event.get("raw", {})
                    event_code = raw.get("event")
                    msg_type = raw.get("message_type")
                    payload = raw.get("payload_msg")
                    print(f"  ℹ️  未知事件: code={event_code}, type={msg_type}")
                    if isinstance(payload, dict):
                        print(f"     payload: {payload}")
                    
                    # Event 599 可能是 LLM 响应
                    if event_code == 599 and isinstance(payload, dict):
                        if 'message' in payload:
                            print(f"\n  💬 LLM 消息: {payload['message']}\n")
                
            except asyncio.TimeoutError:
                print("  ⏱️  超时")
                break
        
        await send_task
        
        # 保存音频
        if tts_audio:
            output_file = "auto_tts_output.pcm"
            with open(output_file, "wb") as f:
                f.write(tts_audio)
            print(f"💾 TTS 音频已保存: {output_file}")
            print(f"   播放: ffplay -f s16le -ar 24000 -ac 1 {output_file}")
        
        print()
        print("=" * 70)
        print(f"ASR: {asr_text}")
        print(f"TTS: {len(tts_audio)} 字节")
        print("=" * 70)
        
    finally:
        await handler.close()


if __name__ == "__main__":
    asyncio.run(test_auto_tts())
