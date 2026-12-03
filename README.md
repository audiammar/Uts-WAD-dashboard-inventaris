# Ruang Stok — Dashboard Inventaris

Dashboard inventaris gudang untuk Soal B UTS Web Application Development. Frontend memakai Vue 3 Composition API dan Fetch API; backend memakai FastAPI, Pydantic, dan data in-memory.

## Prasyarat

- Python 3.10 atau lebih baru
- Node.js 18 atau lebih baru dan npm

## Menjalankan backend

Buka terminal dari folder proyek, lalu jalankan:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

Backend tersedia di `http://localhost:8000`; dokumentasi OpenAPI di `http://localhost:8000/docs`.

## Menjalankan frontend

Buka terminal kedua dari folder proyek:

```powershell
cd frontend
npm install
npm run dev
```

Buka alamat yang ditampilkan Vite, biasanya `http://localhost:5173`. Vite meneruskan permintaan `/api` ke backend lokal di port 8000.

## Fitur

- Daftar barang dengan pencarian berdasarkan nama atau kategori dan pengurutan nama A–Z/Z–A.
- Tambah barang lewat `POST`, ubah stok lewat `PATCH`, dan hapus barang lewat `DELETE`; semua aksi mengubah data backend.
- Empat ringkasan dihitung di frontend dari data inventaris: total barang, barang menipis/habis, kategori unik, dan total unit.
- Tampilan status loading, error, hasil kosong, dan data berhasil; layout menyesuaikan desktop, tablet, dan mobile.
- Grafik batang CSS untuk lima kategori dengan jumlah unit terbanyak.

## Ambang status stok

- **Aman:** lebih dari 5 unit.
- **Menipis:** 1–5 unit.
- **Habis:** 0 unit.

Ambang 5 unit dipilih agar stok operasional kecil terdeteksi sebelum benar-benar habis. Tile “Stok Menipis + Habis” menjumlahkan barang dengan stok 0 sampai 5 unit.

## Data dan API

Seed berisi 24 barang di `backend/data/barang.json`. Backend memuat seed saat proses dimulai dan menyimpan perubahan di memori; perubahan POST/PATCH/DELETE akan kembali ke seed ketika backend dimulai ulang. Endpoint:

- `GET /api/barang` — mengambil semua barang.
- `POST /api/barang` — membuat barang dengan `nama`, `kategori`, `jumlah_stok` (integer non-negatif), dan `lokasi_gudang`.
- `PATCH /api/barang/{id}` — memperbarui `jumlah_stok` (integer non-negatif) untuk barang tersebut.
- `DELETE /api/barang/{id}` — menghapus barang berdasarkan ID.
