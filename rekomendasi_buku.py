# Pustaka bawaan python dan pustaka pendukung antarmuka web
import base64
from concurrent.futures import ThreadPoolExecutor
import html
import os
from io import BytesIO
import pandas as pd
import requests
import streamlit as st
from PIL import Image

# 1. Pengaturan dasar halaman web streamlit
st.set_page_config(
    page_title="Sistem Rekomendasi Buku",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# 2. Aturan gaya css agar tampilan rapi bersih dan ukuran kartu seragam
st.html("""
<style>
/* Pakai font plus jakarta sans untuk semua teks */
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

html, body, .stApp, button, input, select {
    font-family: 'Plus Jakarta Sans', sans-serif !important;
}
/* Sembunyikan menu dan bilah samping bawaan streamlit */
#MainMenu, header, footer, [data-testid="stSidebar"], [data-testid="collapsedControl"] {
    display: none !important;
}
/* Sembunyikan langsung elemen lama yang memudar saat halaman berpindah */
[data-stale="true"] {
    display: none !important;
}
/* Beri sudut membulat dan garis tepi tipis pada kotak kartu */
[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: #ffffff;
    border-radius: 10px;
    border: 1px solid #e2e8f0;
}
/* Warna dan ukuran tombol utama */
button[kind="primary"], [data-testid="stBaseButton-primary"] {
    background-color: #0f172a !important;
    border-color: #0f172a !important;
    color: #ffffff !important;
    min-height: 44px !important;
    font-size: 14px !important;
    font-weight: 600 !important;
}
/* Warna tombol utama saat disentuh kursor */
button[kind="primary"]:hover, [data-testid="stBaseButton-primary"]:hover {
    background-color: #1e293b !important;
    border-color: #1e293b !important;
}
/* Ukuran tinggi tombol kedua */
button[kind="secondary"], [data-testid="stBaseButton-secondary"] {
    min-height: 44px !important;
    font-size: 14px !important;
    font-weight: 500 !important;
}
/* Kotak foto sisi kiri pada halaman masuk */
.login-img-box {
    height: 100vh;
    width: 100%;
    overflow: hidden;
    background-color: #f1f5f9;
    display: flex;
    align-items: center;
    justify-content: center;
}
/* Penuhi kotak kiri dengan foto tanpa merusak rasio gambar */
.login-img-box img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}
/* Ukuran dan warna judul halaman */
.page-title {
    font-size: 22px;
    font-weight: 700;
    color: #0f172a;
    margin-bottom: 4px;
}
/* Ukuran dan warna keterangan di bawah judul */
.page-subtitle {
    font-size: 14px;
    color: #64748b;
    margin-bottom: 18px;
}
/* Kotak gambar sampul buku agar tampil utuh dan tingginya seragam */
.cover-img {
    width: 100%;
    height: 255px;
    box-sizing: border-box;
    object-fit: contain;
    background-color: #f8fafc;
    padding: 8px;
    border-radius: 6px;
    display: block;
    border: 1px solid #e2e8f0;
}
/* Sampul pengganti jika gambar gagal dimuat */
.cover-fallback {
    height: 255px;
    box-sizing: border-box;
    border-radius: 6px;
    padding: 14px;
    background-color: #f1f5f9;
    border: 1px solid #e2e8f0;
    color: #334155;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
/* Batasi judul pada sampul pengganti maksimal lima baris */
.cover-fallback .judul-cover {
    font-size: 13px;
    font-weight: 600;
    line-height: 1.35;
    overflow: hidden;
    display: -webkit-box;
    -webkit-line-clamp: 5;
    -webkit-box-orient: vertical;
}
/* Batasi nama penulis pada sampul pengganti satu baris */
.cover-fallback .penulis-cover {
    font-size: 11px;
    color: #64748b;
    border-top: 1px solid #cbd5e1;
    padding-top: 8px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
/* Potong judul buku di kartu maksimal dua baris */
.card-title {
    font-size: 14px;
    font-weight: 600;
    color: #0f172a;
    line-height: 1.35;
    height: 38px;
    margin-top: 10px;
    overflow: hidden;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
}
/* Potong nama penulis di kartu maksimal satu baris */
.card-author {
    font-size: 13px;
    color: #64748b;
    height: 19px;
    margin-top: 4px;
    margin-bottom: 10px;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
/* Kotak kecil penanda skor prediksi atau rating */
.card-meta {
    display: inline-block;
    font-size: 12px;
    font-weight: 600;
    color: #334155;
    background-color: #f1f5f9;
    border: 1px solid #e2e8f0;
    padding: 3px 9px;
    border-radius: 6px;
}
</style>
""")


# 3. Baca seluruh data dan model dari folder models
# Pakai cache agar file tidak dibaca ulang setiap halaman dimuat ulang
@st.cache_resource
def muat_semua_model():
    buku_populer = pd.read_pickle("models/buku_populer.pkl")
    info_buku = pd.read_pickle("models/info_buku.pkl")
    tabel_pivot = pd.read_pickle("models/tabel_pivot.pkl")
    kemiripan_item = pd.read_pickle("models/kemiripan_item.pkl")
    kemiripan_user = pd.read_pickle("models/kemiripan_user.pkl")
    return buku_populer, info_buku, tabel_pivot, kemiripan_item, kemiripan_user


# Wadah cache gambar sampul di memori agar tidak unduh ulang
@st.cache_resource
def wadah_cache_cover():
    return {}


buku_populer, info_buku, tabel_pivot, kemiripan_item, kemiripan_user = muat_semua_model()
cache_cover = wadah_cache_cover()

# Balik tabel jadi baris berisi user dan kolom berisi judul buku
user_buku = tabel_pivot.T
# Hitung jumlah buku yang dinilai tiap user lalu urutkan dari terbanyak
jumlah_rating_per_user = user_buku.notna().sum(axis=1)
daftar_user_urut = jumlah_rating_per_user.sort_values(ascending=False).index.tolist()


# 4. Fungsi pembantu untuk gambar halaman masuk dan sampul buku
# Ambil file gambar pertama di folder assets untuk sisi kiri halaman masuk
def ambil_gambar_login_b64():
    if os.path.isdir("assets"):
        ekstensi_valid = (".jpg", ".jpeg", ".png", ".webp")
        for nama in sorted(os.listdir("assets")):
            if nama.lower().endswith(ekstensi_valid):
                jalur = os.path.join("assets", nama)
                # Ubah isi file gambar jadi teks base64 supaya langsung tampil
                with open(jalur, "rb") as f:
                    encoded = base64.b64encode(f.read()).decode("utf-8")
                ext = nama.lower().split(".")[-1]
                mime = "jpeg" if ext in ("jpg", "jpeg") else ext
                return f"data:image/{mime};base64,{encoded}"
    return None


# Unduh satu gambar sampul buku dari open library atau amazon
def unduh_satu_cover(url):
    kandidat_url = []
    # Ambil kode isbn dari link gambar bawaan dataset
    if isinstance(url, str) and "/P/" in url:
        isbn = url.split("/P/")[1].split(".")[0]
        kandidat_url.append(f"https://covers.openlibrary.org/b/isbn/{isbn}-M.jpg?default=false")
        kandidat_url.append(f"https://images-na.ssl-images-amazon.com/images/P/{isbn}.01.LZZZZZZZ.jpg")
    elif isinstance(url, str) and url.startswith("http"):
        kandidat_url.append(url)

    headers = {"User-Agent": "BookRecommenderStudentProject/1.0"}
    for target in kandidat_url:
        try:
            respon = requests.get(target, headers=headers, timeout=2.5)
            if respon.status_code == 200:
                gambar = Image.open(BytesIO(respon.content))
                # Abaikan gambar kosong yang ukurannya sangat kecil
                if gambar.width > 10 and gambar.height > 10:
                    # Ubah gambar ke warna rgb dan simpan sementara sebagai teks base64
                    if gambar.mode != "RGB":
                        gambar = gambar.convert("RGB")
                    buf = BytesIO()
                    gambar.save(buf, format="JPEG", quality=85)
                    encoded = base64.b64encode(buf.getvalue()).decode("utf-8")
                    return f"data:image/jpeg;base64,{encoded}"
        except Exception:
            continue
    return None


# Unduh beberapa sampul yang belum ada di cache sekaligus secara paralel
def siapkan_semua_cover(daftar_url):
    url_belum_ada = [u for u in set(daftar_url) if isinstance(u, str) and u not in cache_cover]
    if url_belum_ada:
        with ThreadPoolExecutor(max_workers=8) as executor:
            hasil_list = list(executor.map(unduh_satu_cover, url_belum_ada))
        for url_asli, hasil in zip(url_belum_ada, hasil_list):
            cache_cover[url_asli] = hasil


# Tampilkan daftar buku ke dalam grid empat kolom yang sejajar
def tampilkan_grid_4_kolom(df_buku, fungsi_label):
    daftar = df_buku.reset_index(drop=True)
    # Beri info jika hasil pencarian kosong
    if daftar.empty:
        st.info("Tidak ada buku yang ditemukan.")
        return

    # Unduh semua sampul dulu sebelum menggambar kotak kartu agar tidak ada kotak kosong
    with st.spinner("Memuat daftar buku..."):
        siapkan_semua_cover(daftar["Image-URL-L"].tolist())

    # Buat satu baris baru untuk setiap empat kartu buku
    for awal in range(0, len(daftar), 4):
        baris_grid = daftar.iloc[awal : awal + 4]
        cols = st.columns(4, gap="medium")
        for idx, (_, baris) in enumerate(baris_grid.iterrows()):
            with cols[idx]:
                with st.container(border=True):
                    url_mentah = baris["Image-URL-L"]
                    data_img = cache_cover.get(url_mentah) if isinstance(url_mentah, str) else None
                    judul_aman = html.escape(str(baris["Book-Title"]))
                    penulis_aman = html.escape(str(baris["Book-Author"]))
                    skor_aman = html.escape(str(fungsi_label(baris)))

                    # Pakai sampul asli jika ada atau sampul teks jika gagal
                    if data_img is not None:
                        blok_cover = f'<img class="cover-img" src="{data_img}" alt="{judul_aman}" />'
                    else:
                        blok_cover = (
                            f'<div class="cover-fallback">'
                            f'<div class="judul-cover">{judul_aman}</div>'
                            f'<div class="penulis-cover">{penulis_aman}</div>'
                            f'</div>'
                        )

                    # Tampilkan isi kartu ke halaman web
                    st.html(
                        f'{blok_cover}'
                        f'<div class="card-title" title="{judul_aman}">{judul_aman}</div>'
                        f'<div class="card-author" title="{penulis_aman}">{penulis_aman}</div>'
                        f'<span class="card-meta">{skor_aman}</span>'
                    )


# 5. Fungsi algoritma sistem rekomendasi
# Hitung buku paling mirip memakai skor kemiripan antar buku
def rekomendasi_item_based(judul_buku, jumlah=40):
    if judul_buku not in kemiripan_item.index:
        return pd.DataFrame()
    # Lewati urutan pertama karena itu buku yang sama lalu gabungkan detail buku
    skor_mirip = kemiripan_item[judul_buku].sort_values(ascending=False).iloc[1 : jumlah + 1]
    return pd.DataFrame({
        "Book-Title": skor_mirip.index,
        "Skor Kemiripan": skor_mirip.values.round(3),
    }).merge(info_buku, on="Book-Title", how="left")


# Ambil daftar buku yang pernah diberi rating oleh user
def riwayat_user(user_id):
    if user_id not in user_buku.index:
        return pd.DataFrame()
    rating_saya = user_buku.loc[user_id].dropna().sort_values(ascending=False)
    return pd.DataFrame({
        "Book-Title": rating_saya.index,
        "Rating Anda": rating_saya.values.round(1),
    }).merge(info_buku, on="Book-Title", how="left")


# Hitung rekomendasi pribadi memakai kemiripan antar user
def rekomendasi_user_based(user_id, jumlah=40, top_n_neighbor=30, min_penilai=4):
    if user_id not in user_buku.index:
        return pd.DataFrame()

    # Ambil maksimal tiga puluh user lain yang seleranya paling mirip
    skor_tetangga = kemiripan_user[user_id].drop(index=user_id)
    tetangga_mirip = skor_tetangga[skor_tetangga > 0].sort_values(ascending=False).head(top_n_neighbor)
    if tetangga_mirip.empty:
        return pd.DataFrame()

    # Cari semua buku yang belum pernah dinilai user aktif
    belum_dirating = user_buku.loc[user_id].isna()
    daftar_buku_belum = user_buku.columns[belum_dirating]
    rating_tetangga = user_buku.loc[tetangga_mirip.index, daftar_buku_belum]

    # Hitung prediksi rating memakai rata rata terbobot dari nilai para tetangga
    pembilang = rating_tetangga.fillna(0).mul(tetangga_mirip, axis=0).sum(axis=0)
    sudah_menilai = rating_tetangga.notna().astype(float)
    penyebut = sudah_menilai.mul(tetangga_mirip.abs(), axis=0).sum(axis=0)
    jumlah_penilai = sudah_menilai.sum(axis=0).astype(int)

    buku_ada = penyebut[penyebut > 0].index
    if len(buku_ada) == 0:
        return pd.DataFrame()

    prediksi_skor = pembilang[buku_ada] / penyebut[buku_ada]
    hasil = pd.DataFrame({
        "Book-Title": buku_ada,
        "Prediksi Rating": prediksi_skor.loc[buku_ada].round(2).values,
        "Tetangga Penilai": jumlah_penilai.loc[buku_ada].values,
    })
    # Dahulukan buku yang dinilai minimal empat tetangga di urutan teratas
    hasil["prioritas"] = (hasil["Tetangga Penilai"] >= min_penilai).astype(int)
    hasil = hasil.sort_values(
        by=["prioritas", "Prediksi Rating", "Tetangga Penilai"],
        ascending=[False, False, False],
    ).drop(columns=["prioritas"]).head(jumlah).reset_index(drop=True)
    return hasil.merge(info_buku, on="Book-Title", how="left")


# Tambah batas tampil delapan buku lagi saat tombol ditekan
def tombol_tampilkan_lebih_banyak(total_tersedia):
    if total_tersedia > st.session_state.batas_tampil:
        st.html('<div style="height: 8px;"></div>')
        _, col_tengah, _ = st.columns([1.4, 1.0, 1.4])
        if col_tengah.button("Tampilkan Lebih Banyak", type="secondary", width="stretch"):
            st.session_state.batas_tampil += 8
            st.rerun()


# 6. Simpan kondisi halaman agar tidak hilang saat tombol diklik
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "akun_aktif" not in st.session_state:
    st.session_state.akun_aktif = 254 if 254 in daftar_user_urut else daftar_user_urut[0]
if "menu_aktif" not in st.session_state:
    st.session_state.menu_aktif = "Untuk Anda"
if "batas_tampil" not in st.session_state:
    st.session_state.batas_tampil = 8


# Halaman masuk dengan tampilan terbelah dua sisi penuh
if not st.session_state.logged_in:
    # Gunakan key berbeda agar komponen halaman masuk tidak bertumpuk di halaman utama
    with st.container(key="halaman_masuk"):
        # Hapus jarak pinggir layar supaya foto kiri menempel penuh
        st.html("""
        <style>
        .stMainBlockContainer, .block-container {
            padding: 0 !important;
            max-width: 100% !important;
        }
        [data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] {
            gap: 0 !important;
        }
        div[data-testid="stColumn"] [data-testid="stVerticalBlock"] {
            gap: 0.85rem !important;
        }
        </style>
        """)

        col_kiri, col_kanan = st.columns([1.0, 1.0], gap=None, vertical_alignment="center")

        # Sisi kiri menampilkan foto dari folder assets atau gambar rak bawaan
        with col_kiri:
            gambar_login = ambil_gambar_login_b64()
            if gambar_login is not None:
                st.html(f'<div class="login-img-box"><img src="{gambar_login}" alt="Tema Buku" /></div>')
            else:
                st.html(
                    '<div class="login-img-box">'
                    '<svg width="160" height="160" viewBox="0 0 160 160" fill="none" xmlns="http://www.w3.org/2000/svg">'
                    '<rect x="28" y="34" width="28" height="92" rx="4" fill="#cbd5e1"/>'
                    '<rect x="62" y="24" width="32" height="102" rx="4" fill="#94a3b8"/>'
                    '<rect x="100" y="42" width="26" height="84" rx="4" fill="#475569" transform="rotate(-6 100 42)"/>'
                    '<rect x="20" y="128" width="120" height="6" rx="3" fill="#0f172a"/>'
                    '</svg>'
                    '</div>'
                )

        # Sisi kanan menampilkan formulir pilihan akun dan tombol masuk
        with col_kanan:
            _, col_form, _ = st.columns([0.25, 1.0, 0.25])
            with col_form:
                st.html(
                    '<div style="text-align:center; margin-bottom:24px;">'
                    '<div style="font-size:28px; font-weight:700; color:#0f172a; letter-spacing:-0.02em;">Selamat Datang</div>'
                    '<div style="font-size:15px; color:#64748b; margin-top:6px;">Sistem Rekomendasi Buku</div>'
                    '</div>'
                )

                idx_default = daftar_user_urut.index(st.session_state.akun_aktif) if st.session_state.akun_aktif in daftar_user_urut else 0
                pilihan = st.selectbox(
                    "Akun Pembaca",
                    options=daftar_user_urut,
                    index=idx_default,
                    format_func=lambda x: f"User #{x}",
                )

                st.html('<div style="height: 4px;"></div>')
                # Simpan user terpilih lalu buka halaman utama
                if st.button("Masuk", type="primary", width="stretch"):
                    st.session_state.akun_aktif = pilihan
                    st.session_state.logged_in = True
                    st.session_state.menu_aktif = "Untuk Anda"
                    st.session_state.batas_tampil = 8
                    st.rerun()

                # Masuk sebagai tamu tanpa riwayat penilaian
                if st.button("Masuk sebagai Tamu", type="secondary", width="stretch"):
                    st.session_state.akun_aktif = "Tamu (Pengunjung Baru)"
                    st.session_state.logged_in = True
                    st.session_state.menu_aktif = "Untuk Anda"
                    st.session_state.batas_tampil = 8
                    st.rerun()


# Halaman utama berisi navigasi atas dan empat menu pilihan
else:
    # Gunakan key berbeda supaya tampilan bersih saat baru pindah dari halaman masuk
    with st.container(key="halaman_utama"):
        # Kembalikan batas lebar dan jarak halaman utama
        st.html("""
        <style>
        .stMainBlockContainer, .block-container {
            padding-top: 1.5rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 1200px !important;
        }
        </style>
        """)

        akun = st.session_state.akun_aktif
        # Cek apakah akun yang masuk adalah tamu
        adalah_tamu = akun == "Tamu (Pengunjung Baru)"

        # Navigasi atas berisi identitas akun empat tombol menu dan tombol keluar
        nav_kiri, nav_tengah, nav_kanan = st.columns([1.0, 3.8, 0.7], vertical_alignment="center")

        with nav_kiri:
            if adalah_tamu:
                st.markdown("**Tamu**")
            else:
                st.markdown(f"**User #{akun}**")

        with nav_tengah:
            daftar_menu = ["Untuk Anda", "Mirip Buku Favorit", "Buku Terpopuler", "Riwayat Rating"]
            cols_menu = st.columns([1.05, 1.55, 1.35, 1.25], gap="small")
            for col_btn, nama_menu in zip(cols_menu, daftar_menu):
                tipe = "primary" if st.session_state.menu_aktif == nama_menu else "secondary"
                if col_btn.button(nama_menu, type=tipe, width="stretch"):
                    st.session_state.menu_aktif = nama_menu
                    st.session_state.batas_tampil = 8
                    st.rerun()

        with nav_kanan:
            if st.button("Keluar", type="secondary", width="stretch"):
                st.session_state.logged_in = False
                st.session_state.batas_tampil = 8
                st.rerun()

        st.divider()

        # Menu satu tampilkan rekomendasi pribadi atau buku populer bagi tamu
        if st.session_state.menu_aktif == "Untuk Anda":
            if adalah_tamu:
                st.html(
                    '<div class="page-title">Rekomendasi Untuk Anda</div>'
                    '<div class="page-subtitle">Menampilkan buku terpopuler untuk pengunjung baru</div>'
                )
                tampilkan_grid_4_kolom(
                    buku_populer.head(st.session_state.batas_tampil),
                    lambda r: f"Rating {r['rata_rating']}/10",
                )
                tombol_tampilkan_lebih_banyak(len(buku_populer))
            else:
                st.html(
                    f'<div class="page-title">Rekomendasi Untuk Anda</div>'
                    f'<div class="page-subtitle">Disusun khusus untuk User #{akun}</div>'
                )
                rek_user = rekomendasi_user_based(akun, jumlah=40)
                tampilkan_grid_4_kolom(
                    rek_user.head(st.session_state.batas_tampil),
                    lambda r: f"Prediksi {r['Prediksi Rating']}/10",
                )
                tombol_tampilkan_lebih_banyak(len(rek_user))

        # Menu dua cari buku mirip berdasarkan satu buku acuan
        elif st.session_state.menu_aktif == "Mirip Buku Favorit":
            st.html(
                '<div class="page-title">Mirip Buku Favorit</div>'
                '<div class="page-subtitle">Cari buku serupa berdasarkan pola pembaca</div>'
            )

            semua_judul = sorted(kemiripan_item.index.tolist())
            if not adalah_tamu:
                daftar_fav = riwayat_user(akun)["Book-Title"].tolist()
                col_pilihan, col_sumber = st.columns([3, 1], vertical_alignment="bottom")
                with col_sumber:
                    sumber = st.selectbox("Filter daftar buku:", options=["Riwayat Saya", "Semua Buku"])
                with col_pilihan:
                    opsi_judul = daftar_fav if sumber == "Riwayat Saya" else semua_judul
                    judul_acuan = st.selectbox("Pilih buku acuan:", options=opsi_judul)
            else:
                judul_acuan = st.selectbox("Pilih judul buku:", options=semua_judul)

            hasil_item = rekomendasi_item_based(judul_acuan, jumlah=40)
            tampilkan_grid_4_kolom(
                hasil_item.head(st.session_state.batas_tampil),
                lambda r: f"Kemiripan {r['Skor Kemiripan'] * 100:.1f}%",
            )
            tombol_tampilkan_lebih_banyak(len(hasil_item))

        # Menu tiga tampilkan daftar buku terpopuler dan kotak pencarian
        elif st.session_state.menu_aktif == "Buku Terpopuler":
            st.html(
                '<div class="page-title">Buku Terpopuler</div>'
                '<div class="page-subtitle">Peringkat teratas berdasarkan penilaian pembaca</div>'
            )
            kata_kunci = st.text_input("Cari judul atau penulis:", placeholder="Ketik kata kunci...")
            df_pop = buku_populer.copy()
            # Saring buku menurut kata kunci judul atau nama penulis
            if kata_kunci.strip():
                q = kata_kunci.strip().lower()
                df_pop = df_pop[
                    df_pop["Book-Title"].str.lower().str.contains(q, na=False)
                    | df_pop["Book-Author"].str.lower().str.contains(q, na=False)
                ]
            tampilkan_grid_4_kolom(
                df_pop.head(st.session_state.batas_tampil),
                lambda r: f"Rating {r['rata_rating']} ({int(r['jumlah_rating'])} ulasan)",
            )
            tombol_tampilkan_lebih_banyak(len(df_pop))

        # Menu empat tampilkan riwayat buku yang sudah dinilai user
        elif st.session_state.menu_aktif == "Riwayat Rating":
            if adalah_tamu:
                st.html(
                    '<div class="page-title">Riwayat Rating</div>'
                    '<div class="page-subtitle">Pengunjung Tamu belum memiliki riwayat penilaian buku</div>'
                )
            else:
                df_riwayat = riwayat_user(akun)
                rata_skor = df_riwayat["Rating Anda"].mean()

                col_judul, col_urut = st.columns([3, 1], vertical_alignment="bottom")
                with col_judul:
                    st.html(
                        f'<div class="page-title">Riwayat Rating</div>'
                        f'<div class="page-subtitle">{len(df_riwayat)} buku dinilai · Rata-rata skor {rata_skor:.2f}/10</div>'
                    )
                with col_urut:
                    urutan = st.selectbox(
                        "Urutkan",
                        options=["Rating Tertinggi", "Rating Terendah", "Judul A-Z"],
                        label_visibility="collapsed",
                    )

                # Urutkan daftar riwayat sesuai pilihan dropdown
                if urutan == "Rating Tertinggi":
                    df_riwayat = df_riwayat.sort_values(by=["Rating Anda", "Book-Title"], ascending=[False, True])
                elif urutan == "Rating Terendah":
                    df_riwayat = df_riwayat.sort_values(by=["Rating Anda", "Book-Title"], ascending=[True, True])
                else:
                    df_riwayat = df_riwayat.sort_values(by="Book-Title", ascending=True)

                tampilkan_grid_4_kolom(
                    df_riwayat.head(st.session_state.batas_tampil),
                    lambda r: f"Rating Anda {r['Rating Anda']:g}/10",
                )
                tombol_tampilkan_lebih_banyak(len(df_riwayat))