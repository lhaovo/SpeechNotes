"""
API路由定义
"""
import os
import tempfile
import shutil
import logging
import time
import asyncio
from typing import List
from datetime import datetime

from fastapi import APIRouter, UploadFile, File, HTTPException, Query
from pydub import AudioSegment

from ..core.config import settings
from ..core.exceptions import AudioProcessingError, ModelNotLoadedError, UnsupportedAudioFormatError
from ..models.schemas import (
    ProcessResponse, MergedProcessResponse, SpeakerSegment, 
    MergedSpeakerSegment, AudioMetadata, AIAnalysisRequest, AIAnalysisResponse
)
from ..services.speaker_service import speaker_service
from ..services.asr_service import asr_service
from ..services.storage_factory import StorageFactory
from ..services.audio_storage_service import AudioStorageService
from ..services.ai_analysis_service import ai_analysis_service
from ..utils.audio_utils import (
    convert_audio_to_wav, split_audio_by_segments, create_merged_audio_segments,
    post_process_segments, merge_adjacent_speaker_segments
)

logger = logging.getLogger(__name__)
router = APIRouter()

# 初始化存储服务
audio_storage_service = None
if settings.ENABLE_AUDIO_STORAGE:
    try:
        storage_provider = StorageFactory.create_storage(settings)
        audio_storage_service = AudioStorageService(storage_provider)
        logger.info("音频存储服务初始化成功")
    except Exception as e:
        logger.warning(f"音频存储服务初始化失败: {e}")
        audio_storage_service = None

@router.get("/")
async def root():
    """根路径"""
    return {"message": "说话人识别与语音转文字服务正在运行", "version": "2.0.0"}

@router.get("/health")
async def health_check():
    """健康检查"""
    return {
        "status": "healthy",
        "speaker_model_loaded": speaker_service.is_model_loaded(),
        "model_type": "3D-Speaker",
        "overlap_detection": settings.ENABLE_OVERLAP,
        "asr_configured": bool(settings.ASR_API_URL),
        "asr_url": settings.ASR_API_URL,
        "audio_storage_enabled": settings.ENABLE_AUDIO_STORAGE,
        "storage_provider": settings.STORAGE_PROVIDER,
        "ai_analysis_configured": bool(settings.AI_ANALYSIS_API_KEY),
        "ai_analysis_model": settings.AI_ANALYSIS_MODEL
    }

@router.post("/process_audio", response_model=ProcessResponse)
async def process_audio(
    audio_file: UploadFile = File(...),
    user_id: str = Query(..., description="用户ID，必填项"),
    min_segment_duration: float = None,
    max_speakers: int = None
):
    """处理音频文件：执行说话人分离、语音识别"""
    temp_dir = None
    temp_files = []  # 记录需要清理的临时文件
    
    # 时间统计
    timing_stats = {}
    start_time = time.time()
    
    try:
        # 使用配置默认值或用户自定义值
        min_segment_duration = min_segment_duration or settings.MIN_SEGMENT_DURATION
        max_speakers = max_speakers or settings.MAX_SPEAKERS
        
        if not speaker_service.is_model_loaded():
            raise ModelNotLoadedError()
        
        if not audio_file.filename.lower().endswith(('.wav', '.mp3', '.m4a', '.flac', '.aac')):
            raise UnsupportedAudioFormatError()
        
        # 1. 文件预处理阶段
        step_start = time.time()
        temp_dir = tempfile.mkdtemp()
        
        original_file_path = os.path.join(temp_dir, audio_file.filename)
        with open(original_file_path, "wb") as f:
            shutil.copyfileobj(audio_file.file, f)
        temp_files.append(original_file_path)
        
        wav_file_path = convert_audio_to_wav(original_file_path)
        temp_files.append(wav_file_path)
        
        audio = AudioSegment.from_wav(wav_file_path)
        total_duration = len(audio) / 1000.0
        timing_stats["文件预处理"] = time.time() - step_start
        
        # 2. 说话人分离阶段（异步处理）
        step_start = time.time()
        segments = await speaker_service.perform_diarization_async(wav_file_path)
        segments = post_process_segments(segments, min_segment_duration, max_speakers)
        segment_files = split_audio_by_segments(wav_file_path, segments)
        temp_files.extend(segment_files)
        timing_stats["说话人分离"] = time.time() - step_start
        
        result_segments = []
        
        # 3. 语音识别阶段（并发处理）
        step_start = time.time()
        
        async def process_single_segment(segment_data):
            """处理单个音频片段"""
            i, segment, segment_file = segment_data
            
            try:
                # 执行ASR
                text = await asr_service.transcribe_audio_async(segment_file)
                
                return {
                    "index": i,
                    "segment": segment,
                    "text": text,
                    "success": True
                }
            except Exception as e:
                logger.error(f"片段 {i+1} 处理失败: {e}")
                
                return {
                    "index": i,
                    "segment": segment,
                    "text": f"[处理失败: {str(e)}]",
                    "success": False
                }
        
        # 限制并发数量
        semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_SEGMENTS)
        
        async def process_single_segment_with_limit(segment_data):
            async with semaphore:
                return await process_single_segment(segment_data)
        
        # 并发处理所有片段
        segment_tasks = [
            process_single_segment_with_limit((i, segment, segment_file))
            for i, (segment, segment_file) in enumerate(zip(segments, segment_files))
        ]
        
        # 等待所有片段处理完成
        segment_results = await asyncio.gather(*segment_tasks, return_exceptions=True)
        
        # 按顺序整理结果
        result_segments = []
        for result in sorted(segment_results, key=lambda x: x["index"] if isinstance(x, dict) else 999):
            if isinstance(result, dict):
                result_segments.append(SpeakerSegment(
                    start=result["segment"]["start"],
                    end=result["segment"]["end"],
                    speaker=result["segment"]["speaker"],
                    text=result["text"]
                ))
                logger.info(f"片段 {result['index']+1}/{len(segments)} 处理完成")
            else:
                logger.error(f"片段处理异常: {result}")
        
        timing_stats["语音识别"] = time.time() - step_start
        
        # 4. 音频存储阶段
        step_start = time.time()
        origin_audio_file = None
        segment_audio_files = []
        metadata_url = None
        
        if audio_storage_service:
            try:
                # 保存原始音频
                origin_audio_file = audio_storage_service.save_original_audio(
                    wav_file_path, user_id, audio_file.filename
                )
                
                # 并发保存说话人片段
                segment_urls = await audio_storage_service.save_speaker_segments_async(
                    segment_files, user_id
                )
                
                # 为每个片段添加音频文件路径
                for i, segment in enumerate(result_segments):
                    if i < len(segment_urls):
                        segment.segment_audio_file = segment_urls[i]
                        segment_audio_files.append(segment_urls[i])
                
                # 保存元数据
                metadata = {
                    "session_id": datetime.now().strftime("%Y%m%d_%H%M%S"),
                    "user_id": user_id,
                    "upload_time": datetime.now().isoformat(),
                    "file_name": audio_file.filename,
                    "file_size": os.path.getsize(wav_file_path),
                    "duration": total_duration,
                    "speaker_count": len(set(seg["speaker"] for seg in segments)),
                    "segments_count": len(segments),
                    "overlap_detected": settings.ENABLE_OVERLAP,
                    "segments": [
                        {
                            "start": seg["start"],
                            "end": seg["end"],
                            "speaker": seg["speaker"],
                            "text": result_segments[i].text,
                            "segment_audio_file": result_segments[i].segment_audio_file
                        }
                        for i, seg in enumerate(segments)
                    ],
                    "processing_config": {
                        "min_segment_duration": min_segment_duration,
                        "max_speakers": max_speakers,
                        "enable_overlap": settings.ENABLE_OVERLAP,
                        "asr_model": "SenseVoiceSmall",
                        "speaker_model": "3D-Speaker"
                    }
                }
                
                metadata_url = audio_storage_service.save_metadata(metadata, user_id)
                
                logger.info(f"音频存储完成: 原始音频、{len(segment_audio_files)}个片段、元数据")
                
            except Exception as e:
                logger.error(f"音频存储失败: {e}")
                # 存储失败不影响主要业务流程
        
        timing_stats["音频存储"] = time.time() - step_start
        
        # 提取说话人列表
        speakers = list(set(seg["speaker"] for seg in segments))
        
        # 计算总时间并打印统计信息
        total_time = time.time() - start_time
        timing_stats["总时间"] = total_time
        
        # 打印时间统计
        logger.info("=" * 50)
        logger.info("音频处理时间统计:")
        for step, duration in timing_stats.items():
            if step == "总时间":
                logger.info(f"{step}: {duration:.2f}秒")
            else:
                percentage = (duration / total_time) * 100
                logger.info(f"  {step}: {duration:.2f}秒 ({percentage:.1f}%)")
        logger.info("=" * 50)
        
        return ProcessResponse(
            success=True,
            message=f"处理完成，共识别出 {len(result_segments)} 个说话人片段",
            speakers=speakers,
            origin_audio_file=origin_audio_file,
            segments=result_segments,
            total_duration=total_duration
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"音频处理失败: {e}")
        raise AudioProcessingError(str(e))
    
    finally:
        # 清理临时文件
        if audio_storage_service:
            audio_storage_service.cleanup_temp_files(temp_files)
        
        if temp_dir and os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
            except Exception as e:
                logger.warning(f"清理临时文件失败: {e}")

# 存储管理相关接口
@router.get("/storage/user/{user_id}/summary")
async def get_user_storage_summary(user_id: str):
    """获取用户存储摘要"""
    if not audio_storage_service:
        raise HTTPException(status_code=503, detail="音频存储服务未启用")
    
    try:
        summary = audio_storage_service.get_user_storage_summary(user_id)
        return summary
    except Exception as e:
        logger.error(f"获取用户存储摘要失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取用户存储摘要失败: {e}")

@router.get("/storage/user/{user_id}/files")
async def get_user_files(user_id: str, file_type: str = None):
    """获取用户文件列表"""
    if not audio_storage_service:
        raise HTTPException(status_code=503, detail="音频存储服务未启用")
    
    try:
        files = audio_storage_service.get_user_files(user_id, file_type)
        return {
            "user_id": user_id,
            "file_type": file_type,
            "file_count": len(files),
            "files": files
        }
    except Exception as e:
        logger.error(f"获取用户文件列表失败: {e}")
        raise HTTPException(status_code=500, detail=f"获取用户文件列表失败: {e}")

@router.delete("/storage/user/{user_id}")
async def delete_user_data(user_id: str):
    """删除用户所有数据"""
    if not audio_storage_service:
        raise HTTPException(status_code=503, detail="音频存储服务未启用")
    
    try:
        success = audio_storage_service.delete_user_data(user_id)
        if success:
            return {"message": f"用户 {user_id} 的所有数据已删除"}
        else:
            raise HTTPException(status_code=500, detail="删除用户数据失败")
    except Exception as e:
        logger.error(f"删除用户数据失败: {e}")
        raise HTTPException(status_code=500, detail=f"删除用户数据失败: {e}")

@router.get("/storage/status")
async def get_storage_status():
    """获取存储服务状态"""
    return {
        "enabled": settings.ENABLE_AUDIO_STORAGE,
        "provider": settings.STORAGE_PROVIDER,
        "bucket": settings.MINIO_BUCKET,
        "service_available": audio_storage_service is not None
    }

@router.post("/process_audio_merged", response_model=MergedProcessResponse)
async def process_audio_merged(
    audio_file: UploadFile = File(...),
    user_id: str = Query(..., description="用户ID，必填项"),
    min_segment_duration: float = None,
    max_speakers: int = None,
    max_gap: float = None
):
    """处理音频文件：执行说话人分离、语音识别，并合并相邻的同一说话人片段"""
    temp_dir = None
    temp_files = []  # 记录需要清理的临时文件
    
    # 时间统计
    timing_stats = {}
    start_time = time.time()
    
    try:
        # 使用配置默认值或用户自定义值
        min_segment_duration = min_segment_duration or settings.MIN_SEGMENT_DURATION
        max_speakers = max_speakers or settings.MAX_SPEAKERS
        max_gap = max_gap or settings.MAX_GAP
        
        if not speaker_service.is_model_loaded():
            raise ModelNotLoadedError()
        
        if not audio_file.filename.lower().endswith(('.wav', '.mp3', '.m4a', '.flac', '.aac')):
            raise UnsupportedAudioFormatError()
        
        # 1. 文件预处理阶段
        step_start = time.time()
        temp_dir = tempfile.mkdtemp()
        
        original_file_path = os.path.join(temp_dir, audio_file.filename)
        with open(original_file_path, "wb") as f:
            shutil.copyfileobj(audio_file.file, f)
        temp_files.append(original_file_path)
        
        wav_file_path = convert_audio_to_wav(original_file_path)
        temp_files.append(wav_file_path)
        
        audio = AudioSegment.from_wav(wav_file_path)
        total_duration = len(audio) / 1000.0
        timing_stats["文件预处理"] = time.time() - step_start
        
        # 2. 说话人分离阶段（异步处理）
        step_start = time.time()
        segments = await speaker_service.perform_diarization_async(wav_file_path)
        segments = post_process_segments(segments, min_segment_duration, max_speakers)
        segment_files = split_audio_by_segments(wav_file_path, segments)
        temp_files.extend(segment_files)
        timing_stats["说话人分离"] = time.time() - step_start
        
        result_segments = []
        
        # 3. 语音识别阶段（并发处理）
        step_start = time.time()
        
        async def process_single_segment_merged(segment_data):
            """处理单个音频片段（合并模式）"""
            i, segment, segment_file = segment_data
            
            try:
                # 执行ASR
                text = await asr_service.transcribe_audio_async(segment_file)
                
                return {
                    "index": i,
                    "segment": segment,
                    "text": text,
                    "success": True
                }
            except Exception as e:
                logger.error(f"片段 {i+1} 处理失败: {e}")
                
                return {
                    "index": i,
                    "segment": segment,
                    "text": f"[处理失败: {str(e)}]",
                    "success": False
                }
        
        # 限制并发数量
        semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_SEGMENTS)
        
        async def process_single_segment_with_limit_merged(segment_data):
            async with semaphore:
                return await process_single_segment_merged(segment_data)
        
        # 并发处理所有片段
        segment_tasks = [
            process_single_segment_with_limit_merged((i, segment, segment_file))
            for i, (segment, segment_file) in enumerate(zip(segments, segment_files))
        ]
        
        # 等待所有片段处理完成
        segment_results = await asyncio.gather(*segment_tasks, return_exceptions=True)
        
        # 按顺序整理结果
        result_segments = []
        for result in sorted(segment_results, key=lambda x: x["index"] if isinstance(x, dict) else 999):
            if isinstance(result, dict):
                result_segments.append({
                    "start": result["segment"]["start"],
                    "end": result["segment"]["end"],
                    "speaker": result["segment"]["speaker"],
                    "text": result["text"]
                })
                logger.info(f"片段 {result['index']+1}/{len(segments)} 处理完成")
            else:
                logger.error(f"片段处理异常: {result}")
        
        timing_stats["语音识别"] = time.time() - step_start
        
        # 4. 片段合并阶段
        step_start = time.time()
        logger.info("开始合并相邻的同一说话人片段...")
        merged_segments = merge_adjacent_speaker_segments(result_segments, max_gap)
        timing_stats["片段合并"] = time.time() - step_start
        
        # 创建合并后的音频片段
        merged_audio_files = create_merged_audio_segments(wav_file_path, merged_segments)
        temp_files.extend(merged_audio_files)
        
        # 5. 音频存储阶段
        step_start = time.time()
        origin_audio_file = None
        segment_audio_files = []
        metadata_url = None
        
        if audio_storage_service:
            try:
                # 保存原始音频
                origin_audio_file = audio_storage_service.save_original_audio(
                    wav_file_path, user_id, audio_file.filename
                )
                
                # 并发保存合并后的音频片段
                segment_urls = await audio_storage_service.save_speaker_segments_async(
                    merged_audio_files, user_id
                )
                
                # 为每个合并后的片段添加音频文件路径
                for i, segment in enumerate(merged_segments):
                    if i < len(segment_urls):
                        segment["segment_audio_file"] = segment_urls[i]
                        segment_audio_files.append(segment_urls[i])
                
                # 保存元数据
                metadata = {
                    "session_id": datetime.now().strftime("%Y%m%d_%H%M%S"),
                    "user_id": user_id,
                    "upload_time": datetime.now().isoformat(),
                    "file_name": audio_file.filename,
                    "file_size": os.path.getsize(wav_file_path),
                    "duration": total_duration,
                    "speaker_count": len(set(seg["speaker"] for seg in segments)),
                    "segments_count": len(segments),
                    "overlap_detected": settings.ENABLE_OVERLAP,
                    "segments": [
                        {
                            "start": seg["start"],
                            "end": seg["end"],
                            "speaker": seg["speaker"],
                            "text": result_segments[i]["text"]
                        }
                        for i, seg in enumerate(segments)
                    ],
                    "processing_config": {
                        "min_segment_duration": min_segment_duration,
                        "max_speakers": max_speakers,
                        "enable_overlap": settings.ENABLE_OVERLAP,
                        "asr_model": "SenseVoiceSmall",
                        "speaker_model": "3D-Speaker"
                    }
                }
                
                metadata_url = audio_storage_service.save_metadata(metadata, user_id)
                
                logger.info(f"音频存储完成: 原始音频、{len(segment_audio_files)}个合并片段、元数据")
                
            except Exception as e:
                logger.error(f"音频存储失败: {e}")
                # 存储失败不影响主要业务流程
        
        timing_stats["音频存储"] = time.time() - step_start
        
        # 转换为MergedSpeakerSegment格式
        final_merged_segments = []
        for i, segment in enumerate(merged_segments):
            final_merged_segments.append(MergedSpeakerSegment(
                start=segment["start"],
                end=segment["end"],
                speaker=segment["speaker"],
                text=segment["text"],
                original_segments=segment.get("original_segments", []),
                segment_audio_file=segment.get("segment_audio_file")
            ))
        
        # 构建合并信息
        merge_info = {
            "original_segments": len(result_segments),
            "merged_segments": len(final_merged_segments),
            "merge_ratio": f"{len(final_merged_segments) / len(result_segments) * 100:.1f}%",
            "max_gap_threshold": max_gap
        }
        
        # 提取说话人列表
        speakers = list(set(seg["speaker"] for seg in segments))
        
        # 计算总时间并打印统计信息
        total_time = time.time() - start_time
        timing_stats["总时间"] = total_time
        
        # 打印时间统计
        logger.info("=" * 50)
        logger.info("音频处理时间统计 (合并模式):")
        for step, duration in timing_stats.items():
            if step == "总时间":
                logger.info(f"{step}: {duration:.2f}秒")
            else:
                percentage = (duration / total_time) * 100
                logger.info(f"  {step}: {duration:.2f}秒 ({percentage:.1f}%)")
        logger.info("=" * 50)
        
        return MergedProcessResponse(
            success=True,
            message=f"处理完成，原始片段 {len(result_segments)} 个，合并后 {len(final_merged_segments)} 个",
            speakers=speakers,
            origin_audio_file=origin_audio_file,
            segments=final_merged_segments,
            total_duration=total_duration,
            merge_info=merge_info
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"音频处理失败: {e}")
        raise AudioProcessingError(str(e))
    
    finally:
        # 清理临时文件
        if audio_storage_service:
            audio_storage_service.cleanup_temp_files(temp_files)
        
        if temp_dir and os.path.exists(temp_dir):
            try:
                shutil.rmtree(temp_dir)
            except Exception as e:
                logger.warning(f"清理临时文件失败: {e}")

@router.post("/ai_analysis", response_model=AIAnalysisResponse)
async def ai_analysis(request: AIAnalysisRequest):
    """
    AI分析接口：对转录文本进行智能分析，生成会议纪要
    
    Args:
        request: 包含需要分析的转录文本
        
    Returns:
        AI生成的会议纪要
    """
    try:
        if not request.text or not request.text.strip():
            raise HTTPException(status_code=400, detail="文本内容不能为空")
        
        logger.info(f"收到AI分析请求，文本长度: {len(request.text)} 字符")
        
        analysis_result = await ai_analysis_service.analyze_transcript(request.text)
        
        return AIAnalysisResponse(
            success=True,
            message="AI分析完成",
            analysis_result=analysis_result
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"AI分析失败: {e}")
        return AIAnalysisResponse(
            success=False,
            message=f"AI分析失败: {str(e)}",
            analysis_result=None
        ) 