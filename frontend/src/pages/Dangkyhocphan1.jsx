import { useEffect, useState } from "react";
import axios from "axios";
import "../css/reset.css";
import "../css/menu.css";
import { useModalContext } from "../hook/ModalContext";

function HocPhanDaGhiDanh({ onChonHocPhan }) {
  const { openNotify } = useModalContext();

  const [hocPhanList, setHocPhanList] = useState([]);
  const [daDangKyList, setDaDangKyList] = useState([]);
  const [isNotRegistrationPhase, setIsNotRegistrationPhase] = useState(false); // ✅ thêm state
  const [searchType, setSearchType] = useState("maHocPhan");

  const hocPhanChuyenNganh = hocPhanList.filter(
    (hp) => hp.loai_mon === "chuyen_nganh"
  );
  const hocPhanTuChon = hocPhanList.filter((hp) => hp.loai_mon === "tu_chon");

  useEffect(() => {
    fetchHocPhan();
    fetchDaDangKy();
  }, []);

  const fetchHocPhan = async () => {
    try {
      const res = await axios.get(
        "http://localhost:3000/api/dang-ky/available",
        {
          headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
        }
      );

      const daGhiDanhChuaDangKy = res.data.filter((hp) => !hp.da_dang_ky);
      setHocPhanList(daGhiDanhChuaDangKy);
      setIsNotRegistrationPhase(false); // ✅ Phase mở → hiện fieldset
    } catch (error) {
      if (error.response && error.response.status === 400) {
        // Phase chưa mở
        setIsNotRegistrationPhase(true);
        setHocPhanList([]); // ẩn fieldset
      } else {
        console.error("Lỗi khi tải danh sách học phần đã ghi danh.", error);
        setIsNotRegistrationPhase(true);
      }
    }
  };

  const fetchDaDangKy = async () => {
    try {
      const res = await axios.get("http://localhost:3000/api/dang-ky/my", {
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
      });
      setDaDangKyList(res.data);
    } catch {
      openNotify("Lỗi khi tải danh sách đã đăng ký.", "error");
    }
  };

  const handleHuyDangKy = async (id) => {
    try {
      await axios.delete(`http://localhost:3000/api/dang-ky/${id}`, {
        headers: { Authorization: `Bearer ${localStorage.getItem("token")}` },
      });
      openNotify("Đã hủy đăng ký.", "success");
      fetchDaDangKy();
      fetchHocPhan(); // cập nhật lại học phần chưa đăng ký
    } catch {
      openNotify("Lỗi khi hủy đăng ký.", "error");
    }
  };

  const handleSearch = (e) => {
    e.preventDefault();
    if (!searchQuery.trim()) {
      setFilteredList(hocPhanList);
      return;
    }
    const filtered = hocPhanList.filter((hp) => {
      if (searchType === "maHocPhan") return hp.ma_mon.includes(searchQuery);
      if (searchType === "tenHocPhan") return hp.ten_mon.includes(searchQuery);
      return true;
    });
    setFilteredList(filtered);
  };

  return (
    <section className="main__body">
      <div className="body__title">
        <p className="body__title-text">ĐĂNG KÝ HỌC PHẦN</p>
      </div>

      <div className="body__inner">
        {/* Danh sách học phần đã ghi danh */}
        <form className="search-form search-form__gd" onSubmit={handleSearch}>
          <div className="form__group">
            <select
              id="search-type"
              className="form__select w_380"
              value={searchType}
              onChange={(e) => setSearchType(e.target.value)}
            >
              <option value="maHocPhan">
                1. K497480201 - Công nghệ thông tin
              </option>
              <option value="tenHocPhan">
                2. K497480202 - Sư phạm Tin học
              </option>
            </select>
            <label htmlFor="search-type" className="form__label">
              Chương trình đào tạo
            </label>
          </div>

          <button type="submit" className="form__button ">
            <svg
              className="svg__gd__refesh"
              xmlns="http://www.w3.org/2000/svg"
              viewBox="0 0 640 640"
            >
              <path
                fill="currentColor"
                d="M500.7 138.7L512 149.4L512 96C512 78.3 526.3 64 544 64C561.7 64 576 78.3 576 96L576 224C576 241.7 561.7 256 544 256L416 256C398.3 256 384 241.7 384 224C384 206.3 398.3 192 416 192L463.9 192L456.3 184.8C456.1 184.6 455.9 184.4 455.7 184.2C380.7 109.2 259.2 109.2 184.2 184.2C109.2 259.2 109.2 380.7 184.2 455.7C259.2 530.7 380.7 530.7 455.7 455.7C463.9 447.5 471.2 438.8 477.6 429.6C487.7 415.1 507.7 411.6 522.2 421.7C536.7 431.8 540.2 451.8 530.1 466.3C521.6 478.5 511.9 490.1 501 501C401 601 238.9 601 139 501C39.1 401 39 239 139 139C238.9 39.1 400.7 39 500.7 138.7z"
              />
            </svg>
            Làm mới
          </button>
        </form>

        {!isNotRegistrationPhase && (
          <fieldset className="fieldeset__dkhp mt_20">
            <legend>Đăng ký theo kế hoạch</legend>
            <table className="table tr__hover">
              <thead>
                <tr>
                  <th>STT</th>
                  <th>Mã HP</th>
                  <th>Tên HP</th>
                  <th>Giảng viên</th>
                  <th>STC</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td
                    style={{
                      textAlign: "left",
                      fontWeight: "bolder",
                      fontSize: "14px",
                      color: "#172b4b",
                      backgroundColor: "#92caed",
                    }}
                    colSpan={6}
                  >
                    Bắt buộc
                  </td>
                </tr>
                {hocPhanChuyenNganh.length > 0 ? (
                  hocPhanChuyenNganh.map((hp, index) => (
                    <tr key={hp.hoc_phan_id} onClick={() => onChonHocPhan(hp)}>
                      <td>{index + 1}</td>
                      <td>{hp.ma_mon}</td>
                      <td>{hp.ten_mon}</td>
                      <td>{hp.ten_giang_vien || "Chưa phân công"}</td>
                      <td>{hp.so_tin_chi}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={6} style={{ textAlign: "center" }}>
                      Tất cả học phần đã được đăng ký.
                    </td>
                  </tr>
                )}

                <tr>
                  <td
                    style={{
                      textAlign: "left",
                      fontWeight: "bolder",
                      fontSize: "14px",
                      color: "#172b4b",
                      backgroundColor: "#92caed",
                    }}
                    colSpan={6}
                  >
                    Tự chọn
                  </td>
                </tr>
                {hocPhanTuChon.length > 0 ? (
                  hocPhanTuChon.map((hp, index) => (
                    <tr key={hp.hoc_phan_id} onClick={() => onChonHocPhan(hp)}>
                      <td>{index + 1}</td>
                      <td>{hp.ma_mon}</td>
                      <td>{hp.ten_mon}</td>
                      <td>{hp.ten_giang_vien || "Chưa phân công"}</td>
                      <td>{hp.so_tin_chi}</td>
                    </tr>
                  ))
                ) : (
                  <tr>
                    <td colSpan={6} style={{ textAlign: "center" }}>
                      Tất cả học phần đã được đăng ký.
                    </td>
                  </tr>
                )}

                {/* {hocPhanList.length === 0 && (
                <tr>
                  <td colSpan="5" style={{ textAlign: "center" }}>
                    Tất cả học phần đã được đăng ký lớp.
                  </td>
                </tr>
              )} */}
              </tbody>
            </table>
          </fieldset>
        )}

        {/* ✅ Thông báo nếu chưa đến giai đoạn đăng ký */}
        {isNotRegistrationPhase && (
          <p
            style={{
              color: "red",
              fontWeight: "bold",
              marginTop: "30px",
              marginBottom: "1rem",
              textAlign: "center",
            }}
          >
            Chưa tới thời hạn đăng ký học phần. Vui lòng thử lại sau!
          </p>
        )}

        {/* Danh sách lớp học phần đã đăng ký */}
        <fieldset className="fieldeset__dkhp">
          <legend>
            Kết quả đăng ký: {daDangKyList.length} học phần,{" "}
            {daDangKyList.reduce(
              (total, item) => total + (item.so_tin_chi || 0),
              0
            )}{" "}
            tín chỉ
          </legend>
          <div className="note__dkhp">
            Ghi chú: <span className="note__highlight__yellow"></span> Trùng
            lịch <span className="note__highlight__red"></span> Lớp học phần bị
            hủy
          </div>
          <table className="table table_ddk">
            <thead>
              <tr>
                <th>STT</th>
                <th>Mã lớp HP</th>
                <th>Tên môn</th>
                <th>Giảng viên</th>
                <th>Phòng học</th>
                <th>Ngày học</th>
                <th>Tiết</th>
                <th>Ngày bắt đầu</th>
                <th>Ngày kết thúc</th>
                <th>Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {daDangKyList.length === 0 ? (
                <tr>
                  <td colSpan="10" style={{ textAlign: "center" }}>
                    Chưa đăng ký lớp học phần nào.
                  </td>
                </tr>
              ) : (
                daDangKyList.map((lop, index) => (
                  <tr key={lop.id}>
                    <td>{index + 1}</td>
                    <td>{lop.ma_lop}</td>
                    <td>{lop.ten_mon}</td>
                    <td>{lop.ten_giang_vien || "Chưa phân công"}</td>
                    <td>{lop.phong_hoc}</td>
                    <td>
                      {Array.isArray(lop.ngay_hoc)
                        ? lop.ngay_hoc.join(", ")
                        : lop.ngay_hoc}
                    </td>
                    <td>
                      {lop.tiet_bat_dau} - {lop.tiet_ket_thuc}
                    </td>
                    <td>{lop.ngay_bat_dau?.slice(0, 10)}</td>
                    <td>{lop.ngay_ket_thuc?.slice(0, 10)}</td>
                    <td>
                      <button
                        className="btn__cancel w50__h20"
                        onClick={() => handleHuyDangKy(lop.lop_hoc_phan_id)}
                      >
                        Hủy
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </fieldset>
      </div>
    </section>
  );
}

export default HocPhanDaGhiDanh;
