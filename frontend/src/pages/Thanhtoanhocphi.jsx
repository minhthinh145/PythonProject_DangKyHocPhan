import React, { useEffect, useMemo, useState } from "react";
import { useLocation } from "react-router-dom";
import axios from "axios";
import "../css/reset.css";
import "../css/menu.css";

export default function ThanhToanHP() {
  const [dsHocKy, setDsHocKy] = useState([]);
  const [dsNienKhoa, setDsNienKhoa] = useState([]);

  const [selectedHocKyId, setSelectedHocKyId] = useState("");
  const [selectedNienKhoa, setSelectedNienKhoa] = useState("");

  const [hocPhanList, setHocPhanList] = useState([]);
  const [loading, setLoading] = useState(false);

  const [tongDaThanhToan, setTongDaThanhToan] = useState(0);
  const [tongHocKy, setTongHocKy] = useState(0);

  const [lichSuThanhToan, setLichSuThanhToan] = useState([]);
  const [loadingHistory, setLoadingHistory] = useState(false);

  const location = useLocation();
  const paidFlag = useMemo(
    () => new URLSearchParams(location.search).get("paid") === "1",
    [location.search]
  );

  const token = useMemo(() => localStorage.getItem("token") || "", []);

  const formatCurrency = (n) => `${Number(n || 0).toLocaleString("vi-VN")} đ`;

  // 1) Load danh sách học kỳ
  useEffect(() => {
    const fetchSemesters = async () => {
      try {
        const res = await axios.get(
          "http://localhost:3000/api/metadata/semesters",
          { headers: { Authorization: `Bearer ${token}` } }
        );
        const semesters = res.data || [];
        setDsHocKy(semesters);
        const uniqueNK = [...new Set(semesters.map((hk) => hk.ten_nien_khoa))];
        setDsNienKhoa(uniqueNK);
      } catch (err) {
        console.error("Lỗi tải học kỳ:", err?.response?.data || err.message);
      }
    };
    fetchSemesters();
  }, [token]);

  // 2) Load học phí theo học kỳ đã chọn
  useEffect(() => {
    const fetchHocPhi = async () => {
      if (!selectedHocKyId) {
        setHocPhanList([]);
        setTongHocKy(0);
        setTongDaThanhToan(0);
        return;
      }
      setLoading(true);
      try {
        const res = await axios.get("http://localhost:3000/api/hoc-phi", {
          params: { hocKyId: selectedHocKyId },
          headers: { Authorization: `Bearer ${token}` },
        });

        // Chuẩn hoá dữ liệu để tương thích cả API cũ & mới
        const raw = res.data || {};
        const items = (raw.hocPhan ?? raw.chiTiet ?? []).map((x) => ({
          ma_mon: x.ma_mon ?? x.ma_hoc_phan ?? "",
          ten_mon: x.ten_mon ?? x.ten_hoc_phan ?? "",
          so_tin_chi: Number(x.so_tin_chi ?? 0),
          hoc_phi_mon: Number(x.hoc_phi_mon ?? x.hocPhiMon ?? 0),
        }));
        const total = Number(raw.tongHocKy ?? raw.tong_hoc_phi ?? 0);
        const paid = Number(raw.tongDaThanhToan ?? raw.tong_da_thanh_toan ?? 0);

        setHocPhanList(items);
        setTongHocKy(total);
        setTongDaThanhToan(paid);
      } catch (err) {
        console.error("Lỗi tải học phí:", err?.response?.data || err.message);
      } finally {
        setLoading(false);
      }
    };
    fetchHocPhi();
    // Refetch sau khi payment-success quay lại với ?paid=1
  }, [selectedHocKyId, paidFlag, token]);

  // 3) Lấy lịch sử thanh toán (refetch khi đổi học kỳ để người dùng dễ kiểm tra)
  useEffect(() => {
    const fetchHistory = async () => {
      setLoadingHistory(true);
      try {
        const res = await axios.get(
          "http://localhost:3000/api/payment/history",
          { headers: { Authorization: `Bearer ${token}` } }
        );
        setLichSuThanhToan(res.data || []);
      } catch (err) {
        console.error("Lỗi tải lịch sử:", err?.response?.data || err.message);
      } finally {
        setLoadingHistory(false);
      }
    };
    fetchHistory();
  }, [selectedHocKyId, paidFlag, token]);

  // 4) Gọi API tạo thanh toán
  const handleThanhToan = async () => {
    try {
      if (!selectedHocKyId) {
        alert("Bạn chưa chọn học kỳ");
        return;
      }
      const amount = Math.max(
        0,
        Number(tongHocKy || 0) - Number(tongDaThanhToan || 0)
      );
      if (!Number.isFinite(amount) || amount <= 0) {
        alert("Không còn số tiền cần thanh toán");
        return;
      }

      const res = await axios.post(
        "http://localhost:3000/api/payment/create",
        { hocKyId: selectedHocKyId, amount },
        { headers: { Authorization: `Bearer ${token}` } }
      );

      if (res.data?.payUrl) {
        window.location.href = res.data.payUrl;
      } else {
        alert("Không nhận được payUrl từ server.");
      }
    } catch (err) {
      console.error("Lỗi thanh toán:", err?.response?.data || err.message);
      alert(
        `Thanh toán thất bại: ${
          err?.response?.data?.message || "Lỗi không xác định"
        }`
      );
    }
  };

  const soTienCanThanhToan = Math.max(
    0,
    Number(tongHocKy) - Number(tongDaThanhToan)
  );
  const isPayDisabled =
    !selectedHocKyId || Number(tongHocKy) === 0 || soTienCanThanhToan <= 0;

  return (
    <section className="main__body">
      <div className="body__title">
        <p className="body__title-text">THANH TOÁN HỌC PHÍ</p>
      </div>

      <div className="body__inner">
        <div className="selecy__duyethp__container">
          {/* Chọn Niên khóa */}
          <div className="mr_20">
            <select
              className="form__select w__200"
              value={selectedNienKhoa}
              onChange={(e) => {
                setSelectedNienKhoa(e.target.value);
                setSelectedHocKyId("");
              }}
            >
              <option value="">-- Chọn Niên khóa --</option>
              {dsNienKhoa.map((nk) => (
                <option key={nk} value={nk}>
                  {nk}
                </option>
              ))}
            </select>
          </div>

          {/* Chọn Học kỳ */}
          <div className="mr_20">
            <select
              className="form__select w__200"
              value={selectedHocKyId}
              onChange={(e) => setSelectedHocKyId(e.target.value)}
              disabled={!selectedNienKhoa}
            >
              <option value="">-- Chọn Học kỳ --</option>
              {dsHocKy
                .filter((hk) => hk.ten_nien_khoa === selectedNienKhoa)
                .map((hk) => (
                  <option key={hk.hoc_ky_id} value={hk.hoc_ky_id}>
                    Học kỳ {hk.ma_hoc_ky}
                  </option>
                ))}
            </select>
          </div>
        </div>

        {/* Bảng học phần */}
        <fieldset className="fieldeset__dkhp mt_20">
          <legend>Thanh toán</legend>
          <table className="table table__tkb mt_20">
            <thead>
              <tr>
                <th>STT</th>
                <th>Mã học phần</th>
                <th>Tên học phần</th>
                <th>Số tín chỉ</th>
                <th>Học phí</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr>
                  <td colSpan="5">Đang tải...</td>
                </tr>
              ) : hocPhanList.length === 0 ? (
                <tr>
                  <td className="empty-state" colSpan="5">
                    Đã thanh toán hết học phí
                  </td>
                </tr>
              ) : (
                hocPhanList.map((hp, index) => (
                  <tr key={`${hp.ma_mon || index}`}>
                    <td>{index + 1}</td>
                    <td>{hp.ma_mon}</td>
                    <td>{hp.ten_mon}</td>
                    <td>{hp.so_tin_chi}</td>
                    <td>{formatCurrency(hp.hoc_phi_mon)}</td>
                  </tr>
                ))
              )}

              <tr>
                <td className="thanh-toan__table" colSpan="2">
                  Tổng học phí
                </td>
                <td className="thanh-toan__table">
                  {formatCurrency(tongHocKy)}
                </td>
                <td className="thanh-toan__table">
                  {formatCurrency(tongDaThanhToan)}
                </td>
                <td className="thanh-toan__table">
                  {formatCurrency(soTienCanThanhToan)}
                </td>
              </tr>
            </tbody>
          </table>
          {/* Nút thanh toán */}
          <div className="mt_20">
            <button
              className="btn__thanhtoan"
              onClick={handleThanhToan}
              disabled={isPayDisabled}
              title={
                isPayDisabled
                  ? "Chọn học kỳ và đảm bảo còn số tiền cần thanh toán"
                  : ""
              }
            >
              <svg
                width="60px"
                height="60px"
                viewBox="0 0 60 60"
                version="1.1"
                xmlns="http://www.w3.org/2000/svg"
                xmlnsXlink="http://www.w3.org/1999/xlink"
              >
                <title>momo_icon_square_pinkbg</title>
                <g
                  id="5.-Kiểm-tra-giao-dịch"
                  stroke="none"
                  strokeWidth="1"
                  fill="none"
                  fillRule="evenodd"
                >
                  <g id="momo_icon_square_pinkbg">
                    <path
                      d="M55.9459459,0 L4.05405405,0 C2.56756757,0 1.21621622,0 0,0 L0,55.9459459 C0,57.4324324 0,58.7837838 0,60 L60,60 C60,58.7837838 60,57.4324324 60,55.9459459 L60,0 C58.7837838,0 57.4324324,0 55.9459459,0 Z"
                      id="Path"
                    ></path>
                    <g
                      id="Group"
                      transform="translate(4.000000, 5.500000)"
                      fill="#fff"
                      fillRule="nonzero"
                    >
                      <path
                        d="M40.9111892,22.0954907 C47.0426493,22.0954907 52,17.1564987 52,11.0477454 C52,4.93899204 47.0426493,0 40.9111892,0 C34.7797291,0 29.8223783,4.93899204 29.8223783,11.0477454 C29.8223783,17.1564987 34.7797291,22.0954907 40.9111892,22.0954907 Z M40.9111892,6.34270557 C43.5203211,6.34270557 45.633718,8.44827586 45.633718,11.0477454 C45.633718,13.6472149 43.5203211,15.7527851 40.9111892,15.7527851 C38.3020572,15.7527851 36.1886603,13.6472149 36.1886603,11.0477454 C36.1886603,8.44827586 38.3020572,6.34270557 40.9111892,6.34270557 Z"
                        id="Shape"
                      ></path>
                      <path
                        d="M40.9111892,26.8785146 C34.7797291,26.8785146 29.8223783,31.8175066 29.8223783,37.9262599 C29.8223783,44.0350133 34.7797291,48.9740053 40.9111892,48.9740053 C47.0426493,48.9740053 52,44.0350133 52,37.9262599 C52,31.8175066 47.0426493,26.8785146 40.9111892,26.8785146 Z M40.9111892,42.6312997 C38.3020572,42.6312997 36.1886603,40.5257294 36.1886603,37.9262599 C36.1886603,35.3267905 38.3020572,33.2212202 40.9111892,33.2212202 C43.5203211,33.2212202 45.633718,35.3267905 45.633718,37.9262599 C45.633718,40.5257294 43.5203211,42.6312997 40.9111892,42.6312997 Z"
                        id="Shape"
                      ></path>
                      <path
                        d="M18.3161064,26.8785146 C16.4375314,26.8785146 14.7155043,27.5023873 13.3326643,28.5421751 C11.9498244,27.5023873 10.201706,26.8785146 8.34922228,26.8785146 C3.75715003,26.8785146 0.0260913196,30.595756 0.0260913196,35.1708223 L0.0260913196,49 L6.39237331,49 L6.39237331,35.0928382 C6.39237331,34.0530504 7.22729553,33.2212202 8.27094832,33.2212202 C9.3146011,33.2212202 10.1495233,34.0530504 10.1495233,35.0928382 L10.1495233,48.9740053 L16.5158053,48.9740053 L16.5158053,35.0928382 C16.5158053,34.0530504 17.3507275,33.2212202 18.3943803,33.2212202 C19.4380331,33.2212202 20.2729553,34.0530504 20.2729553,35.0928382 L20.2729553,48.9740053 L26.613146,48.9740053 L26.613146,35.1448276 C26.613146,30.595756 22.9081786,26.8785146 18.3161064,26.8785146 Z"
                        id="Path"
                      ></path>
                      <path
                        d="M18.3161064,0 C16.4375314,0 14.7155043,0.623872679 13.3326643,1.66366048 C11.9498244,0.623872679 10.201706,0 8.34922228,0 C3.73105871,0 0,3.71724138 0,8.29230769 L0,22.0954907 L6.36628199,22.0954907 L6.36628199,8.21432361 C6.36628199,7.17453581 7.20120421,6.34270557 8.244857,6.34270557 C9.28850978,6.34270557 10.123432,7.17453581 10.123432,8.21432361 L10.123432,22.0954907 L16.489714,22.0954907 L16.489714,8.21432361 C16.489714,7.17453581 17.3246362,6.34270557 18.368289,6.34270557 C19.4119418,6.34270557 20.246864,7.17453581 20.246864,8.21432361 L20.246864,22.0954907 L26.613146,22.0954907 L26.613146,8.29230769 C26.613146,3.71724138 22.9081786,0 18.3161064,0 Z"
                        id="Path"
                      ></path>
                    </g>
                  </g>
                </g>
              </svg>
              <p>Thanh toán bằng MoMo</p>
            </button>
          </div>
        </fieldset>

        {/* Lịch sử thanh toán */}
        <fieldset className="fieldeset__dkhp mt_20">
          <legend>Lịch sử thanh toán</legend>
          <div className="mt_40">
            <table className="table table__tkb mt_10">
              <thead>
                <tr>
                  <th>STT</th>
                  <th>Học kỳ</th>
                  <th>Số tiền</th>
                  <th>Trạng thái</th>
                  <th>Ngày thanh toán</th>
                </tr>
              </thead>
              <tbody>
                {loadingHistory ? (
                  <tr>
                    <td colSpan="5">Đang tải...</td>
                  </tr>
                ) : lichSuThanhToan.length === 0 ? (
                  <tr>
                    <td className="empty-state" colSpan="5">
                      Chưa có lịch sử thanh toán
                    </td>
                  </tr>
                ) : (
                  lichSuThanhToan.map((ls, index) => (
                    <tr
                      key={
                        ls.id ||
                        ls.hoc_phi_id ||
                        `${ls.ten_hoc_ky || ls.hoc_ky || "hk"}-${
                          ls.ten_nien_khoa || "nk"
                        }-${index}`
                      }
                    >
                      <td>{index + 1}</td>
                      <td>
                        {ls.ten_hoc_ky
                          ? `Học kỳ ${ls.ten_hoc_ky}${
                              ls.ten_nien_khoa ? ` (${ls.ten_nien_khoa})` : ""
                            }`
                          : ls.hoc_ky || "-"}
                      </td>
                      <td>{formatCurrency(ls.tong_hoc_phi)}</td>
                      <td>
                        {ls.trang_thai_thanh_toan === "da_thanh_toan" ? (
                          <div className="badge-paid">Đã thanh toán</div>
                        ) : (
                          <div className="badge-unpaid">
                            {ls.trang_thai_thanh_toan}
                          </div>
                        )}
                      </td>

                      <td>
                        {ls.ngay_thanh_toan
                          ? new Date(ls.ngay_thanh_toan).toLocaleString("vi-VN")
                          : "-"}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </fieldset>
      </div>
    </section>
  );
}
