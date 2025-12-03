import React, { useMemo, useState, useRef, useEffect } from 'react';
import { formatTime, getSpeakerColor } from '../utils/helpers';
import { Card, CardHeader, CardTitle, CardContent } from './ui/card';
import { Select, SelectTrigger, SelectValue, SelectContent, SelectItem } from './ui/select';
import { Button } from './ui/button';
import { Download, Edit2, Check, X } from 'lucide-react';
import { Input } from './ui/input';

const Transcript = ({ segments, speakerFilter, setSpeakerFilter, speakers, onExport, onPlaySegment, speakerNames, onUpdateSpeakerName, getSpeakerDisplayName }) => {
    const [editingSpeaker, setEditingSpeaker] = useState(null);
    const [editingName, setEditingName] = useState('');
    const contentRef = useRef(null);
    const inputRef = useRef(null);
    const scrollPositionRef = useRef(0);

    const filteredSegments = useMemo(() => {
        if (!segments) return [];
        if (speakerFilter === 'all') return segments;
        return segments.filter(seg => seg.speaker === speakerFilter);
    }, [segments, speakerFilter]);

    const startEditing = (speaker, e) => {
        e.stopPropagation();
        e.preventDefault();
        // 保存当前滚动位置
        if (contentRef.current) {
            scrollPositionRef.current = contentRef.current.scrollTop;
        }
        setEditingSpeaker(speaker);
        setEditingName(getSpeakerDisplayName(speaker));
    };

    // 当编辑状态改变时，恢复滚动位置并聚焦输入框
    useEffect(() => {
        if (editingSpeaker && contentRef.current) {
            // 先立即恢复滚动位置，阻止任何自动滚动
            if (contentRef.current) {
                contentRef.current.scrollTop = scrollPositionRef.current;
            }
            
            // 使用双重 requestAnimationFrame 和 setTimeout 确保在 DOM 完全更新后执行
            requestAnimationFrame(() => {
                requestAnimationFrame(() => {
                    // 再次确保滚动位置
                    if (contentRef.current) {
                        contentRef.current.scrollTop = scrollPositionRef.current;
                    }
                    // 延迟聚焦，避免触发滚动
                    setTimeout(() => {
                        if (inputRef.current && contentRef.current) {
                            // 在聚焦前再次确保滚动位置
                            contentRef.current.scrollTop = scrollPositionRef.current;
                            // 使用 preventScroll 选项（如果支持）
                            try {
                                inputRef.current.focus({ preventScroll: true });
                            } catch (e) {
                                // 如果不支持 preventScroll，使用普通 focus
                                inputRef.current.focus();
                            }
                            inputRef.current.select();
                            // 聚焦后再次确保滚动位置
                            setTimeout(() => {
                                if (contentRef.current) {
                                    contentRef.current.scrollTop = scrollPositionRef.current;
                                }
                            }, 0);
                        }
                    }, 10);
                });
            });
        }
    }, [editingSpeaker]);

    const saveEditing = () => {
        if (editingName.trim() && editingSpeaker) {
            onUpdateSpeakerName(editingSpeaker, editingName.trim());
        }
        setEditingSpeaker(null);
        setEditingName('');
    };

    const cancelEditing = () => {
        setEditingSpeaker(null);
        setEditingName('');
    };

    return (
        <Card className="flex-1 flex flex-col min-h-0 overflow-hidden">
            <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-4 border-b">
                <CardTitle className="text-lg font-semibold">对话记录</CardTitle>
                <div className="flex gap-2 items-center">
                    <Select value={speakerFilter} onValueChange={setSpeakerFilter}>
                        <SelectTrigger className="w-[140px] h-8 text-xs">
                            <SelectValue placeholder="选择说话人" />
                        </SelectTrigger>
                        <SelectContent>
                            <SelectItem value="all">全部说话人</SelectItem>
                            {speakers.map(speaker => (
                                <SelectItem key={speaker} value={speaker}>
                                    {getSpeakerDisplayName(speaker)}
                                </SelectItem>
                            ))}
                        </SelectContent>
                    </Select>
                    <Button variant="ghost" size="icon" className="h-8 w-8" onClick={onExport} title="导出对话">
                        <Download className="h-4 w-4" />
                    </Button>
                </div>
            </CardHeader>

            <CardContent ref={contentRef} className="flex-1 overflow-y-auto p-0">
                {filteredSegments.length > 0 ? (
                    <div className="flex flex-col divide-y">
                        {filteredSegments.map((segment, index) => (
                            <div 
                                key={index} 
                                className="p-4 hover:bg-slate-50 transition-colors cursor-pointer border-l-4 space-y-2"
                                style={{ borderLeftColor: getSpeakerColor(segment.speaker) }}
                                onClick={() => onPlaySegment(segment)}
                            >
                                <div className="flex justify-between items-center">
                                    {editingSpeaker === segment.speaker ? (
                                        <div className="flex items-center gap-2" onClick={(e) => e.stopPropagation()}>
                                            <Input 
                                                ref={inputRef}
                                                value={editingName}
                                                onChange={(e) => setEditingName(e.target.value)}
                                                className="h-7 text-sm w-32"
                                                style={{ scrollMargin: 0 }}
                                                onKeyDown={(e) => {
                                                    if (e.key === 'Enter') saveEditing();
                                                    if (e.key === 'Escape') cancelEditing();
                                                }}
                                                onFocus={(e) => {
                                                    // 立即恢复滚动位置，阻止自动滚动
                                                    if (contentRef.current) {
                                                        contentRef.current.scrollTop = scrollPositionRef.current;
                                                    }
                                                }}
                                                onMouseDown={(e) => {
                                                    // 在鼠标按下时也保持滚动位置
                                                    if (contentRef.current) {
                                                        contentRef.current.scrollTop = scrollPositionRef.current;
                                                    }
                                                }}
                                            />
                                            <Button size="icon" variant="ghost" className="h-6 w-6" onClick={saveEditing}>
                                                <Check className="h-3 w-3 text-green-600" />
                                            </Button>
                                            <Button size="icon" variant="ghost" className="h-6 w-6" onClick={cancelEditing}>
                                                <X className="h-3 w-3 text-red-600" />
                                            </Button>
                                        </div>
                                    ) : (
                                        <span className="font-bold text-base flex items-center gap-2 group">
                                            <span style={{ color: getSpeakerColor(segment.speaker) }}>
                                                {getSpeakerDisplayName(segment.speaker)}
                                            </span>
                                            <Button 
                                                size="icon" 
                                                variant="ghost" 
                                                className="h-5 w-5 opacity-0 group-hover:opacity-100 transition-opacity"
                                                onClick={(e) => startEditing(segment.speaker, e)}
                                            >
                                                <Edit2 className="h-3 w-3" />
                                            </Button>
                                        </span>
                                    )}
                                    <span className="text-xs text-muted-foreground">{formatTime(segment.start)}</span>
                                </div>
                                <p className="text-sm text-slate-700 leading-relaxed">{segment.text}</p>
                            </div>
                        ))}
                    </div>
                ) : (
                    <div className="text-center py-12 text-muted-foreground text-sm">
                        暂无对话记录
                    </div>
                )}
            </CardContent>
        </Card>
    );
};

export default Transcript;
