// src/hooks/useSidebar.js
import { useState, useEffect } from "react";

export default function useSidebar() {
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // ESC để đóng
  useEffect(() => {
    const onKey = (e) => e.key === "Escape" && setSidebarOpen(false);
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  // Tự đóng khi resize lên desktop
  useEffect(() => {
    const m = window.matchMedia("(min-width: 1025px)");
    const onChange = () => m.matches && setSidebarOpen(false);
    m.addEventListener?.("change", onChange);
    return () => m.removeEventListener?.("change", onChange);
  }, []);

  return { sidebarOpen, setSidebarOpen };
}
