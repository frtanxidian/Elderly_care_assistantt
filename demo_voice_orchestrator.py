"""
Demo: Voice Session Orchestrator (ASR → Agent → TTS)

Demonstrates the complete voice interaction flow:
1. Simulate audio input frames
2. Run the orchestrator
3. Receive and display events (asr_partial, asr_final, agent_final, tts_audio, tts_end)
4. Save TTS audio output
"""
import asyncio
import struct
from typing import AsyncIterator
from coze_service import CozeService


async def simulate_audio_frames(duration_sec: float = 2.0, sample_rate: int = 16000, use_tone: bool = True) -> AsyncIterator[bytes]:
    """
    Simulate audio frame generator (tone or silence for testing)
    
    Args:
        duration_sec: Duration of audio in seconds
        sample_rate: Sample rate (16000 Hz for the service)
        use_tone: If True, generate a tone; if False, generate silence
        
    Yields:
        bytes: PCM16LE audio frames (6400 bytes each = 3200 samples = ~200ms)
    """
    import math
    
    frame_samples = 3200  # 200ms at 16kHz
    frame_size = frame_samples * 2  # 2 bytes per sample (int16)
    total_samples = int(sample_rate * duration_sec)
    
    audio_type = "tone audio" if use_tone else "silent audio"
    print(f"[AudioSimulator] Generating {duration_sec}s of {audio_type} ({total_samples} samples)")
    
    offset = 0
    frame_count = 0
    
    while offset < total_samples:
        samples_in_frame = min(frame_samples, total_samples - offset)
        
        if use_tone:
            # Generate a simple tone (simulates speech energy)
            # Mix two frequencies for more natural sound
            frequency1 = 300  # Base frequency (simulates fundamental)
            frequency2 = 600  # Harmonic
            amplitude = 8000  # Moderate volume
            
            tone_samples = [
                int(amplitude * 0.7 * math.sin(2 * math.pi * frequency1 * (offset + i) / sample_rate) +
                    amplitude * 0.3 * math.sin(2 * math.pi * frequency2 * (offset + i) / sample_rate))
                for i in range(samples_in_frame)
            ]
            
            # Pack as PCM16LE
            frame_data = struct.pack(f"<{samples_in_frame}h", *tone_samples)
        else:
            # Generate silence
            silence_samples = [0] * samples_in_frame
            frame_data = struct.pack(f"<{samples_in_frame}h", *silence_samples)
        
        # Pad if last frame is incomplete
        if len(frame_data) < frame_size:
            frame_data += b'\x00' * (frame_size - len(frame_data))
        
        yield frame_data
        
        offset += samples_in_frame
        frame_count += 1
        
        # Simulate real-time streaming delay (~200ms per frame)
        await asyncio.sleep(0.2)
    
    print(f"[AudioSimulator] Generated {frame_count} frames")


async def demo_voice_orchestrator():
    """
    Main demo function: runs the voice session orchestrator
    
    Flow:
    1. Create CozeService instance
    2. Generate simulated audio frames (with tone, not silence)
    3. Run run_voice_session and process events
    4. Save TTS audio output to file
    """
    print("=" * 70)
    print("DEMO: Voice Session Orchestrator (ASR → Agent → TTS)")
    print("=" * 70)
    
    # Initialize service
    service = CozeService()
    session_id = "demo_session_001"
    
    # Prepare audio frame iterator with TONE (not silence!)
    # This generates a simple audio signal that the service can detect
    audio_iter = simulate_audio_frames(duration_sec=3.0, use_tone=True)
    
    # Storage for events and audio
    events_log = []
    tts_audio_chunks = bytearray()
    
    try:
        print(f"\n[DEMO] Starting voice session (session_id={session_id})...\n")
        
        # Run the orchestrator
        event_count = 0
        async for event in service.run_voice_session(session_id, audio_iter):
            event_count += 1
            event_type = event.get("type")
            
            # Log event
            events_log.append(event)
            
            # Display event information
            if event_type == "asr_partial":
                text = event.get("text", "")
                print(f"  [ASR Partial] {text}")
            
            elif event_type == "asr_final":
                text = event.get("text", "")
                print(f"\n✓ [ASR Final] User said: '{text}'\n")
            
            elif event_type == "agent_final":
                text = event.get("text", "")
                print(f"✓ [Agent Response] {text}\n")
            
            elif event_type == "tts_audio":
                audio_chunk = event.get("audio", b"")
                tts_audio_chunks.extend(audio_chunk)
                print(f"  [TTS Audio] Received {len(audio_chunk)} bytes (total: {len(tts_audio_chunks)})")
            
            elif event_type == "tts_end":
                print(f"\n✓ [TTS Complete] Synthesis finished\n")
            
            elif event_type == "error":
                error_msg = event.get("message", "Unknown error")
                print(f"\n✗ [Error] {error_msg}\n")
                break
            
            # Safety limit
            if event_count > 200:
                print(f"[DEMO] Reached event limit, stopping...")
                break
        
        # Save TTS audio to file
        if tts_audio_chunks:
            output_file = "demo_tts_output.pcm"
            with open(output_file, "wb") as f:
                f.write(tts_audio_chunks)
            
            print(f"\n{'='*70}")
            print(f"TTS Audio Saved: {output_file}")
            print(f"Size: {len(tts_audio_chunks)} bytes")
            print(f"Duration: ~{len(tts_audio_chunks) / (24000 * 2):.1f}s (assuming 24kHz PCM16LE)")
            print(f"\nPlay with:")
            print(f"  ffplay -f s16le -ar 24000 -ac 1 {output_file}")
            print(f"{'='*70}\n")
        
        # Print event summary
        print(f"\n{'='*70}")
        print("EVENT SUMMARY")
        print(f"{'='*70}")
        
        event_counts = {}
        for evt in events_log:
            evt_type = evt.get("type", "unknown")
            event_counts[evt_type] = event_counts.get(evt_type, 0) + 1
        
        for evt_type, count in sorted(event_counts.items()):
            print(f"  {evt_type:20s}: {count:3d}")
        
        print(f"{'='*70}")
        
        # Extract key results
        asr_final_events = [e for e in events_log if e.get("type") == "asr_final"]
        agent_final_events = [e for e in events_log if e.get("type") == "agent_final"]
        
        if asr_final_events:
            print(f"\nRecognized Speech:")
            for evt in asr_final_events:
                print(f"  • {evt.get('text', 'N/A')}")
        
        if agent_final_events:
            print(f"\nAgent Responses:")
            for evt in agent_final_events:
                print(f"  • {evt.get('text', 'N/A')}")
        
        print(f"\n{'='*70}\n")
        
    except Exception as e:
        print(f"\n[DEMO] Error: {e}\n")
        import traceback
        traceback.print_exc()
    
    finally:
        print("[DEMO] Demo complete!")


async def demo_with_custom_audio():
    """
    Alternative demo: use a pre-recorded audio file instead of simulated frames
    
    Usage:
        Place a PCM16LE 16kHz mono audio file named 'input.pcm' in the project root
    """
    import os
    
    async def read_audio_file(file_path: str, frame_size: int = 6400) -> AsyncIterator[bytes]:
        """Read audio file and yield frames"""
        if not os.path.exists(file_path):
            print(f"[Error] Audio file not found: {file_path}")
            return
        
        with open(file_path, "rb") as f:
            while True:
                frame = f.read(frame_size)
                if not frame:
                    break
                
                # Pad last frame if needed
                if len(frame) < frame_size:
                    frame += b'\x00' * (frame_size - len(frame))
                
                yield frame
                await asyncio.sleep(0.2)  # Simulate real-time
    
    print("=" * 70)
    print("DEMO: Voice Orchestrator with Custom Audio File")
    print("=" * 70)
    
    service = CozeService()
    session_id = "demo_custom_audio"
    
    audio_file = "input.pcm"
    if not os.path.exists(audio_file):
        print(f"\n[Error] Audio file '{audio_file}' not found.")
        print(f"[Info] Please provide a PCM16LE 16kHz mono audio file.")
        print(f"[Info] Falling back to simulated audio...\n")
        await demo_voice_orchestrator()
        return
    
    audio_iter = read_audio_file(audio_file)
    tts_audio = bytearray()
    
    try:
        print(f"\n[DEMO] Processing audio file: {audio_file}\n")
        
        async for event in service.run_voice_session(session_id, audio_iter):
            event_type = event.get("type")
            
            if event_type == "asr_final":
                print(f"✓ ASR: {event.get('text')}")
            elif event_type == "agent_final":
                print(f"✓ Agent: {event.get('text')}")
            elif event_type == "tts_audio":
                tts_audio.extend(event.get("audio", b""))
            elif event_type == "tts_end":
                print(f"✓ TTS Complete ({len(tts_audio)} bytes)")
                break
            elif event_type == "error":
                print(f"✗ Error: {event.get('message')}")
                break
        
        if tts_audio:
            output_file = "demo_custom_tts_output.pcm"
            with open(output_file, "wb") as f:
                f.write(tts_audio)
            print(f"\n✓ Saved: {output_file}")
    
    except Exception as e:
        print(f"[Error] {e}")


if __name__ == "__main__":
    # Run the main demo
    asyncio.run(demo_voice_orchestrator())
    
    # Uncomment to test with custom audio file:
    # asyncio.run(demo_with_custom_audio())
