import React from 'react';
import Icon from '../../common/Icon';

const EmptyState = () => (
  <div className="flex items-center justify-center h-full text-gray-500">
    <div className="text-center">
      <Icon name="Search" size={48} className="mx-auto mb-4 opacity-50" />
      <h2 className="text-lg font-medium mb-2">Start a conversation</h2>
      <p className="text-sm">Ask a question and get answers from your selected sources</p>
    </div>
  </div>
);

export default EmptyState;