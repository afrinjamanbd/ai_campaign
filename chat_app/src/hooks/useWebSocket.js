import { useState, useEffect, useRef } from 'react';

const useWebSocket = (initialUrl = '') => {
  const [url, setUrl] = useState(initialUrl);
  const [lastMessage, setLastMessage] = useState(null);
  const [connectionStatus, setConnectionStatus] = useState('Disconnected');
  
  const serviceRef = useRef(null);

  // Initialize service
  useEffect(() => {
    class WebSocketService {
      constructor() {
        this.socket = null;
        this.listeners = {
          message: [],
          statusChange: [],
          error: []
        };
        this.status = 'Disconnected';
      }

      connect(url) {
        if (this.socket && (this.socket.readyState === WebSocket.OPEN || this.socket.readyState === WebSocket.CONNECTING)) {
          return;
        }

        this.updateStatus('Connecting');
        
        try {
          this.socket = new WebSocket(url);
          
          this.socket.onopen = () => {
            this.updateStatus('Connected');
          };

          this.socket.onmessage = (event) => {
            try {
              const data = JSON.parse(event.data);
              this.notifyListeners('message', data);
            } catch (error) {
              this.notifyListeners('message', { 
                text: event.data, 
                timestamp: Date.now() 
              });
            }
          };

          this.socket.onclose = () => {
            this.updateStatus('Disconnected');
            this.socket = null;
          };

          this.socket.onerror = (error) => {
            this.updateStatus('Error');
            this.notifyListeners('error', error);
          };
        } catch (error) {
          this.updateStatus('Error');
          this.notifyListeners('error', error);
        }
      }

      disconnect() {
        if (this.socket) {
          this.socket.close(1000, 'User disconnected');
          this.socket = null;
        }
        this.updateStatus('Disconnected');
      }

      sendMessage(message) {
        if (this.socket && this.socket.readyState === WebSocket.OPEN) {
          this.socket.send(JSON.stringify(message));
          return true;
        }
        return false;
      }

      updateStatus(newStatus) {
        this.status = newStatus;
        this.notifyListeners('statusChange', newStatus);
      }

      subscribe(event, callback) {
        if (this.listeners[event]) {
          this.listeners[event].push(callback);
        }
      }

      unsubscribe(event, callback) {
        if (this.listeners[event]) {
          this.listeners[event] = this.listeners[event].filter(cb => cb !== callback);
        }
      }

      notifyListeners(event, data) {
        if (this.listeners[event]) {
          this.listeners[event].forEach(callback => callback(data));
        }
      }

      isConnected() {
        return this.status === 'Connected';
      }
    }

    serviceRef.current = new WebSocketService();

    const service = serviceRef.current;
    
    const handleMessage = (message) => setLastMessage(message);
    const handleStatusChange = (status) => setConnectionStatus(status);
    
    service.subscribe('message', handleMessage);
    service.subscribe('statusChange', handleStatusChange);

    return () => {
      service.unsubscribe('message', handleMessage);
      service.unsubscribe('statusChange', handleStatusChange);
      service.disconnect();
    };
  }, []);

  useEffect(() => {
    if (url && serviceRef.current) {
      serviceRef.current.connect(url);
    }
  }, [url]);

  const sendMessage = (message) => {
    return serviceRef.current ? serviceRef.current.sendMessage(message) : false;
  };

  const connect = (newUrl) => {
    setUrl(newUrl);
  };

  const disconnect = () => {
    if (serviceRef.current) {
      serviceRef.current.disconnect();
    }
  };

  return { 
    sendMessage, 
    lastMessage, 
    connectionStatus, 
    setUrl: connect,
    url,
    disconnect,
    isConnected: serviceRef.current ? serviceRef.current.isConnected() : false
  };
};

export default useWebSocket;
