// API Card
// API Name:         TheMealDB
// Base URL:         https://www.themealdb.com/api/json/v1/1
// Endpoint used:    /search.php?s={query}
// HTTP method:      GET
// Status code seen: 200
// Fields used:      meals[].idMeal, meals[].strMeal, meals[].strCategory,
//                   meals[].strArea, meals[].strMealThumb
// Auth: No | HTTPS: Yes | CORS: Yes (Access-Control-Allow-Origin: *)

// ---------- Step 2: TypeScript Interfaces ----------

interface Meal {
  idMeal: string;
  strMeal: string;
  strCategory: string | null;
  strArea: string | null;
  strMealThumb: string | null; // image URL
}

interface MealResponse {
  meals: Meal[] | null; // null when no results are returned
}

// ---------- Step 5: Fetch Helper with Error Handling ----------

const TIMEOUT_MS = 5000;

// Generic helper - works with any type T
async function getJSON<T>(url: string): Promise<T> {
  // Create an AbortController for the request timeout
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS); // 5000 ms

  try {
    const response = await fetch(url, { signal: controller.signal });

    // fetch() does NOT reject on 404/500 - we must check ok!
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }

    return await response.json() as T;
  } finally {
    clearTimeout(timer);
  }
}

// ---------- Step 6: The setStatus and render Functions ----------

const statusEl = document.getElementById("status") as HTMLParagraphElement;
const resultsEl = document.getElementById("results") as HTMLDivElement;
const exportBtn = document.getElementById("exportBtn") as HTMLButtonElement;

// The items currently displayed (used by the CSV export - Step 12)
let currentItems: Meal[] = [];

// Display the current status message (Loading / Loaded / No results / Error)
function setStatus(text: string): void {
  statusEl.textContent = text;
}

// Create a DOM card for one result item
// IMPORTANT: use createElement + textContent, NOT innerHTML with API data
function createCard(item: Meal): HTMLElement {
  const card = document.createElement("div");
  card.className = "card";

  if (item.strMealThumb) {
    const img = document.createElement("img");
    img.src = `${item.strMealThumb}/medium`; // smaller preview of the image
    img.alt = item.strMeal;
    img.loading = "lazy";
    card.appendChild(img);
  }

  const title = document.createElement("h3");
  title.textContent = item.strMeal; // the main field of the item

  const detail = document.createElement("p");
  detail.textContent = `${item.strCategory ?? "Unknown category"} · ${item.strArea ?? "Unknown area"}`; // a secondary field

  card.appendChild(title);
  card.appendChild(detail);
  return card;
}

// Render an array of items into the results area
function render(items: Meal[]): void {
  resultsEl.innerHTML = ""; // OK: clearing our own container
  currentItems = items;
  exportBtn.disabled = items.length === 0;

  if (items.length === 0) {
    setStatus("No results found.");
    return;
  }

  items.forEach(item => resultsEl.appendChild(createCard(item)));
  setStatus(`Loaded ${items.length} result(s).`);
}

// ---------- Step 7: Interaction Handler ----------

const searchForm = document.getElementById("searchForm") as HTMLFormElement;
const queryInput = document.getElementById("queryInput") as HTMLInputElement;
const searchBtn = document.getElementById("searchBtn") as HTMLButtonElement;

// Build the request URL with the search parameter
function buildURL(query: string): string {
  const BASE_URL = "https://www.themealdb.com/api/json/v1/1/search.php"; // base URL of the chosen API
  return `${BASE_URL}?s=${encodeURIComponent(query)}`;
}

async function search(): Promise<void> {
  const query = queryInput.value.trim();
  if (!query) {
    setStatus("Please enter a search term.");
    return;
  }

  // Disable the button while the request is in progress
  searchBtn.disabled = true;
  exportBtn.disabled = true;
  setStatus("Loading...");
  resultsEl.innerHTML = "";

  try {
    const data = await getJSON<MealResponse>(buildURL(query));
    const items: Meal[] = data.meals ?? []; // extract the array from the response
    render(items);

    // Save the last search term (Step 8)
    localStorage.setItem("lastQuery", query);

  } catch (err: unknown) {
    let msg = err instanceof Error ? err.message : "Unknown error";
    // controller.abort() rejects fetch with an AbortError -> it was our 5s timeout
    if (err instanceof DOMException && err.name === "AbortError") {
      msg = `Timeout after ${TIMEOUT_MS / 1000} seconds`;
    }
    currentItems = [];
    setStatus(`Load failed: ${msg}`);
  } finally {
    searchBtn.disabled = false; // re-enable the button
  }
}

searchForm.addEventListener("submit", (e) => {
  e.preventDefault();
  search();
});

// ---------- Step 8: Persistence with localStorage ----------

// On page load, restore the previously saved search query
window.addEventListener("DOMContentLoaded", () => {
  const lastQuery = localStorage.getItem("lastQuery");
  if (lastQuery) {
    queryInput.value = lastQuery;
    // Optional: trigger the search automatically
    search();
  }
});

// ---------- Step 12 (Bonus): CSV Export with the Blob API ----------

// Escape one CSV value: wrap it in quotes and double any inner quotes
function toCSVField(value: string | null): string {
  return `"${(value ?? "").replace(/"/g, '""')}"`;
}

function exportCSV(): void {
  if (currentItems.length === 0) {
    setStatus("Nothing to export.");
    return;
  }

  const header = ["id", "name", "category", "area", "image"];
  const rows = currentItems.map(m =>
    [m.idMeal, m.strMeal, m.strCategory, m.strArea, m.strMealThumb].map(toCSVField).join(",")
  );
  const csv = [header.join(","), ...rows].join("\r\n");

  const blob = new Blob([csv], { type: "text/csv;charset=utf-8" });
  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");
  link.href = url;
  link.download = "meals.csv";
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

exportBtn.addEventListener("click", exportCSV);
