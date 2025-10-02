// src/components/index.js
export { default as Icon } from './common/Icon';
export { default as EmptyState } from './layout/EmptyState';
export { default as LoadingIndicator } from './layout/LoadingIndicator';
export { default as Message } from './chat/Message';
export { default as ChatMessages } from './chat/ChatMessages';
export { default as ChatInput } from './chat/ChatInput';
export { default as SelectionPanel } from './sidebar/SelectionPanel';
export { default as ConnectionConfig } from './sidebar/ConnectionConfig';

// src/hooks/index.js
export { default as useWebSocket } from '../hooks/useWebSocket';
export { default as useMessages } from '../hooks/useMessages';
export { default as useSelection } from '../hooks/useSelection';

// src/services/index.js
export { default as WebSocketService } from '../services/websocket/WebSocketService';
export { default as MessageService } from '../services/message/MessageService';
export { default as SelectionService } from '../services/selection/SelectionService';