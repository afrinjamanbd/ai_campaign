class WebSocketService {
  constructor() {
    this.socket = null;
    this.listeners = {
      message: [],
      statusChange: [],
      error: []
    };
    this.status = 'Disconnected';
    this.reconnectAttempts = 0;
    this.maxReconnectAttempts = 5;
    this.reconnectInterval = null;
  }

  connect(url) {
    if (this.socket && this.socket.readyState === WebSocket.OPEN) {
      return;
    }

    this.updateStatus('Connecting');
    
    try {
      this.socket = new WebSocket(url);
      
      this.socket.onopen = () => {
        this.updateStatus('Connected');
        this.reconnectAttempts = 0;
        this.clearReconnectInterval();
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

      this.socket.onclose = (event) => {
        this.updateStatus('Disconnected');
        this.socket = null;
        
        if (!event.wasClean && this.reconnectAttempts < this.maxReconnectAttempts) {
          this.scheduleReconnect(url);
        }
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
    this.clearReconnectInterval();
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

  scheduleReconnect(url) {
    this.reconnectAttempts++;
    const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000);
    
    this.reconnectInterval = setTimeout(() => {
      console.log(`Reconnection attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts}`);
      this.connect(url);
    }, delay);
  }

  clearReconnectInterval() {
    if (this.reconnectInterval) {
      clearTimeout(this.reconnectInterval);
      this.reconnectInterval = null;
    }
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

  getStatus() {
    return this.status;
  }

  isConnected() {
    return this.status === 'Connected';
  }
}

export default WebSocketService;
