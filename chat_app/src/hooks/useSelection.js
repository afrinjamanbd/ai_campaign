import { useState, useEffect, useRef } from 'react';

const useSelection = (items, initialSelection = []) => {
  const [selected, setSelected] = useState(initialSelection);
  const serviceRef = useRef(null);

  useEffect(() => {
    class SelectionService {
      constructor(items = []) {
        this.items = items;
        this.selected = new Set();
      }

      setItems(items) {
        this.items = items;
      }

      toggleItem(id) {
        if (this.selected.has(id)) {
          this.selected.delete(id);
        } else {
          this.selected.add(id);
        }
      }

      selectAll() {
        this.items.forEach(item => this.selected.add(item.id));
      }

      deselectAll() {
        this.selected.clear();
      }

      isAllSelected() {
        return this.items.length > 0 && this.items.every(item => this.selected.has(item.id));
      }

      getSelected() {
        return Array.from(this.selected);
      }

      setSelected(selectedIds) {
        this.selected = new Set(selectedIds);
      }

      getSelectedCount() {
        return this.selected.size;
      }
    }

    serviceRef.current = new SelectionService(items);
    serviceRef.current.setSelected(initialSelection);
    setSelected([...initialSelection]);
  }, [items]);

  const toggleItem = (id) => {
    if (serviceRef.current) {
      serviceRef.current.toggleItem(id);
      setSelected(serviceRef.current.getSelected());
    }
  };

  const toggleAll = () => {
    if (serviceRef.current) {
      if (serviceRef.current.isAllSelected()) {
        serviceRef.current.deselectAll();
      } else {
        serviceRef.current.selectAll();
      }
      setSelected(serviceRef.current.getSelected());
    }
  };

  const setSelection = (selectedIds) => {
    if (serviceRef.current) {
      serviceRef.current.setSelected(selectedIds);
      setSelected(serviceRef.current.getSelected());
    }
  };

  return {
    selected,
    toggleItem,
    toggleAll,
    setSelection,
    isAllSelected: serviceRef.current ? serviceRef.current.isAllSelected() : false,
    selectedCount: serviceRef.current ? serviceRef.current.getSelectedCount() : 0
  };
};

export default useSelection;