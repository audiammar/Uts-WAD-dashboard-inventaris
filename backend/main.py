import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Response, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict, Field, StrictInt


DATA_FILE = Path(__file__).parent / "data" / "barang.json"


class BarangInput(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    nama: str = Field(min_length=2, max_length=100)
    kategori: str = Field(min_length=2, max_length=60)
    jumlah_stok: StrictInt = Field(ge=0)
    lokasi_gudang: str = Field(min_length=2, max_length=100)


class Barang(BarangInput):
    id: int


def load_seed_data() -> list[Barang]:
    with DATA_FILE.open(encoding="utf-8") as seed_file:
        seed_data = json.load(seed_file)
    return [Barang.model_validate(item) for item in seed_data]


barang: list[Barang] = load_seed_data()

app = FastAPI(
    title="API Dashboard Inventaris",
    description=(
        "REST API inventaris gudang untuk dashboard UTS Web Application "
        "Development. Data dimuat dari JSON saat server dimulai dan disimpan "
        "di memori selama server berjalan."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:4173",
        "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)


@app.get(
    "/api/barang",
    response_model=list[Barang],
    summary="Ambil semua barang",
    description="Mengembalikan seluruh barang inventaris yang sedang tersimpan di memori.",
)
async def get_barang() -> list[Barang]:
    return barang


@app.post(
    "/api/barang",
    response_model=Barang,
    status_code=status.HTTP_201_CREATED,
    summary="Tambah barang",
    description="Memvalidasi dan menambahkan satu barang baru ke inventaris.",
)
async def create_barang(payload: BarangInput) -> Barang:
    new_id = max((item.id for item in barang), default=0) + 1
    new_barang = Barang(id=new_id, **payload.model_dump())
    barang.append(new_barang)
    return new_barang


class StockUpdate(BaseModel):
    jumlah_stok: StrictInt = Field(ge=0)


@app.patch(
    "/api/barang/{barang_id}",
    response_model=Barang,
    summary="Ubah stok barang",
    description="Memperbarui jumlah stok barang; jumlah harus berupa integer non-negatif.",
)
async def update_stok(barang_id: int, payload: StockUpdate) -> Barang:
    for index, item in enumerate(barang):
        if item.id == barang_id:
            updated_item = item.model_copy(
                update={"jumlah_stok": payload.jumlah_stok}
            )
            barang[index] = updated_item
            return updated_item
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Barang tidak ditemukan")


@app.delete(
    "/api/barang/{barang_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Hapus barang",
    description="Menghapus barang berdasarkan ID; mengembalikan 404 jika ID tidak ditemukan.",
)
async def delete_barang(barang_id: int) -> Response:
    for index, item in enumerate(barang):
        if item.id == barang_id:
            barang.pop(index)
            return Response(status_code=status.HTTP_204_NO_CONTENT)
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Barang tidak ditemukan")
