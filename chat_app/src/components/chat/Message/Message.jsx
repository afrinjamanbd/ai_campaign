import React from 'react';
import { MESSAGE_TYPES } from '../../../utils/constants';

const Message = ({ message }) => {
  const isUser = message.type === MESSAGE_TYPES.USER;
  
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-4`}>
      <div className={`max-w-3xl px-4 py-3 rounded-lg ${
        isUser 
          ? 'bg-blue-600 text-white ml-12' 
          : 'bg-gray-100 text-gray-900 mr-12'
      }`}>
        <div className="text-sm">{message.text}</div>
        
        {message.sources && message.sources.length > 0 && (
          <div className="mt-2 pt-2 border-t border-opacity-20 border-white">
            <div className="text-xs opacity-75">
              Sources: {message.sources.join(', ')}
            </div>
          </div>
        )}
        
        {message.channels && message.channels.length > 0 && (
          <div className="mt-1">
            <div className="text-xs opacity-75">
              Channels: {message.channels.join(', ')}
            </div>
          </div>
        )}
        
        <div className="text-xs opacity-60 mt-1">
          {new Date(message.timestamp).toLocaleTimeString()}
        </div>
      </div>
    </div>
  );
};

export default Message;