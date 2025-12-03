"""
音频处理工具函数
"""
import os
import tempfile
import logging
from pydub import AudioSegment
from typing import List, Dict

logger = logging.getLogger(__name__)

def convert_audio_to_wav(audio_file_path: str) -> str:
    """将音频文件转换为wav格式"""
    try:
        file_ext = os.path.splitext(audio_file_path)[1].lower()
        
        if file_ext == '.wav':
            audio = AudioSegment.from_wav(audio_file_path)
        elif file_ext == '.mp3':
            audio = AudioSegment.from_mp3(audio_file_path)
        elif file_ext == '.m4a':
            audio = AudioSegment.from_file(audio_file_path, format='m4a')
        elif file_ext == '.flac':
            audio = AudioSegment.from_file(audio_file_path, format='flac')
        elif file_ext == '.aac':
            audio = AudioSegment.from_file(audio_file_path, format='aac')
        else:
            audio = AudioSegment.from_file(audio_file_path)
        
        # 转换为16kHz单声道wav
        audio = audio.set_frame_rate(16000).set_channels(1)
        
        wav_path = audio_file_path.rsplit('.', 1)[0] + '_converted.wav'
        audio.export(wav_path, format='wav')
        
        return wav_path
        
    except Exception as e:
        logger.error(f"音频格式转换失败: {e}")
        raise

def split_audio_by_segments(audio_file_path: str, segments: List[Dict]) -> List[str]:
    """根据说话人片段分割音频"""
    try:
        logger.info("开始分割音频...")
        
        audio = AudioSegment.from_wav(audio_file_path)
        
        segment_files = []
        temp_dir = tempfile.mkdtemp()
        
        for idx, segment in enumerate(segments):
            start_time = segment["start"] * 1000
            end_time = segment["end"] * 1000
            
            audio_segment = audio[start_time:end_time]
            
            segment_file = os.path.join(temp_dir, f"segment_{idx}.wav")
            audio_segment.export(segment_file, format='wav')
            segment_files.append(segment_file)
        
        logger.info(f"音频分割完成，生成 {len(segment_files)} 个片段")
        return segment_files
        
    except Exception as e:
        logger.error(f"音频分割失败: {e}")
        raise

def create_merged_audio_segments(audio_file_path: str, merged_segments: List[Dict]) -> List[str]:
    """根据合并后的片段创建音频文件"""
    try:
        logger.info("开始创建合并后的音频片段...")
        
        audio = AudioSegment.from_wav(audio_file_path)
        
        segment_files = []
        temp_dir = tempfile.mkdtemp()
        
        for idx, segment in enumerate(merged_segments):
            start_time = segment["start"] * 1000  # 转换为毫秒
            end_time = segment["end"] * 1000
            
            audio_segment = audio[start_time:end_time]
            
            segment_file = os.path.join(temp_dir, f"merged_segment_{idx}.wav")
            audio_segment.export(segment_file, format='wav')
            segment_files.append(segment_file)
        
        logger.info(f"合并音频片段创建完成，生成 {len(segment_files)} 个片段")
        return segment_files
        
    except Exception as e:
        logger.error(f"创建合并音频片段失败: {e}")
        raise

def post_process_segments(segments: List[Dict], min_segment_duration: float = 0.8, max_speakers: int = 5) -> List[Dict]:
    """后处理片段：智能合并过短的片段和相似的说话人"""
    if not segments:
        return segments
    
    # 按开始时间排序
    segments = sorted(segments, key=lambda x: x["start"])
    
    # 合并过短的片段
    merged_segments = []
    current_segment = None
    
    for segment in segments:
        duration = segment["end"] - segment["start"]
        
        if duration < min_segment_duration:
            if current_segment and current_segment["speaker"] == segment["speaker"]:
                current_segment["end"] = max(current_segment["end"], segment["end"])
            else:
                if current_segment:
                    time_gap = segment["start"] - current_segment["end"]
                    if time_gap < 0.3:
                        current_segment["end"] = segment["end"]
                    else:
                        merged_segments.append(current_segment)
                        current_segment = segment.copy()
                else:
                    current_segment = segment.copy()
        else:
            if current_segment:
                merged_segments.append(current_segment)
            current_segment = segment.copy()
    
    if current_segment:
        merged_segments.append(current_segment)
    
    # 限制最大说话人数量
    unique_speakers = set(seg["speaker"] for seg in merged_segments)
    
    if len(unique_speakers) > max_speakers:
        logger.info(f"检测到说话人数量过多({len(unique_speakers)})，进行合并处理")
        
        speaker_durations = {}
        for segment in merged_segments:
            speaker = segment["speaker"]
            duration = segment["end"] - segment["start"]
            if speaker not in speaker_durations:
                speaker_durations[speaker] = 0
            speaker_durations[speaker] += duration
        
        sorted_speakers = sorted(speaker_durations.items(), key=lambda x: x[1], reverse=True)
        keep_speakers = [sp[0] for sp in sorted_speakers[:max_speakers]]
        
        speaker_mapping = {}
        for i, speaker in enumerate(keep_speakers):
            speaker_mapping[speaker] = f"SPEAKER_{i:02d}"
        
        for segment in merged_segments:
            if segment["speaker"] in speaker_mapping:
                segment["speaker"] = speaker_mapping[segment["speaker"]]
            else:
                segment["speaker"] = f"SPEAKER_{max_speakers-1:02d}"
    
    logger.info(f"后处理完成: 原始片段 {len(segments)} -> 处理后 {len(merged_segments)}")
    return merged_segments

def merge_adjacent_speaker_segments(segments: List[Dict], max_gap: float = 2.0) -> List[Dict]:
    """合并相邻的同一说话人片段"""
    if not segments:
        return segments
    
    # 按开始时间排序
    segments = sorted(segments, key=lambda x: x["start"])
    
    merged_segments = []
    current_segment = None
    merge_count = 0
    total_merged = 0
    
    for i, segment in enumerate(segments):
        if current_segment is None:
            current_segment = {
                "start": segment["start"],
                "end": segment["end"],
                "speaker": segment["speaker"],
                "text": segment["text"],
                "original_segments": [i]
            }
        elif current_segment["speaker"] == segment["speaker"]:
            # 同一说话人，检查时间间隔
            time_gap = segment["start"] - current_segment["end"]
            
            if time_gap <= max_gap:
                # 间隔小于阈值，合并片段
                current_segment["end"] = segment["end"]
                current_segment["text"] += " " + segment["text"]
                current_segment["original_segments"].append(i)
                merge_count += 1
                total_merged += 1
                    
                logger.debug(f"合并片段 {i}: {segment['start']:.2f}-{segment['end']:.2f} "
                            f"到 {current_segment['start']:.2f}-{current_segment['end']:.2f}")
            else:
                # 间隔过大，保存当前片段，开始新片段
                merged_segments.append(current_segment)
                current_segment = {
                    "start": segment["start"],
                    "end": segment["end"],
                    "speaker": segment["speaker"],
                    "text": segment["text"],
                    "original_segments": [i]
                }
        else:
            # 不同说话人，保存当前片段，开始新片段
            merged_segments.append(current_segment)
            current_segment = {
                "start": segment["start"],
                "end": segment["end"],
                "speaker": segment["speaker"],
                "text": segment["text"],
                "original_segments": [i]
            }
    
    # 添加最后一个片段
    if current_segment:
        merged_segments.append(current_segment)
    
    logger.info(f"片段合并完成: 原始片段 {len(segments)} -> 合并后 {len(merged_segments)}, "
                f"合并操作 {merge_count} 次, 总合并片段 {total_merged}")
    
    return merged_segments 