import React, { useState, useEffect } from 'react';
import { 
  ChatMessages, 
  ChatInput, 
  SelectionPanel, 
  ConnectionConfig, 
  Icon 
} from './components';
import { useWebSocket, useMessages, useSelection } from './hooks';
import { DATA_SOURCES, CHANNELS, MESSAGE_TYPES } from './utils/constants';

const ChatApp = () => {
  const [inputValue, setInputValue] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [showSettings, setShowSettings] = useState(true);

  // Custom hooks
  const { messages, addMessage } = useMessages();
  const { sendMessage, lastMessage, connectionStatus } = useWebSocket('ws://localhost:8000/ws/credentials/');
  
  const { 
    selected: selectedSources, 
    toggleItem: toggleSource,
    toggleAll: toggleAllSources,
    isAllSelected: isAllSourcesSelected
  } = useSelection(DATA_SOURCES, ['GTM']);
  
  const { 
    selected: selectedChannels, 
    toggleItem: toggleChannel,
    toggleAll: toggleAllChannels,
    isAllSelected: isAllChannelsSelected
  } = useSelection(CHANNELS, ['Email']);

  // Handle incoming WebSocket messages
  useEffect(() => {
    if (lastMessage) {
      addMessage({
        ...lastMessage,
        type: MESSAGE_TYPES.ASSISTANT
      });
      setIsLoading(false);
    }
  }, [lastMessage, addMessage]);

  const handleSendMessage = () => {
    if (!inputValue.trim()) return;

    const userMessage = {
      text: inputValue,
      type: MESSAGE_TYPES.USER,
      sources: selectedSources.map(id => DATA_SOURCES.find(s => s.id === id)?.name).filter(Boolean),
      channels: selectedChannels.map(id => CHANNELS.find(c => c.id === id)?.name).filter(Boolean)
    };

    addMessage(userMessage);
    setIsLoading(true);

    const payload = {
      query: inputValue,
      dataSources: selectedSources,
      channels: selectedChannels,
      timestamp: Date.now()
    };

    const messageSent = sendMessage(payload);

    // Fallback mock response
    if (!messageSent) {
      setTimeout(() => {
        addMessage({
          text: `Mock response for: "${inputValue}". Using sources: ${selectedSources.join(', ')} and channels: ${selectedChannels.join(', ')}.`,
          type: MESSAGE_TYPES.ASSISTANT,
          sources: selectedSources.map(id => DATA_SOURCES.find(s => s.id === id)?.name),
          channels: selectedChannels.map(id => CHANNELS.find(c => c.id === id)?.name)
        });
        setIsLoading(false);
      }, 1000);
    }

    setInputValue('');
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSendMessage();
    }
  };

  return (
    <div className="flex h-screen bg-gray-50">
      {/* Sidebar */}
      <div className={`${showSettings ? 'w-80' : 'w-16'} bg-white border-r border-gray-200 transition-all duration-300 flex flex-col`}>
        <div className="p-4 border-b border-gray-200">
          <button
            onClick={() => setShowSettings(!showSettings)}
            className="w-full flex items-center justify-center p-2 text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <Icon name="Search" size={20} />
            {showSettings && <span className="ml-2 font-medium">Search Settings</span>}
          </button>
        </div>

        {showSettings && (
          <div className="flex-1 p-4 overflow-y-auto">
            <ConnectionConfig
              connectionStatus={connectionStatus}
            />
            
            <SelectionPanel
              title="Data Sources"
              items={DATA_SOURCES}
              selected={selectedSources}
              onToggleItem={toggleSource}
              onToggleAll={toggleAllSources}
              isAllSelected={isAllSourcesSelected}
              iconName="Database"
            />

            <SelectionPanel
              title="Channels"
              items={CHANNELS}
              selected={selectedChannels}
              onToggleItem={toggleChannel}
              onToggleAll={toggleAllChannels}
              isAllSelected={isAllChannelsSelected}
              iconName="Hash"
            />
          </div>
        )}
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="bg-white border-b border-gray-200 p-4">
          <div className="flex items-center justify-between">
            <h1 className="text-xl font-semibold text-gray-900">AI Search Assistant</h1>
            <div className="text-sm text-gray-500">
              {selectedSources.length} source{selectedSources.length !== 1 ? 's' : ''}, {selectedChannels.length} channel{selectedChannels.length !== 1 ? 's' : ''}
            </div>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4">
          <ChatMessages messages={messages} isLoading={isLoading} />
        </div>

        {/* Input Area */}
        <ChatInput
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
          onSend={handleSendMessage}
          onKeyPress={handleKeyPress}
          disabled={!inputValue.trim() || isLoading}
          selectedSources={selectedSources}
          selectedChannels={selectedChannels}
        />
      </div>
    </div>
  );
};

export default ChatApp;
