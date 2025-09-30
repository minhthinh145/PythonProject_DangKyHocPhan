// =============================
// File: src/pages/ThongKePDT.jsx
// Description: Refactor to external CSS (no inline styles)
// =============================
import {
  useEffect,
  useMemo,
  useState,
  useCallback,
  useRef,
  startTransition,
  memo,
} from "react";
import axios from "axios";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from "recharts";
import "../css/menu.css";

/** ===========================
 *  Helpers (stable)
 *  =========================== */
const fmt = (n) =>
  Number(n || 0).toLocaleString("vi-VN", { maximumFractionDigits: 1 });
const fmtMoney = (n) =>
  Number(n || 0).toLocaleString("vi-VN", { maximumFractionDigits: 0 }) + " đ";
const percentStr = (v) => `${v}%`;

const COLORS = [
  "#0c4874",
  "#00C49F",
  "#df9a1bff",
  "#d1373e",
  "#a78bfa",
  "#10b981",
];

// Heuristic: large datasets -> turn off expensive animations
const isBig = (arr, limit = 30) =>
  Array.isArray(arr) ? arr.length > limit : false;

/** ===========================
 *  UI: Card & Modal (memoized)
 *  =========================== */
const KPI = memo(function KPI({ title, value, sub }) {
  return (
    <div className="kpi">
      <div className="kpi__title">{title}</div>
      <div className="kpi__value">{value}</div>
      {!!sub && <div className="kpi__sub">{sub}</div>}
    </div>
  );
});

const ChartCard = memo(function ChartCard({
  title,
  height = 260,
  onZoom,
  children,
}) {
  const chartClass = height >= 520 ? "tk-chart tk-chart--lg" : "tk-chart";
  return (
    <div className="tk-card">
      <div className="tk-card__head">
        <div className="tk-card__title">{title}</div>
        <button className="btn-tk__zoom" onClick={onZoom} title="Phóng to">
          <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640">
            <path
              fill="#0c4874"
              d="M480 272C480 317.9 465.1 360.3 440 394.7L566.6 521.4C579.1 533.9 579.1 554.2 566.6 566.7C554.1 579.2 533.8 579.2 521.3 566.7L394.7 440C360.3 465.1 317.9 480 272 480C157.1 480 64 386.9 64 272C64 157.1 157.1 64 272 64C386.9 64 480 157.1 480 272zM272 416C351.5 416 416 351.5 416 272C416 192.5 351.5 128 272 128C192.5 128 128 192.5 128 272C128 351.5 192.5 416 272 416z"
            />
          </svg>
        </button>
      </div>
      <div className={chartClass}>{children}</div>
    </div>
  );
});

function ChartModal({ open, title, onClose, children }) {
  if (!open) return null;
  return (
    <>
      <div className="tk-modal__overlay" onClick={onClose} />
      <div className="tk-modal">
        <div className="tk-modal__head">
          <div className="tk-modal__title">{title}</div>
          <button className="btn-tk__close" onClick={onClose} title="Đóng">
            <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 640">
              <path
                fill="#d1373e"
                d="M183.1 137.4C170.6 124.9 150.3 124.9 137.8 137.4C125.3 149.9 125.3 170.2 137.8 182.7L275.2 320L137.9 457.4C125.4 469.9 125.4 490.2 137.9 502.7C150.4 515.2 170.7 515.2 183.2 502.7L320.5 365.3L457.9 502.6C470.4 515.1 490.7 515.1 503.2 502.6C515.7 490.1 515.7 469.8 503.2 457.3L365.8 320L503.1 182.6C515.6 170.1 515.6 149.8 503.1 137.3C490.6 124.8 470.3 124.8 457.8 137.3L320.5 274.7L183.1 137.4z"
              />
            </svg>
          </button>
        </div>
        <div className="tk-chart tk-chart--lg">{children}</div>
      </div>
    </>
  );
}

/** ===========================
 *  Axios instance + caching + cancellation
 *  =========================== */
function useApi(token) {
  const instance = useMemo(() => {
    const ax = axios.create({
      baseURL: "http://localhost:3000",
      headers: { Authorization: `Bearer ${token}` },
    });
    return ax;
  }, [token]);
  return instance;
}

/** ===========================
 *  Main page
 *  =========================== */
export default function ThongKePDT() {
  const [semesters, setSemesters] = useState([]);
  const [hkId, setHkId] = useState("");

  // Data buckets
  const [core, setCore] = useState(null);
  const [classActions, setClassActions] = useState({
    overloaded: [],
    underfilled: [],
  });
  const [payments, setPayments] = useState({
    phai_thu: 0,
    da_thu: 0,
    ti_le_thu_pct: 0,
    theo_khoa: [],
  });
  const [enrollByFaculty, setEnrollByFaculty] = useState([]); // {ten_khoa, so_sv, luot_dang_ky}
  const [teacherLoad, setTeacherLoad] = useState({ busiest: [], lightest: [] });
  const [subjectDemand, setSubjectDemand] = useState({
    shortage: [],
    surplus: [],
  });
  const [headcount, setHeadcount] = useState({ per_faculty: [], totals: {} });

  const [loading, setLoading] = useState(false);

  // Modal
  const [zoomOpen, setZoomOpen] = useState(false);
  const [zoomTitle, setZoomTitle] = useState("");
  const [zoomKey, setZoomKey] = useState(null);

  const token = useMemo(() => localStorage.getItem("token"), []);
  const api = useApi(token);

  // Simple in-memory cache per hkId to avoid refetching
  const cacheRef = useRef(new Map());

  // Formatters (stable refs for Tooltip/YAxis)
  const moneyFmt = useCallback((v) => fmtMoney(v), []);
  const pctFmt = useCallback((v) => percentStr(v), []);

  // Reduced motion (respect OS setting)
  const reduceMotion = useMemo(() => {
    if (typeof window === "undefined" || !window.matchMedia) return false;
    return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  }, []);

  /** Load semesters */
  useEffect(() => {
    if (!token) return;
    let aborter = new AbortController();
    (async () => {
      try {
        const res = await api.get("/api/metadata/semesters", {
          signal: aborter.signal,
        });
        const list = res.data || [];
        setSemesters(list);
        const current = list.find((s) => s.trang_thai_hien_tai) || list[0];
        if (current?.hoc_ky_id) setHkId(current.hoc_ky_id);
      } catch (e) {
        if (e.name !== "CanceledError" && e.code !== "ERR_CANCELED")
          console.error("Load semesters error:", e);
      }
    })();
    return () => aborter.abort("semesters-unmount");
  }, [token, api]);

  /** Fetch all stats by hkId (cancellable + cached) */
  const fetchAll = useCallback(
    async (id) => {
      if (!id || !token) return;

      // Cache hit
      if (cacheRef.current.has(id)) {
        const cached = cacheRef.current.get(id);
        startTransition(() => {
          setCore(cached.core);
          setClassActions(cached.classActions);
          setPayments(cached.payments);
          setEnrollByFaculty(cached.enrollByFaculty);
          setTeacherLoad(cached.teacherLoad);
          setSubjectDemand(cached.subjectDemand);
          setHeadcount(cached.headcount);
        });
        return;
      }

      setLoading(true);
      const aborter = new AbortController();
      try {
        const [
          coreRes,
          clsRes,
          payRes,
          enrollRes,
          teacherRes,
          subjectRes,
          headRes,
        ] = await Promise.all([
          api.get(`/api/pdt/stats/core`, {
            params: { hkId: id },
            signal: aborter.signal,
          }),
          api.get(`/api/pdt/stats/classes-actions`, {
            params: { hkId: id, limit: 10 },
            signal: aborter.signal,
          }),
          api.get(`/api/pdt/stats/payments`, {
            params: { hkId: id },
            signal: aborter.signal,
          }),
          api.get(`/api/pdt/stats/enrollment-by-student-faculty`, {
            params: { hkId: id },
            signal: aborter.signal,
          }),
          api.get(`/api/pdt/stats/teacher-load`, {
            params: { hkId: id, limit: 8 },
            signal: aborter.signal,
          }),
          api.get(`/api/pdt/stats/subjects-demand`, {
            params: { hkId: id, limit: 10 },
            signal: aborter.signal,
          }),
          api.get(`/api/pdt/stats/faculty-headcount`, {
            params: { hkId: id, activeOnly: 1 },
            signal: aborter.signal,
          }),
        ]);

        const next = {
          core: coreRes.data || null,
          classActions: clsRes.data || { overloaded: [], underfilled: [] },
          payments: payRes.data || {
            phai_thu: 0,
            da_thu: 0,
            ti_le_thu_pct: 0,
            theo_khoa: [],
          },
          enrollByFaculty: enrollRes.data || [],
          teacherLoad: teacherRes.data || { busiest: [], lightest: [] },
          subjectDemand: subjectRes.data || { shortage: [], surplus: [] },
          headcount: headRes.data || { per_faculty: [], totals: {} },
        };

        cacheRef.current.set(id, next);

        startTransition(() => {
          setCore(next.core);
          setClassActions(next.classActions);
          setPayments(next.payments);
          setEnrollByFaculty(next.enrollByFaculty);
          setTeacherLoad(next.teacherLoad);
          setSubjectDemand(next.subjectDemand);
          setHeadcount(next.headcount);
        });
      } catch (e) {
        if (e.name !== "CanceledError" && e.code !== "ERR_CANCELED")
          console.error("Fetch stats error:", e);
      } finally {
        setLoading(false);
      }
      return () => aborter.abort("stats-change-hk");
    },
    [token, api]
  );

  useEffect(() => {
    fetchAll(hkId);
  }, [hkId, fetchAll]);

  /** Modal helpers */
  const openZoom = (title, key) => {
    setZoomTitle(title);
    setZoomKey(key);
    setZoomOpen(true);
  };
  const closeZoom = () => setZoomOpen(false);

  /** Derived datasets */
  const kpiCards = useMemo(() => {
    if (!core) return [];
    return [
      { title: "Số lớp đã mở", value: fmt(core.so_lop_mo) },
      { title: "Tỉ lệ đăng ký", value: fmt(core.ti_le_lap_day_pct) + " %" },
      { title: "SV đã đăng ký", value: fmt(core.so_sv_da_dang_ky) },
      { title: "Xung đột TKB", value: fmt(core.so_xung_dot_tkb) },
      { title: "Đề xuất đang chờ duyệt", value: fmt(core.de_xuat_cho_duyet) },
      {
        title: "Tiến độ thu học phí",
        value: fmt(core?.hoc_phi?.ti_le_thu_pct) + " %",
        sub: `${fmtMoney(core?.hoc_phi?.da_thu)} / ${fmtMoney(
          core?.hoc_phi?.phai_thu
        )}`,
      },
    ];
  }, [core]);

  const paymentsByFaculty = useMemo(() => {
    return (payments?.theo_khoa || []).map((x) => ({
      ten_khoa: x.ten_khoa,
      da_thu: Number(x.da_thu || 0),
    }));
  }, [payments]);

  const enrollChartData = useMemo(() => {
    return (enrollByFaculty || []).map((x) => ({
      ten_khoa: x.ten_khoa,
      so_sv: Number(x.so_sv || 0),
      luot_dk: Number(x.luot_dang_ky || 0),
    }));
  }, [enrollByFaculty]);

  const headcountBars = useMemo(() => {
    return (headcount?.per_faculty || []).map((x) => ({
      ten_khoa: x.ten_khoa,
      sv: Number(x.so_sv || 0),
      gv: Number(x.so_gv || 0),
      mon: Number(x.so_mon || 0),
      sv_da_dk: Number(x.sv_da_dang_ky_hk || 0),
    }));
  }, [headcount]);

  // Animation config (disable if big or user prefers reduced motion)
  const anim = useMemo(
    () => ({
      active: (arr) => !reduceMotion && !isBig(arr),
      duration: 400,
      easing: "ease-out",
    }),
    [reduceMotion]
  );

  /** ===========================
   *  Render
   *  =========================== */
  return (
    <section className="main__body">
      <div className="body__title">
        <p className="body__title-text">THỐNG KÊ</p>
      </div>

      <div className="ml__20 mr_20">
        {/* Top controls */}
        <div className="tk-toolbar">
          <div>
            <label className="tk-label">Chọn học kỳ: </label>
            <select
              className="tk-select"
              value={hkId}
              onChange={(e) => setHkId(e.target.value)}
            >
              <option value="">-- chọn --</option>
              {semesters.map((s) => (
                <option key={s.hoc_ky_id} value={s.hoc_ky_id}>
                  {s.ten_nien_khoa} - {s.ten_hoc_ky} ({s.ma_hoc_ky})
                </option>
              ))}
            </select>
          </div>
          <div className={`tk-status ${loading ? "is-loading" : ""}`}>
            ⏳ {loading ? "Đang tải dữ liệu..." : "Đã sẵn sàng"}
          </div>
        </div>

        {/* KPIs */}
        <div className="tk-grid tk-grid-12 tk-gap-16">
          {kpiCards.map((k, idx) => (
            <div key={idx} className="tk-col-span-2">
              <KPI title={k.title} value={k.value} sub={k.sub} />
            </div>
          ))}
        </div>

        {/* Charts grid */}
        <div className="tk-grid tk-grid-12 tk-gap-16 tk-mt-16">
          {/* 1. Thu học phí theo khoa */}
          <div className="tk-col-span-6">
            <ChartCard
              title="Thu học phí theo khoa"
              onZoom={() =>
                openZoom("Thu học phí theo khoa", "paymentsByFaculty")
              }
            >
              <ResponsiveContainer width="100%" height="100%" debounce={150}>
                <BarChart data={paymentsByFaculty} barCategoryGap="15%">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="ten_khoa" />
                  <YAxis tickFormatter={fmt} />
                  <Tooltip formatter={moneyFmt} />
                  <Legend />
                  <Bar
                    dataKey="da_thu"
                    name="Đã thu"
                    fill={COLORS[0]}
                    isAnimationActive={anim.active(paymentsByFaculty)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          {/* 2. Đăng ký theo khoa (SV & lượt) */}
          <div className="tk-col-span-6">
            <ChartCard
              title="Đăng ký theo khoa (SV duy nhất & lượt)"
              onZoom={() => openZoom("Đăng ký theo khoa", "enroll")}
            >
              <ResponsiveContainer width="100%" height="100%" debounce={150}>
                <BarChart data={enrollChartData} barCategoryGap="15%">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="ten_khoa" />
                  <YAxis tickFormatter={fmt} />
                  <Tooltip />
                  <Legend />
                  <Bar
                    dataKey="so_sv"
                    name="Số SV"
                    fill={COLORS[1]}
                    isAnimationActive={anim.active(enrollChartData)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                  <Bar
                    dataKey="luot_dk"
                    name="Lượt đăng ký"
                    fill={COLORS[2]}
                    isAnimationActive={anim.active(enrollChartData)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          {/* 3. Đầu người theo khoa (SV/GV/Học phần) */}
          <div className="tk-col-span-12">
            <ChartCard
              title="Đầu người theo khoa (SV / GV / Học phần) & SV đã đăng ký"
              onZoom={() => openZoom("Đầu người theo khoa", "headcount")}
            >
              <ResponsiveContainer width="100%" height="100%" debounce={150}>
                <BarChart data={headcountBars} barCategoryGap="12%">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="ten_khoa" />
                  <YAxis tickFormatter={fmt} />
                  <Tooltip />
                  <Legend />
                  <Bar
                    dataKey="sv"
                    name="SV"
                    fill={COLORS[0]}
                    isAnimationActive={anim.active(headcountBars)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                  <Bar
                    dataKey="gv"
                    name="GV"
                    fill={COLORS[1]}
                    isAnimationActive={anim.active(headcountBars)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                  <Bar
                    dataKey="mon"
                    name="Học phần"
                    fill={COLORS[2]}
                    isAnimationActive={anim.active(headcountBars)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                  <Bar
                    dataKey="sv_da_dk"
                    name="SV đã đăng ký"
                    fill={COLORS[3]}
                    isAnimationActive={anim.active(headcountBars)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          {/* 4. Lớp quá tải */}
          <div className="tk-col-span-6">
            <ChartCard
              title="Lớp quá tải (≥95%)"
              onZoom={() => openZoom("Lớp quá tải", "overloaded")}
            >
              <ResponsiveContainer width="100%" height="100%" debounce={150}>
                <BarChart data={classActions.overloaded} barCategoryGap="20%">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="ma_lop" />
                  <YAxis tickFormatter={pctFmt} />
                  <Tooltip formatter={pctFmt} />
                  <Legend />
                  <Bar
                    dataKey="fill_percent"
                    name="% lấp đầy"
                    fill={COLORS[4]}
                    isAnimationActive={anim.active(classActions.overloaded)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          {/* 5. Lớp ít người */}
          <div className="tk-col-span-6">
            <ChartCard
              title="Lớp ít người (≤30%)"
              onZoom={() => openZoom("Lớp ít người", "underfilled")}
            >
              <ResponsiveContainer width="100%" height="100%" debounce={150}>
                <BarChart data={classActions.underfilled} barCategoryGap="20%">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="ma_lop" />
                  <YAxis tickFormatter={pctFmt} />
                  <Tooltip formatter={pctFmt} />
                  <Legend />
                  <Bar
                    dataKey="fill_percent"
                    name="% lấp đầy"
                    fill={COLORS[5]}
                    isAnimationActive={anim.active(classActions.underfilled)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          {/* 6. Nhu cầu môn học: thiếu chỗ */}
          <div className="tk-col-span-6">
            <ChartCard
              title="Lớp học phần thiếu chỗ"
              onZoom={() => openZoom("Lớp học phần thiếu chỗ", "shortage")}
            >
              <ResponsiveContainer width="100%" height="100%" debounce={150}>
                <BarChart data={subjectDemand.shortage} barCategoryGap="18%">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="ma_mon" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar
                    dataKey="thieu"
                    name="Thiếu chỗ"
                    fill={COLORS[0]}
                    isAnimationActive={anim.active(subjectDemand.shortage)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          {/* 7. Nhu cầu Lớp học phần học: dư chỗ */}
          <div className="tk-col-span-6">
            <ChartCard
              title="Lớp học phần dư chỗ"
              onZoom={() => openZoom("Lớp học phần dư chỗ", "surplus")}
            >
              <ResponsiveContainer width="100%" height="100%" debounce={150}>
                <BarChart data={subjectDemand.surplus} barCategoryGap="18%">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="ma_mon" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar
                    dataKey="du"
                    name="Dư chỗ"
                    fill={COLORS[1]}
                    isAnimationActive={anim.active(subjectDemand.surplus)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          {/* 8. Tải giảng viên: bận nhất & nhàn nhất */}
          <div className="tk-col-span-6">
            <ChartCard
              title="Giảng viên bận nhất (theo tổng SV)"
              onZoom={() => openZoom("Giảng viên bận nhất", "busiest")}
            >
              <ResponsiveContainer width="100%" height="100%" debounce={150}>
                <BarChart data={teacherLoad.busiest} barCategoryGap="15%">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="ten_giang_vien" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar
                    dataKey="tong_sv"
                    name="Tổng SV"
                    fill={COLORS[2]}
                    isAnimationActive={anim.active(teacherLoad.busiest)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                  <Bar
                    dataKey="so_lop"
                    name="Số lớp"
                    fill={COLORS[0]}
                    isAnimationActive={anim.active(teacherLoad.busiest)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          <div className="tk-col-span-6">
            <ChartCard
              title="Giảng viên nhàn nhất (theo tổng SV)"
              onZoom={() => openZoom("Giảng viên nhàn nhất", "lightest")}
            >
              <ResponsiveContainer width="100%" height="100%" debounce={150}>
                <BarChart data={teacherLoad.lightest} barCategoryGap="15%">
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="ten_giang_vien" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar
                    dataKey="tong_sv"
                    name="Tổng SV"
                    fill={COLORS[3]}
                    isAnimationActive={anim.active(teacherLoad.lightest)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                  <Bar
                    dataKey="so_lop"
                    name="Số lớp"
                    fill={COLORS[1]}
                    isAnimationActive={anim.active(teacherLoad.lightest)}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                  />
                </BarChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>

          {/* 9. Donut nhanh cho tiến độ thu học phí tổng kỳ */}
          <div className="tk-col-span-12">
            <ChartCard
              title="Tiến độ thu học phí (tổng kỳ)"
              onZoom={() =>
                openZoom("Tiến độ thu học phí (tổng kỳ)", "tuitionDonut")
              }
            >
              <ResponsiveContainer width="100%" height="100%" debounce={150}>
                <PieChart>
                  <Pie
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={90}
                    data={[
                      {
                        name: "Đã thu",
                        value: Number(core?.hoc_phi?.da_thu || 0),
                      },
                      {
                        name: "Chưa thu",
                        value: Math.max(
                          0,
                          Number(core?.hoc_phi?.phai_thu || 0) -
                            Number(core?.hoc_phi?.da_thu || 0)
                        ),
                      },
                    ]}
                    isAnimationActive={anim.active([1, 2])}
                    animationDuration={anim.duration}
                    animationEasing={anim.easing}
                    label
                  >
                    <Cell fill={COLORS[0]} />
                    <Cell fill="#ddd" />
                  </Pie>
                  <Tooltip formatter={moneyFmt} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </ChartCard>
          </div>
        </div>
      </div>

      {/* Zoom Modal */}
      <ChartModal open={zoomOpen} title={zoomTitle} onClose={closeZoom}>
        {zoomKey === "paymentsByFaculty" && (
          <ResponsiveContainer width="100%" height="100%" debounce={150}>
            <BarChart data={paymentsByFaculty} barCategoryGap="12%">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="ten_khoa" />
              <YAxis tickFormatter={fmt} />
              <Tooltip formatter={moneyFmt} />
              <Legend />
              <Bar
                dataKey="da_thu"
                name="Đã thu"
                fill={COLORS[0]}
                isAnimationActive={anim.active(paymentsByFaculty)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
            </BarChart>
          </ResponsiveContainer>
        )}

        {zoomKey === "enroll" && (
          <ResponsiveContainer width="100%" height="100%" debounce={150}>
            <BarChart data={enrollChartData} barCategoryGap="12%">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="ten_khoa" />
              <YAxis tickFormatter={fmt} />
              <Tooltip />
              <Legend />
              <Bar
                dataKey="so_sv"
                name="Số SV"
                fill={COLORS[1]}
                isAnimationActive={anim.active(enrollChartData)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
              <Bar
                dataKey="luot_dk"
                name="Lượt đăng ký"
                fill={COLORS[2]}
                isAnimationActive={anim.active(enrollChartData)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
            </BarChart>
          </ResponsiveContainer>
        )}

        {zoomKey === "headcount" && (
          <ResponsiveContainer width="100%" height="100%" debounce={150}>
            <BarChart data={headcountBars} barCategoryGap="10%">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="ten_khoa" />
              <YAxis tickFormatter={fmt} />
              <Tooltip />
              <Legend />
              <Bar
                dataKey="sv"
                name="SV"
                fill={COLORS[0]}
                isAnimationActive={anim.active(headcountBars)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
              <Bar
                dataKey="gv"
                name="GV"
                fill={COLORS[1]}
                isAnimationActive={anim.active(headcountBars)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
              <Bar
                dataKey="mon"
                name="Học phần"
                fill={COLORS[2]}
                isAnimationActive={anim.active(headcountBars)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
              <Bar
                dataKey="sv_da_dk"
                name="SV đã đăng ký"
                fill={COLORS[3]}
                isAnimationActive={anim.active(headcountBars)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
            </BarChart>
          </ResponsiveContainer>
        )}

        {zoomKey === "overloaded" && (
          <ResponsiveContainer width="100%" height="100%" debounce={150}>
            <BarChart data={classActions.overloaded} barCategoryGap="18%">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="ma_lop" />
              <YAxis tickFormatter={pctFmt} />
              <Tooltip formatter={pctFmt} />
              <Legend />
              <Bar
                dataKey="fill_percent"
                name="% lấp đầy"
                fill={COLORS[4]}
                isAnimationActive={anim.active(classActions.overloaded)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
            </BarChart>
          </ResponsiveContainer>
        )}

        {zoomKey === "underfilled" && (
          <ResponsiveContainer width="100%" height="100%" debounce={150}>
            <BarChart data={classActions.underfilled} barCategoryGap="18%">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="ma_lop" />
              <YAxis tickFormatter={pctFmt} />
              <Tooltip formatter={pctFmt} />
              <Legend />
              <Bar
                dataKey="fill_percent"
                name="% lấp đầy"
                fill={COLORS[5]}
                isAnimationActive={anim.active(classActions.underfilled)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
            </BarChart>
          </ResponsiveContainer>
        )}

        {zoomKey === "shortage" && (
          <ResponsiveContainer width="100%" height="100%" debounce={150}>
            <BarChart data={subjectDemand.shortage} barCategoryGap="16%">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="ma_mon" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar
                dataKey="thieu"
                name="Thiếu chỗ"
                fill={COLORS[0]}
                isAnimationActive={anim.active(subjectDemand.shortage)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
            </BarChart>
          </ResponsiveContainer>
        )}

        {zoomKey === "surplus" && (
          <ResponsiveContainer width="100%" height="100%" debounce={150}>
            <BarChart data={subjectDemand.surplus} barCategoryGap="16%">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="ma_mon" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar
                dataKey="du"
                name="Dư chỗ"
                fill={COLORS[1]}
                isAnimationActive={anim.active(subjectDemand.surplus)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
            </BarChart>
          </ResponsiveContainer>
        )}

        {zoomKey === "busiest" && (
          <ResponsiveContainer width="100%" height="100%" debounce={150}>
            <BarChart data={teacherLoad.busiest} barCategoryGap="12%">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="ten_giang_vien" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar
                dataKey="tong_sv"
                name="Tổng SV"
                fill={COLORS[2]}
                isAnimationActive={anim.active(teacherLoad.busiest)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
              <Bar
                dataKey="so_lop"
                name="Số lớp"
                fill={COLORS[0]}
                isAnimationActive={anim.active(teacherLoad.busiest)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
            </BarChart>
          </ResponsiveContainer>
        )}

        {zoomKey === "lightest" && (
          <ResponsiveContainer width="100%" height="100%" debounce={150}>
            <BarChart data={teacherLoad.lightest} barCategoryGap="12%">
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="ten_giang_vien" />
              <YAxis />
              <Tooltip />
              <Legend />
              <Bar
                dataKey="tong_sv"
                name="Tổng SV"
                fill={COLORS[3]}
                isAnimationActive={anim.active(teacherLoad.lightest)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
              <Bar
                dataKey="so_lop"
                name="Số lớp"
                fill={COLORS[1]}
                isAnimationActive={anim.active(teacherLoad.lightest)}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
              />
            </BarChart>
          </ResponsiveContainer>
        )}

        {zoomKey === "tuitionDonut" && (
          <ResponsiveContainer width="100%" height="100%" debounce={150}>
            <PieChart>
              <Pie
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                innerRadius={80}
                outerRadius={140}
                data={[
                  { name: "Đã thu", value: Number(core?.hoc_phi?.da_thu || 0) },
                  {
                    name: "Chưa thu",
                    value: Math.max(
                      0,
                      Number(core?.hoc_phi?.phai_thu || 0) -
                        Number(core?.hoc_phi?.da_thu || 0)
                    ),
                  },
                ]}
                isAnimationActive={anim.active([1, 2])}
                animationDuration={anim.duration}
                animationEasing={anim.easing}
                label
              >
                <Cell fill={COLORS[0]} />
                <Cell fill="#ddd" />
              </Pie>
              <Tooltip formatter={moneyFmt} />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        )}
      </ChartModal>
    </section>
  );
}
