class SelectionService {
  constructor(items = []) {
    this.items = items;
    this.selected = new Set();
  }

  setItems(items) {
    this.items = items;
  }

  selectItem(id) {
    this.selected.add(id);
  }

  deselectItem(id) {
    this.selected.delete(id);
  }

  toggleItem(id) {
    if (this.selected.has(id)) {
      this.deselectItem(id);
    } else {
      this.selectItem(id);
    }
  }

  selectAll() {
    this.items.forEach(item => this.selected.add(item.id));
  }

  deselectAll() {
    this.selected.clear();
  }

  isSelected(id) {
    return this.selected.has(id);
  }

  isAllSelected() {
    return this.items.length > 0 && this.items.every(item => this.selected.has(item.id));
  }

  getSelected() {
    return Array.from(this.selected);
  }

  getSelectedItems() {
    return this.items.filter(item => this.selected.has(item.id));
  }

  setSelected(selectedIds) {
    this.selected = new Set(selectedIds);
  }

  getSelectedCount() {
    return this.selected.size;
  }
}

export default SelectionService;
