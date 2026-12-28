const GRADE_INFO = {
  A: { title: "Grade A", desc: "Mutu terbaik" },
  B: { title: "Grade B", desc: "Mutu sedang" },
  C: { title: "Grade C", desc: "Mutu standar" },
};

const CONF_LABEL = {
  tinggi: "Keyakinan Tinggi",
  sedang: "Keyakinan Sedang",
  rendah: "Keyakinan Rendah",
};

const form = document.getElementById("predict-form");
const inpBerat = document.getElementById("berat");
const inpPanjang = document.getElementById("panjang");
const inpLingkar = document.getElementById("lingkar");
const btnSubmit = document.getElementById("btn-submit");
const btnLabel = btnSubmit.querySelector(".btn-label");
const btnReset = document.getElementById("btn-reset");

const stateEmpty = document.getElementById("state-empty");
const stateRejected = document.getElementById("state-rejected");
const rejectedList = document.getElementById("rejected-list");
const stateSuccess = document.getElementById("state-success");

const gradeBanner = document.getElementById("grade-banner");
const gradeLetter = document.getElementById("grade-letter");
const gradeTitle = document.getElementById("grade-title");
const gradeDesc = document.getElementById("grade-desc");
const confBadge = document.getElementById("confidence-badge");
const confValue = document.getElementById("confidence-value");
const altGrade = document.getElementById("alt-grade");

const warningBox = document.getElementById("warning-box");
const warningList = document.getElementById("warning-list");
const probaBars = document.getElementById("proba-bars");

const featVolume = document.getElementById("feat-volume");
const featDensity = document.getElementById("feat-density");
const featRatio = document.getElementById("feat-ratio");
const evaluatedInput = document.getElementById("evaluated-input");
const modelInfoBar = document.getElementById("model-info-bar");

function setLoading(loading) {
  btnSubmit.disabled = loading;
  btnSubmit.classList.toggle("loading", loading);
  btnLabel.textContent = loading ? "Menilai..." : "Cek Grade";
}

function showState(name) {
  stateEmpty.classList.toggle("hidden", name !== "empty");
  stateRejected.classList.toggle("hidden", name !== "rejected");
  stateSuccess.classList.toggle("hidden", name !== "success");
}

function renderList(ul, messages) {
  ul.innerHTML = "";
  for (const msg of messages) {
    const li = document.createElement("li");
    li.textContent = msg;
    ul.appendChild(li);
  }
}

function formatPct(value) {
  return `${Math.round(value * 100)}%`;
}

function renderRejected(messages) {
  renderList(rejectedList, messages);
  showState("rejected");
}

function renderSuccess(data) {
  const g = data.grade;
  const key = g.toLowerCase();
  const info = GRADE_INFO[g] || { title: `Grade ${g}`, desc: "" };

  gradeBanner.className = `grade-banner is-${key}`;
  gradeLetter.textContent = g;
  gradeTitle.textContent = info.title;
  gradeDesc.textContent = info.desc;

  const confTier = data.tingkat_keyakinan || "sedang";
  confBadge.className = `confidence-badge conf-${confTier}`;
  confBadge.textContent = CONF_LABEL[confTier] || confTier;
  confValue.textContent = formatPct(data.keyakinan);
  altGrade.textContent = data.alternatif ? `Alternatif: Grade ${data.alternatif}` : "";

  if (Array.isArray(data.peringatan) && data.peringatan.length > 0) {
    renderList(warningList, data.peringatan);
    warningBox.classList.remove("hidden");
  } else {
    warningBox.classList.add("hidden");
  }

  probaBars.innerHTML = "";
  for (const [label, prob] of Object.entries(data.probabilitas || {})) {
    const row = document.createElement("div");
    row.className = "proba-row";

    const lbl = document.createElement("span");
    lbl.className = "proba-label";
    lbl.textContent = `Grade ${label}`;

    const track = document.createElement("div");
    track.className = "proba-track";

    const fill = document.createElement("div");
    fill.className = `proba-fill fill-${label.toLowerCase()}`;
    fill.style.width = `${Math.max(0, Math.min(100, prob * 100))}%`;
    track.appendChild(fill);

    const pct = document.createElement("span");
    pct.className = "proba-pct";
    pct.textContent = formatPct(prob);

    row.append(lbl, track, pct);
    probaBars.appendChild(row);
  }

  const t = data.fitur_turunan || {};
  featVolume.textContent =
    typeof t.Volume === "number" ? `${t.Volume.toLocaleString("id-ID", { maximumFractionDigits: 0 })} cm³` : "-";
  featDensity.textContent =
    typeof t.Density === "number" ? `${t.Density.toFixed(4)} g/cm³` : "-";
  featRatio.textContent =
    typeof t.Rasio_L_C === "number" ? t.Rasio_L_C.toFixed(3) : "-";

  const inp = data.input || {};
  if (typeof inp.Weight === "number") {
    evaluatedInput.textContent = `Input dinilai: Berat ${inp.Weight} g · Panjang ${inp.Length} cm · Lingkar ${inp.Circumference} cm`;
  } else {
    evaluatedInput.textContent = "";
  }

  showState("success");
}

function updateHints(batas) {
  if (!batas) return;
  if (batas.Weight) {
    document.getElementById("hint-berat").textContent =
      `Batas wajar: ${batas.Weight[0]}–${batas.Weight[1]} g · timbangan dapur`;
  }
  if (batas.Length) {
    document.getElementById("hint-panjang").textContent =
      `Batas wajar: ${batas.Length[0]}–${batas.Length[1]} cm · dari pangkal ke ujung`;
  }
  if (batas.Circumference) {
    document.getElementById("hint-lingkar").textContent =
      `Batas wajar: ${batas.Circumference[0]}–${batas.Circumference[1]} cm · lingkar bagian tengah`;
  }
}

async function loadModelInfo() {
  try {
    const res = await fetch("/api/model-info");
    if (!res.ok) throw new Error("Gagal memuat info model");
    const info = await res.json();

    updateHints(info.batas_fisik);

    const m = info.metrik || {};
    const parts = [];
    if (info.nama_model) {
      parts.push(`<span>Model aktif: <strong>${info.nama_model}</strong></span>`);
    }
    if (typeof m.n_data === "number") {
      parts.push(`<span>Data: <strong>${m.n_data}</strong> buah</span>`);
    }
    if (typeof m.akurasi_holdout === "number") {
      parts.push(`<span>Akurasi uji: <strong>${Math.round(m.akurasi_holdout * 100)}%</strong></span>`);
    }
    if (info.tanggal_latih) {
      parts.push(`<span>Dilatih: <strong>${info.tanggal_latih}</strong></span>`);
    }
    if (info.sumber_dataset) {
      parts.push(`<span>Dataset: ${info.sumber_dataset}</span>`);
    }
    modelInfoBar.innerHTML = parts.join('<span class="info-dot">•</span>');
  } catch (_err) {
    modelInfoBar.innerHTML = "<span>Info model tidak dapat dimuat.</span>";
  }
}

form.addEventListener("submit", async (e) => {
  e.preventDefault();

  const rawBerat = inpBerat.value.trim();
  const rawPanjang = inpPanjang.value.trim();
  const rawLingkar = inpLingkar.value.trim();

  if (!rawBerat || !rawPanjang || !rawLingkar) {
    renderRejected(["Mohon isi berat, panjang, dan lingkar buah terlebih dahulu."]);
    return;
  }

  setLoading(true);
  try {
    const res = await fetch("/api/predict", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        berat: Number(rawBerat),
        panjang: Number(rawPanjang),
        lingkar: Number(rawLingkar),
      }),
    });

    if (!res.ok) {
      throw new Error(`HTTP ${res.status}`);
    }

    const data = await res.json();
    if (data.status === "ditolak") {
      renderRejected(data.peringatan || ["Input tidak valid."]);
    } else {
      renderSuccess(data);
    }
  } catch (_err) {
    renderRejected([
      "Tidak dapat terhubung ke server prediksi. Pastikan server FastAPI sedang berjalan.",
    ]);
  } finally {
    setLoading(false);
  }
});

btnReset.addEventListener("click", () => {
  form.reset();
  showState("empty");
  inpBerat.focus();
});

loadModelInfo();
