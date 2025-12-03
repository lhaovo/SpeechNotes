import React, { useState, useEffect, useRef, useMemo } from 'react';
import Sidebar from './components/Sidebar';
import AudioPlayer from './components/AudioPlayer';
import Transcript from './components/Transcript';
import Summary from './components/Summary';
import UploadModal from './components/UploadModal';
import { Button } from './components/ui/button';
import { ToastProvider, ToastViewport, Toast, ToastTitle, ToastDescription } from './components/ui/toast';
import { formatTime, formatDuration } from './utils/helpers';

const API_BASE = 'http://localhost:8379';
const DEFAULT_USER_ID = 'test_user';

const App = () => {
    const [userId] = useState(DEFAULT_USER_ID);
    const [sessionTitle, setSessionTitle] = useState('新建会话');
    const [currentFileId, setCurrentFileId] = useState(null);
    const [showUploadModal, setShowUploadModal] = useState(false);
    const [historyFiles, setHistoryFiles] = useState([]);
    const [audioData, setAudioData] = useState(null);
    const [params, setParams] = useState({ minDuration: 3, maxSpeakers: 10, maxGap: 2 });
    
    const [isPlaying, setIsPlaying] = useState(false);
    const [currentTime, setCurrentTime] = useState('00:00');
    const [totalTime, setTotalTime] = useState('00:00');
    const audioRef = useRef(null);

    const [processing, setProcessing] = useState(false);
    const [progress, setProgress] = useState(0);
    const [progressText, setProgressText] = useState('');

    const [speakerFilter, setSpeakerFilter] = useState('all');
    const [speakerNames, setSpeakerNames] = useState({}); // 说话人名称映射
    const [sidebarOpen, setSidebarOpen] = useState(window.innerWidth >= 1024); // 侧边栏显示状态
    const [aiAnalysis, setAiAnalysis] = useState(null); // AI分析结果
    const [aiAnalyzing, setAiAnalyzing] = useState(false); // AI分析中
    const [toast, setToast] = useState({ show: false, message: '', type: 'default' });

    const totalWords = useMemo(() => {
        return audioData?.segments?.reduce((sum, seg) => sum + seg.text.length, 0) || 0;
    }, [audioData]);

    const keyDecisions = useMemo(() => {
        if (!audioData?.segments) return [];
        return audioData.segments
            .filter(seg => ['决定', '确定', '同意'].some(k => seg.text.includes(k)))
            .map(seg => seg.text.slice(0, 60) + (seg.text.length > 60 ? '...' : ''))
            .slice(0, 3);
    }, [audioData]);

    const actionItems = useMemo(() => {
        if (!audioData?.segments) return [];
        return audioData.segments
            .filter(seg => ['需要', '应该', '要'].some(k => seg.text.includes(k)))
            .map(seg => seg.text.slice(0, 60) + (seg.text.length > 60 ? '...' : ''))
            .slice(0, 3);
    }, [audioData]);

    const speakerStats = useMemo(() => {
        if (!audioData?.segments) return {};
        const stats = {};
        audioData.segments.forEach(segment => {
            if (!stats[segment.speaker]) {
                stats[segment.speaker] = { count: 0, duration: 0, words: 0 };
            }
            stats[segment.speaker].count++;
            stats[segment.speaker].duration += segment.end - segment.start;
            stats[segment.speaker].words += segment.text.length;
        });
        return stats;
    }, [audioData]);

    const relatedFiles = useMemo(() => {
         return []; 
    }, [audioData]);

    useEffect(() => {
        loadHistory();
    }, [userId]);

    const showToastMessage = (message, type = 'default') => {
        setToast({ show: true, message, type });
        setTimeout(() => setToast(prev => ({ ...prev, show: false })), 3000);
    };

    const loadHistory = async () => {
        try {
            const res = await fetch(`${API_BASE}/get_records?user_id=${userId}&skip=0&limit=100`);
            if (res.ok) {
                const data = await res.json();
                console.log('加载历史记录:', data);
                const records = (data.records || []).map(record => ({
                    file_name: record.file_name,
                    session_id: record.session_id,
                    upload_time: record.upload_time,
                    created_at: record.created_at,
                    file_path: null // 数据库记录不需要file_path，使用session_id加载
                })).sort((a, b) => {
                    if (!a.created_at || !b.created_at) return 0;
                    return new Date(b.created_at) - new Date(a.created_at);
                });
                setHistoryFiles(records);
                console.log('处理后的历史记录:', records);
                if (!audioData && records.length > 0) {
                    loadSession(records[0]);
                }
            } else {
                const errorText = await res.text();
                console.error('加载历史记录失败:', res.status, errorText);
                showToastMessage(`加载历史记录失败: ${res.status}`, 'destructive');
            }
        } catch (error) {
            console.error('History load failed', error);
            showToastMessage(`加载历史记录失败: ${error.message}`, 'destructive');
        }
    };

    const loadSession = async (file) => {
        console.log('loadSession called with:', file);
        if (currentFileId === file.file_name) {
            console.log('文件已加载，跳过');
            return;
        }
        try {
            setCurrentFileId(file.file_name);
            const sessionId = file.session_id || file.file_name;
            console.log('Loading session:', sessionId);
            const res = await fetch(`${API_BASE}/get_record/${sessionId}`);
            if (!res.ok) {
                const errorText = await res.text();
                console.error('加载会话失败:', res.status, errorText);
                throw new Error(`Failed to load session: ${res.status}`);
            }
            
            const record = await res.json();
            console.log('Loaded record:', record);

            setAudioData({
                origin_audio_file: record.origin_audio_file || '',
                total_duration: record.duration,
                speakers: [...new Set((record.segments || []).map(s => s.speaker))],
                segments: record.segments || []
            });

            setSessionTitle(record.file_name.replace(/\.[^/.]+$/, ""));
            setIsPlaying(false);
            setCurrentTime('00:00');
            setTotalTime(formatDuration(record.duration));
            setAiAnalysis(record.ai_analysis_result || null);
            showToastMessage(`已加载: ${record.file_name}`, 'default');
            
            // 在移动端加载会话后自动关闭侧边栏
            if (window.innerWidth < 1024) {
                setSidebarOpen(false);
            }

        } catch (error) {
            console.error('loadSession error:', error);
            showToastMessage(`加载会话失败: ${error.message}`, 'destructive');
        }
    };

    const performAIAnalysis = async (segments) => {
        try {
            setAiAnalyzing(true);
            
            // 构建转录文本
            const transcript = segments.map(seg => {
                const speakerName = speakerNames[seg.speaker] || seg.speaker;
                return `${speakerName}: ${seg.text}`;
            }).join('\n');
            
            const res = await fetch(`${API_BASE}/ai_analysis`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ text: transcript })
            });

            if (!res.ok) throw new Error('AI分析失败');

            const data = await res.json();
            if (data.success && data.analysis_result) {
                setAiAnalysis(data.analysis_result);
                showToastMessage('AI分析完成', 'success');
            } else {
                throw new Error(data.message || 'AI分析失败');
            }

        } catch (error) {
            console.error('AI分析失败:', error);
            showToastMessage(`AI分析失败: ${error.message}`, 'destructive');
        } finally {
            setAiAnalyzing(false);
        }
    };

    const handleProcessAudio = async (file) => {
        const formData = new FormData();
        formData.append('audio_file', file);
        
        setProcessing(true);
        setProgress(0);
        setProgressText('上传中...');
        setAiAnalysis(null); // 清空旧的AI分析结果

        try {
            setProgress(30);
            setProgressText('处理中，请稍候...');
            
            const query = new URLSearchParams({
                user_id: userId,
                min_segment_duration: params.minDuration,
                max_speakers: params.maxSpeakers,
                max_gap: params.maxGap
            });

            const res = await fetch(`${API_BASE}/process_audio_merged?${query}`, {
                method: 'POST',
                body: formData
            });

            if (!res.ok) throw new Error('处理失败');

            setProgress(70);
            setProgressText('完成处理...');

            const data = await res.json();
            setAudioData(data);
            setSessionTitle(file.name.replace(/\.[^/.]+$/, ""));
            
            setProgress(75);
            setProgressText('保存记录到数据库...');
            
            // 保存记录到数据库（如果后端返回了metadata）
            if (data.metadata && data.session_id) {
                try {
                    const fullText = data.segments.map(seg => seg.text).join('\n');
                    console.log('准备保存记录到数据库:', { session_id: data.session_id, metadata: data.metadata });
                    
                    const saveRes = await fetch(`${API_BASE}/save_record`, {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({
                            metadata: data.metadata,
                            full_text: fullText,
                            origin_audio_file: data.origin_audio_file
                        })
                    });
                    
                    if (saveRes.ok) {
                        const saveData = await saveRes.json();
                        console.log('保存记录成功:', saveData);
                    } else {
                        const errorText = await saveRes.text();
                        console.error('保存记录到数据库失败:', saveRes.status, errorText);
                        showToastMessage('保存记录到数据库失败', 'destructive');
                    }
                } catch (saveError) {
                    console.error('保存记录到数据库失败:', saveError);
                    showToastMessage(`保存记录失败: ${saveError.message}`, 'destructive');
                }
            } else {
                console.warn('后端未返回metadata或session_id，无法保存到数据库', { has_metadata: !!data.metadata, has_session_id: !!data.session_id });
            }
            
            await loadHistory();
            if (historyFiles.length > 0) setCurrentFileId(historyFiles[0].file_name);

            setProgress(85);
            setProgressText('正在进行AI分析...');
            
            // 调用AI分析
            await performAIAnalysis(data.segments);

            setProgress(100);
            setProgressText('全部完成！');

            setTimeout(() => {
                setProcessing(false);
                setShowUploadModal(false);
                showToastMessage('音频处理和AI分析完成', 'success');
            }, 1000);

        } catch (error) {
            setProcessing(false);
            showToastMessage(`处理失败: ${error.message}`, 'destructive');
        }
    };

    const togglePlay = () => {
        if (audioRef.current) {
            if (isPlaying) audioRef.current.pause();
            else audioRef.current.play();
            setIsPlaying(!isPlaying);
        }
    };

    const handleTimeUpdate = () => {
        if (audioRef.current) {
            setCurrentTime(formatTime(audioRef.current.currentTime));
            setTotalTime(formatTime(audioRef.current.duration || 0));
        }
    };

    const playSegment = (segment) => {
        if (segment.segment_audio_file) {
            new Audio(segment.segment_audio_file).play();
        } else if (audioRef.current && segment.start) {
            audioRef.current.currentTime = segment.start;
            audioRef.current.play();
            setIsPlaying(true);
        }
    };

    const exportConversation = () => {
        if (!audioData?.segments) {
            showToastMessage('没有可导出的对话', 'destructive');
            return;
        }
        
        const speakerDisplayNames = audioData.speakers.map(s => getSpeakerDisplayName(s));
        let text = `对话记录\n\n标题: ${sessionTitle}\n时长: ${formatDuration(audioData.total_duration)}\n`;
        text += `说话人: ${speakerDisplayNames.join(', ')}\n片段数: ${audioData.segments.length}\n\n${'='.repeat(50)}\n\n`;
        
        audioData.segments.forEach(seg => {
            text += `[${getSpeakerDisplayName(seg.speaker)}] ${formatTime(seg.start)}\n${seg.text}\n\n`;
        });

        const url = URL.createObjectURL(new Blob([text], { type: 'text/plain;charset=utf-8' }));
        const a = document.createElement('a');
        a.href = url;
        a.download = `${sessionTitle}_对话记录.txt`;
        a.click();
        URL.revokeObjectURL(url);
        showToastMessage('导出成功', 'default');
    };

    const updateSpeakerName = (speaker, newName) => {
        setSpeakerNames(prev => ({
            ...prev,
            [speaker]: newName
        }));
    };

    const getSpeakerDisplayName = (speaker) => {
        return speakerNames[speaker] || speaker;
    };

    const resetSession = () => {
        setAudioData(null);
        setSessionTitle('新建会话');
        setCurrentFileId(null);
        setIsPlaying(false);
        setCurrentTime('00:00');
        setTotalTime('00:00');
        setSpeakerNames({});
        setAiAnalysis(null); // 清空AI分析结果
        if (audioRef.current) {
            audioRef.current.pause();
            audioRef.current.src = '';
        }
        setShowUploadModal(true);
        
        // 在移动端新建会话后关闭侧边栏
        if (window.innerWidth < 1024) {
            setSidebarOpen(false);
        }
    };

    return (
        <ToastProvider>
            <div className="flex h-screen bg-background text-foreground overflow-hidden relative">
                {/* 遮罩层，仅在移动端侧边栏打开时显示 */}
                {sidebarOpen && (
                    <div 
                        className="fixed inset-0 bg-black/50 z-30 lg:hidden"
                        onClick={() => setSidebarOpen(false)}
                    />
                )}

                <Sidebar 
                    historyFiles={historyFiles} 
                    currentFileId={currentFileId} 
                    onLoadSession={loadSession} 
                    onResetSession={resetSession}
                    isOpen={sidebarOpen}
                    onClose={() => setSidebarOpen(false)}
                />

                <div className="flex-1 flex flex-col min-w-0 relative z-10">
                    {/* 浮动的打开按钮，仅在侧边栏隐藏时显示 */}
                    {!sidebarOpen && (
                        <Button 
                            variant="default" 
                            size="icon" 
                            onClick={() => setSidebarOpen(true)}
                            className="fixed top-4 left-4 z-50 h-10 w-10 rounded-lg shadow-lg bg-slate-900 hover:bg-slate-800 text-white"
                        >
                            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 6h16M4 12h16M4 18h16" />
                            </svg>
                        </Button>
                    )}

                    <header className="h-16 flex items-center justify-center border-b bg-card px-6 shrink-0">
                        <h1 className="text-lg font-semibold">{sessionTitle}</h1>
                    </header>

                    <main className="flex-1 flex overflow-hidden">
                        <section className="w-2/5 flex flex-col gap-4 p-4 min-w-0 overflow-hidden shrink-0">
                            <AudioPlayer 
                                audioUrl={audioData?.origin_audio_file}
                                audioRef={audioRef}
                                isPlaying={isPlaying}
                                togglePlay={togglePlay}
                                currentTime={currentTime}
                                totalTime={totalTime}
                                onTimeUpdate={handleTimeUpdate}
                                onEnded={() => setIsPlaying(false)}
                                userId={userId}
                                onAudioLoad={(audioUrl) => {
                                    if (audioRef.current) {
                                        audioRef.current.src = audioUrl;
                                        audioRef.current.load();
                                        setIsPlaying(false);
                                        setCurrentTime('00:00');
                                        
                                        // 等待音频元数据加载后更新总时长
                                        audioRef.current.addEventListener('loadedmetadata', () => {
                                            if (audioRef.current) {
                                                setTotalTime(formatTime(audioRef.current.duration || 0));
                                            }
                                        }, { once: true });
                                        
                                        if (audioUrl) {
                                            showToastMessage('音频已加载', 'default');
                                        }
                                    }
                                }}
                            />
                            <Transcript 
                                segments={audioData?.segments}
                                speakers={audioData?.speakers || []}
                                speakerFilter={speakerFilter}
                                setSpeakerFilter={setSpeakerFilter}
                                onExport={exportConversation}
                                onPlaySegment={playSegment}
                                speakerNames={speakerNames}
                                onUpdateSpeakerName={updateSpeakerName}
                                getSpeakerDisplayName={getSpeakerDisplayName}
                            />
                        </section>

                        <Summary 
                            audioData={audioData}
                            totalWords={totalWords}
                            keyDecisions={keyDecisions}
                            actionItems={actionItems}
                            speakerStats={speakerStats}
                            relatedFiles={relatedFiles}
                            speakerNames={speakerNames}
                            getSpeakerDisplayName={getSpeakerDisplayName}
                            aiAnalysis={aiAnalysis}
                            aiAnalyzing={aiAnalyzing}
                            onRequestAIAnalysis={() => performAIAnalysis(audioData.segments)}
                            onDownloadFile={(file) => {
                                const a = document.createElement('a');
                                a.href = file.file_path;
                                a.download = file.file_name;
                                a.click();
                                showToastMessage('开始下载', 'default');
                            }}
                        />
                    </main>
                </div>

                {showUploadModal && (
                    <UploadModal 
                        onClose={() => setShowUploadModal(false)}
                        onProcess={handleProcessAudio}
                        processing={processing}
                        progress={progress}
                        progressText={progressText}
                        params={params}
                        setParams={setParams}
                    />
                )}

                <Toast open={toast.show} onOpenChange={(open) => setToast(prev => ({...prev, show: open}))} variant={toast.type}>
                    <div className="grid gap-1">
                        {toast.title && <ToastTitle>{toast.title}</ToastTitle>}
                        <ToastDescription>{toast.message}</ToastDescription>
                    </div>
                </Toast>
                <ToastViewport />
            </div>
        </ToastProvider>
    );
};

export default App;
