import React from 'react';
import Icon from '../../common/Icon';

const SelectionPanel = ({ 
  title, 
  items, 
  selected, 
  onToggleItem, 
  onToggleAll, 
  isAllSelected, 
  iconName 
}) => (
  <div className="mb-6">
    <div className="flex items-center mb-3">
      <Icon name={iconName} size={18} className="mr-2 text-gray-600" />
      <h3 className="text-sm font-medium text-gray-700">{title}</h3>
    </div>
    <div className="space-y-2">
      <label className="flex items-center text-sm">
        <input
          type="checkbox"
          checked={isAllSelected}
          onChange={onToggleAll}
          className="mr-2 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
        />
        <span className="font-medium">All {title}</span>
      </label>
      {items.map((item) => (
        <label key={item.id} className="flex items-start text-sm">
          <input
            type="checkbox"
            checked={selected.includes(item.id)}
            onChange={() => onToggleItem(item.id)}
            className="mr-2 mt-0.5 rounded border-gray-300 text-blue-600 focus:ring-blue-500"
          />
          <div>
            <div className="font-medium text-gray-900">{item.name}</div>
            <div className="text-gray-500 text-xs">{item.description}</div>
          </div>
        </label>
      ))}
    </div>
  </div>
);

export default SelectionPanel;