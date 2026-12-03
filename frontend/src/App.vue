<script setup>
import { computed, onMounted, ref } from "vue";

const API_URL = "/api/barang";
const items = ref([]);
const searchQuery = ref("");
const sortDirection = ref("asc");
const isLoading = ref(true);
const errorMessage = ref("");
const successMessage = ref("");
const isFormOpen = ref(false);
const isSubmitting = ref(false);
const deletingId = ref(null);
const editingItem = ref(null);
const editingStock = ref(0);
const isSavingStock = ref(false);

const emptyForm = () => ({
  nama: "",
  kategori: "",
  jumlah_stok: "",
  lokasi_gudang: "",
});
const form = ref(emptyForm());

const filteredItems = computed(() => {
  const query = searchQuery.value.trim().toLocaleLowerCase("id");
  if (!query) return items.value;

  return items.value.filter((item) =>
    [item.nama, item.kategori].some((value) =>
      value.toLocaleLowerCase("id").includes(query),
    ),
  );
});

const sortedItems = computed(() =>
  [...filteredItems.value].sort((first, second) => {
    const comparison = first.nama.localeCompare(second.nama, "id", {
      sensitivity: "base",
    });
    return sortDirection.value === "asc" ? comparison : -comparison;
  }),
);

const lowOrEmptyCount = computed(() =>
  items.value.reduce(
    (total, item) => total + (item.jumlah_stok <= 5 ? 1 : 0),
    0,
  ),
);
const stockConditionSummary = computed(() =>
  items.value.reduce(
    (counts, item) => {
      if (item.jumlah_stok === 0) counts.empty += 1;
      else if (item.jumlah_stok <= 5) counts.low += 1;
      else counts.safe += 1;
      return counts;
    },
    { safe: 0, low: 0, empty: 0 },
  ),
);
const categoryCount = computed(
  () =>
    items.value
      .map((item) => item.kategori.trim().toLocaleLowerCase("id"))
      .reduce(
        (unique, category) =>
          unique.includes(category) ? unique : [...unique, category],
        [],
      ).length,
);
const totalUnits = computed(() =>
  items.value.reduce((total, item) => total + item.jumlah_stok, 0),
);
const categorySummary = computed(() => {
  const grouped = items.value.reduce((summary, item) => {
    const existing = summary.find((entry) => entry.nama === item.kategori);
    if (existing) {
      existing.unit += item.jumlah_stok;
      existing.totalBarang += 1;
    } else {
      summary.push({
        nama: item.kategori,
        unit: item.jumlah_stok,
        totalBarang: 1,
      });
    }
    return summary;
  }, []);

  const highestCount = grouped.reduce(
    (highest, category) => Math.max(highest, category.unit),
    0,
  );

  return grouped
    .map((category) => ({
      ...category,
      width: highestCount ? Math.max((category.unit / highestCount) * 100, 4) : 0,
    }))
    .sort((first, second) => second.unit - first.unit)
    .slice(0, 5);
});

const formatNumber = (value) =>
  new Intl.NumberFormat("id-ID").format(value);
const formatId = (id) => `BRG-${String(id).padStart(4, "0")}`;
const stockStatus = (stock) => {
  if (stock === 0) return { label: "Habis", className: "status--empty" };
  if (stock <= 5) return { label: "Menipis", className: "status--low" };
  return { label: "Aman", className: "status--safe" };
};

async function loadItems() {
  isLoading.value = true;
  errorMessage.value = "";
  try {
    const response = await fetch(API_URL);
    if (!response.ok) throw new Error(`Server merespons dengan status ${response.status}.`);
    items.value = await response.json();
  } catch (error) {
    errorMessage.value =
      error instanceof Error
        ? `Tidak dapat memuat inventaris. ${error.message}`
        : "Tidak dapat memuat inventaris. Periksa koneksi backend.";
  } finally {
    isLoading.value = false;
  }
}

async function addItem() {
  isSubmitting.value = true;
  errorMessage.value = "";
  successMessage.value = "";
  try {
    const response = await fetch(API_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        ...form.value,
        jumlah_stok: Number(form.value.jumlah_stok),
      }),
    });
    if (!response.ok) {
      const details = await response.json();
      const validationMessage = details.detail
        ? details.detail
            .map((issue) => issue.msg || issue)
            .join(", ")
        : `Server merespons dengan status ${response.status}.`;
      throw new Error(validationMessage);
    }
    const addedItem = await response.json();
    form.value = emptyForm();
    isFormOpen.value = false;
    successMessage.value = `${addedItem.nama} berhasil ditambahkan.`;
    await loadItems();
  } catch (error) {
    errorMessage.value =
      error instanceof Error ? error.message : "Barang gagal ditambahkan.";
  } finally {
    isSubmitting.value = false;
  }
}

async function removeItem(item) {
  deletingId.value = item.id;
  errorMessage.value = "";
  successMessage.value = "";
  try {
    const response = await fetch(`${API_URL}/${item.id}`, { method: "DELETE" });
    if (!response.ok) {
      const details = await response.json().catch(() => null);
      throw new Error(
        details?.detail || `Barang gagal dihapus (status ${response.status}).`,
      );
    }
    if (editingItem.value?.id === item.id) cancelStockEdit();
    successMessage.value = `${item.nama} berhasil dihapus.`;
    await loadItems();
  } catch (error) {
    errorMessage.value =
      error instanceof Error ? error.message : "Barang gagal dihapus.";
  } finally {
    deletingId.value = null;
  }
}

function startStockEdit(item) {
  editingItem.value = { id: item.id, nama: item.nama };
  editingStock.value = item.jumlah_stok;
  errorMessage.value = "";
  successMessage.value = "";
}

function cancelStockEdit() {
  editingItem.value = null;
}

async function saveStockEdit() {
  if (!editingItem.value) return;
  if (!Number.isInteger(editingStock.value) || editingStock.value < 0) {
    errorMessage.value = "Jumlah stok harus berupa bilangan bulat minimal 0.";
    return;
  }

  isSavingStock.value = true;
  errorMessage.value = "";
  successMessage.value = "";
  try {
    const response = await fetch(`${API_URL}/${editingItem.value.id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ jumlah_stok: editingStock.value }),
    });
    if (!response.ok) {
      const details = await response.json().catch(() => null);
      const detail = Array.isArray(details?.detail)
        ? details.detail.map((issue) => issue.msg).join(", ")
        : details?.detail;
      throw new Error(
        detail || `Stok gagal diperbarui (status ${response.status}).`,
      );
    }

    const updatedItem = await response.json();
    editingItem.value = null;
    successMessage.value = `Stok ${updatedItem.nama} diperbarui menjadi ${formatNumber(updatedItem.jumlah_stok)} unit.`;
    await loadItems();
  } catch (error) {
    errorMessage.value =
      error instanceof Error ? error.message : "Stok gagal diperbarui.";
  } finally {
    isSavingStock.value = false;
  }
}

function toggleSort() {
  sortDirection.value = sortDirection.value === "asc" ? "desc" : "asc";
}

onMounted(loadItems);
</script>

<template>
  <div class="app-shell">
    <aside class="sidebar">
      <a class="brand" href="#" aria-label="Ruang Stok, beranda">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 32 32" fill="none">
            <path d="M5 10.5 16 4l11 6.5v11L16 28 5 21.5v-11Z" />
            <path d="M5.5 10.5 16 17l10.5-6.5M16 17v10.5M10.5 7.5 22 14.2" />
          </svg>
        </span>
        <span class="brand-copy">
          <strong>ruang<span>stok</span></strong>
          <small>INVENTORY CONSOLE</small>
        </span>
      </a>

      <div class="sidebar-section-label">WORKSPACE</div>
      <nav class="side-nav" aria-label="Navigasi utama">
        <a class="nav-link nav-link--active" href="#dashboard">
          <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <rect x="3.5" y="3.5" width="7" height="7" rx="1.5" />
            <rect x="13.5" y="3.5" width="7" height="7" rx="1.5" />
            <rect x="3.5" y="13.5" width="7" height="7" rx="1.5" />
            <rect x="13.5" y="13.5" width="7" height="7" rx="1.5" />
          </svg>
          <span>Ringkasan</span>
        </a>
        <a class="nav-link" href="#daftar-barang">
          <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
            <path d="M4 7h16M4 12h16M4 17h10" />
            <circle cx="18" cy="17" r="2" />
          </svg>
          <span>Daftar barang</span>
          <span class="nav-count">{{ formatNumber(items.length) }}</span>
        </a>
      </nav>

      <div class="sidebar-bottom">
        <div class="sidebar-note">
          <span class="note-icon" aria-hidden="true">
            <svg viewBox="0 0 24 24" fill="none">
              <path d="M12 3.5v17M3.5 12h17M5.99 5.99l12.02 12.02M18.01 5.99 5.99 18.01" />
            </svg>
          </span>
          <div>
            <strong>Stok terpantau</strong>
            <p>Data inventaris selalu siap dilihat.</p>
          </div>
        </div>
        <div class="profile">
          <span class="profile-avatar">RS</span>
          <div class="profile-copy">
            <strong>Ruang Stok</strong>
            <span>Admin gudang</span>
          </div>
          <span class="profile-menu" aria-hidden="true">···</span>
        </div>
      </div>
    </aside>

    <main id="dashboard" class="main-content">
      <header class="topbar">
        <div class="breadcrumb">
          <span class="breadcrumb-divider">/</span>
          <strong>Inventaris</strong>
        </div>
        <div class="topbar-right">
          <span class="live-indicator"><i></i> Sistem aktif</span>
          <span class="topbar-date">{{ new Date().toLocaleDateString("id-ID", { day: "numeric", month: "long", year: "numeric" }) }}</span>
        </div>
      </header>

      <div class="page-content">
        <section class="page-heading">
          <div>
            <div class="eyebrow"><span></span> MONITORING PERSEDIAAN</div>
            <h1>Dashboard Inventaris</h1>
            <p class="page-subtitle">
              Pantau stok dan lokasi barang gudang dalam satu tempat.
            </p>
          </div>
          <div class="heading-meta">
            <span class="meta-icon" aria-hidden="true">
              <svg viewBox="0 0 24 24" fill="none">
                <path d="M4 7.5 12 3l8 4.5v9L12 21l-8-4.5v-9Z" />
                <path d="m4.5 7.8 7.5 4.3 7.5-4.3M12 12v8.5" />
              </svg>
            </span>
            <span><strong>Gudang utama</strong><small>Lokasi operasional</small></span>
          </div>
        </section>

        <section class="stats-grid" aria-label="Ringkasan inventaris">
          <article class="stat-card">
            <div class="stat-top">
              <span class="stat-label">Total Barang</span>
              <span class="stat-icon stat-icon--blue" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="m12 3 8 4.5v9L12 21l-8-4.5v-9L12 3Z" />
                  <path d="m4.5 7.7 7.5 4.4 7.5-4.4M12 12v9" />
                </svg>
              </span>
            </div>
            <div class="stat-value">{{ formatNumber(items.length) }}</div>
            <div class="stat-foot"><span class="stat-dot stat-dot--blue"></span> Jenis barang tercatat</div>
          </article>
          <article class="stat-card">
            <div class="stat-top">
              <span class="stat-label">Stok Menipis + Habis</span>
              <span class="stat-icon stat-icon--amber" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M12 3.5 21 20H3l9-16.5Z" />
                  <path d="M12 9v4.5M12 17h.01" />
                </svg>
              </span>
            </div>
            <div class="stat-value">{{ formatNumber(lowOrEmptyCount) }}</div>
            <div class="stat-foot"><span class="stat-dot stat-dot--amber"></span> Perlu perhatian</div>
          </article>
          <article class="stat-card">
            <div class="stat-top">
              <span class="stat-label">Jumlah Kategori</span>
              <span class="stat-icon stat-icon--violet" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none">
                  <rect x="3.5" y="3.5" width="7" height="7" rx="1.5" />
                  <rect x="13.5" y="3.5" width="7" height="7" rx="1.5" />
                  <rect x="3.5" y="13.5" width="7" height="7" rx="1.5" />
                  <rect x="13.5" y="13.5" width="7" height="7" rx="1.5" />
                </svg>
              </span>
            </div>
            <div class="stat-value">{{ formatNumber(categoryCount) }}</div>
            <div class="stat-foot"><span class="stat-dot stat-dot--violet"></span> Kategori unik</div>
          </article>
          <article class="stat-card">
            <div class="stat-top">
              <span class="stat-label">Total Unit</span>
              <span class="stat-icon stat-icon--green" aria-hidden="true">
                <svg viewBox="0 0 24 24" fill="none">
                  <path d="M4 19V9m5 10V5m5 14v-7m5 7V7" />
                </svg>
              </span>
            </div>
            <div class="stat-value">{{ formatNumber(totalUnits) }}</div>
            <div class="stat-foot"><span class="stat-dot stat-dot--green"></span> Unit di semua lokasi</div>
          </article>
        </section>

        <section class="overview-grid" aria-label="Analisis stok">
          <article class="panel stock-panel">
            <div class="panel-heading">
              <div>
                <h2>Stok per kategori</h2>
                <p>Distribusi unit pada kategori teratas</p>
              </div>
              <span class="panel-tag">TOP 5</span>
            </div>
            <div v-if="isLoading" class="chart-loading">Memuat ringkasan...</div>
            <div v-else-if="categorySummary.length" class="category-chart">
              <div v-for="(category, index) in categorySummary" :key="category.nama" class="category-row">
                <div class="category-info">
                  <span class="category-name">{{ category.nama }}</span>
                  <span class="category-count">{{ formatNumber(category.unit) }} unit</span>
                </div>
                <div class="bar-track">
                  <div
                    class="bar-fill"
                    :class="`bar-fill--${index + 1}`"
                    :style="{ width: `${category.width}%` }"
                  ></div>
                </div>
              </div>
            </div>
            <div v-else class="chart-loading">Belum ada data kategori.</div>
          </article>

          <article class="panel status-panel">
            <div class="panel-heading">
              <div>
                <h2>Kondisi stok</h2>
                <p>Status persediaan saat ini</p>
              </div>
              <span class="status-pulse"><i></i> LIVE</span>
            </div>
            <div class="status-summary">
              <div class="status-summary-row">
                <span class="status-summary-label"><i class="legend-dot legend-dot--safe"></i>Aman</span>
                <strong>{{ formatNumber(stockConditionSummary.safe) }}<small> barang</small></strong>
              </div>
              <div class="status-summary-row">
                <span class="status-summary-label"><i class="legend-dot legend-dot--low"></i>Menipis</span>
                <strong>{{ formatNumber(stockConditionSummary.low) }}<small> barang</small></strong>
              </div>
              <div class="status-summary-row">
                <span class="status-summary-label"><i class="legend-dot legend-dot--empty"></i>Habis</span>
                <strong>{{ formatNumber(stockConditionSummary.empty) }}<small> barang</small></strong>
              </div>
            </div>
            <div class="status-footnote">
              <span class="footnote-icon">i</span>
              Menipis jika stok ≤ 5 unit
            </div>
          </article>
        </section>

        <section id="daftar-barang" class="panel inventory-panel">
          <div class="inventory-heading">
            <div>
              <div class="inventory-title-line">
                <h2>Daftar barang</h2>
                <span class="result-count">{{ formatNumber(filteredItems.length) }} barang</span>
              </div>
              <p>Kelola barang dan pantau ketersediaan stok.</p>
            </div>
            <button
              class="button button--primary"
              type="button"
              :aria-expanded="isFormOpen"
              @click="isFormOpen = !isFormOpen"
            >
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M12 5v14M5 12h14" />
              </svg>
              Tambah barang
            </button>
          </div>

          <form v-if="isFormOpen" class="add-form" @submit.prevent="addItem">
            <div class="form-heading">
              <div>
                <h3>Barang baru</h3>
                <p>Lengkapi detail barang untuk ditambahkan ke inventaris.</p>
              </div>
              <button class="icon-button" type="button" aria-label="Tutup form" @click="isFormOpen = false">×</button>
            </div>
            <div class="form-grid">
              <label>
                Nama barang
                <input v-model.trim="form.nama" required minlength="2" maxlength="100" placeholder="Contoh: Kertas A4 80 gsm" />
              </label>
              <label>
                Kategori
                <input v-model.trim="form.kategori" required minlength="2" maxlength="60" placeholder="Contoh: Alat Tulis" />
              </label>
              <label>
                Jumlah stok
                <input v-model="form.jumlah_stok" required type="number" min="0" step="1" placeholder="0" />
              </label>
              <label>
                Lokasi gudang
                <input v-model.trim="form.lokasi_gudang" required minlength="2" maxlength="100" placeholder="Contoh: Rak ATK A-01" />
              </label>
            </div>
            <div class="form-actions">
              <button class="button button--quiet" type="button" @click="isFormOpen = false">Batal</button>
              <button class="button button--primary" type="submit" :disabled="isSubmitting">
                {{ isSubmitting ? "Menyimpan..." : "Simpan barang" }}
              </button>
            </div>
          </form>

          <div class="toolbar">
            <label class="search-box">
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <circle cx="10.8" cy="10.8" r="6.8" />
                <path d="m16 16 4.5 4.5" />
              </svg>
              <input v-model="searchQuery" type="search" placeholder="Cari nama atau kategori barang..." aria-label="Cari nama atau kategori barang" />
              <kbd>⌘ K</kbd>
            </label>
            <button class="button button--outline" type="button" @click="toggleSort">
              <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                <path d="M8 5v14m0 0-3.5-3.5M8 19l3.5-3.5M16 19V5m0 0-3.5 3.5M16 5l3.5 3.5" />
              </svg>
              Nama {{ sortDirection === "asc" ? "A–Z" : "Z–A" }}
            </button>
          </div>

          <form
            v-if="editingItem"
            class="edit-stock-form"
            @submit.prevent="saveStockEdit"
          >
            <div class="edit-stock-copy">
              <strong>Ubah stok — {{ editingItem.nama }}</strong>
              <span>Masukkan jumlah baru dalam unit.</span>
            </div>
            <label class="stock-input-label">
              Jumlah stok
              <input
                v-model.number="editingStock"
                required
                type="number"
                min="0"
                step="1"
                aria-label="Jumlah stok baru"
              />
            </label>
            <div class="edit-stock-actions">
              <button
                class="button button--quiet"
                type="button"
                :disabled="isSavingStock"
                @click="cancelStockEdit"
              >
                Batal
              </button>
              <button
                class="button button--primary"
                type="submit"
                :disabled="isSavingStock"
              >
                {{ isSavingStock ? "Menyimpan..." : "Simpan stok" }}
              </button>
            </div>
          </form>

          <div v-if="errorMessage" class="alert alert--error" role="alert">
            <span class="alert-icon">!</span>
            <span>{{ errorMessage }}</span>
            <button type="button" aria-label="Tutup pesan" @click="errorMessage = ''">×</button>
          </div>
          <div v-if="successMessage" class="alert alert--success" role="status">
            <span class="alert-icon">✓</span>
            <span>{{ successMessage }}</span>
            <button type="button" aria-label="Tutup pesan" @click="successMessage = ''">×</button>
          </div>

          <div v-if="isLoading" class="state-panel" role="status">
            <span class="spinner"></span>
            <strong>Memuat data inventaris</strong>
            <span>Sedang mengambil data dari server...</span>
          </div>
          <div v-else-if="!errorMessage && sortedItems.length === 0" class="state-panel">
            <span class="empty-illustration" aria-hidden="true">
              <svg viewBox="0 0 48 48" fill="none">
                <path d="m24 6 16 9v18l-16 9-16-9V15l16-9Z" />
                <path d="m8.5 15.5 15.5 9 15.5-9M24 24.5V42" />
                <path d="M18 18l6 3.5 6-3.5" />
              </svg>
            </span>
            <strong>{{ searchQuery ? "Barang tidak ditemukan" : "Belum ada barang" }}</strong>
            <span>{{ searchQuery ? "Coba kata kunci lain atau periksa ejaan." : "Tambahkan barang pertama ke inventaris Anda." }}</span>
            <button v-if="searchQuery" class="text-button" type="button" @click="searchQuery = ''">Hapus pencarian</button>
          </div>
          <div v-else-if="!errorMessage" class="table-wrap">
            <table class="inventory-table">
              <thead>
                <tr>
                  <th scope="col">BARANG</th>
                  <th scope="col">KATEGORI</th>
                  <th scope="col">LOKASI GUDANG</th>
                  <th scope="col">JUMLAH STOK</th>
                  <th scope="col">STATUS</th>
                  <th scope="col"><span class="sr-only">Aksi</span></th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="item in sortedItems" :key="item.id">
                  <td>
                    <div class="item-cell">
                      <span class="item-avatar">{{ item.nama.slice(0, 1).toLocaleUpperCase("id") }}</span>
                      <span class="item-copy"><strong>{{ item.nama }}</strong><small>{{ formatId(item.id) }}</small></span>
                    </div>
                  </td>
                  <td><span class="category-pill">{{ item.kategori }}</span></td>
                  <td>
                    <span class="location-cell">
                      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                        <path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z" />
                        <circle cx="12" cy="10" r="2.2" />
                      </svg>
                      {{ item.lokasi_gudang }}
                    </span>
                  </td>
                  <td><strong class="stock-number">{{ formatNumber(item.jumlah_stok) }}</strong><span class="stock-unit"> unit</span></td>
                  <td><span class="status-badge" :class="stockStatus(item.jumlah_stok).className"><i></i>{{ stockStatus(item.jumlah_stok).label }}</span></td>
                  <td class="item-actions">
                    <button
                      class="edit-button"
                      type="button"
                      :aria-label="`Edit stok ${item.nama}`"
                      :disabled="isSavingStock || deletingId === item.id"
                      @click="startStockEdit(item)"
                    >
                      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                        <path d="m14 5 5 5M4 20l4.5-1 10-10a2.1 2.1 0 0 0-3-3l-10 10L4 20Z" />
                      </svg>
                    </button>
                    <button
                      class="delete-button"
                      type="button"
                      :aria-label="`Hapus ${item.nama}`"
                      :disabled="deletingId === item.id || isSavingStock"
                      @click="removeItem(item)"
                    >
                      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                        <path d="M4.5 7h15M10 11v6m4-6v6M6.5 7l.8 13h9.4l.8-13M9 7V4h6v3" />
                      </svg>
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
            <div class="mobile-inventory-list">
              <article v-for="item in sortedItems" :key="item.id" class="mobile-item">
                <div class="mobile-item-top">
                  <div class="item-cell">
                    <span class="item-avatar">{{ item.nama.slice(0, 1).toLocaleUpperCase("id") }}</span>
                    <span class="item-copy"><strong>{{ item.nama }}</strong><small>{{ formatId(item.id) }}</small></span>
                  </div>
                  <div class="item-actions">
                    <button
                      class="edit-button"
                      type="button"
                      :aria-label="`Edit stok ${item.nama}`"
                      :disabled="isSavingStock || deletingId === item.id"
                      @click="startStockEdit(item)"
                    >
                      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
                        <path d="m14 5 5 5M4 20l4.5-1 10-10a2.1 2.1 0 0 0-3-3l-10 10L4 20Z" />
                      </svg>
                    </button>
                    <button class="delete-button" type="button" :aria-label="`Hapus ${item.nama}`" :disabled="deletingId === item.id || isSavingStock" @click="removeItem(item)">
                      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M4.5 7h15M10 11v6m4-6v6M6.5 7l.8 13h9.4l.8-13M9 7V4h6v3" /></svg>
                    </button>
                  </div>
                </div>
                <div class="mobile-item-details">
                  <span class="category-pill">{{ item.kategori }}</span>
                  <span class="status-badge" :class="stockStatus(item.jumlah_stok).className"><i></i>{{ stockStatus(item.jumlah_stok).label }}</span>
                </div>
                <div class="mobile-item-bottom">
                  <span class="location-cell">
                    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M19 10c0 5-7 11-7 11S5 15 5 10a7 7 0 1 1 14 0Z" /><circle cx="12" cy="10" r="2.2" /></svg>
                    {{ item.lokasi_gudang }}
                  </span>
                  <strong class="mobile-stock">{{ formatNumber(item.jumlah_stok) }} <small>unit</small></strong>
                </div>
              </article>
            </div>
            <div class="table-footer">
              <span>Menampilkan <strong>{{ formatNumber(sortedItems.length) }}</strong> dari <strong>{{ formatNumber(items.length) }}</strong> barang</span>
              <span class="footer-live"><i></i> Data tersinkron</span>
            </div>
          </div>
        </section>

        <footer class="page-footer">
          <span>© 2026 Ruang Stok <i>·</i> Dashboard Inventaris</span>
          <span>Dirancang untuk operasional yang lebih tertata.</span>
        </footer>
      </div>
    </main>
  </div>
</template>
