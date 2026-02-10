"""
ASR 功能测试脚本 - 使用真实人声音频测试
ASR Function Test - Using real voice audio
"""
import asyncio
import wave
import os
from realtime_voice_handler import RealtimeVoiceHandler


async def test_asr_with_real_voice():
    """使用真实人声音频测试 ASR 功能"""
    print("=" * 70)
    print("ASR 功能测试 - 使用真实人声音频")
    print("ASR Function Test - Using Real Voice Audio")
    print("=" * 70)
    print()
    
    # 音频文件路径
    audio_file = "python3.7/whoareyou.wav"
    
    if not os.path.exists(audio_file):
        print(f"❌ 错误: 找不到音频文件 {audio_file}")
        print(f"❌ Error: Audio file not found {audio_file}")
        return False
    
    # 从配置文件读取凭证
    try:
        from config import VOLCANO_APP_ID, VOLCANO_ACCESS_TOKEN
        app_id = VOLCANO_APP_ID
        access_token = VOLCANO_ACCESS_TOKEN
        print(f"✓ 已加载配置")
        print(f"  App ID: {app_id}")
        print(f"  Access Token: {access_token[:20]}...")
    except ImportError:
        app_id = "8939362752"
        access_token = "jp-ndUgdU0CFkH9mFSDV1oA8Jd8Hz94Q"
        print(f"⚠ 使用默认凭证")
    
    print()
    
    # 初始化处理器
    handler = RealtimeVoiceHandler(
        app_id=app_id,
        access_token=access_token,
        input_mod="audio"
    )
    
    connection_success = False
    asr_success = False
    asr_results = []
    asr_partial_results = []
    tts_audio_chunks = []
    
    try:
        # 步骤 1: 读取音频文件
        print(f"[1/5] 读取音频文件: {audio_file}")
        print(f"      Reading audio file: {audio_file}")
        
        with wave.open(audio_file, "rb") as wav:
            channels = wav.getnchannels()
            sample_width = wav.getsampwidth()
            framerate = wav.getframerate()
            n_frames = wav.getnframes()
            
            print(f"      音频格式:")
            print(f"        声道: {channels}")
            print(f"        采样率: {framerate} Hz")
            print(f"        位深: {sample_width * 8} bit")
            print(f"        时长: {n_frames / framerate:.2f} 秒")
            
            # 读取音频数据
            pcm_data = wav.readframes(n_frames)
            
            # 检查格式是否符合要求
            if framerate != 16000:
                print(f"      ⚠ 警告: 采样率不是 16000Hz，可能需要重采样")
            if channels != 1:
                print(f"      ⚠ 警告: 不是单声道，可能需要转换")
            if sample_width != 2:
                print(f"      ⚠ 警告: 不是 16-bit，可能需要转换")
        
        print(f"      ✓ 读取成功: {len(pcm_data)} 字节")
        print()
        
        # 步骤 2: 连接到服务器
        print("[2/5] 连接到 Doubao Realtime Dialogue 服务器...")
        print("      Connecting to server...")
        await handler.connect()
        print("      ✓ 连接成功！")
        print()
        connection_success = True
        
        # 步骤 3: 发送音频流
        print("[3/5] 发送音频流到服务器...")
        print("      Sending audio stream to server...")
        
        async def send_audio():
            frame_size = 6400  # 3200 samples * 2 bytes = 200ms
            offset = 0
            frame_count = 0
            total_frames = (len(pcm_data) + frame_size - 1) // frame_size
            
            while offset < len(pcm_data):
                frame = pcm_data[offset:offset + frame_size]
                
                # 如果最后一帧不够，填充静音
                if len(frame) < frame_size:
                    frame += b'\x00' * (frame_size - len(frame))
                
                await handler.send_audio_frame(frame)
                frame_count += 1
                
                # 每5帧显示一次进度
                if frame_count % 5 == 0 or frame_count == total_frames:
                    progress = (frame_count / total_frames) * 100
                    print(f"      进度: {frame_count}/{total_frames} 帧 ({progress:.1f}%)")
                
                offset += frame_size
                
                # 模拟实时流 - 200ms 每帧
                await asyncio.sleep(0.2)
            
            print(f"      ✓ 音频发送完成: {frame_count} 帧")
        
        # 启动发送任务
        send_task = asyncio.create_task(send_audio())
        
        # 步骤 4: 接收和处理 ASR/TTS 事件
        print()
        print("[4/5] 接收 ASR 识别结果和 TTS 响应...")
        print("      Receiving ASR results and TTS responses...")
        print()
        
        event_count = 0
        max_events = 200  # 增加限制以确保能收到所有事件
        
        while event_count < max_events:
            try:
                # 接收原始响应
                raw_resp = await asyncio.wait_for(handler.receive_raw(), timeout=8.0)
                
                # 规范化事件
                event = handler.normalize_event(raw_resp)
                event_count += 1
                
                event_type = event.get("type")
                
                # 处理不同类型的事件
                if event_type == "asr_partial":
                    # ASR 部分识别结果
                    text = event.get("text", "")
                    asr_partial_results.append(text)
                    # 显示原始事件代码和内容用于调试
                    raw_event = event.get("raw", {})
                    event_code = raw_event.get("event", "N/A")
                    payload = raw_event.get("payload_msg", {})
                    print(f"      🎤 ASR 部分 (event={event_code}): '{text}'")
                    if isinstance(payload, dict) and payload:
                        print(f"         payload: {payload}")
                
                elif event_type == "asr_final":
                    # ASR 最终识别结果
                    text = event.get("text", "")
                    asr_results.append(text)
                    asr_success = True
                    # 显示原始事件用于调试
                    raw_event = event.get("raw", {})
                    event_code = raw_event.get("event", "N/A")
                    payload = raw_event.get("payload_msg", {})
                    print(f"      ✅ ASR 最终 (event={event_code}): '{text}'")
                    print(f"      ✅ ASR Final: '{text}'")
                    if isinstance(payload, dict) and payload:
                        print(f"         完整 payload: {payload}")
                
                elif event_type == "tts_audio":
                    # TTS 音频块
                    audio = event.get("audio", b"")
                    tts_audio_chunks.append(audio)
                    total_tts = sum(len(c) for c in tts_audio_chunks)
                    print(f"      🔊 TTS 音频: +{len(audio)} 字节 (总计: {total_tts} 字节)")
                
                elif event_type == "tts_end":
                    # TTS 合成完成
                    print(f"      ✅ TTS 合成完成")
                
                elif event_type == "session_end":
                    # 会话结束
                    print(f"      ✅ 会话结束")
                    break
                
                elif event_type == "unknown":
                    # 未知事件（调试信息）
                    raw_event = event.get("raw", {})
                    event_code = raw_event.get("event", "N/A")
                    message_type = raw_event.get("message_type", "N/A")
                    payload = raw_event.get("payload_msg", {})
                    print(f"      ℹ️  未知事件: code={event_code}, type={message_type}")
                    if payload:
                        print(f"         payload: {payload}")
                    break
                
                elif event_type == "unknown":
                    # 未知事件（调试信息）
                    event_code = event.get("raw", {}).get("event", "N/A")
                    print(f"      ℹ️  未知事件: code={event_code}")
                
            except asyncio.TimeoutError:
                print("      ⏱️  接收超时 - 没有更多事件")
                break
            except Exception as e:
                print(f"      ❌ 接收错误: {e}")
                break
        
        # 等待发送任务完成
        await send_task
        
        print()
        
        # 保存 TTS 响应音频
        if tts_audio_chunks:
            output_file = "asr_test_response.pcm"
            with open(output_file, "wb") as f:
                for chunk in tts_audio_chunks:
                    f.write(chunk)
            print(f"      💾 TTS 响应已保存: {output_file}")
            print(f"         播放命令: ffplay -f s16le -ar 24000 -ac 1 {output_file}")
        
    except Exception as e:
        print(f"      ❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
        connection_success = False
    
    finally:
        # 步骤 5: 关闭连接
        if connection_success:
            print()
            print("[5/5] 关闭连接...")
            print("      Closing connection...")
            await handler.close()
            print("      ✓ 连接已关闭")
        print()
    
    # ==================== 测试结果报告 ====================
    print("=" * 70)
    print("📊 测试结果报告 / Test Results Report")
    print("=" * 70)
    print()
    
    # 1. 连接测试
    print("1️⃣  连接测试 / Connection Test")
    if connection_success:
        print("   ✅ PASSED - 连接建立成功")
    else:
        print("   ❌ FAILED - 连接失败")
    print()
    
    # 2. ASR 测试
    print("2️⃣  ASR 识别测试 / ASR Recognition Test")
    if asr_success:
        print("   ✅ PASSED - ASR 功能正常（收到最终结果）")
        print(f"   📝 识别结果数量: {len(asr_results)}")
        print(f"   📝 部分结果数量: {len(asr_partial_results)}")
        print()
        print("   识别的文本 / Recognized Text:")
        for i, text in enumerate(asr_results, 1):
            print(f"      {i}. {text}")
    elif asr_partial_results and any(r for r in asr_partial_results if r):
        print("   ✅ PASSED - ASR 功能正常（收到部分结果）")
        print(f"   📝 部分结果数量: {len(asr_partial_results)}")
        # 过滤出非空结果
        non_empty = [r for r in asr_partial_results if r]
        print()
        print("   识别的文本 / Recognized Text (部分结果):")
        for i, text in enumerate(non_empty[-5:], 1):  # 显示最后5个
            print(f"      {i}. {text}")
        if len(non_empty) > 0:
            print()
            print(f"   💬 最终识别: {non_empty[-1]}")
        asr_success = True  # 标记为成功
    else:
        print("   ❌ FAILED - 未收到 ASR 识别结果")
    print()
    
    # 3. TTS 测试
    print("3️⃣  TTS 响应测试 / TTS Response Test")
    if tts_audio_chunks:
        total_tts = sum(len(c) for c in tts_audio_chunks)
        print(f"   ✅ PASSED - 收到 TTS 响应")
        print(f"   🔊 音频块数量: {len(tts_audio_chunks)}")
        print(f"   🔊 总字节数: {total_tts}")
    else:
        print("   ℹ️  INFO - 未收到 TTS 音频响应")
    print()
    
    # 4. 总体评估
    print("=" * 70)
    print("🎯 总体评估 / Overall Assessment")
    print("=" * 70)
    
    if connection_success and asr_success:
        print("🎉 测试成功！ASR 功能工作正常！")
        print("🎉 Test PASSED! ASR function is working properly!")
        print()
        print("✅ 所有关键功能验证通过:")
        print("   ✓ WebSocket 连接正常")
        print("   ✓ 音频流发送成功")
        print("   ✓ ASR 语音识别成功")
        if tts_audio_chunks:
            print("   ✓ TTS 语音合成成功")
    elif connection_success and not asr_success:
        print("⚠️  部分成功 - 连接正常但 ASR 未返回结果")
        print("⚠️  Partial Success - Connection OK but no ASR results")
        print()
        print("可能的原因:")
        print("  - 音频质量或格式问题")
        print("  - 音频内容不包含清晰语音")
        print("  - 需要更长的音频输入")
    else:
        print("❌ 测试失败")
        print("❌ Test FAILED")
        print()
        print("请检查:")
        print("  - 网络连接")
        print("  - API 凭证")
        print("  - 音频文件格式")
    
    print("=" * 70)
    
    return connection_success and asr_success


async def main():
    """主函数"""
    print()
    success = await test_asr_with_real_voice()
    print()
    return 0 if success else 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    exit(exit_code)
