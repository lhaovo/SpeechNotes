import React from 'react';
import { formatDateShort } from '../utils/helpers';
import { Button } from './ui/button';
import { Plus, Music, ChevronLeft } from 'lucide-react';

const Sidebar = ({ historyFiles, currentFileId, onLoadSession, onResetSession, isOpen, onClose }) => (
    <aside 
        className={`
            bg-slate-900 text-slate-100 flex flex-col border-r border-slate-800 h-full 
            transition-all duration-300 fixed lg:relative z-40
            ${isOpen ? 'translate-x-0 w-64' : '-translate-x-full w-64 lg:translate-x-0 lg:w-0 lg:border-0'}
        `}
        style={{ 
            overflow: isOpen ? 'visible' : 'hidden'
        }}
    >
        <div className="p-6 border-b border-slate-800">
            <div className="flex items-center justify-between mb-6">
                <div className="text-xl font-bold text-white flex items-center gap-2">
                    🎙️ SpeechNotes
                </div>
                <Button 
                    variant="ghost" 
                    size="icon" 
                    onClick={onClose}
                    className="h-8 w-8 text-slate-400 hover:text-white hover:bg-slate-800"
                >
                    <ChevronLeft className="h-5 w-5" />
                </Button>
            </div>
            <Button 
                onClick={onResetSession} 
                className="w-full gap-2 bg-primary hover:bg-primary/90"
            >
                <Plus className="h-4 w-4" /> 新建会话
            </Button>
        </div>
        
        <div className="flex-1 overflow-y-auto p-4">
            <div className="text-xs font-bold uppercase tracking-wider text-slate-500 mb-3 px-2">
                历史记录
            </div>
            {historyFiles.length > 0 ? (
                <div className="flex flex-col gap-2">
                    {historyFiles.map((file, index) => (
                        <div 
                            key={file.session_id || file.file_name || `history-${index}`}
                            className={`flex items-center gap-3 p-3 rounded-lg cursor-pointer transition-colors ${
                                currentFileId === file.file_name 
                                    ? 'bg-primary text-white' 
                                    : 'hover:bg-slate-800 text-slate-300'
                            }`}
                            onClick={(e) => {
                                e.preventDefault();
                                e.stopPropagation();
                                console.log('Sidebar item clicked:', file);
                                if (onLoadSession) {
                                    onLoadSession(file);
                                } else {
                                    console.error('onLoadSession is not defined');
                                }
                            }}
                        >
                            <Music className="h-4 w-4 shrink-0" />
                            <div className="flex-1 min-w-0">
                                <div className="text-sm font-medium truncate">{file.file_name}</div>
                                <div className="text-xs opacity-70">{formatDateShort(file.created_at)}</div>
                            </div>
                        </div>
                    ))}
                </div>
            ) : (
                <div className="text-center py-8 text-sm text-slate-500">暂无历史记录</div>
            )}
        </div>
    </aside>
);

export default Sidebar;
