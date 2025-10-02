export const DATA_SOURCES = [
  { id: 'GTM', name: 'GTM Campaign', icon: 'Globe', description: 'Prepare with google tag manager' },
  { id: 'Shopify', name: 'Shopify Campaign', icon: 'FileText', description: 'Prepare with Shopify' },
  { id: 'Facebook', name: 'Facebook Campaign', icon: 'Database', description: 'Prepare with Facebook Pixel' }
];

export const CHANNELS = [
  { id: 'Email', name: 'Email', icon: 'Hash', description: 'General Email' },
  { id: 'SMS', name: 'SMS', icon: 'Users', description: 'SMS Users' },
  { id: 'Push', name: 'Push Notification', icon: 'MessageCircle', description: 'Push Notification' },
  { id: 'WhatsApp', name: 'WhatsApp', icon: 'MessageCircle', description: 'WhatsApp Customer' }

];

export const MESSAGE_TYPES = {
  USER: 'user',
  ASSISTANT: 'assistant'
};

export const CONNECTION_STATUS = {
  CONNECTED: 'Connected',
  DISCONNECTED: 'Disconnected',
  ERROR: 'Error',
  CONNECTING: 'Connecting'
};
