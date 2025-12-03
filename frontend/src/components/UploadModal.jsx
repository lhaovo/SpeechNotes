import React, { useState, useRef } from 'react';
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogFooter } from './ui/dialog';
import { Button } from './ui/button';
import { Input } from './ui/input';
import { Label } from './ui/label';
import { Progress } from './ui/progress';
import { UploadCloud, FileAudio } from 'lucide-react';

const UploadModal = ({ onClose, onProcess, processing, progress, progressText, params, setParams }) => {
    const fileInputRef = useRef(null);
    const [selectedFile, setSelectedFile] = useState(null);
    const [dragOver, setDragOver] = useState(false);

    const handleFileSelect = (e) => {
        if (e.target.files[0]) setSelectedFile(e.target.files[0]);
    };

    const handleDrop = (e) => {
        e.preventDefault();
        setDragOver(false);
        if (e.dataTransfer.files[0]) setSelectedFile(e.dataTransfer.files[0]);
    };

    return (
        <Dialog open={true} onOpenChange={onClose}>
            <DialogContent className="sm:max-w-[500px]">
                <DialogHeader>
                    <DialogTitle>上传音频文件</DialogTitle>
                </DialogHeader>
                
                <div className="space-y-6 py-4">
                    <div 
                        className={`border-2 border-dashed rounded-xl p-8 text-center cursor-pointer transition-colors ${
                            dragOver ? 'border-primary bg-primary/5' : 'border-muted-foreground/25 hover:border-primary/50'
                        }`}
                        onClick={() => fileInputRef.current.click()}
                        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                        onDragLeave={(e) => { e.preventDefault(); setDragOver(false); }}
                        onDrop={handleDrop}
                    >
                        <div className="flex flex-col items-center gap-2">
                            {selectedFile ? (
                                <>
                                    <FileAudio className="h-10 w-10 text-primary" />
                                    <p className="text-sm font-medium">{selectedFile.name}</p>
                                    <p className="text-xs text-muted-foreground">点击更换文件</p>
                                </>
                            ) : (
                                <>
                                    <UploadCloud className="h-10 w-10 text-muted-foreground" />
                                    <p className="text-sm font-medium">拖拽或点击上传音频文件</p>
                                    <p className="text-xs text-muted-foreground">支持 WAV, MP3, M4A, FLAC, AAC</p>
                                </>
                            )}
                        </div>
                        <input 
                            ref={fileInputRef} 
                            type="file" 
                            onChange={handleFileSelect} 
                            accept=".wav,.mp3,.m4a,.flac,.aac" 
                            hidden 
                        />
                    </div>

                    <div className="grid grid-cols-3 gap-4">
                        <div className="space-y-2">
                            <Label>最小片段(秒)</Label>
                            <Input 
                                type="number" 
                                value={params.minDuration} 
                                onChange={e => setParams({...params, minDuration: parseFloat(e.target.value)})} 
                                step="0.1" min="0" 
                            />
                        </div>
                        <div className="space-y-2">
                            <Label>最大说话人</Label>
                            <Input 
                                type="number" 
                                value={params.maxSpeakers} 
                                onChange={e => setParams({...params, maxSpeakers: parseInt(e.target.value)})} 
                                min="1" 
                            />
                        </div>
                        <div className="space-y-2">
                            <Label>最大间隔(秒)</Label>
                            <Input 
                                type="number" 
                                value={params.maxGap} 
                                onChange={e => setParams({...params, maxGap: parseFloat(e.target.value)})} 
                                step="0.1" min="0" 
                            />
                        </div>
                    </div>

                    {processing && (
                        <div className="space-y-2">
                            <div className="flex justify-between text-xs text-muted-foreground">
                                <span>{progressText}</span>
                                <span>{progress}%</span>
                            </div>
                            <Progress value={progress} />
                        </div>
                    )}
                </div>

                <DialogFooter>
                    <Button variant="outline" onClick={onClose} disabled={processing}>取消</Button>
                    <Button 
                        onClick={() => onProcess(selectedFile)} 
                        disabled={!selectedFile || processing}
                    >
                        {processing ? '处理中...' : '开始处理'}
                    </Button>
                </DialogFooter>
            </DialogContent>
        </Dialog>
    );
};

export default UploadModal;
