import React, { useEffect } from "react";
import { createPortal } from "react-dom";
import "../css/modal.css";
import "../css/reset.css";

function NotifyModal({ open, message, type = "success", onClose }) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e) => e.key === "Escape" && onClose?.();
    document.addEventListener("keydown", onKey);
    // khóa scroll nền
    const prev = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = prev;
    };
  }, [open, onClose]);

  if (!open) return null;

  const modal = (
    <>
      <div className="modal-overlay" onClick={onClose} />
      <div
        role="dialog"
        aria-modal="true"
        className={`notify-modal ${type}`}
        onClick={(e) => e.stopPropagation()} // chặn click lan lên overlay
      >
        <p>{message}</p>
        <button autoFocus onClick={onClose} className="btn-close-notify">
          Đóng
        </button>
      </div>
    </>
  );

  // dùng portal để đảm bảo overlay nằm cuối <body>
  return createPortal(modal, document.body);
}

export default NotifyModal;
