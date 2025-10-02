import { useState, useEffect, useRef, useCallback } from 'react';

const useMessages = () => {
  const [messages, setMessages] = useState([]);
  const serviceRef = useRef(null);

  useEffect(() => {
    class MessageService {
      constructor() {
        this.messages = [];
        this.listeners = [];
      }

      addMessage(message) {
        const formattedMessage = {
          id: this.generateId(),
          timestamp: Date.now(),
          type: 'assistant',
          ...message
        };
        
        this.messages.push(formattedMessage);
        this.notifyListeners([...this.messages]);
        return formattedMessage;
      }

      generateId() {
        return `msg_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
      }

      subscribe(callback) {
        this.listeners.push(callback);
      }

      unsubscribe(callback) {
        this.listeners = this.listeners.filter(cb => cb !== callback);
      }

      notifyListeners(messages) {
        this.listeners.forEach(callback => callback(messages));
      }

      clearMessages() {
        this.messages = [];
        this.notifyListeners([]);
      }
    }

    serviceRef.current = new MessageService();
    const service = serviceRef.current;
    const handleMessagesUpdate = (updatedMessages) => setMessages(updatedMessages);
    
    service.subscribe(handleMessagesUpdate);
    
    return () => {
      service.unsubscribe(handleMessagesUpdate);
    };
  }, []);

  const addMessage = useCallback((message) => {
    return serviceRef.current ? serviceRef.current.addMessage(message) : null;
  }, []);

  const clearMessages = useCallback(() => {
    if (serviceRef.current) {
      serviceRef.current.clearMessages();
    }
  }, []);

  return { 
    messages, 
    addMessage, 
    clearMessages
  };
};

export default useMessages;