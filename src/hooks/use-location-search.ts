"use client";

import { useEffect, useId, useState, type KeyboardEvent } from "react";
import type { Location } from "@/lib/api/types";

function fold(text: string) {
  return text.trim().toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replaceAll("đ", "d").replace(/[\s-]+/g, " ");
}

export function filterLocations<T extends { name: string }>(items: T[], query: string) {
  const term = fold(query);
  if (!term) return items;
  const exact = query.trim().toLowerCase().normalize();
  const matches = items.filter(item => fold(item.name).includes(term));
  const first = matches.findIndex(item => item.name.toLowerCase().normalize() === exact);
  if (first > 0) matches.unshift(...matches.splice(first, 1));
  return matches;
}

export function useLocationSearch(options: Pick<Location, "id" | "name">[], value: string, onSelect: (id: string) => void) {
  const listId = useId();
  const [query, setQuery] = useState<string | null>(null);
  const [index, setIndex] = useState(0);
  const open = query !== null;
  const matches = filterLocations(options, query ?? "");
  const activeId = open && matches[index] ? `${listId}-${matches[index].id}` : undefined;
  const text = query ?? options.find(item => item.id === value)?.name ?? "";

  useEffect(() => {
    if (activeId) document.getElementById(activeId)?.scrollIntoView({ block: "nearest" });
  }, [activeId]);

  function search(input: string) {
    setQuery(input);
    setIndex(0);
  }
  function choose(id: string) {
    onSelect(id);
    setQuery(null);
  }
  function onKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.nativeEvent.isComposing) return;
    const key = event.key;
    if (key === "ArrowDown" || key === "ArrowUp") {
      event.preventDefault();
      if (!open) setQuery("");
      if (!matches.length) return;
      const last = matches.length - 1;
      if (key === "ArrowDown") setIndex(!open || index >= last ? 0 : index + 1);
      else setIndex(!open || !index ? last : index - 1);
    } else if (open && key === "Enter") {
      event.preventDefault();
      if (matches[index]) choose(matches[index].id);
    } else if (open && key === "Escape") {
      event.preventDefault();
      setQuery(null);
    }
  }
  return { listId, open, text, matches, activeId, search, choose, onKeyDown, close: () => setQuery(null) };
}
