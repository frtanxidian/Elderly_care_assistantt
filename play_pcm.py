"""
PCM文件播放脚本
支持播放指定的PCM音频文件
"""
import sys
import pyaudio
import wave
import os


def play_pcm(pcm_file, channels=1, sample_rate=24000, sample_width=4, audio_format_type='float32'):
    """
    播放PCM文件
    
    参数:
        pcm_file: PCM文件路径
        channels: 声道数 (默认: 1 - 单声道)
        sample_rate: 采样率 (默认: 24000 Hz)
        sample_width: 采样位宽 (默认: 4字节 - Float32)
        audio_format_type: 音频格式类型 ('int16' 或 'float32'，默认: 'float32')
    """
    if not os.path.exists(pcm_file):
        print(f"错误: 文件 '{pcm_file}' 不存在")
        return
    
    # 获取文件大小
    file_size = os.path.getsize(pcm_file)
    print(f"正在播放: {pcm_file}")
    print(f"文件大小: {file_size} 字节")
    print(f"音频参数: {channels}声道, {sample_rate}Hz, 格式={audio_format_type}")
    
    # 初始化PyAudio
    p = pyaudio.PyAudio()
    
    # 根据格式类型选择PyAudio格式
    if audio_format_type.lower() == 'float32':
        audio_format = pyaudio.paFloat32
        sample_width = 4
    elif audio_format_type.lower() == 'int16':
        audio_format = pyaudio.paInt16
        sample_width = 2
    else:
        # 兼容旧的sample_width参数
        if sample_width == 2:
            audio_format = pyaudio.paInt16
        elif sample_width == 4:
            audio_format = pyaudio.paFloat32
        else:
            audio_format = pyaudio.paInt16
    
    # 打开音频输出流
    stream = p.open(
        format=audio_format,
        channels=channels,
        rate=sample_rate,
        output=True,
        frames_per_buffer=3200
    )
    
    try:
        # 读取并播放PCM数据
        with open(pcm_file, 'rb') as f:
            chunk_size = 3200 * sample_width * channels
            data = f.read(chunk_size)
            
            while data:
                stream.write(data)
                data = f.read(chunk_size)
        
        print("播放完成！")
    
    except KeyboardInterrupt:
        print("\n播放已中断")
    
    except Exception as e:
        print(f"播放出错: {e}")
    
    finally:
        # 清理资源
        stream.stop_stream()
        stream.close()
        p.terminate()


if __name__ == "__main__":
    # 默认参数（匹配 config.py 中的 output_audio_config）
    pcm_file = "test_orchestrator_tts_output.pcm"
    channels = 1
    sample_rate = 24000
    audio_format_type = 'float32'  # 修改为 Float32 格式，匹配 TTS 输出
    
    # 命令行参数解析
    if len(sys.argv) > 1:
        pcm_file = sys.argv[1]
    if len(sys.argv) > 2:
        channels = int(sys.argv[2])
    if len(sys.argv) > 3:
        sample_rate = int(sys.argv[3])
    if len(sys.argv) > 4:
        audio_format_type = sys.argv[4]  # 'int16' 或 'float32'
    
    print("=" * 50)
    print("PCM音频播放器")
    print("=" * 50)
    
    # 播放音频
    play_pcm(pcm_file, channels, sample_rate, audio_format_type=audio_format_type)
    
    print("\n使用说明:")
    print("  python play_pcm.py <文件名> [声道数] [采样率] [格式类型]")
    print("  例如: python play_pcm.py test.pcm 1 24000 float32")
    print("  格式类型: 'int16' 或 'float32'（默认: float32）")
    print("  python play_pcm.py <文件名> [声道数] [采样率] [采样位宽]")
    print("  例如: python play_pcm.py test.pcm 1 24000 2")
