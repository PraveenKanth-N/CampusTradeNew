// main.js — CampusTrade+ Enhanced MVP (Offline Simulation)

document.addEventListener("DOMContentLoaded", () => {
  const page = document.body.getAttribute("data-page");

  // Fetch stored data safely
  const items = JSON.parse(localStorage.getItem("items") || "[]");
  const dealers = JSON.parse(localStorage.getItem("dealers") || "[]");

  // Initialize pages
  if (page === "seller") initSeller(items);
  if (page === "buyer") initBuyer(items);
  if (page === "dealer") initDealer(dealers);
  if (page === "admin") initAdmin(items);
});

// ✅ SELLER PAGE
function initSeller(items) {
  const form = document.querySelector("form");
  form.addEventListener("submit", (e) => {
    e.preventDefault();

    const itemName = form.querySelector("input[type='text']").value.trim();
    const price = form.querySelector("input[type='number']").value.trim();
    const desc = form.querySelector("textarea").value.trim();

    if (!itemName || !price || !desc) {
      alert("⚠️ Please fill all fields!");
      return;
    }

    const newItem = {
      id: Date.now(),
      name: itemName,
      price,
      desc,
      seller: "VIT Student",
      status: "pending",
      timestamp: new Date().toLocaleString()
    };

    items.push(newItem);
    localStorage.setItem("items", JSON.stringify(items));

    alert("✅ Item submitted for admin approval!");
    form.reset();
  });
}

// ✅ BUYER PAGE
function initBuyer(items) {
  const section = document.querySelector(".grid");
  section.innerHTML = "";

  const approvedItems = items.filter((i) => i.status === "approved");

  if (approvedItems.length === 0) {
    section.innerHTML = "<p>No approved items available at the moment.</p>";
    return;
  }

  approvedItems.forEach((item) => {
    const div = document.createElement("div");
    div.className = "product-card";
    div.innerHTML = `
      <h3>${item.name}</h3>
      <p>💰 Price: ₹${item.price}</p>
      <p>👤 Seller: ${item.seller}</p>
      <p>🕓 Posted on: ${item.timestamp}</p>
      <p>${item.desc}</p>
      <button class="btn-primary">Buy Now</button>
    `;
    section.appendChild(div);
  });
}

// ✅ DEALER PAGE
function initDealer() {
  let coins = parseInt(localStorage.getItem("dealerCoins") || "85");
  const coinDisplay = document.getElementById("coin-count");
  coinDisplay.textContent = coins;

  document.getElementById("promote-btn").addEventListener("click", () => {
    coins += 5;
    localStorage.setItem("dealerCoins", coins);
    coinDisplay.textContent = coins;

    alert("⭐ You earned 5 CampusCoins for promoting an item!");
  });
}

// ✅ ADMIN PAGE
function initAdmin(items) {
  const section = document.querySelector(".grid");
  section.innerHTML = "";

  if (items.length === 0) {
    section.innerHTML = "<p>No pending items yet.</p>";
    return;
  }

  items.forEach((item) => {
    const div = document.createElement("div");
    div.className = "product-card";
    div.innerHTML = `
      <h3>${item.name}</h3>
      <p>💰 ₹${item.price}</p>
      <p>${item.desc}</p>
      <p><strong>Status:</strong> ${item.status}</p>
      <p>📅 ${item.timestamp}</p>
      <button class="btn-primary" onclick="approveItem(${item.id})">Approve</button>
      <button class="btn-secondary" onclick="rejectItem(${item.id})">Reject</button>
    `;
    section.appendChild(div);
  });
}

function approveItem(id) {
  const items = JSON.parse(localStorage.getItem("items") || "[]");
  const item = items.find((i) => i.id === id);
  if (item) item.status = "approved";
  localStorage.setItem("items", JSON.stringify(items));
  alert("✅ Item approved successfully!");
  location.reload();
}

function rejectItem(id) {
  const items = JSON.parse(localStorage.getItem("items") || "[]");
  const updated = items.filter((i) => i.id !== id);
  localStorage.setItem("items", JSON.stringify(updated));
  alert("❌ Item rejected and removed.");
  location.reload();
}
