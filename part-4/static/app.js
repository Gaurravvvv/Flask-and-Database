const outEl = document.getElementById("out");
const healthDot = document.getElementById("healthDot");
const healthText = document.getElementById("healthText");

const authorSelect = document.getElementById("authorSelect");
const bookAuthorSelect = document.getElementById("bookAuthorSelect");
const bookMoveAuthorSelect = document.getElementById("bookMoveAuthorSelect");
const bookSelect = document.getElementById("bookSelect");

function pretty(obj) {
  return JSON.stringify(obj, null, 2);
}

function setOutput(obj) {
  outEl.textContent = typeof obj === "string" ? obj : pretty(obj);
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  const isJson = (res.headers.get("content-type") || "").includes("application/json");
  const body = isJson ? await res.json() : await res.text();
  if (!res.ok) {
    const err = typeof body === "string" ? { error: body } : body;
    throw new Error(`HTTP ${res.status}: ${pretty(err)}`);
  }
  return body;
}

function setSelectOptions(select, items, { valueKey = "id", labelFn } = {}) {
  select.innerHTML = "";
  for (const [idx, item] of items.entries()) {
    const opt = document.createElement("option");
    opt.value = item[valueKey];
    opt.textContent = labelFn ? labelFn(item, idx) : String(item[valueKey]);
    select.appendChild(opt);
  }
}

async function refreshLists() {
  const authorsRes = await api("/api/authors");
  const booksRes = await api("/api/books");

  const authors = authorsRes.authors || [];
  const books = booksRes.books || [];

  setSelectOptions(authorSelect, authors, {
    labelFn: (a, idx) => `${idx + 1} — ${a.name}${a.email ? ` (${a.email})` : ""} [id=${a.id}]`,
  });
  setSelectOptions(bookAuthorSelect, authors, {
    labelFn: (a, idx) => `${idx + 1} — ${a.name} [id=${a.id}]`,
  });
  setSelectOptions(bookMoveAuthorSelect, authors, {
    labelFn: (a, idx) => `${idx + 1} — ${a.name} [id=${a.id}]`,
  });
  setSelectOptions(bookSelect, books, {
    labelFn: (b, idx) => `${idx + 1} — ${b.title} (author_id=${b.author_id}, id=${b.id})`,
  });

  setOutput({
    success: true,
    message: "Lists refreshed",
    authors_count: authors.length,
    books_count: books.length,
  });
}

document.getElementById("btnHealth").addEventListener("click", async () => {
  try {
    const data = await api("/api/health");
    healthDot.classList.remove("bad");
    healthDot.classList.add("ok");
    healthText.textContent = "API OK";
    setOutput(data);
  } catch (e) {
    healthDot.classList.remove("ok");
    healthDot.classList.add("bad");
    healthText.textContent = "API FAILED";
    setOutput(String(e));
  }
});

document.getElementById("btnRefresh").addEventListener("click", async () => {
  try {
    await refreshLists();
  } catch (e) {
    setOutput(String(e));
  }
});

document.getElementById("btnDumpAuthors").addEventListener("click", async () => {
  try {
    setOutput(await api("/api/authors"));
  } catch (e) {
    setOutput(String(e));
  }
});

document.getElementById("btnDumpBooks").addEventListener("click", async () => {
  try {
    setOutput(await api("/api/books"));
  } catch (e) {
    setOutput(String(e));
  }
});

document.getElementById("btnCreateAuthor").addEventListener("click", async () => {
  try {
    const name = document.getElementById("authorName").value.trim();
    const email = document.getElementById("authorEmail").value.trim();
    const payload = { name };
    if (email) payload.email = email;
    const data = await api("/api/authors", { method: "POST", body: JSON.stringify(payload) });
    setOutput(data);
    await refreshLists();
  } catch (e) {
    setOutput(String(e));
  }
});

document.getElementById("btnGetAuthor").addEventListener("click", async () => {
  try {
    const id = authorSelect.value;
    const include = document.getElementById("includeBooks").value;
    setOutput(await api(`/api/authors/${id}?include_books=${include}`));
  } catch (e) {
    setOutput(String(e));
  }
});

document.getElementById("btnUpdateAuthor").addEventListener("click", async () => {
  try {
    const id = authorSelect.value;
    const name = document.getElementById("authorNewName").value;
    const email = document.getElementById("authorNewEmail").value;
    const payload = {};
    if (name !== "") payload.name = name;
    if (email !== "") payload.email = email;
    const data = await api(`/api/authors/${id}`, { method: "PUT", body: JSON.stringify(payload) });
    setOutput(data);
    await refreshLists();
  } catch (e) {
    setOutput(String(e));
  }
});

document.getElementById("btnDeleteAuthor").addEventListener("click", async () => {
  try {
    const id = authorSelect.value;
    const data = await api(`/api/authors/${id}`, { method: "DELETE" });
    setOutput(data);
    await refreshLists();
  } catch (e) {
    setOutput(String(e));
  }
});

document.getElementById("btnCreateBook").addEventListener("click", async () => {
  try {
    const title = document.getElementById("bookTitle").value.trim();
    const yearRaw = document.getElementById("bookYear").value.trim();
    const isbn = document.getElementById("bookIsbn").value.trim();
    const author_id = Number(bookAuthorSelect.value);
    const payload = { title, author_id };
    if (yearRaw) payload.year = Number(yearRaw);
    if (isbn) payload.isbn = isbn;
    const data = await api("/api/books", { method: "POST", body: JSON.stringify(payload) });
    setOutput(data);
    await refreshLists();
  } catch (e) {
    setOutput(String(e));
  }
});

document.getElementById("btnGetBook").addEventListener("click", async () => {
  try {
    const id = bookSelect.value;
    setOutput(await api(`/api/books/${id}`));
  } catch (e) {
    setOutput(String(e));
  }
});

document.getElementById("btnUpdateBook").addEventListener("click", async () => {
  try {
    const id = bookSelect.value;
    const title = document.getElementById("bookNewTitle").value;
    const year = document.getElementById("bookNewYear").value;
    const isbn = document.getElementById("bookNewIsbn").value;
    const moveAuthorId = bookMoveAuthorSelect.value;

    const payload = {};
    if (title !== "") payload.title = title;
    if (year !== "") payload.year = year === "" ? null : Number(year);
    if (isbn !== "") payload.isbn = isbn; // blank clears on backend
    if (moveAuthorId !== "") payload.author_id = Number(moveAuthorId);

    const data = await api(`/api/books/${id}`, { method: "PUT", body: JSON.stringify(payload) });
    setOutput(data);
    await refreshLists();
  } catch (e) {
    setOutput(String(e));
  }
});

document.getElementById("btnDeleteBook").addEventListener("click", async () => {
  try {
    const id = bookSelect.value;
    const data = await api(`/api/books/${id}`, { method: "DELETE" });
    setOutput(data);
    await refreshLists();
  } catch (e) {
    setOutput(String(e));
  }
});

// Initial load
refreshLists().catch((e) => setOutput(String(e)));

