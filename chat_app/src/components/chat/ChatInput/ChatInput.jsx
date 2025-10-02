import React from 'react';
import Icon from '../../common/Icon';
import { DATA_SOURCES, CHANNELS } from '../../../utils/constants';

const ChatInput = ({ 
  value, 
  onChange, 
  onSend, 
  onKeyPress, 
  disabled, 
  selectedSources, 
  selectedChannels 
}) => (
  <div className="bg-white border-t border-gray-200 p-4">
    <div className="max-w-4xl mx-auto">
      <div className="flex items-end space-x-3">
        <div className="flex-1 relative">
          <textarea
            value={value}
            onChange={onChange}
            onKeyPress={onKeyPress}
            placeholder="Ask anything..."
            className="w-full p-3 pr-12 border border-gray-300 rounded-lg resize-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            rows="1"
            style={{ minHeight: '44px', maxHeight: '120px' }}
          />
          <button
            onClick={onSend}
            disabled={disabled}
            className="absolute right-2 bottom-2 p-1.5 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
          >
            <Icon name="Send" size={16} />
          </button>
        </div>
      </div>
      {(selectedSources.length > 0 || selectedChannels.length > 0) && (
        <div className="mt-2 text-xs text-gray-500">
          Active: {selectedSources.map(id => DATA_SOURCES.find(s => s.id === id)?.name).join(', ')} • {selectedChannels.map(id => CHANNELS.find(c => c.id === id)?.name).join(', ')}
        </div>
      )}
    </div>
  </div>
);

export default ChatInput;