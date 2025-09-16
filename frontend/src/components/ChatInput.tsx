'use client';

import { useState, useRef, KeyboardEvent } from 'react';

interface ChatInputProps {
  onSendMessage: (message: string) => void;
  disabled?: boolean;
}

export default function ChatInput({ onSendMessage, disabled = false }: ChatInputProps) {
  const [message, setMessage] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  const handleSubmit = () => {
    if (message.trim() && !disabled) {
      onSendMessage(message);
      setMessage('');
      if (textareaRef.current) {
        textareaRef.current.style.height = 'auto';
      }
    }
  };

  const handleKeyPress = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const adjustTextareaHeight = () => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 140)}px`;
    }
  };

  return (
    <div 
      className="bg-white rounded-2xl border border-farcaster-gray-200 shadow-lg"
      style={{ padding: '20px' }}
    >
      <div className="flex items-end space-x-4">
        <div className="flex-1">
          <textarea
            ref={textareaRef}
            value={message}
            onChange={(e) => {
              setMessage(e.target.value);
              adjustTextareaHeight();
            }}
            onKeyPress={handleKeyPress}
            placeholder="Ask me about Neynar, Farcaster Frames, or building on the protocol..."
            disabled={disabled}
            className="w-full resize-none border-0 outline-none text-farcaster-gray-900 placeholder-farcaster-gray-500 bg-transparent min-h-[28px] max-h-[140px] text-base leading-relaxed"
            rows={1}
          />
        </div>
        
        <button
          onClick={handleSubmit}
          disabled={!message.trim() || disabled}
          className={`flex-shrink-0 p-3 rounded-xl transition-all duration-200 ${
            message.trim() && !disabled
              ? 'bg-farcaster-purple-600 text-white hover:bg-farcaster-purple-700 shadow-md hover:shadow-lg transform hover:scale-105'
              : 'bg-farcaster-gray-200 text-farcaster-gray-400 cursor-not-allowed'
          }`}
        >
          {disabled ? (
            <svg className="w-5 h-5 animate-spin" fill="none" viewBox="0 0 24 24">
              <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
              <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
            </svg>
          ) : (
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8" />
            </svg>
          )}
        </button>
      </div>
      
      <div className="mt-3 flex items-center justify-between text-sm text-farcaster-gray-500">
        <span className="hidden sm:inline">Press Enter to send, Shift+Enter for new line</span>
        <span className="sm:hidden">Enter to send</span>
        <span>{message.length}/2000</span>
      </div>
    </div>
  );
}
