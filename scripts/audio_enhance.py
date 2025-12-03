#!/usr/bin/env python3
"""
音频增强预处理脚本
用于改善音频质量，提高说话人分离效果

使用方法:
python audio_enhance.py input.wav [output.wav]
"""

import sys
import os
import numpy as np
import logging
from pydub import AudioSegment
from pydub.effects import normalize, compress_dynamic_range
from scipy import signal
from scipy.signal import butter, filtfilt
import argparse

# 设置日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AudioEnhancer:
    """音频增强器"""
    
    def __init__(self):
        self.silence_threshold = 300  # 降低静音阈值
        self.min_voice_duration = 0.5  # 最小语音片段时长(秒)
        self.target_rms = 0.1  # 目标RMS值
        
    def enhance_audio(self, input_path: str, output_path: str = None) -> str:
        """增强音频质量"""
        try:
            logger.info(f"开始增强音频: {input_path}")
            
            # 检查输入文件
            if not os.path.exists(input_path):
                raise FileNotFoundError(f"输入文件不存在: {input_path}")
            
            # 加载音频
            audio = AudioSegment.from_wav(input_path)
            original_duration = len(audio) / 1000.0
            logger.info(f"原始音频时长: {original_duration:.2f}秒")
            
            # 分析原始音频质量
            self._analyze_audio_quality(audio, "原始")
            
            # 1. 降噪处理
            logger.info("执行降噪处理...")
            audio = self._denoise(audio)
            
            # 2. 动态范围压缩
            logger.info("执行动态范围压缩...")
            audio = self._compress_dynamic_range(audio)
            
            # 3. 标准化音量
            logger.info("执行音量标准化...")
            audio = self._normalize_volume(audio)
            
            # 4. 静音检测和增强
            logger.info("执行静音检测增强...")
            audio = self._enhance_silence_detection(audio)
            
            # 5. 高通滤波（去除低频噪音）
            logger.info("执行高通滤波...")
            audio = self._high_pass_filter(audio, cutoff=80)
            
            # 6. 语音活动检测增强
            logger.info("执行语音活动增强...")
            audio = self._enhance_voice_activity(audio)
            
            # 7. 最终优化
            logger.info("执行最终优化...")
            audio = self._final_optimization(audio)
            
            # 保存增强后的音频
            if output_path is None:
                base_name = os.path.splitext(input_path)[0]
                output_path = f"{base_name}_enhanced.wav"
            
            audio.export(output_path, format='wav')
            
            # 分析增强效果
            self._analyze_enhancement(input_path, output_path)
            
            logger.info(f"音频增强完成: {output_path}")
            return output_path
            
        except Exception as e:
            logger.error(f"音频增强失败: {e}")
            raise
    
    def _analyze_audio_quality(self, audio: AudioSegment, label: str):
        """分析音频质量"""
        try:
            samples = np.array(audio.get_array_of_samples())
            
            # 计算基本指标
            total_samples = len(samples)
            non_zero_samples = np.count_nonzero(samples)
            voice_ratio = self._calculate_voice_ratio(samples)
            
            logger.info(f"{label}音频质量分析:")
            logger.info(f"  总样本数: {total_samples}")
            logger.info(f"  非零样本: {non_zero_samples} ({non_zero_samples/total_samples*100:.1f}%)")
            logger.info(f"  语音比例: {voice_ratio*100:.1f}%")
            logger.info(f"  RMS值: {audio.rms:.2f}")
            logger.info(f"  最大振幅: {np.max(np.abs(samples))}")
            
            # 判断是否适合说话人分离
            if voice_ratio < 0.1:
                logger.warning("⚠️  语音内容极少，说话人分离可能失败")
            elif voice_ratio < 0.3:
                logger.warning("⚠️  语音内容较少，说话人分离效果可能不佳")
            else:
                logger.info("✅ 语音内容充足，适合说话人分离")
                
        except Exception as e:
            logger.warning(f"音频质量分析失败: {e}")
    
    def _denoise(self, audio: AudioSegment) -> AudioSegment:
        """降噪处理"""
        try:
            # 转换为numpy数组进行处理
            samples = np.array(audio.get_array_of_samples(), dtype=np.float32)
            
            # 简单的谱减法降噪
            # 计算噪声谱（使用前0.5秒作为噪声估计）
            noise_samples = int(0.5 * audio.frame_rate)
            if len(samples) > noise_samples:
                noise_spectrum = np.abs(np.fft.fft(samples[:noise_samples]))
                noise_floor = np.mean(noise_spectrum) * 0.05  # 降低噪声底限
                
                # 对每个频段应用谱减法
                fft = np.fft.fft(samples)
                magnitude = np.abs(fft)
                phase = np.angle(fft)
                
                # 谱减法
                enhanced_magnitude = magnitude - noise_floor
                enhanced_magnitude = np.maximum(enhanced_magnitude, magnitude * 0.05)
                
                # 重构信号
                enhanced_fft = enhanced_magnitude * np.exp(1j * phase)
                enhanced_samples = np.real(np.fft.ifft(enhanced_fft))
                
                # 转换回AudioSegment
                enhanced_samples = np.clip(enhanced_samples, -32768, 32767).astype(np.int16)
                return AudioSegment(enhanced_samples.tobytes(), 
                                  frame_rate=audio.frame_rate,
                                  sample_width=audio.sample_width,
                                  channels=audio.channels)
            else:
                return audio
                
        except Exception as e:
            logger.warning(f"降噪处理失败: {e}")
            return audio
    
    def _compress_dynamic_range(self, audio: AudioSegment) -> AudioSegment:
        """动态范围压缩"""
        try:
            # 使用pydub的动态范围压缩
            return compress_dynamic_range(audio, threshold=-25.0, ratio=3.0, attack=5.0, release=50.0)
        except Exception as e:
            logger.warning(f"动态范围压缩失败: {e}")
            return audio
    
    def _normalize_volume(self, audio: AudioSegment) -> AudioSegment:
        """标准化音量"""
        try:
            # 计算目标音量
            current_rms = audio.rms
            if current_rms > 0:
                target_db = 20 * np.log10(self.target_rms / (current_rms / 32767.0))
                target_db = max(-15, min(5, target_db))  # 限制在合理范围内
                return audio + target_db
            return audio
        except Exception as e:
            logger.warning(f"音量标准化失败: {e}")
            return audio
    
    def _enhance_silence_detection(self, audio: AudioSegment) -> AudioSegment:
        """增强静音检测"""
        try:
            # 降低静音阈值，让更多内容被识别为语音
            samples = np.array(audio.get_array_of_samples())
            
            # 使用更低的阈值检测静音
            silence_mask = np.abs(samples) < self.silence_threshold
            
            # 对静音部分进行轻微增强
            enhanced_samples = samples.copy()
            enhanced_samples[silence_mask] = enhanced_samples[silence_mask] * 2.0  # 增强静音部分
            
            # 转换回AudioSegment
            enhanced_samples = np.clip(enhanced_samples, -32768, 32767).astype(np.int16)
            return AudioSegment(enhanced_samples.tobytes(),
                              frame_rate=audio.frame_rate,
                              sample_width=audio.sample_width,
                              channels=audio.channels)
        except Exception as e:
            logger.warning(f"静音检测增强失败: {e}")
            return audio
    
    def _high_pass_filter(self, audio: AudioSegment, cutoff: int = 80) -> AudioSegment:
        """高通滤波，去除低频噪音"""
        try:
            samples = np.array(audio.get_array_of_samples(), dtype=np.float32)
            
            # 设计高通滤波器
            nyquist = audio.frame_rate / 2
            normal_cutoff = cutoff / nyquist
            b, a = butter(4, normal_cutoff, btype='high', analog=False)
            
            # 应用滤波器
            filtered_samples = filtfilt(b, a, samples)
            
            # 转换回AudioSegment
            filtered_samples = np.clip(filtered_samples, -32768, 32767).astype(np.int16)
            return AudioSegment(filtered_samples.tobytes(),
                              frame_rate=audio.frame_rate,
                              sample_width=audio.sample_width,
                              channels=audio.channels)
        except Exception as e:
            logger.warning(f"高通滤波失败: {e}")
            return audio
    
    def _enhance_voice_activity(self, audio: AudioSegment) -> AudioSegment:
        """增强语音活动检测"""
        try:
            # 使用更激进的语音增强
            samples = np.array(audio.get_array_of_samples(), dtype=np.float32)
            
            # 计算滑动窗口的RMS
            window_size = int(0.1 * audio.frame_rate)  # 100ms窗口
            rms_values = []
            
            for i in range(0, len(samples) - window_size, window_size // 2):
                window = samples[i:i + window_size]
                rms = np.sqrt(np.mean(window ** 2))
                rms_values.append(rms)
            
            # 找到语音活动区域
            rms_threshold = np.percentile(rms_values, 20)  # 使用20%分位数作为阈值
            
            # 增强语音活动区域
            enhanced_samples = samples.copy()
            for i, rms in enumerate(rms_values):
                start_idx = i * window_size // 2
                end_idx = min(start_idx + window_size, len(samples))
                
                if rms > rms_threshold:
                    # 增强语音区域
                    enhanced_samples[start_idx:end_idx] *= 1.5
                else:
                    # 轻微增强非语音区域
                    enhanced_samples[start_idx:end_idx] *= 1.2
            
            # 转换回AudioSegment
            enhanced_samples = np.clip(enhanced_samples, -32768, 32767).astype(np.int16)
            return AudioSegment(enhanced_samples.tobytes(),
                              frame_rate=audio.frame_rate,
                              sample_width=audio.sample_width,
                              channels=audio.channels)
        except Exception as e:
            logger.warning(f"语音活动增强失败: {e}")
            return audio
    
    def _final_optimization(self, audio: AudioSegment) -> AudioSegment:
        """最终优化"""
        try:
            # 轻微压缩动态范围
            audio = compress_dynamic_range(audio, threshold=-30.0, ratio=2.0, attack=10.0, release=100.0)
            
            # 最终标准化
            audio = normalize(audio)
            
            return audio
        except Exception as e:
            logger.warning(f"最终优化失败: {e}")
            return audio
    
    def _analyze_enhancement(self, original_path: str, enhanced_path: str):
        """分析增强效果"""
        try:
            original = AudioSegment.from_wav(original_path)
            enhanced = AudioSegment.from_wav(enhanced_path)
            
            # 分析原始音频
            orig_samples = np.array(original.get_array_of_samples())
            orig_voice_ratio = self._calculate_voice_ratio(orig_samples)
            
            # 分析增强后音频
            enh_samples = np.array(enhanced.get_array_of_samples())
            enh_voice_ratio = self._calculate_voice_ratio(enh_samples)
            
            logger.info("=" * 50)
            logger.info("增强效果分析:")
            logger.info(f"  原始语音比例: {orig_voice_ratio*100:.1f}%")
            logger.info(f"  增强后语音比例: {enh_voice_ratio*100:.1f}%")
            logger.info(f"  改善程度: {(enh_voice_ratio/orig_voice_ratio-1)*100:.1f}%")
            logger.info(f"  原始RMS: {original.rms:.2f}")
            logger.info(f"  增强后RMS: {enhanced.rms:.2f}")
            logger.info("=" * 50)
            
            # 判断是否适合说话人分离
            if enh_voice_ratio > 0.3:
                logger.info("✅ 增强后音频适合说话人分离")
            else:
                logger.warning("⚠️  增强后音频仍可能不适合说话人分离")
            
        except Exception as e:
            logger.warning(f"增强效果分析失败: {e}")
    
    def _calculate_voice_ratio(self, samples: np.ndarray) -> float:
        """计算语音比例"""
        silence_mask = np.abs(samples) < self.silence_threshold
        return 1.0 - (np.sum(silence_mask) / len(samples))

def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='音频增强预处理脚本')
    parser.add_argument('input', help='输入音频文件路径')
    parser.add_argument('output', nargs='?', help='输出音频文件路径（可选）')
    parser.add_argument('--threshold', type=int, default=300, help='静音检测阈值（默认300）')
    parser.add_argument('--verbose', '-v', action='store_true', help='详细输出')
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # 检查输入文件
    if not os.path.exists(args.input):
        logger.error(f"输入文件不存在: {args.input}")
        sys.exit(1)
    
    # 创建增强器
    enhancer = AudioEnhancer()
    enhancer.silence_threshold = args.threshold
    
    try:
        # 执行增强
        output_path = enhancer.enhance_audio(args.input, args.output)
        print(f"\n✅ 音频增强完成！")
        print(f"输入文件: {args.input}")
        print(f"输出文件: {output_path}")
        print(f"\n现在可以使用增强后的音频进行说话人分离了。")
        
    except Exception as e:
        logger.error(f"音频增强失败: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
