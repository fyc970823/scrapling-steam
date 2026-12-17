const $ = (id) => document.getElementById(id);

function setStatus(text, isError = false) {
  const el = $("status");
  el.textContent = text;
  el.className = "status" + (isError ? " error" : "");
  return el;
}

async function loadOptions() {
  const res = await fetch("/api/options");
  const opt = await res.json();

  opt.tags.forEach((t) => {
    const label = document.createElement("label");
    label.className = "chip";
    const cb = document.createElement("input");
    cb.type = "checkbox";
    cb.value = t.id;
    const span = document.createElement("span");
    span.textContent = t.name;
    label.append(cb, span);
    $("tags").appendChild(label);
  });

  opt.sorts.forEach((s) => {
    const o = document.createElement("option");
    o.value = s.id;
    o.textContent = s.name;
    $("sort").appendChild(o);
  });
}

function makeCard(g) {
  const card = document.createElement("div");
  card.className = "card";

  const imgBox = document.createElement("div");
  if (g.img && g.img.startsWith("https://")) {
    const im = document.createElement("img");
    im.src = g.img;
    im.alt = "";
    im.loading = "lazy";
    imgBox.appendChild(im);
  }

  const info = document.createElement("div");

  const h = document.createElement("h3");
  const a = document.createElement("a");
  a.textContent = g.name;
  a.href = g.link;
  a.target = "_blank";
  a.rel = "noopener";
  h.appendChild(a);

  const rel = document.createElement("div");
  rel.className = "meta";
  rel.textContent = "發售日：" + g.released;

  const price = document.createElement("div");
  price.className = "price";
  price.textContent = g.price;
  if (g.discount) {
    const off = document.createElement("span");
    off.className = "off";
    off.textContent = g.discount;
    price.appendChild(off);
  }

  const rv = document.createElement("div");
  rv.className = "meta " + (g.pct >= 70 ? "good" : g.pct >= 0 && g.pct < 40 ? "badr" : "");
  rv.textContent = g.review;

  info.append(h, rel, price, rv);
  card.append(imgBox, info);
  return card;
}

function render(data, priceFiltered, priceText) {
  const box = $("results");
  box.innerHTML = "";

  if (data.count === 0) {
    if (priceFiltered && data.raw_count > 0) {
      setStatus(`Steam 找到 ${data.raw_count} 款，但沒有任何一款符合價格 ${priceText}。`);
    } else {
      setStatus("沒有符合條件的遊戲，換個條件試試。");
    }
    return;
  }

  setStatus(`找到 ${data.count} 款`);
  data.games.forEach((g) => box.appendChild(makeCard(g)));
}

$("form").addEventListener("submit", async (e) => {
  e.preventDefault();

  const p = new URLSearchParams();
  const q = $("q").value.trim();
  if (q) p.set("q", q);
  document.querySelectorAll("#tags input:checked").forEach((cb) => p.append("tags", cb.value));
  if ($("min").value) p.set("min_price", $("min").value);
  if ($("max").value !== "") p.set("max_price", $("max").value);
  p.set("sort", $("sort").value);
  if ($("specials").checked) p.set("specials", "true");
  if ($("free").checked) p.set("free_only", "true");

  setStatus("搜尋中…");
  $("go").disabled = true;
  $("results").innerHTML = "";

  try {
    const res = await fetch("/api/search?" + p.toString());
    const data = await res.json();
    if (!res.ok) {
      throw new Error(typeof data.detail === "string" ? data.detail : "輸入格式不正確");
    }
    const minV = Number($("min").value || 0);
    const maxRaw = $("max").value;
    const priceFiltered = minV > 0 || maxRaw !== "";
    const priceText = `NT$${minV}～${maxRaw !== "" ? "NT$" + maxRaw : "不限"}`;
    render(data, priceFiltered, priceText);
  } catch (err) {
    setStatus("錯誤：" + err.message, true);
  } finally {
    $("go").disabled = false;
  }
});

loadOptions().catch(() => setStatus("無法載入選項，請確認後端有啟動。", true));