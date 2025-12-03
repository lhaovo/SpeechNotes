import React from 'react';
import { formatDuration, getSpeakerColor, getFileIcon } from '../utils/helpers';
import { Card, CardHeader, CardTitle, CardContent } from './ui/card';
import { Button } from './ui/button';
import { RefreshCw, Download, FileText, CheckCircle2, Lightbulb, Sparkles, Loader2 } from 'lucide-react';
import { Badge } from './ui/badge';
import { Separator } from './ui/separator';

const Summary = ({ 
    audioData, 
    totalWords, 
    keyDecisions, 
    actionItems, 
    speakerStats, 
    relatedFiles, 
    onDownloadFile, 
    speakerNames, 
    getSpeakerDisplayName,
    aiAnalysis,
    aiAnalyzing,
    onRequestAIAnalysis
}) => {
    if (!audioData) {
        return (
            <aside className="flex-1 flex flex-col gap-4 h-full overflow-hidden">
                <Card className="h-full flex flex-col">
                    <CardHeader className="border-b">
                        <CardTitle className="text-xl">🤖 AI总结</CardTitle>
                    </CardHeader>
                    <CardContent className="flex-1 flex items-center justify-center text-sm text-muted-foreground">
                        上传音频后将显示AI总结信息
                    </CardContent>
                </Card>
            </aside>
        );
    }

    return (
        <aside className="flex-1 flex flex-col h-full overflow-hidden bg-slate-50/50 border-l">
            <div className="p-6 border-b bg-white flex justify-between items-center">
                <h2 className="text-xl font-bold flex items-center gap-2">
                    🤖 AI总结
                </h2>
                <Button 
                    variant="ghost" 
                    size="icon" 
                    className="h-8 w-8" 
                    title="重新生成AI分析"
                    onClick={onRequestAIAnalysis}
                    disabled={aiAnalyzing}
                >
                    {aiAnalyzing ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                    ) : (
                        <RefreshCw className="h-4 w-4" />
                    )}
                </Button>
            </div>

            <div className="flex-1 overflow-y-auto p-6 space-y-6">
                {/* 统计卡片 */}
                <div className="grid grid-cols-4 gap-3">
                    <StatsCard label="总时长" value={formatDuration(audioData.total_duration)} />
                    <StatsCard label="说话人" value={`${audioData.speakers.length}人`} />
                    <StatsCard label="片段数" value={audioData.segments.length} />
                    <StatsCard label="总字数" value={totalWords} />
                </div>

                {/* AI分析结果 */}
                {aiAnalyzing ? (
                    <>
                        <Separator />
                        <div className="bg-gradient-to-br from-purple-50 to-pink-50 p-6 rounded-xl border border-purple-200 shadow-sm">
                            <div className="flex items-center gap-3 text-purple-700">
                                <Loader2 className="h-5 w-5 animate-spin" />
                                <span className="text-base font-medium">AI正在分析中，请稍候...</span>
                            </div>
                        </div>
                    </>
                ) : aiAnalysis ? (
                    <>
                        <Separator />
                        <div className="bg-gradient-to-br from-purple-50 to-pink-50 p-6 rounded-xl border border-purple-200 shadow-sm">
                            <div className="flex items-start gap-3 mb-4">
                                <Sparkles className="h-5 w-5 text-purple-600 mt-0.5 shrink-0" />
                                <h3 className="text-lg font-bold text-purple-900">AI智能分析</h3>
                            </div>
                            <div className="prose prose-sm max-w-none text-purple-900 leading-relaxed whitespace-pre-wrap">
                                {aiAnalysis}
                            </div>
                        </div>
                    </>
                ) : null}

                <Separator />

                {/* 关键决策 */}
                <div className="space-y-4">
                    <h3 className="text-base font-bold flex items-center gap-2">
                        <Lightbulb className="h-5 w-5 text-yellow-500" /> 关键决策
                    </h3>
                    {keyDecisions.length > 0 ? (
                        <ul className="space-y-3">
                            {keyDecisions.map((d, i) => (
                                <li key={i} className="text-base text-slate-700 flex gap-3 items-start bg-yellow-50 p-4 rounded-lg border border-yellow-200">
                                    <span className="mt-2 w-2 h-2 rounded-full bg-yellow-500 shrink-0" />
                                    {d}
                                </li>
                            ))}
                        </ul>
                    ) : <p className="text-sm text-muted-foreground italic">未检测到关键决策</p>}
                </div>

                <Separator />

                {/* 行动项 */}
                <div className="space-y-4">
                    <h3 className="text-base font-bold flex items-center gap-2">
                        <CheckCircle2 className="h-5 w-5 text-green-500" /> 行动项
                    </h3>
                    {actionItems.length > 0 ? (
                        <ul className="space-y-3">
                            {actionItems.map((a, i) => (
                                <li key={i} className="text-base text-slate-700 flex gap-3 items-start bg-green-50 p-4 rounded-lg border border-green-200">
                                    <span className="mt-2 w-2 h-2 rounded-full bg-green-500 shrink-0" />
                                    {a}
                                </li>
                            ))}
                        </ul>
                    ) : <p className="text-sm text-muted-foreground italic">未检测到行动项</p>}
                </div>

                <Separator />

                {/* 发言统计 */}
                <div className="space-y-4">
                    <h3 className="text-base font-bold">🗣️ 发言统计</h3>
                    <div className="space-y-3">
                        {Object.entries(speakerStats).map(([speaker, stat]) => (
                            <div key={speaker} className="flex items-center justify-between text-base bg-white p-4 rounded-lg border shadow-sm">
                                <div className="flex items-center gap-3">
                                    <div className="w-3 h-3 rounded-full" style={{ background: getSpeakerColor(speaker) }} />
                                    <span className="font-semibold" style={{ color: getSpeakerColor(speaker) }}>
                                        {getSpeakerDisplayName(speaker)}
                                    </span>
                                </div>
                                <div className="text-sm text-muted-foreground flex gap-3">
                                    <span>{stat.count}次</span>
                                    <span>{formatDuration(stat.duration)}</span>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>

                {/* 相关文件 */}
                {relatedFiles.length > 0 && (
                    <>
                        <Separator />
                        <div className="space-y-3">
                            <h3 className="text-sm font-semibold flex items-center gap-2">
                                <FileText className="h-4 w-4 text-slate-500" /> 相关文件
                            </h3>
                            <div className="space-y-2">
                                {relatedFiles.map(file => (
                                    <div key={file.file_path} className="flex items-center justify-between p-2 bg-white rounded border text-sm">
                                        <div className="flex items-center gap-2 truncate">
                                            <span className="text-lg">{getFileIcon(file.file_name)}</span>
                                            <span className="truncate">{file.file_name}</span>
                                        </div>
                                        <Button variant="ghost" size="sm" className="h-6 text-xs" onClick={() => onDownloadFile(file)}>
                                            下载
                                        </Button>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </>
                )}
            </div>
        </aside>
    );
};

const StatsCard = ({ label, value }) => (
    <div className="bg-white p-3 rounded-lg border shadow-sm text-center hover:shadow-md transition-shadow">
        <div className="text-xs text-muted-foreground mb-1">{label}</div>
        <div className="text-lg font-bold text-primary">{value}</div>
    </div>
);

export default Summary;
