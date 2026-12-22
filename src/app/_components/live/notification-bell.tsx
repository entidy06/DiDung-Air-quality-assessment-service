"use client";

import { Bell, X } from "lucide-react";
import { createContext, useContext, useEffect, useId, useRef } from "react";
import type { useNotifications } from "@/hooks/use-account";

export const InboxContext = createContext<ReturnType<typeof useNotifications> | null>(null);

export function NotificationBell() {
  const vm = useContext(InboxContext);
  const id = useId();
  const button = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const enabled = !!vm;

  function openLatest() {
    button.current?.scrollIntoView({ block: "nearest", behavior: "instant" });
    button.current?.focus({ preventScroll: true });
    panel.current?.showPopover();
    if (list.current) list.current.scrollTop = 0;
  }

  useEffect(() => {
    if (!enabled) return;
    const followLink = () => {
      if (window.location.hash !== "#app-notifications") return;
      window.history.replaceState(null, "", window.location.pathname + window.location.search);
      openLatest();
    };
    followLink();
    window.addEventListener("hashchange", followLink);
    return () => window.removeEventListener("hashchange", followLink);
  }, [enabled]);

  if (!vm) return null;
  const { unread, items, resource, mutation, toast } = vm;
  return <div className="inbox">
    <button ref={button} type="button" className="inbox-bell" popoverTarget={id}
      aria-label={unread ? `Thông báo, ${unread} chưa đọc` : "Thông báo"}>
      <Bell size={23} aria-hidden="true" />
      {unread > 0 && <span>{unread > 99 ? "99+" : unread}</span>}
    </button>
    <div id={id} ref={panel} popover="auto" className="inbox-panel" role="region" aria-label="Thông báo" data-lenis-prevent="">
      <div className="inbox-head">
        <div><h2>Thông báo</h2>{resource.status === "ready" && <small>{unread} chưa đọc</small>}</div>
        <button type="button" className="inbox-close" aria-label="Đóng thông báo" popoverTarget={id} popoverTargetAction="hide"><X size={19} /></button>
      </div>
      <div ref={list} className="inbox-list" tabIndex={0}>
        {resource.status === "loading" && <p role="status">Đang tải dữ liệu…</p>}
        {resource.status === "ready" && !items.length && <p>Bạn chưa có thông báo nào.</p>}
        {items.map(item => <article key={item.id}>
          <strong className={item.is_read ? undefined : "inbox-new"}>{item.title}</strong>
          <p>{item.body}</p>
          <div className="inbox-meta"><span>{item.time}</span>{item.is_read ? "Đã đọc" :
            <button type="button" disabled={mutation.pending} onClick={() => void vm.markRead(item.id)}>Đánh dấu đã đọc</button>}</div>
        </article>)}
        {resource.error && <p role="alert">{resource.error} <button type="button" onClick={resource.reload}>Thử lại</button></p>}
        {vm.more && !resource.error && <button type="button" className="inbox-more" disabled={vm.loadingMore} onClick={vm.loadMore}>{vm.loadingMore ? "Đang tải…" : "Xem thêm"}</button>}
      </div>
      {mutation.error && <p role="alert">{mutation.error}</p>}
    </div>
    {toast && <div className="inbox-toast" role="status">
      <div><small>Thông báo mới</small><h3>{toast.title}</h3><p>{toast.body}</p>
        <button type="button" onClick={() => { vm.dismiss(); openLatest(); }}>Xem thông báo</button>
      </div>
      <button type="button" className="inbox-close" aria-label="Đóng thông báo mới" onClick={vm.dismiss}><X size={19} /></button>
    </div>}
  </div>;
}
