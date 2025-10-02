import React from 'react';
import { 
  Send, Search, Database, Radio, Globe, FileText, 
  Hash, Users, MessageCircle, Settings, X, Menu 
} from 'lucide-react';

const iconMap = {
  Send, Search, Database, Radio, Globe, FileText, 
  Hash, Users, MessageCircle, Settings, X, Menu
};

const Icon = ({ name, size = 20, className = '', ...props }) => {
  const IconComponent = iconMap[name];
  
  if (!IconComponent) {
    console.warn(`Icon "${name}" not found`);
    return null;
  }
  
  return <IconComponent size={size} className={className} {...props} />;
};

export default Icon;
