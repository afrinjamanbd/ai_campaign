import React from 'react';

const LoadingIndicator = () => (
  <div className="flex justify-start mb-4">
    <div className="bg-gray-100 text-gray-900 max-w-3xl px-4 py-3 rounded-lg mr-12">
      <div className="flex items-center">
        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-blue-600 mr-2"></div>
        <span className="text-sm">Searching...</span>
      </div>
    </div>
  </div>
);
export default LoadingIndicator;
