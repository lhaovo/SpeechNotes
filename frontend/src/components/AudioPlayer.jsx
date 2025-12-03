import React from 'react';
import { Button } from './ui/button';
import { Play, Pause } from 'lucide-react';
import { Card } from './ui/card';

const AudioPlayer = ({ audioUrl, onTimeUpdate, onEnded, isPlaying, togglePlay, currentTime, totalTime, audioRef }) => (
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
                    <div className="h-16 bg-gradient-to-r from-slate-200 via-primary/30 to-slate-200 rounded-lg opacity-30 w-full"></div>
                </div>
            ) : (
                <div className="text-center py-8 text-muted-foreground text-sm">
                    点击"新建会话"或选择历史记录
                </div>
            )}
        </Card>
    </div>
);

export default AudioPlayer;
