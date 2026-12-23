"use client";

import { ChevronDown, Search, X } from "lucide-react";
import { useEffect, useRef, type RefObject } from "react";
import { useLocationSearch } from "@/hooks/use-location-search";
import type { Location } from "@/lib/api/types";

type Props = {
  id: string;
  label: string;
  placeholder: string;
  options: Pick<Location, "id" | "name">[];
  value: string;
  onSelect: (id: string) => void;
  onSearch?: () => void;
  disabled?: boolean;
  inputRef?: RefObject<HTMLInputElement | null>;
};

export function LocationSearch({ id, label, placeholder, options, value, onSelect, onSearch, disabled, inputRef }: Props) {
  const localRef = useRef<HTMLInputElement>(null);
  const input = inputRef ?? localRef;
  const vm = useLocationSearch(options, value, onSelect);
  const clear = vm.open && !!vm.text;
  useEffect(() => {
    if (!vm.open && input.current === document.activeElement) input.current?.select();
  }, [input, vm.open, value]);
  return <div className="location-search">
    <div className="location-field">
      <Search size={18} aria-hidden="true" />
      <input ref={input} id={id} role="combobox" aria-label={label} aria-autocomplete="list" autoComplete="off"
        aria-expanded={vm.open} aria-controls={vm.open ? vm.listId : undefined} aria-activedescendant={vm.activeId}
        placeholder={placeholder} disabled={disabled} value={vm.text} onChange={event => { onSearch?.(); vm.search(event.target.value); }}
        onFocus={event => event.target.select()} onClick={() => { if (!vm.open) vm.search(""); }}
        onBlur={vm.close} onKeyDown={vm.onKeyDown} />
      <button type="button" tabIndex={-1} disabled={disabled} aria-label={clear ? "Xóa từ khóa" : vm.open ? "Đóng gợi ý" : "Mở gợi ý"}
        onMouseDown={event => event.preventDefault()} onClick={() => {
          input.current?.focus();
          if (vm.open && !clear) vm.close();
          else vm.search("");
        }}>
        {clear ? <X size={17} /> : <ChevronDown size={18} />}
      </button>
    </div>
    {vm.open && <div className="location-menu" data-lenis-prevent="" onMouseDown={event => event.preventDefault()}>
      <div id={vm.listId} role="listbox" aria-label="Gợi ý khu vực">
        {vm.matches.map(item => <div key={item.id} id={`${vm.listId}-${item.id}`} role="option"
          aria-selected={vm.activeId === `${vm.listId}-${item.id}`} onClick={() => vm.choose(item.id)}>{item.name}</div>)}
      </div>
      {!vm.matches.length && <div role="status">Không tìm thấy khu vực phù hợp.</div>}
    </div>}
  </div>;
}
