"""
Voice Orchestrator 完整流程测试 - 使用真实 WAV 音频文件
ASR → Agent → TTS Complete Flow Test with Real Audio
"""
import asyncio
import wave
import os
from typing import AsyncIterator
from coze_service import CozeService


async def read_wav_as_frames(wav_path: str, frame_size: int = 6400) -> AsyncIterator[bytes]:
    """
    读取 WAV 文件并以帧形式生成音频数据
    
    Args:
        wav_path: WAV 文件路径
        frame_size: 每帧字节数 (默认 6400 = 3200 samples = 200ms @ 16kHz)
        
    Yields:
        bytes: PCM16LE 音频帧
    """
    print(f"[AudioReader] 读取 WAV 文件: {wav_path}")
    
    with wave.open(wav_path, "rb") as wav:
        channels = wav.getnchannels()
        sample_width = wav.getsampwidth()
        framerate = wav.getframerate()
        n_frames = wav.getnframes()
        duration = n_frames / framerate
        
        print(f"[AudioReader] 音频信息:")
        print(f"  声道: {channels}")
        print(f"  采样率: {framerate} Hz")
        print(f"  位深: {sample_width * 8} bit")
        print(f"  时长: {duration:.2f} 秒")
        print(f"  总帧数: {n_frames}")
        
        # 验证格式
        if framerate != 16000:
            print(f"  ⚠️  警告: 采样率不是 16000Hz，可能影响识别效果")
        if channels != 1:
            print(f"  ⚠️  警告: 不是单声道，可能需要转换")
        if sample_width != 2:
            print(f"  ⚠️  警告: 不是 16-bit，可能需要转换")
        
        # 读取所有 PCM 数据
        pcm_data = wav.readframes(n_frames)
        total_bytes = len(pcm_data)
        print(f"  读取完成: {total_bytes} 字节")
        print()
    
    # 按帧发送
    offset = 0
    frame_count = 0
    total_frames = (total_bytes + frame_size - 1) // frame_size
    
    print(f"[AudioReader] 开始发送音频帧 (共 {total_frames} 帧)...")
    
    while offset < total_bytes:
        frame = pcm_data[offset:offset + frame_size]
        
        # 如果最后一帧不足，填充静音
        if len(frame) < frame_size:
            frame += b'\x00' * (frame_size - len(frame))
        
        yield frame
        
        frame_count += 1
        if frame_count % 5 == 0 or frame_count == total_frames:
            progress = (frame_count / total_frames) * 100
            print(f"  发送进度: {frame_count}/{total_frames} 帧 ({progress:.1f}%)")
        
        offset += frame_size
        
        # 模拟实时流（200ms 每帧）
        await asyncio.sleep(0.2)
    
    print(f"[AudioReader] 音频发送完成: {frame_count} 帧")


async def test_orchestrator_with_wav():
    """
    使用真实 WAV 文件测试完整的 ASR → Agent → TTS 流程
    """
    print("=" * 70)
    print("Voice Orchestrator 完整流程测试")
    print("ASR → Agent → TTS with Real Audio File")
    print("=" * 70)
    print()
    
    # 音频文件路径
    wav_file = "python3.7/whoareyou.wav"
    
    if not os.path.exists(wav_file):
        print(f"❌ 错误: 找不到音频文件 {wav_file}")
        print(f"请确保文件存在于指定路径")
        return False
    
    # 初始化服务
    service = CozeService()
    session_id = "test_wav_session_001"
    
    # 事件统计
    events_log = []
    asr_texts = []
    agent_response = ""
    tts_audio = bytearray()
    
    try:
        print(f"[测试] 会话 ID: {session_id}")
        print(f"[测试] 音频文件: {wav_file}")
        print()
        
        # 创建音频帧迭代器
        audio_iter = read_wav_as_frames(wav_file)
        
        print("=" * 70)
        print("开始运行 Voice Orchestrator...")
        print("=" * 70)
        print()
        
        # 运行 orchestrator
        event_count = 0
        async for event in service.run_voice_session(session_id, audio_iter):
            event_count += 1
            event_type = event.get("type")
            events_log.append(event)
            
            # 显示事件信息
            if event_type == "asr_partial":
                text = event.get("text", "")
                if text:  # 只显示非空的部分结果
                    print(f"  🎤 [ASR 部分] {text}")
            
            elif event_type == "asr_final":
                text = event.get("text", "")
                asr_texts.append(text)
                print(f"\n✅ [ASR 最终] 用户说: '{text}'")
                print()
            
            elif event_type == "agent_final":
                text = event.get("text", "")
                agent_response = text
                print(f"🤖 [Agent 回复] {text}")
                print()
            
            elif event_type == "tts_audio":
                audio_chunk = event.get("audio", b"")
                tts_audio.extend(audio_chunk)
                if len(tts_audio) % 50000 < len(audio_chunk):  # 每 50KB 显示一次
                    print(f"  🔊 [TTS 音频] 已接收 {len(tts_audio)} 字节")
            
            elif event_type == "tts_end":
                print(f"\n✅ [TTS 完成] 语音合成完成")
                print(f"   总音频大小: {len(tts_audio)} 字节")
                print()
                break  # TTS 完成，结束测试
            
            elif event_type == "session_end":
                print(f"\n✅ [会话结束]")
                break
            
            elif event_type == "error":
                error_msg = event.get("message", "Unknown error")
                print(f"\n❌ [错误] {error_msg}")
                print()
                break
            
            # 安全限制
            if event_count > 300:
                print(f"[警告] 达到事件数量限制，停止测试")
                break
        
        # 保存 TTS 音频
        if tts_audio:
            output_file = "test_orchestrator_tts_output.pcm"
            with open(output_file, "wb") as f:
                f.write(tts_audio)
            
            print("=" * 70)
            print("💾 TTS 音频输出")
            print("=" * 70)
            print(f"文件: {output_file}")
            print(f"大小: {len(tts_audio)} 字节")
            print(f"时长: ~{len(tts_audio) / (24000 * 2):.2f} 秒 (24kHz PCM16LE)")
            print()
            print("播放命令:")
            print(f"  ffplay -f s16le -ar 24000 -ac 1 {output_file}")
            print()
            print("转换为 WAV:")
            print(f"  ffmpeg -f s16le -ar 24000 -ac 1 -i {output_file} output.wav")
            print("=" * 70)
            print()
        
        # 测试结果报告
        print("=" * 70)
        print("📊 测试结果报告")
        print("=" * 70)
        print()
        
        # 事件统计
        print("1️⃣  事件统计")
        event_counts = {}
        for evt in events_log:
            evt_type = evt.get("type", "unknown")
            event_counts[evt_type] = event_counts.get(evt_type, 0) + 1
        
        for evt_type, count in sorted(event_counts.items()):
            print(f"   {evt_type:20s}: {count:3d}")
        print()
        
        # ASR 结果
        print("2️⃣  ASR 语音识别")
        if asr_texts:
            print(f"   ✅ 成功识别 {len(asr_texts)} 段文本")
            for i, text in enumerate(asr_texts, 1):
                print(f"   {i}. {text}")
        else:
            print(f"   ❌ 未识别到文本")
        print()
        
        # Agent 回复
        print("3️⃣  Agent 对话")
        if agent_response:
            print(f"   ✅ Agent 回复:")
            print(f"   {agent_response}")
        else:
            print(f"   ❌ 未收到 Agent 回复")
        print()
        
        # TTS 输出
        print("4️⃣  TTS 语音合成")
        if tts_audio:
            print(f"   ✅ 成功生成语音")
            print(f"   大小: {len(tts_audio)} 字节")
            print(f"   时长: ~{len(tts_audio) / (24000 * 2):.2f} 秒")
        else:
            print(f"   ❌ 未生成语音")
        print()
        
        # 总体评估
        print("=" * 70)
        print("🎯 总体评估")
        print("=" * 70)
        
        asr_success = len(asr_texts) > 0
        agent_success = len(agent_response) > 0
        tts_success = len(tts_audio) > 0
        
        if asr_success and agent_success and tts_success:
            print("🎉 测试完全成功!")
            print()
            print("✅ 所有关键功能验证通过:")
            print("   ✓ ASR 语音识别成功")
            print("   ✓ Agent 对话响应成功")
            print("   ✓ TTS 语音合成成功")
            print("   ✓ 完整流程正常运行")
            success = True
        elif asr_success and agent_success:
            print("⚠️  部分成功 - ASR 和 Agent 正常，TTS 未完成")
            success = True
        elif asr_success:
            print("⚠️  部分成功 - ASR 正常，但 Agent/TTS 未完成")
            success = False
        else:
            print("❌ 测试失败 - ASR 未识别到内容")
            print()
            print("可能的原因:")
            print("  1. 音频文件格式不符合要求（需要 PCM16LE 16kHz mono）")
            print("  2. 音频内容为静音或噪音")
            print("  3. 网络连接问题")
            print("  4. API 凭证问题")
            success = False
        
        print("=" * 70)
        
        return success
        
    except Exception as e:
        print(f"\n❌ 测试过程中发生错误: {e}")
        import traceback
        traceback.print_exc()
        return False


async def test_orchestrator_with_custom_wav(wav_path: str):
    """
    使用自定义 WAV 文件测试（简化版）
    
    Args:
        wav_path: WAV 文件路径
    """
    print("=" * 70)
    print(f"测试音频文件: {wav_path}")
    print("=" * 70)
    print()
    
    if not os.path.exists(wav_path):
        print(f"❌ 文件不存在: {wav_path}")
        return False
    
    service = CozeService()
    audio_iter = read_wav_as_frames(wav_path)
    
    asr_text = ""
    agent_text = ""
    tts_bytes = 0
    
    try:
        async for event in service.run_voice_session("custom_session", audio_iter):
            event_type = event.get("type")
            
            if event_type == "asr_final":
                asr_text = event.get("text", "")
                print(f"✅ 识别: {asr_text}")
            
            elif event_type == "agent_final":
                agent_text = event.get("text", "")
                print(f"✅ 回复: {agent_text}")
            
            elif event_type == "tts_audio":
                tts_bytes += len(event.get("audio", b""))
            
            elif event_type == "tts_end":
                print(f"✅ TTS: {tts_bytes} 字节")
                break
            
            elif event_type == "error":
                print(f"❌ 错误: {event.get('message')}")
                break
        
        print()
        print(f"结果: ASR='{asr_text}', Agent='{agent_text}', TTS={tts_bytes}字节")
        return len(asr_text) > 0
        
    except Exception as e:
        print(f"❌ 错误: {e}")
        return False


async def main():
    """主函数"""
    print()
    
    # 运行主测试
    success = await test_orchestrator_with_wav()
    
    print()
    
    # 可选: 测试其他音频文件
    # await test_orchestrator_with_custom_wav("your_audio.wav")
    
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
