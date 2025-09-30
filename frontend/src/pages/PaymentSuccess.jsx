import { useEffect, useRef, useState } from "react";
import { useSearchParams, useNavigate } from "react-router-dom";
import axios from "axios";
import NotifyModal from "../hook/NotifyPaymentModal";

export default function PaymentSuccess() {
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const sentRef = useRef(false);
  const [open, setOpen] = useState(false);
  const [msg, setMsg] = useState("Đang xử lý kết quả...");
  const [type, setType] = useState("success");

  useEffect(() => {
    const run = async () => {
      if (sentRef.current) return;
      sentRef.current = true;

      const resultCode = params.get("resultCode");
      const orderId = params.get("orderId");

      try {
        if (resultCode === "0" && orderId) {
          await axios.post(
            "http://localhost:3000/api/payment/confirm",
            { orderId },
            {
              headers: {
                Authorization: `Bearer ${localStorage.getItem("token")}`,
              },
            }
          );
          setMsg("Thanh toán thành công!");
          setType("success");
        } else {
          setMsg("Thanh toán thất bại hoặc bị hủy.");
          setType("error");
        }
      } catch (e) {
        console.error(e);
        setMsg("Đã thanh toán trên MoMo nhưng xác nhận nội bộ lỗi.");
        setType("warning");
      } finally {
        setOpen(true); // mở modal cho người dùng tự đóng
      }
    };
    run();
  }, [params]);

  return (
    <>
      <NotifyModal
        open={open}
        type={type}
        message={msg}
        onClose={() => navigate("/main/thanh-toan-hoc-phi")}
      />
    </>
  );
}
