import React, { useState, useEffect, useRef } from 'react';
import { Button } from './ui/button';
import { Play, Pause, Loader2 } from 'lucide-react';
import { Card } from './ui/card';
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from './ui/select';

const API_BASE = 'http://localhost:8379';

const AudioPlayer = ({ audioUrl, onTimeUpdate, onEnded, isPlaying, togglePlay, currentTime, totalTime, audioRef, userId, onAudioLoad }) => {
    const [storageEnabled, setStorageEnabled] = useState(false);
    const [audioFiles, setAudioFiles] = useState([]);
    const [loadingFiles, setLoadingFiles] = useState(false);
    const [selectedFile, setSelectedFile] = useState(null);
    const [progress, setProgress] = useState(0);
    const progressBarRef = useRef(null);

    useEffect(() => {
        checkStorageStatus();
    }, []);

    useEffect(() => {
        if (audioRef.current && audioRef.current.duration) {
            const updateProgress = () => {
                if (audioRef.current && audioRef.current.duration) {
                    const percent = (audioRef.current.currentTime / audioRef.current.duration) * 100;
                    setProgress(percent);
                }
            };
            const audio = audioRef.current;
            audio.addEventListener('timeupdate', updateProgress);
            return () => {
                audio.removeEventListener('timeupdate', updateProgress);
            };
        }
    }, [audioRef, audioUrl]);

    const checkStorageStatus = async () => {
        try {
            const res = await fetch(`${API_BASE}/storage/status`);
            if (res.ok) {
                const data = await res.json();
                const enabled = data.enabled && data.service_available;
                setStorageEnabled(enabled);
            }
        } catch (error) {
            console.error('检查存储状态失败:', error);
            setStorageEnabled(false);
        }
    };

    const loadAudioFiles = async () => {
        if (!userId) return;
        setLoadingFiles(true);
        try {
            const res = await fetch(`${API_BASE}/storage/user/${userId}/files?file_type=original`);
            if (res.ok) {
                const data = await res.json();
                const files = (data.files || []).map(file => ({
                    file_name: file.file_name,
                    file_path: file.file_path,
                    file_url: file.file_url,
                    file_size: file.file_size,
                    created_at: file.created_at
                })).sort((a, b) => {
                    if (!a.created_at || !b.created_at) return 0;
                    return new Date(b.created_at) - new Date(a.created_at);
                });
                setAudioFiles(files);
            }
        } catch (error) {
            console.error('加载音频文件列表失败:', error);
        } finally {
            setLoadingFiles(false);
        }
    };

    const handleFileSelect = (fileUrl) => {
        if (fileUrl && onAudioLoad) {
            setSelectedFile(fileUrl);
            // 直接使用URL加载音频
            onAudioLoad(fileUrl);
        }
    };

    const handleProgressClick = (e) => {
        if (!audioRef.current || !progressBarRef.current) return;
        
        const rect = progressBarRef.current.getBoundingClientRect();
        const clickX = e.clientX - rect.left;
        const percent = clickX / rect.width;
        
        if (audioRef.current.duration) {
            const newTime = percent * audioRef.current.duration;
            audioRef.current.currentTime = newTime;
            setProgress(percent * 100);
        }
    };

    return (
        <div className="shrink-0">
            <Card className="p-6">
                {audioUrl ? (
                    <div className="flex flex-col gap-4">
                        <div className="flex items-center gap-4">
                            <Button 
                                size="icon"
                                className="h-12 w-12 rounded-full shrink-0"
                                onClick={togglePlay}
                            >
                                {isPlaying ? <Pause className="h-6 w-6" /> : <Play className="h-6 w-6 ml-1" />}
                            </Button>
                            <div className="text-sm text-muted-foreground tabular-nums">
                                {currentTime} / {totalTime}
                            </div>
                        </div>
                        <audio 
                            ref={audioRef} 
                            src={audioUrl} 
                            onTimeUpdate={onTimeUpdate} 
                            onEnded={onEnded}
                            className="hidden"
                        />
                        <div 
                            ref={progressBarRef}
                            className="h-2 w-full bg-slate-200 rounded-full cursor-pointer relative overflow-hidden"
                            onClick={handleProgressClick}
                        >
                            <div 
                                className="h-full bg-primary rounded-full transition-all duration-100"
                                style={{ width: `${progress}%` }}
                            />
                        </div>
                    </div>
                ) : (
                    <div className="flex flex-col gap-4">
                        {!storageEnabled ? (
                            <div className="text-center py-8 text-muted-foreground text-sm">
                                存储服务未启用，无法加载音频文件
                            </div>
                        ) : (
                            <div className="flex flex-col gap-4">
                                <div className="text-center py-2 text-muted-foreground text-sm font-medium">
                                    从存储加载音频
                                </div>
                                {audioFiles.length === 0 && !loadingFiles ? (
                                    <Button 
                                        onClick={loadAudioFiles}
                                        className="w-full"
                                        disabled={loadingFiles}
                                    >
                                        {loadingFiles ? (
                                            <>
                                                <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                                                加载中...
                                            </>
                                        ) : (
                                            '加载音频文件'
                                        )}
                                    </Button>
                                ) : loadingFiles ? (
                                    <div className="flex items-center justify-center gap-2 text-sm text-muted-foreground py-8">
                                        <Loader2 className="h-4 w-4 animate-spin" />
                                        加载音频文件列表中...
                                    </div>
                                ) : (
                                    <div className="flex flex-col gap-3">
                                        <Select 
                                            value={selectedFile || undefined} 
                                            onValueChange={handleFileSelect}
                                        >
                                            <SelectTrigger className="h-10 text-sm">
                                                <SelectValue placeholder="选择音频文件" />
                                            </SelectTrigger>
                                            <SelectContent>
                                                {audioFiles.map((file, index) => (
                                                    <SelectItem key={index} value={file.file_url || file.file_path}>
                                                        {file.file_name}
                                                    </SelectItem>
                                                ))}
                                            </SelectContent>
                                        </Select>
                                        <Button 
                                            variant="outline"
                                            size="sm"
                                            onClick={loadAudioFiles}
                                            disabled={loadingFiles}
                                        >
                                            {loadingFiles ? (
                                                <>
                                                    <Loader2 className="h-3 w-3 mr-2 animate-spin" />
                                                    刷新中...
                                                </>
                                            ) : (
                                                '刷新列表'
                                            )}
                                        </Button>
                                    </div>
                                )}
                            </div>
                        )}
                    </div>
                )}
            </Card>
        </div>
    );
};

export default AudioPlayer;
