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

  getMessages() {
    return [...this.messages];
  }

  updateMessage(id, updates) {
    const index = this.messages.findIndex(msg => msg.id === id);
    if (index !== -1) {
      this.messages[index] = { ...this.messages[index], ...updates };
      this.notifyListeners([...this.messages]);
    }
  }

  deleteMessage(id) {
    this.messages = this.messages.filter(msg => msg.id !== id);
    this.notifyListeners([...this.messages]);
  }

  clearMessages() {
    this.messages = [];
    this.notifyListeners([]);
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
}

export default MessageService;
