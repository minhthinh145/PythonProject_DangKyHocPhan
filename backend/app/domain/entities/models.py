from typing import Optional
import datetime
import decimal
import uuid

from sqlalchemy import ARRAY, Boolean, CheckConstraint, Column, Date, DateTime, ForeignKeyConstraint, Index, Integer, Numeric, PrimaryKeyConstraint, String, Table, Text, UniqueConstraint, Uuid, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass


class HeThong(Base):
    __tablename__ = 'he_thong'
    __table_args__ = (
        CheckConstraint('trang_thai_phase >= 1 AND trang_thai_phase <= 5', name='he_thong_trang_thai_phase_check'),
        PrimaryKeyConstraint('id', name='he_thong_pkey')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    ten_phase: Mapped[str] = mapped_column(String(100), nullable=False)
    trang_thai_phase: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('1'))
    ngay_bat_dau: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime)
    ngay_ket_thuc: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime)
    mo_ta: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))


class Khoa(Base):
    __tablename__ = 'khoa'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='khoa_pkey'),
        UniqueConstraint('ma_khoa', name='khoa_ma_khoa_key')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    ma_khoa: Mapped[str] = mapped_column(String(10), nullable=False)
    ten_khoa: Mapped[str] = mapped_column(String(255), nullable=False)
    ngay_thanh_lap: Mapped[Optional[datetime.date]] = mapped_column(Date)
    trang_thai_hoat_dong: Mapped[Optional[bool]] = mapped_column(Boolean, server_default=text('true'))
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    mon_hoc: Mapped[list['MonHoc']] = relationship('MonHoc', back_populates='khoa')
    nganh_hoc: Mapped[list['NganhHoc']] = relationship('NganhHoc', back_populates='khoa')
    users: Mapped[list['Users']] = relationship('Users', secondary='tro_ly_khoa', back_populates='khoa')
    users_: Mapped[list['Users']] = relationship('Users', secondary='truong_khoa', back_populates='khoa_')
    giang_vien: Mapped[list['GiangVien']] = relationship('GiangVien', back_populates='khoa')
    sinh_vien: Mapped[list['SinhVien']] = relationship('SinhVien', back_populates='khoa')


class LichSuXoaLopHocPhan(Base):
    __tablename__ = 'lich_su_xoa_lop_hoc_phan'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='lich_su_xoa_lop_hoc_phan_pkey'),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    lop_hoc_phan_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    ma_lop: Mapped[Optional[str]] = mapped_column(String(50))
    ten_hoc_phan: Mapped[Optional[str]] = mapped_column(Text)
    ten_giang_vien: Mapped[Optional[str]] = mapped_column(Text)
    so_luong_toi_da: Mapped[Optional[int]] = mapped_column(Integer)
    so_luong_hien_tai: Mapped[Optional[int]] = mapped_column(Integer)
    phong_hoc: Mapped[Optional[str]] = mapped_column(Text)
    ngay_hoc: Mapped[Optional[list[str]]] = mapped_column(ARRAY(Text()))
    gio_hoc: Mapped[Optional[str]] = mapped_column(Text)
    ngay_bat_dau: Mapped[Optional[datetime.date]] = mapped_column(Date)
    ngay_ket_thuc: Mapped[Optional[datetime.date]] = mapped_column(Date)
    tong_so_tiet: Mapped[Optional[int]] = mapped_column(Integer)
    dia_diem: Mapped[Optional[str]] = mapped_column(Text)
    nguoi_xoa: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid)
    thoi_gian_xoa: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('now()'))


class NienKhoa(Base):
    __tablename__ = 'nien_khoa'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='nien_khoa_pkey'),
        UniqueConstraint('ten_nien_khoa', name='nien_khoa_ten_nien_khoa_key'),
        Index('idx_nk_ten', 'ten_nien_khoa')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    ten_nien_khoa: Mapped[str] = mapped_column(String(20), nullable=False)
    ngay_bat_dau: Mapped[Optional[datetime.date]] = mapped_column(Date)
    ngay_ket_thuc: Mapped[Optional[datetime.date]] = mapped_column(Date)
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    hoc_ky: Mapped[list['HocKy']] = relationship('HocKy', back_populates='nien_khoa')


class PaymentTransactions(Base):
    __tablename__ = 'payment_transactions'
    __table_args__ = (
        PrimaryKeyConstraint('id', name='payment_transactions_pkey'),
        UniqueConstraint('order_id', name='payment_transactions_order_id_key'),
        Index('idx_pay_hk_status', 'hoc_ky_id', 'status')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    order_id: Mapped[str] = mapped_column(Text, nullable=False)
    sinh_vien_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    hoc_ky_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    amount: Mapped[decimal.Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False, server_default=text("'created'::character varying"))
    pay_url: Mapped[Optional[str]] = mapped_column(Text)
    result_code: Mapped[Optional[str]] = mapped_column(Text)
    message: Mapped[Optional[str]] = mapped_column(Text)
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('now()'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('now()'))


class TaiKhoan(Base):
    __tablename__ = 'tai_khoan'
    __table_args__ = (
        CheckConstraint("loai_tai_khoan::text = ANY (ARRAY['phong_dao_tao'::character varying::text, 'truong_khoa'::character varying::text, 'tro_ly_khoa'::character varying::text, 'sinh_vien'::character varying::text, 'giang_vien'::character varying::text])", name='tai_khoan_loai_tai_khoan_check'),
        PrimaryKeyConstraint('id', name='tai_khoan_pkey'),
        UniqueConstraint('ten_dang_nhap', name='tai_khoan_ten_dang_nhap_key')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    ten_dang_nhap: Mapped[str] = mapped_column(String(50), nullable=False)
    mat_khau: Mapped[str] = mapped_column(String(255), nullable=False)
    loai_tai_khoan: Mapped[str] = mapped_column(String(20), nullable=False)
    trang_thai_hoat_dong: Mapped[Optional[bool]] = mapped_column(Boolean, server_default=text('true'))
    ngay_tao: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    users: Mapped[list['Users']] = relationship('Users', back_populates='tai_khoan')


class HocKy(Base):
    __tablename__ = 'hoc_ky'
    __table_args__ = (
        CheckConstraint('ngay_ket_thuc IS NULL OR ngay_bat_dau IS NULL OR ngay_ket_thuc > ngay_bat_dau', name='hoc_ky_ngay_check'),
        ForeignKeyConstraint(['id_nien_khoa'], ['nien_khoa.id'], ondelete='CASCADE', name='hoc_ky_id_nien_khoa_fkey'),
        PrimaryKeyConstraint('id', name='hoc_ky_pkey'),
        UniqueConstraint('ma_hoc_ky', 'id_nien_khoa', name='unique_hoc_ky_per_nien_khoa'),
        UniqueConstraint('ma_hoc_ky', 'id_nien_khoa', name='hoc_ky_ma_hoc_ky_id_nien_khoa_key'),
        Index('idx_hk_mahk_nk', 'ma_hoc_ky', 'id_nien_khoa'),
        Index('idx_hk_mhk', 'ma_hoc_ky', 'id_nien_khoa'),
        Index('idx_hoc_ky_hien_tai', 'trang_thai_hien_tai'),
        Index('idx_hoc_ky_id_nien_khoa', 'id_nien_khoa')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    ten_hoc_ky: Mapped[str] = mapped_column(String(50), nullable=False)
    ma_hoc_ky: Mapped[str] = mapped_column(String(10), nullable=False)
    id_nien_khoa: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    trang_thai_hien_tai: Mapped[Optional[bool]] = mapped_column(Boolean, server_default=text('false'))
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    ngay_bat_dau: Mapped[Optional[datetime.date]] = mapped_column(Date)
    ngay_ket_thuc: Mapped[Optional[datetime.date]] = mapped_column(Date)

    nien_khoa: Mapped['NienKhoa'] = relationship('NienKhoa', back_populates='hoc_ky')
    hoc_phan: Mapped[list['HocPhan']] = relationship('HocPhan', back_populates='hoc_ky_')
    de_xuat_hoc_phan: Mapped[list['DeXuatHocPhan']] = relationship('DeXuatHocPhan', back_populates='hoc_ky_')
    hoc_phi: Mapped[list['HocPhi']] = relationship('HocPhi', back_populates='hoc_ky_')
    lich_su_dang_ky: Mapped[list['LichSuDangKy']] = relationship('LichSuDangKy', back_populates='hoc_ky')
    lop_hoc_phan: Mapped[list['LopHocPhan']] = relationship('LopHocPhan', back_populates='hoc_ky')


class MonHoc(Base):
    __tablename__ = 'mon_hoc'
    __table_args__ = (
        CheckConstraint("loai_mon::text = ANY (ARRAY['co_so'::character varying::text, 'chuyen_nganh'::character varying::text, 'tu_chon'::character varying::text, 'thuc_tap'::character varying::text, 'do_an'::character varying::text])", name='mon_hoc_loai_mon_check'),
        CheckConstraint('so_tin_chi > 0', name='mon_hoc_so_tin_chi_check'),
        ForeignKeyConstraint(['khoa_id'], ['khoa.id'], ondelete='CASCADE', name='mon_hoc_khoa_id_fkey'),
        PrimaryKeyConstraint('id', name='mon_hoc_pkey'),
        UniqueConstraint('ma_mon', name='mon_hoc_ma_mon_key'),
        Index('idx_mh_khoa', 'khoa_id'),
        Index('idx_mon_hoc_khoa_id', 'khoa_id'),
        Index('idx_mon_hoc_ma_mon', 'ma_mon')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    ma_mon: Mapped[str] = mapped_column(String(20), nullable=False)
    ten_mon: Mapped[str] = mapped_column(String(255), nullable=False)
    so_tin_chi: Mapped[int] = mapped_column(Integer, nullable=False)
    khoa_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    loai_mon: Mapped[Optional[str]] = mapped_column(String(50), server_default=text("'chuyen_nganh'::character varying"))
    la_mon_chung: Mapped[Optional[bool]] = mapped_column(Boolean, server_default=text('false'))
    thu_tu_hoc: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('1'))
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    khoa: Mapped['Khoa'] = relationship('Khoa', back_populates='mon_hoc')
    hoc_phan: Mapped[list['HocPhan']] = relationship('HocPhan', back_populates='mon_hoc')
    mon_hoc_nganh: Mapped[list['MonHocNganh']] = relationship('MonHocNganh', back_populates='mon_hoc')
    mon_tien_quyet: Mapped[list['MonTienQuyet']] = relationship('MonTienQuyet', foreign_keys='[MonTienQuyet.mon_hoc_id]', back_populates='mon_hoc')
    mon_tien_quyet_: Mapped[list['MonTienQuyet']] = relationship('MonTienQuyet', foreign_keys='[MonTienQuyet.mon_tien_quyet_id]', back_populates='mon_tien_quyet')
    de_xuat_hoc_phan: Mapped[list['DeXuatHocPhan']] = relationship('DeXuatHocPhan', back_populates='mon_hoc')


class NganhHoc(Base):
    __tablename__ = 'nganh_hoc'
    __table_args__ = (
        ForeignKeyConstraint(['khoa_id'], ['khoa.id'], ondelete='CASCADE', name='nganh_hoc_khoa_id_fkey'),
        PrimaryKeyConstraint('id', name='nganh_hoc_pkey'),
        UniqueConstraint('ma_nganh', name='nganh_hoc_ma_nganh_key')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    ma_nganh: Mapped[str] = mapped_column(String(20), nullable=False)
    ten_nganh: Mapped[str] = mapped_column(String(255), nullable=False)
    khoa_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    khoa: Mapped['Khoa'] = relationship('Khoa', back_populates='nganh_hoc')
    mon_hoc_nganh: Mapped[list['MonHocNganh']] = relationship('MonHocNganh', back_populates='nganh')
    sinh_vien: Mapped[list['SinhVien']] = relationship('SinhVien', back_populates='nganh')


class Users(Base):
    __tablename__ = 'users'
    __table_args__ = (
        ForeignKeyConstraint(['tai_khoan_id'], ['tai_khoan.id'], ondelete='CASCADE', name='users_tai_khoan_id_fkey'),
        PrimaryKeyConstraint('id', name='users_pkey'),
        Index('idx_users_tai_khoan_id', 'tai_khoan_id')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    ho_ten: Mapped[str] = mapped_column(String(255), nullable=False)
    ma_nhan_vien: Mapped[Optional[str]] = mapped_column(String(20))
    tai_khoan_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid)
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    tai_khoan: Mapped[Optional['TaiKhoan']] = relationship('TaiKhoan', back_populates='users')
    khoa: Mapped[list['Khoa']] = relationship('Khoa', secondary='tro_ly_khoa', back_populates='users')
    khoa_: Mapped[list['Khoa']] = relationship('Khoa', secondary='truong_khoa', back_populates='users_')


class GiangVien(Users):
    __tablename__ = 'giang_vien'
    __table_args__ = (
        ForeignKeyConstraint(['id'], ['users.id'], ondelete='CASCADE', name='giang_vien_id_fkey'),
        ForeignKeyConstraint(['khoa_id'], ['khoa.id'], ondelete='CASCADE', name='giang_vien_khoa_id_fkey'),
        PrimaryKeyConstraint('id', name='giang_vien_pkey'),
        Index('idx_giang_vien_khoa_id', 'khoa_id'),
        Index('idx_gv_khoa', 'khoa_id')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    khoa_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    chuyen_mon: Mapped[Optional[str]] = mapped_column(Text)
    trinh_do: Mapped[Optional[str]] = mapped_column(String(50))
    kinh_nghiem_giang_day: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('0'))

    khoa: Mapped['Khoa'] = relationship('Khoa', back_populates='giang_vien')
    de_xuat_hoc_phan: Mapped[list['DeXuatHocPhan']] = relationship('DeXuatHocPhan', back_populates='giang_vien')
    lop_hoc_phan: Mapped[list['LopHocPhan']] = relationship('LopHocPhan', back_populates='giang_vien')


class HocPhan(Base):
    __tablename__ = 'hoc_phan'
    __table_args__ = (
        CheckConstraint('so_lop > 0', name='hoc_phan_so_lop_check'),
        ForeignKeyConstraint(['id_hoc_ky'], ['hoc_ky.id'], ondelete='CASCADE', name='hoc_phan_id_hoc_ky_fkey'),
        ForeignKeyConstraint(['mon_hoc_id'], ['mon_hoc.id'], ondelete='CASCADE', name='hoc_phan_mon_hoc_id_fkey'),
        PrimaryKeyConstraint('id', name='hoc_phan_pkey'),
        Index('idx_hoc_phan_hoc_ky_nam', 'hoc_ky', 'nam_hoc'),
        Index('idx_hoc_phan_id_hoc_ky', 'id_hoc_ky'),
        Index('idx_hoc_phan_mon_hoc_id', 'mon_hoc_id'),
        Index('idx_hp_hk', 'id_hoc_ky')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    mon_hoc_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    ten_hoc_phan: Mapped[str] = mapped_column(String(255), nullable=False)
    id_hoc_ky: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    so_lop: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('1'))
    trang_thai_mo: Mapped[Optional[bool]] = mapped_column(Boolean, server_default=text('false'))
    hoc_ky: Mapped[Optional[str]] = mapped_column(String(10))
    nam_hoc: Mapped[Optional[str]] = mapped_column(String(20))
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    hoc_ky_: Mapped['HocKy'] = relationship('HocKy', back_populates='hoc_phan')
    mon_hoc: Mapped['MonHoc'] = relationship('MonHoc', back_populates='hoc_phan')
    ghi_danh: Mapped[list['GhiDanh']] = relationship('GhiDanh', back_populates='hoc_phan')
    lop_hoc_phan: Mapped[list['LopHocPhan']] = relationship('LopHocPhan', back_populates='hoc_phan')


class MonHocNganh(Base):
    __tablename__ = 'mon_hoc_nganh'
    __table_args__ = (
        ForeignKeyConstraint(['mon_hoc_id'], ['mon_hoc.id'], ondelete='CASCADE', name='mon_hoc_nganh_mon_hoc_id_fkey'),
        ForeignKeyConstraint(['nganh_id'], ['nganh_hoc.id'], ondelete='CASCADE', name='mon_hoc_nganh_nganh_id_fkey'),
        PrimaryKeyConstraint('id', name='mon_hoc_nganh_pkey'),
        UniqueConstraint('mon_hoc_id', 'nganh_id', name='mon_hoc_nganh_mon_hoc_id_nganh_id_key')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    mon_hoc_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    nganh_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)

    mon_hoc: Mapped['MonHoc'] = relationship('MonHoc', back_populates='mon_hoc_nganh')
    nganh: Mapped['NganhHoc'] = relationship('NganhHoc', back_populates='mon_hoc_nganh')


class MonTienQuyet(Base):
    __tablename__ = 'mon_tien_quyet'
    __table_args__ = (
        CheckConstraint('mon_hoc_id <> mon_tien_quyet_id', name='mon_tien_quyet_check'),
        ForeignKeyConstraint(['mon_hoc_id'], ['mon_hoc.id'], ondelete='CASCADE', name='mon_tien_quyet_mon_hoc_id_fkey'),
        ForeignKeyConstraint(['mon_tien_quyet_id'], ['mon_hoc.id'], ondelete='CASCADE', name='mon_tien_quyet_mon_tien_quyet_id_fkey'),
        PrimaryKeyConstraint('id', name='mon_tien_quyet_pkey'),
        UniqueConstraint('mon_hoc_id', 'mon_tien_quyet_id', name='mon_tien_quyet_mon_hoc_id_mon_tien_quyet_id_key')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    mon_hoc_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    mon_tien_quyet_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    bat_buoc: Mapped[Optional[bool]] = mapped_column(Boolean, server_default=text('true'))
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    mon_hoc: Mapped['MonHoc'] = relationship('MonHoc', foreign_keys=[mon_hoc_id], back_populates='mon_tien_quyet')
    mon_tien_quyet: Mapped['MonHoc'] = relationship('MonHoc', foreign_keys=[mon_tien_quyet_id], back_populates='mon_tien_quyet_')


class PhongDaoTao(Users):
    __tablename__ = 'phong_dao_tao'
    __table_args__ = (
        ForeignKeyConstraint(['id'], ['users.id'], ondelete='CASCADE', name='phong_dao_tao_id_fkey'),
        PrimaryKeyConstraint('id', name='phong_dao_tao_pkey')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    chuc_vu: Mapped[Optional[str]] = mapped_column(String(100))


class SinhVien(Users):
    __tablename__ = 'sinh_vien'
    __table_args__ = (
        ForeignKeyConstraint(['id'], ['users.id'], ondelete='CASCADE', name='sinh_vien_id_fkey'),
        ForeignKeyConstraint(['khoa_id'], ['khoa.id'], ondelete='CASCADE', name='sinh_vien_khoa_id_fkey'),
        ForeignKeyConstraint(['nganh_id'], ['nganh_hoc.id'], ondelete='SET NULL', name='sinh_vien_nganh_id_fkey'),
        PrimaryKeyConstraint('id', name='sinh_vien_pkey'),
        UniqueConstraint('ma_so_sinh_vien', name='sinh_vien_ma_so_sinh_vien_key'),
        Index('idx_sinh_vien_khoa_id', 'khoa_id'),
        Index('idx_sinh_vien_ma_so', 'ma_so_sinh_vien'),
        Index('idx_sv_khoa', 'khoa_id')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    ma_so_sinh_vien: Mapped[str] = mapped_column(String(20), nullable=False)
    khoa_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    lop: Mapped[Optional[str]] = mapped_column(String(50))
    khoa_hoc: Mapped[Optional[str]] = mapped_column(String(10))
    ngay_nhap_hoc: Mapped[Optional[datetime.date]] = mapped_column(Date)
    nganh_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid)

    khoa: Mapped['Khoa'] = relationship('Khoa', back_populates='sinh_vien')
    nganh: Mapped[Optional['NganhHoc']] = relationship('NganhHoc', back_populates='sinh_vien')
    ghi_danh: Mapped[list['GhiDanh']] = relationship('GhiDanh', back_populates='sinh_vien')
    hoc_phi: Mapped[list['HocPhi']] = relationship('HocPhi', back_populates='sinh_vien')
    lich_su_dang_ky: Mapped[list['LichSuDangKy']] = relationship('LichSuDangKy', back_populates='sinh_vien')
    lich_su_dang_ky_old: Mapped[list['LichSuDangKyOld']] = relationship('LichSuDangKyOld', back_populates='sinh_vien')
    thoi_khoa_bieu: Mapped[list['ThoiKhoaBieu']] = relationship('ThoiKhoaBieu', back_populates='sinh_vien')
    dang_ky_hoc_phan: Mapped[list['DangKyHocPhan']] = relationship('DangKyHocPhan', back_populates='sinh_vien')


t_tro_ly_khoa = Table(
    'tro_ly_khoa', Base.metadata,
    Column('id', Uuid, primary_key=True),
    Column('khoa_id', Uuid, nullable=False),
    ForeignKeyConstraint(['id'], ['users.id'], ondelete='CASCADE', name='tro_ly_khoa_id_fkey'),
    ForeignKeyConstraint(['khoa_id'], ['khoa.id'], ondelete='CASCADE', name='tro_ly_khoa_khoa_id_fkey'),
    PrimaryKeyConstraint('id', name='tro_ly_khoa_pkey')
)


t_truong_khoa = Table(
    'truong_khoa', Base.metadata,
    Column('id', Uuid, primary_key=True),
    Column('khoa_id', Uuid, nullable=False),
    ForeignKeyConstraint(['id'], ['users.id'], ondelete='CASCADE', name='truong_khoa_id_fkey'),
    ForeignKeyConstraint(['khoa_id'], ['khoa.id'], ondelete='CASCADE', name='truong_khoa_khoa_id_fkey'),
    PrimaryKeyConstraint('id', name='truong_khoa_pkey'),
    UniqueConstraint('khoa_id', name='truong_khoa_khoa_id_key')
)


class DeXuatHocPhan(Base):
    __tablename__ = 'de_xuat_hoc_phan'
    __table_args__ = (
        CheckConstraint('so_luong_lop > 0', name='de_xuat_hoc_phan_so_luong_lop_check'),
        CheckConstraint("trang_thai::text = ANY (ARRAY['cho_duyet'::character varying::text, 'truong_khoa_duyet'::character varying::text, 'pdt_duyet'::character varying::text, 'tu_choi'::character varying::text])", name='de_xuat_hoc_phan_trang_thai_check'),
        ForeignKeyConstraint(['giang_vien_id'], ['giang_vien.id'], ondelete='SET NULL', name='de_xuat_hoc_phan_giang_vien_id_fkey'),
        ForeignKeyConstraint(['id_hoc_ky'], ['hoc_ky.id'], ondelete='CASCADE', name='de_xuat_hoc_phan_id_hoc_ky_fkey'),
        ForeignKeyConstraint(['mon_hoc_id'], ['mon_hoc.id'], ondelete='CASCADE', name='de_xuat_hoc_phan_mon_hoc_id_fkey'),
        ForeignKeyConstraint(['tro_ly_khoa_id'], ['tro_ly_khoa.id'], ondelete='CASCADE', name='de_xuat_hoc_phan_tro_ly_khoa_id_fkey'),
        ForeignKeyConstraint(['truong_khoa_id'], ['truong_khoa.id'], ondelete='CASCADE', name='de_xuat_hoc_phan_truong_khoa_id_fkey'),
        PrimaryKeyConstraint('id', name='de_xuat_hoc_phan_pkey'),
        Index('idx_de_xuat_hoc_phan_id_hoc_ky', 'id_hoc_ky')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    mon_hoc_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    tro_ly_khoa_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    id_hoc_ky: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    truong_khoa_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid)
    so_luong_lop: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('1'))
    giang_vien_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid)
    trang_thai: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'cho_duyet'::character varying"))
    ngay_tao: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    ngay_duyet: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime)
    hoc_ky: Mapped[Optional[str]] = mapped_column(String(10))
    nam_hoc: Mapped[Optional[str]] = mapped_column(String(20))

    giang_vien: Mapped[Optional['GiangVien']] = relationship('GiangVien', back_populates='de_xuat_hoc_phan')
    hoc_ky_: Mapped['HocKy'] = relationship('HocKy', back_populates='de_xuat_hoc_phan')
    mon_hoc: Mapped['MonHoc'] = relationship('MonHoc', back_populates='de_xuat_hoc_phan')


class GhiDanh(Base):
    __tablename__ = 'ghi_danh'
    __table_args__ = (
        CheckConstraint("trang_thai::text = ANY (ARRAY['da_ghi_danh'::character varying::text, 'da_huy'::character varying::text])", name='ghi_danh_trang_thai_check'),
        ForeignKeyConstraint(['hoc_phan_id'], ['hoc_phan.id'], ondelete='CASCADE', name='ghi_danh_hoc_phan_id_fkey'),
        ForeignKeyConstraint(['sinh_vien_id'], ['sinh_vien.id'], ondelete='CASCADE', name='ghi_danh_sinh_vien_id_fkey'),
        PrimaryKeyConstraint('id', name='ghi_danh_pkey'),
        UniqueConstraint('sinh_vien_id', 'hoc_phan_id', name='ghi_danh_sinh_vien_id_hoc_phan_id_key'),
        Index('idx_ghi_danh_sinh_vien_id', 'sinh_vien_id')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    sinh_vien_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    hoc_phan_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    ngay_ghi_danh: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    trang_thai: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'da_ghi_danh'::character varying"))

    hoc_phan: Mapped['HocPhan'] = relationship('HocPhan', back_populates='ghi_danh')
    sinh_vien: Mapped['SinhVien'] = relationship('SinhVien', back_populates='ghi_danh')


class HocPhi(Base):
    __tablename__ = 'hoc_phi'
    __table_args__ = (
        CheckConstraint("trang_thai_thanh_toan::text = ANY (ARRAY['chua_thanh_toan'::character varying::text, 'da_thanh_toan'::character varying::text, 'thanh_toan_mot_phan'::character varying::text])", name='hoc_phi_trang_thai_thanh_toan_check'),
        ForeignKeyConstraint(['hoc_ky_id'], ['hoc_ky.id'], name='hoc_phi_hoc_ky_id_fkey'),
        ForeignKeyConstraint(['sinh_vien_id'], ['sinh_vien.id'], ondelete='CASCADE', name='hoc_phi_sinh_vien_id_fkey'),
        PrimaryKeyConstraint('id', name='hoc_phi_pkey'),
        UniqueConstraint('sinh_vien_id', 'hoc_ky', 'nam_hoc', name='hoc_phi_sinh_vien_id_hoc_ky_nam_hoc_key')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    sinh_vien_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    hoc_ky: Mapped[str] = mapped_column(String(10), nullable=False)
    nam_hoc: Mapped[str] = mapped_column(String(20), nullable=False)
    tong_hoc_phi: Mapped[Optional[decimal.Decimal]] = mapped_column(Numeric(15, 2), server_default=text('0'))
    trang_thai_thanh_toan: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'chua_thanh_toan'::character varying"))
    ngay_tinh_toan: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    ngay_thanh_toan: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime)
    phi_moi_tin_chi: Mapped[Optional[decimal.Decimal]] = mapped_column(Numeric(10, 2), server_default=text('700000'))
    hoc_ky_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid)

    hoc_ky_: Mapped[Optional['HocKy']] = relationship('HocKy', back_populates='hoc_phi')
    sinh_vien: Mapped['SinhVien'] = relationship('SinhVien', back_populates='hoc_phi')
    chi_tiet_hoc_phi: Mapped[list['ChiTietHocPhi']] = relationship('ChiTietHocPhi', back_populates='hoc_phi')


class LichSuDangKy(Base):
    __tablename__ = 'lich_su_dang_ky'
    __table_args__ = (
        ForeignKeyConstraint(['id_hoc_ky'], ['hoc_ky.id'], ondelete='CASCADE', name='lich_su_dang_ky_id_hoc_ky_fkey'),
        ForeignKeyConstraint(['sinh_vien_id'], ['sinh_vien.id'], ondelete='CASCADE', name='lich_su_dang_ky_sinh_vien_id_fkey1'),
        PrimaryKeyConstraint('id', name='lich_su_dang_ky_pkey1'),
        UniqueConstraint('sinh_vien_id', 'id_hoc_ky', name='lich_su_dang_ky_sinh_vien_id_id_hoc_ky_key')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    sinh_vien_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    id_hoc_ky: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    ngay_tao: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    hoc_ky: Mapped['HocKy'] = relationship('HocKy', back_populates='lich_su_dang_ky')
    sinh_vien: Mapped['SinhVien'] = relationship('SinhVien', back_populates='lich_su_dang_ky')


class LichSuDangKyOld(Base):
    __tablename__ = 'lich_su_dang_ky_old'
    __table_args__ = (
        CheckConstraint('hoc_ky = ANY (ARRAY[1, 2, 3])', name='lich_su_dang_ky_hoc_ky_check'),
        ForeignKeyConstraint(['sinh_vien_id'], ['sinh_vien.id'], ondelete='CASCADE', name='lich_su_dang_ky_sinh_vien_id_fkey'),
        PrimaryKeyConstraint('id', name='lich_su_dang_ky_pkey'),
        UniqueConstraint('sinh_vien_id', 'nam_hoc', 'hoc_ky', name='lich_su_dang_ky_sinh_vien_id_nam_hoc_hoc_ky_key')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    sinh_vien_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    nam_hoc: Mapped[str] = mapped_column(String(20), nullable=False)
    hoc_ky: Mapped[int] = mapped_column(Integer, nullable=False)
    ngay_tao: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    sinh_vien: Mapped['SinhVien'] = relationship('SinhVien', back_populates='lich_su_dang_ky_old')
    chi_tiet_lich_su_dang_ky: Mapped[list['ChiTietLichSuDangKy']] = relationship('ChiTietLichSuDangKy', back_populates='lich_su_dang_ky')


class LopHocPhan(Base):
    __tablename__ = 'lop_hoc_phan'
    __table_args__ = (
        CheckConstraint('so_luong_hien_tai <= so_luong_toi_da', name='lop_hoc_phan_check'),
        CheckConstraint('so_luong_hien_tai >= 0', name='lop_hoc_phan_so_luong_hien_tai_check'),
        CheckConstraint('so_luong_toi_da > 0', name='lop_hoc_phan_so_luong_toi_da_check'),
        CheckConstraint('so_tiet_moi_buoi > 0', name='lop_hoc_phan_so_tiet_moi_buoi_check'),
        CheckConstraint('tiet_bat_dau >= 1 AND tiet_bat_dau <= 15', name='lop_hoc_phan_tiet_bat_dau_check'),
        CheckConstraint('tiet_ket_thuc > tiet_bat_dau', name='lop_hoc_phan_check1'),
        CheckConstraint('tiet_ket_thuc >= 1 AND tiet_ket_thuc <= 15', name='lop_hoc_phan_tiet_ket_thuc_check'),
        CheckConstraint('tong_so_tiet > 0', name='lop_hoc_phan_tong_so_tiet_check'),
        ForeignKeyConstraint(['giang_vien_id'], ['giang_vien.id'], ondelete='SET NULL', name='lop_hoc_phan_giang_vien_id_fkey'),
        ForeignKeyConstraint(['hoc_ky_id'], ['hoc_ky.id'], name='lop_hoc_phan_hoc_ky_id_fkey'),
        ForeignKeyConstraint(['hoc_phan_id'], ['hoc_phan.id'], ondelete='CASCADE', name='lop_hoc_phan_hoc_phan_id_fkey'),
        PrimaryKeyConstraint('id', name='lop_hoc_phan_pkey'),
        Index('idx_lhp_hk', 'hoc_ky_id'),
        Index('idx_lhp_hoc_phan_id', 'hoc_phan_id'),
        Index('idx_lhp_hp', 'hoc_phan_id'),
        Index('idx_lop_hoc_phan_giang_vien_id', 'giang_vien_id'),
        Index('idx_lop_hoc_phan_hoc_phan_id', 'hoc_phan_id')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    hoc_phan_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    ma_lop: Mapped[str] = mapped_column(String(20), nullable=False)
    giang_vien_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid)
    so_luong_toi_da: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('50'))
    so_luong_hien_tai: Mapped[Optional[int]] = mapped_column(Integer, server_default=text('0'))
    phong_hoc: Mapped[Optional[str]] = mapped_column(String(20))
    ngay_hoc: Mapped[Optional[list[str]]] = mapped_column(ARRAY(Text()))
    tiet_bat_dau: Mapped[Optional[int]] = mapped_column(Integer)
    tiet_ket_thuc: Mapped[Optional[int]] = mapped_column(Integer)
    gio_hoc: Mapped[Optional[str]] = mapped_column(String(50))
    tong_so_tiet: Mapped[Optional[int]] = mapped_column(Integer)
    so_tiet_moi_buoi: Mapped[Optional[int]] = mapped_column(Integer)
    ngay_bat_dau: Mapped[Optional[datetime.date]] = mapped_column(Date)
    ngay_ket_thuc: Mapped[Optional[datetime.date]] = mapped_column(Date)
    created_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    hoc_ky_id: Mapped[Optional[uuid.UUID]] = mapped_column(Uuid)

    giang_vien: Mapped[Optional['GiangVien']] = relationship('GiangVien', back_populates='lop_hoc_phan')
    hoc_ky: Mapped[Optional['HocKy']] = relationship('HocKy', back_populates='lop_hoc_phan')
    hoc_phan: Mapped['HocPhan'] = relationship('HocPhan', back_populates='lop_hoc_phan')
    chi_tiet_hoc_phi: Mapped[list['ChiTietHocPhi']] = relationship('ChiTietHocPhi', back_populates='lop_hoc_phan')
    chi_tiet_thoi_khoa_bieu: Mapped[list['ChiTietThoiKhoaBieu']] = relationship('ChiTietThoiKhoaBieu', back_populates='lop_hoc_phan')
    dang_ky_hoc_phan: Mapped[list['DangKyHocPhan']] = relationship('DangKyHocPhan', back_populates='lop_hoc_phan')
    lich_day_lop_hoc_phan: Mapped[list['LichDayLopHocPhan']] = relationship('LichDayLopHocPhan', back_populates='lop_hoc_phan')


class ThoiKhoaBieu(Base):
    __tablename__ = 'thoi_khoa_bieu'
    __table_args__ = (
        ForeignKeyConstraint(['sinh_vien_id'], ['sinh_vien.id'], ondelete='CASCADE', name='thoi_khoa_bieu_sinh_vien_id_fkey'),
        PrimaryKeyConstraint('id', name='thoi_khoa_bieu_pkey'),
        UniqueConstraint('sinh_vien_id', 'hoc_ky', 'nam_hoc', name='thoi_khoa_bieu_sinh_vien_id_hoc_ky_nam_hoc_key')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    sinh_vien_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    hoc_ky: Mapped[str] = mapped_column(String(10), nullable=False)
    nam_hoc: Mapped[str] = mapped_column(String(20), nullable=False)
    ngay_tao: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    sinh_vien: Mapped['SinhVien'] = relationship('SinhVien', back_populates='thoi_khoa_bieu')
    chi_tiet_thoi_khoa_bieu: Mapped[list['ChiTietThoiKhoaBieu']] = relationship('ChiTietThoiKhoaBieu', back_populates='thoi_khoa_bieu')


class ChiTietHocPhi(Base):
    __tablename__ = 'chi_tiet_hoc_phi'
    __table_args__ = (
        ForeignKeyConstraint(['hoc_phi_id'], ['hoc_phi.id'], ondelete='CASCADE', name='chi_tiet_hoc_phi_hoc_phi_id_fkey'),
        ForeignKeyConstraint(['lop_hoc_phan_id'], ['lop_hoc_phan.id'], ondelete='CASCADE', name='chi_tiet_hoc_phi_lop_hoc_phan_id_fkey'),
        PrimaryKeyConstraint('id', name='chi_tiet_hoc_phi_pkey'),
        UniqueConstraint('hoc_phi_id', 'lop_hoc_phan_id', name='chi_tiet_hoc_phi_hoc_phi_id_lop_hoc_phan_id_key')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    hoc_phi_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    lop_hoc_phan_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    so_tin_chi: Mapped[int] = mapped_column(Integer, nullable=False)
    phi_tin_chi: Mapped[decimal.Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    thanh_tien: Mapped[decimal.Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    hoc_phi: Mapped['HocPhi'] = relationship('HocPhi', back_populates='chi_tiet_hoc_phi')
    lop_hoc_phan: Mapped['LopHocPhan'] = relationship('LopHocPhan', back_populates='chi_tiet_hoc_phi')


class ChiTietThoiKhoaBieu(Base):
    __tablename__ = 'chi_tiet_thoi_khoa_bieu'
    __table_args__ = (
        ForeignKeyConstraint(['lop_hoc_phan_id'], ['lop_hoc_phan.id'], ondelete='CASCADE', name='chi_tiet_thoi_khoa_bieu_lop_hoc_phan_id_fkey'),
        ForeignKeyConstraint(['thoi_khoa_bieu_id'], ['thoi_khoa_bieu.id'], ondelete='CASCADE', name='chi_tiet_thoi_khoa_bieu_thoi_khoa_bieu_id_fkey'),
        PrimaryKeyConstraint('id', name='chi_tiet_thoi_khoa_bieu_pkey'),
        UniqueConstraint('thoi_khoa_bieu_id', 'lop_hoc_phan_id', name='chi_tiet_thoi_khoa_bieu_thoi_khoa_bieu_id_lop_hoc_phan_id_key')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    thoi_khoa_bieu_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    lop_hoc_phan_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)

    lop_hoc_phan: Mapped['LopHocPhan'] = relationship('LopHocPhan', back_populates='chi_tiet_thoi_khoa_bieu')
    thoi_khoa_bieu: Mapped['ThoiKhoaBieu'] = relationship('ThoiKhoaBieu', back_populates='chi_tiet_thoi_khoa_bieu')


class DangKyHocPhan(Base):
    __tablename__ = 'dang_ky_hoc_phan'
    __table_args__ = (
        CheckConstraint("trang_thai::text = ANY (ARRAY['da_dang_ky'::character varying::text, 'da_huy'::character varying::text])", name='dang_ky_hoc_phan_trang_thai_check'),
        ForeignKeyConstraint(['lop_hoc_phan_id'], ['lop_hoc_phan.id'], ondelete='CASCADE', name='dang_ky_hoc_phan_lop_hoc_phan_id_fkey'),
        ForeignKeyConstraint(['sinh_vien_id'], ['sinh_vien.id'], ondelete='CASCADE', name='dang_ky_hoc_phan_sinh_vien_id_fkey'),
        PrimaryKeyConstraint('id', name='dang_ky_hoc_phan_pkey'),
        UniqueConstraint('sinh_vien_id', 'lop_hoc_phan_id', name='dang_ky_hoc_phan_sinh_vien_id_lop_hoc_phan_id_key'),
        Index('idx_dang_ky_lop_hoc_phan_id', 'lop_hoc_phan_id'),
        Index('idx_dang_ky_sinh_vien_id', 'sinh_vien_id'),
        Index('idx_dkhp_lhp', 'lop_hoc_phan_id', 'trang_thai'),
        Index('idx_dkhp_lhp_trangthai', 'lop_hoc_phan_id', 'trang_thai')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    sinh_vien_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    lop_hoc_phan_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    ngay_dang_ky: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))
    trang_thai: Mapped[Optional[str]] = mapped_column(String(20), server_default=text("'da_dang_ky'::character varying"))
    co_xung_dot: Mapped[Optional[bool]] = mapped_column(Boolean, server_default=text('false'))

    lop_hoc_phan: Mapped['LopHocPhan'] = relationship('LopHocPhan', back_populates='dang_ky_hoc_phan')
    sinh_vien: Mapped['SinhVien'] = relationship('SinhVien', back_populates='dang_ky_hoc_phan')
    chi_tiet_lich_su_dang_ky: Mapped[list['ChiTietLichSuDangKy']] = relationship('ChiTietLichSuDangKy', back_populates='dang_ky_hoc_phan')


class LichDayLopHocPhan(Base):
    __tablename__ = 'lich_day_lop_hoc_phan'
    __table_args__ = (
        CheckConstraint('thu >= 2 AND thu <= 8', name='lich_day_lop_hoc_phan_thu_check'),
        CheckConstraint('tiet_bat_dau >= 1 AND tiet_bat_dau <= 15', name='lich_day_lop_hoc_phan_tiet_bat_dau_check'),
        CheckConstraint('tiet_ket_thuc >= 1 AND tiet_ket_thuc <= 15', name='lich_day_lop_hoc_phan_tiet_ket_thuc_check'),
        ForeignKeyConstraint(['lop_hoc_phan_id'], ['lop_hoc_phan.id'], ondelete='CASCADE', name='lich_day_lop_hoc_phan_lop_hoc_phan_id_fkey'),
        PrimaryKeyConstraint('id', name='lich_day_lop_hoc_phan_pkey'),
        UniqueConstraint('lop_hoc_phan_id', 'ngay_hoc', name='lich_day_lop_hoc_phan_lop_hoc_phan_id_ngay_hoc_key'),
        Index('idx_lich_day_lhp_lhp_id', 'lop_hoc_phan_id'),
        Index('idx_lich_day_lhp_ngay_hoc', 'ngay_hoc')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    lop_hoc_phan_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    ngay_hoc: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    tiet_bat_dau: Mapped[int] = mapped_column(Integer, nullable=False)
    tiet_ket_thuc: Mapped[int] = mapped_column(Integer, nullable=False)
    thu: Mapped[Optional[int]] = mapped_column(Integer)
    phong_hoc: Mapped[Optional[str]] = mapped_column(String(20))

    lop_hoc_phan: Mapped['LopHocPhan'] = relationship('LopHocPhan', back_populates='lich_day_lop_hoc_phan')


class ChiTietLichSuDangKy(Base):
    __tablename__ = 'chi_tiet_lich_su_dang_ky'
    __table_args__ = (
        CheckConstraint("hanh_dong::text = ANY (ARRAY['dang_ky'::character varying::text, 'huy_dang_ky'::character varying::text])", name='chi_tiet_lich_su_dang_ky_hanh_dong_check'),
        ForeignKeyConstraint(['dang_ky_hoc_phan_id'], ['dang_ky_hoc_phan.id'], ondelete='CASCADE', name='chi_tiet_lich_su_dang_ky_dang_ky_hoc_phan_id_fkey'),
        ForeignKeyConstraint(['lich_su_dang_ky_id'], ['lich_su_dang_ky_old.id'], ondelete='CASCADE', name='chi_tiet_lich_su_dang_ky_lich_su_dang_ky_id_fkey'),
        PrimaryKeyConstraint('id', name='chi_tiet_lich_su_dang_ky_pkey')
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, server_default=text('uuid_generate_v4()'))
    lich_su_dang_ky_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    dang_ky_hoc_phan_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)
    hanh_dong: Mapped[str] = mapped_column(String(20), nullable=False)
    thoi_gian: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime, server_default=text('CURRENT_TIMESTAMP'))

    dang_ky_hoc_phan: Mapped['DangKyHocPhan'] = relationship('DangKyHocPhan', back_populates='chi_tiet_lich_su_dang_ky')
    lich_su_dang_ky: Mapped['LichSuDangKyOld'] = relationship('LichSuDangKyOld', back_populates='chi_tiet_lich_su_dang_ky')
