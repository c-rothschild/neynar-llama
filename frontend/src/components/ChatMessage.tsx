'use client';

import { useState } from 'react';
import type { Message } from '@/app/page';

interface ChatMessageProps {
  message: Message;
}

export default function ChatMessage({ message }: ChatMessageProps) {
  const [showSources, setShowSources] = useState(false);
  const [showThinking, setShowThinking] = useState(false);

  const formatTime = (date: Date) => {
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
  };

  const isUser = message.role === 'user';

  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} animate-fade-in`}>
      <div className={`max-w-[85%] ${isUser ? 'order-1' : 'order-2'}`}>
        {/* Avatar */}
        <div className={`flex items-end space-x-2 ${isUser ? 'flex-row-reverse space-x-reverse' : ''}`}>
          <div className={`flex-shrink-0 w-7 h-7 rounded-full flex items-center justify-center ${
            isUser 
              ? 'bg-farcaster-purple-600 text-white' 
              : 'bg-farcaster-blue-600 text-white'
          }`}>
            {isUser ? (
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
              </svg>
            ) : (
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
              </svg>
            )}
          </div>
          
          {/* Message bubble */}
          <div 
            className={`rounded-xl shadow-sm ${
              isUser 
                ? 'text-white' 
                : 'bg-white text-farcaster-gray-900 border border-farcaster-gray-200'
            }`}
            style={{ 
              padding: '12px 16px',
              backgroundColor: isUser ? '#9333ea' : undefined
            }}
          >
            <div className="prose prose-sm max-w-none">
              <div className="whitespace-pre-wrap break-words text-sm leading-relaxed">
                {message.content}
              </div>
            </div>
            
            {/* Timestamp */}
            <div className={`text-xs mt-1.5 ${
              isUser ? 'text-farcaster-purple-100' : 'text-farcaster-gray-500'
            }`}>
              {formatTime(message.timestamp)}
            </div>
          </div>
        </div>

        {/* Sources and Thinking Steps (only for assistant messages) */}
        {!isUser && (message.sources?.length || message.thinking_steps?.length) && (
          <div className="mt-1.5 ml-9 space-y-1.5">
            {/* Thinking Steps */}
            {message.thinking_steps && message.thinking_steps.length > 0 && (
              <div className="bg-farcaster-gray-50 rounded-lg p-4 border border-farcaster-gray-200">
                <button
                  onClick={() => setShowThinking(!showThinking)}
                  className="flex items-center space-x-1.5 text-xs font-medium text-farcaster-gray-700 hover:text-farcaster-purple-600 transition-colors"
                >
                  <svg 
                    className={`w-3.5 h-3.5 transition-transform ${showThinking ? 'rotate-180' : ''}`} 
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                  <span>Thinking Process</span>
                </button>
                {showThinking && (
                  <div className="mt-1.5 space-y-1.5 animate-slide-up">
                    {message.thinking_steps.map((step, index) => (
                      <div key={index} className="text-xs text-farcaster-gray-600 bg-white rounded p-4 border border-farcaster-gray-200">
                        <span className="font-medium text-farcaster-purple-600">Step {index + 1}:</span> {step}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            {/* Sources */}
            {message.sources && message.sources.length > 0 && (
              <div className="bg-farcaster-gray-50 rounded-lg p-4 border border-farcaster-gray-200">
                <button
                  onClick={() => setShowSources(!showSources)}
                  className="flex items-center space-x-1.5 text-xs font-medium text-farcaster-gray-700 hover:text-farcaster-purple-600 transition-colors"
                >
                  <svg 
                    className={`w-3.5 h-3.5 transition-transform ${showSources ? 'rotate-180' : ''}`} 
                    fill="none" 
                    stroke="currentColor" 
                    viewBox="0 0 24 24"
                  >
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                  </svg>
                  <span>Sources ({message.sources.length})</span>
                </button>
                {showSources && (
                  <div className="mt-1.5 space-y-1.5 animate-slide-up">
                    {message.sources.map((source, index) => (
                      <a
                        key={index}
                        href={source.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="block text-xs text-farcaster-blue-600 hover:text-farcaster-purple-600 hover:underline transition-colors bg-white rounded p-4 border border-farcaster-gray-200"
                      >
                        <div className="font-medium">{source.title || source.url}</div>
                        <div className="text-xs text-farcaster-gray-500 truncate">{source.url}</div>
                      </a>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
