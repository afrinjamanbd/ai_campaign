import React from 'react';
import Icon from '../../common/Icon';

const ConnectionConfig = ({ connectionStatus }) => {
  const staticUrl = 'ws://localhost:8000/ws/credentials/';
  
  return (
    <div className="mb-6">
      <div className="flex items-center mb-3">
        <Icon name="Radio" size={18} className="mr-2 text-gray-600" />
        <h3 className="text-sm font-medium text-gray-700">Connection</h3>
      </div>
      <div className="w-full p-2 bg-gray-50 border border-gray-200 rounded-md text-sm text-gray-700">
        {staticUrl}
      </div>
      <div className="mt-2 text-xs">
        Status: <span className={`font-medium ${
          connectionStatus === 'Connected' ? 'text-green-600' : 
          connectionStatus === 'Error' ? 'text-red-600' : 'text-gray-600'
        }`}>
          {connectionStatus}
        </span>
      </div>
    </div>
  );
};

export default ConnectionConfig;