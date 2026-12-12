import { useState, useEffect } from "react";
import { login, register, apiGet, apiPost, apiPatch, apiDelete, apiPut } from "./api.js";

// Cover gradients by category — gives each book a colored "cover"
const COVER_GRADIENTS = [
  ["#667eea", "#764ba2"], ["#f093fb", "#f5576c"], ["#4facfe", "#00f2fe"],
  ["#43e97b", "#38f9d7"], ["#fa709a", "#fee140"], ["#30cfd0", "#330867"],
  ["#a8edea", "#fed6e3"], ["#ff9a9e", "#fecfef"], ["#ffecd2", "#fcb69f"],
  ["#84fab0", "#8fd3f4"],
];
function coverGradient(book) {
  const idx = (book.id || 0) % COVER_GRADIENTS.length;
  const [a, b] = COVER_GRADIENTS[idx];
  return `linear-gradient(135deg, ${a}, ${b})`;
}
function stars(rating) {
  if (!rating) return "☆☆☆☆☆";
  return "★★★★★".slice(0, Math.round(rating)) + "☆☆☆☆☆".slice(0, 5 - Math.round(rating));
}

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("token") || "");
  const [role, setRole] = useState(localStorage.getItem("role") || "");
  const [tab, setTab] = useState("home");
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    if (token) { localStorage.setItem("token", token); localStorage.setItem("role", role); }
  }, [token, role]);

  const logout = () => { setToken(""); setRole(""); localStorage.clear(); };

  if (!token) return <AuthScreen onLogin={(t, r) => { setToken(t); setRole(r); }} />;

  const navItems = [
    { id: "home", label: "Home", icon: "🏠", section: "Browse" },
    { id: "catalog", label: "Book Catalog", icon: "📚", section: "Browse" },
    { id: "smart", label: "Smart Search", icon: "🔍", section: "Browse" },
    { id: "issues", label: "My Issues", icon: "📖", section: "My Account" },
    { id: "recs", label: "Recommendations", icon: "✨", section: "My Account" },
    { id: "fines", label: "Fines", icon: "💰", section: "My Account" },
    { id: "notif", label: "Notifications", icon: "🔔", section: "My Account" },
  ];
  if (role !== "student") {
    navItems.push({ id: "students", label: "Students", icon: "🎓", section: "Librarian" });
    navItems.push({ id: "manage", label: "Manage Books", icon: "📝", section: "Librarian" });
    navItems.push({ id: "admin", label: "Dashboard", icon: "📊", section: "Librarian" });
  }

  const sections = [...new Set(navItems.map(n => n.section))];

  return (
    <div className="layout">
      {sidebarOpen && <div className="overlay show" onClick={() => setSidebarOpen(false)} />}
      <div className={`sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="sidebar-header">
          <span className="logo">📚 Smart Library</span>
        </div>
        <div className="sidebar-header" style={{ borderBottom: "none", paddingBottom: 0 }}>
          <span className="sub">Cloud-Native Library System</span>
        </div>
        {sections.map(sec => (
          <div key={sec}>
            <div className="nav-section">{sec}</div>
            {navItems.filter(n => n.section === sec).map(n => (
              <div key={n.id} className={`nav-item ${tab === n.id ? "active" : ""}`}
                   onClick={() => { setTab(n.id); setSidebarOpen(false); }}>
                <span className="icon">{n.icon}</span>
                <span>{n.label}</span>
              </div>
            ))}
          </div>
        ))}
        <div className="sidebar-footer">
          <div className="user-name">{role === "student" ? "Student" : "Librarian"}</div>
          <div>Logged in</div>
          <span className="logout" onClick={logout}>Sign out →</span>
        </div>
      </div>

      <div className="main">
        <TopBar token={token} onMenu={() => setSidebarOpen(true)} />
        <div className="content">
          {tab === "home" && <Home token={token} role={role} setTab={setTab} />}
          {tab === "catalog" && <Catalog token={token} role={role} />}
          {tab === "smart" && <SmartSearch token={token} />}
          {tab === "issues" && <MyIssues token={token} role={role} />}
          {tab === "recs" && <Recommendations token={token} />}
          {tab === "fines" && <Fines token={token} role={role} />}
          {tab === "notif" && <Notifications token={token} />}
          {tab === "students" && <StudentManagement token={token} />}
          {tab === "manage" && <BookManagement token={token} />}
          {tab === "admin" && <Dashboard token={token} />}
        </div>
      </div>
    </div>
  );
}

// ===== Top bar with search =====
function TopBar({ token, onMenu }) {
  const [q, setQ] = useState("");
  const [smart, setSmart] = useState(false);
  const search = () => {
    const params = new URLSearchParams();
    if (q) params.set("q", q);
    if (smart) window.location.hash = `#/smart?q=${encodeURIComponent(q)}`;
    else window.location.hash = `#/catalog?q=${encodeURIComponent(q)}`;
    window.dispatchEvent(new HashChangeEvent("hashchange"));
  };
  return (
    <div className="topbar">
      <button className="menu-btn" onClick={onMenu} style={{ color: "var(--accent)" }}>☰</button>
      <div className="search-box">
        <input placeholder="Search books by title, author, or keyword…" value={q}
               onChange={e => setQ(e.target.value)} onKeyDown={e => e.key === "Enter" && search()} />
        <button className="search-btn" onClick={search}>🔍</button>
      </div>
      <label className="smart-toggle">
        <input type="checkbox" checked={smart} onChange={e => setSmart(e.target.checked)} />
        Smart Search
      </label>
    </div>
  );
}

// ===== Home — student dashboard with stats + recent books =====
function Home({ token, role, setTab }) {
  const [stats, setStats] = useState(null);
  const [recent, setRecent] = useState([]);
  const [notifCount, setNotifCount] = useState(0);

  useEffect(() => {
    if (role === "student") {
      apiGet("/api/v1/issues", token).then(issues => {
        const active = issues.filter(i => i.status === "active");
        const overdue = active.filter(i => new Date(i.due_date) < new Date());
        setStats({ active: active.length, overdue: overdue.length, total: issues.length });
      }).catch(() => setStats({ active: 0, overdue: 0, total: 0 }));
      apiGet("/api/v1/notifications/unread-count", token).then(r => setNotifCount(r.unread)).catch(() => {});
    }
    apiGet("/api/v1/books", token).then(books => setRecent(books.slice(0, 10))).catch(() => {});
  }, [token, role]);

  return (
    <div>
      <h2 className="page-title">Welcome back 👋</h2>
      <p className="page-subtitle">Browse, borrow, and discover books in your smart library.</p>

      {role === "student" && stats && (
        <div className="stats-grid">
          <div className="stat-card issued">
            <div className="stat-icon">📖</div>
            <div className="stat-body"><div className="num">{stats.active}</div><div className="label">Active Issues</div></div>
          </div>
          <div className="stat-card overdue">
            <div className="stat-icon">⏰</div>
            <div className="stat-body"><div className="num" style={{ color: "var(--red)" }}>{stats.overdue}</div><div className="label">Overdue</div></div>
          </div>
          <div className="stat-card borrowed">
            <div className="stat-icon">✅</div>
            <div className="stat-body"><div className="num">{stats.total}</div><div className="label">Total Borrowed</div></div>
          </div>
          <div className="stat-card fine">
            <div className="stat-icon">🔔</div>
            <div className="stat-body"><div className="num">{notifCount}</div><div className="label">Unread Alerts</div></div>
          </div>
        </div>
      )}

      <h3 className="section-title">📚 Recently Added</h3>
      <div className="book-grid">
        {recent.map(b => <BookTile key={b.id} book={b} token={token} role={role} />)}
      </div>
      <div style={{ textAlign: "center", marginTop: 16 }}>
        <button className="btn" onClick={() => setTab("catalog")}>View Full Catalog →</button>
      </div>
    </div>
  );
}

// ===== Catalog — full book grid with search =====
function Catalog({ token, role }) {
  const [q, setQ] = useState("");
  const [books, setBooks] = useState([]);
  const [err, setErr] = useState("");

  const search = async () => {
    setErr("");
    try {
      const params = q ? `?q=${encodeURIComponent(q)}` : "";
      setBooks(await apiGet(`/api/v1/books${params}`, token));
    } catch (e) { setErr(e.message); }
  };
  useEffect(() => { search(); /* eslint-disable-next-line */ }, []);

  return (
    <div>
      <h2 className="page-title">Book Catalog</h2>
      <p className="page-subtitle">{books.length} books available · search by title, author, or keyword</p>
      <div className="flex-gap" style={{ marginBottom: 16 }}>
        <input className="search-box" style={{ flex: 1, padding: "9px 14px", border: "1px solid var(--border)", borderRadius: 6, fontSize: ".85rem" }}
               placeholder="Filter books…" value={q} onChange={e => setQ(e.target.value)} onKeyDown={e => e.key === "Enter" && search()} />
        <button className="btn" onClick={search}>Search</button>
      </div>
      {err && <div className="error-banner">{err}</div>}
      {books.length === 0 ? <EmptyState emoji="📚" text="No books found" /> : (
        <div className="book-grid">
          {books.map(b => <BookTile key={b.id} book={b} token={token} role={role} onRefresh={search} />)}
        </div>
      )}
    </div>
  );
}

// ===== Book tile (Amazon-style card) =====
function BookTile({ book, token, role, onRefresh }) {
  const [err, setErr] = useState("");
  const issue = async () => {
    setErr("");
    try {
      await apiPost("/api/v1/issues", { book_id: book.id }, token);
      if (onRefresh) onRefresh();
    } catch (e) { setErr(e.message); }
  };
  const title = book.title;
  const author = book.authors?.map(a => a.author.name).join(", ") || "Unknown";
  const avail = book.available_copies;
  const cats = book.categories?.map(c => c.category.name) || [];

  return (
    <div className="book-tile">
      <div className="book-cover">
        <div className="gradient" style={{ background: coverGradient(book) }}></div>
        <div className="cover-title">{title}</div>
      </div>
      <div className="book-info">
        <div className="b-title">{title}</div>
        <div className="b-author">{author}</div>
        <div className="b-rating">
          <span className="stars">{stars(book.avg_rating)}</span>
          <span className="rating-text">{book.avg_rating ? book.avg_rating.toFixed(1) : "New"}</span>
        </div>
        <div className="b-meta">📍 {book.location_rack || "—"} · 📋 {book.edition || "1st"}</div>
        {cats.length > 0 && (
          <div style={{ marginBottom: 8 }}>
            {cats.slice(0, 2).map(c => <span key={c} className="tag-chip">{c}</span>)}
          </div>
        )}
        <div className="b-actions">
          {avail > 0
            ? <span className="avail-badge avail-yes">● In Stock ({avail})</span>
            : <span className="avail-badge avail-no">● Out of Stock</span>}
          {role === "student" && avail > 0 && (
            <button className="btn btn-primary btn-sm" style={{ marginLeft: 8 }} onClick={issue}>Issue</button>
          )}
          {err && <div style={{ color: "var(--red)", fontSize: ".7rem", marginTop: 4 }}>{err}</div>}
        </div>
      </div>
    </div>
  );
}

// ===== Smart Search =====
function SmartSearch({ token }) {
  const [q, setQ] = useState("");
  const [results, setResults] = useState([]);
  const [searched, setSearched] = useState(false);

  const search = async () => {
    if (!q.trim()) return;
    try {
      setResults(await apiGet(`/api/v1/books/smart-search?q=${encodeURIComponent(q)}`, token));
      setSearched(true);
    } catch (e) { setResults([]); setSearched(true); }
  };

  return (
    <div>
      <h2 className="page-title">🔍 Smart Search</h2>
      <p className="page-subtitle">Semantic search — describe what you're looking for in natural language.</p>
      <div className="flex-gap" style={{ marginBottom: 16, maxWidth: 640 }}>
        <input style={{ flex: 1, padding: "10px 14px", border: "2px solid var(--border)", borderRadius: 6, fontSize: ".88rem" }}
               placeholder='e.g. "books related to artificial intelligence"'
               value={q} onChange={e => setQ(e.target.value)} onKeyDown={e => e.key === "Enter" && search()} />
        <button className="btn btn-primary" onClick={search}>Smart Search</button>
      </div>
      {searched && results.length === 0 && <EmptyState emoji="🔍" text="No semantic matches found" />}
      <div className="card">
        <div className="card-body">
          {results.map((r, i) => (
            <div className="smart-result" key={r.id}>
              <div className="sr-rank">#{i + 1}</div>
              <div className="sr-body">
                <div className="sr-title">{r.title}</div>
                <div className="sr-meta">{r.authors?.join(", ") || "—"} · {r.tags || "no tags"}</div>
                <div className="flex-gap" style={{ marginTop: 6 }}>
                  <div className="match-bar"><div className="match-fill" style={{ width: `${Math.round(r.score * 100)}%` }}></div></div>
                  <span className="rating-text">{Math.round(r.score * 100)}% match</span>
                  {r.available_copies > 0
                    ? <span className="avail-badge avail-yes">In Stock</span>
                    : <span className="avail-badge avail-no">Unavailable</span>}
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

// ===== My Issues =====
function MyIssues({ token, role }) {
  const [issues, setIssues] = useState([]);
  const [err, setErr] = useState("");
  const load = async () => { try { setIssues(await apiGet("/api/v1/issues", token)); } catch (e) { setErr(e.message); } };
  useEffect(() => { load(); /* eslint-disable-next-line */ }, []);
  const ret = async (id) => { try { await apiPost(`/api/v1/issues/${id}/return`, {}, token); load(); } catch (e) { setErr(e.message); } };
  const overdue = (d) => new Date(d) < new Date();

  return (
    <div>
      <h2 className="page-title">📖 My Issues</h2>
      <p className="page-subtitle">Track your borrowed books, due dates, and returns.</p>
      {err && <div className="error-banner">{err}</div>}
      {issues.length === 0 ? <EmptyState emoji="📖" text="No books issued yet. Browse the catalog to get started!" /> : (
        <div className="card">
          <div className="card-header">Active & Past Issues ({issues.length})</div>
          <div className="card-body">
            {issues.map(i => (
              <div className="list-row" key={i.id}>
                <div className="lr-main">
                  <div className="lr-title">Book #{i.book_id}</div>
                  <div className="lr-sub">Issued: {i.issued_at?.slice(0, 10)} · Due: {i.due_date}</div>
                </div>
                <div className="lr-actions">
                  {i.status === "active" ? (
                    overdue(i.due_date)
                      ? <span className="badge badge-red">Overdue</span>
                      : <span className="badge badge-green">Active</span>
                  ) : <span className="badge badge-blue">Returned</span>}
                  {i.status === "active" && <button className="btn btn-sm" onClick={() => ret(i.id)}>Return</button>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ===== Recommendations =====
function Recommendations({ token }) {
  const [recs, setRecs] = useState([]);
  useEffect(() => { apiGet("/api/v1/smart/recommendations", token).then(setRecs).catch(() => {}); /* eslint-disable-next-line */ }, []);
  return (
    <div>
      <h2 className="page-title">✨ Recommended for You</h2>
      <p className="page-subtitle">Personalized picks based on your borrowing history and reading patterns.</p>
      {recs.length === 0 ? <EmptyState emoji="✨" text="No recommendations yet — borrow a few books to get personalized picks!" /> : (
        <div className="book-grid">
          {recs.map(b => <BookTile key={b.id} book={b} token={token} role="student" />)}
        </div>
      )}
    </div>
  );
}

// ===== Fines =====
function Fines({ token, role }) {
  const [fines, setFines] = useState([]);
  const [err, setErr] = useState("");
  const load = async () => { try { setFines(await apiGet("/api/v1/fines", token)); } catch (e) { setErr(e.message); } };
  useEffect(() => { load(); /* eslint-disable-next-line */ }, []);
  const pay = async (id) => { try { await apiPost(`/api/v1/fines/${id}/pay`, {}, token); load(); } catch (e) { setErr(e.message); } };
  const unpaidTotal = fines.filter(f => f.status === "unpaid").reduce((s, f) => s + f.amount, 0);

  return (
    <div>
      <h2 className="page-title">💰 Fines</h2>
      <p className="page-subtitle">{fines.filter(f => f.status === "unpaid").length} unpaid fines · Total due: ₹{unpaidTotal.toFixed(2)}</p>
      {err && <div className="error-banner">{err}</div>}
      {fines.length === 0 ? <EmptyState emoji="🎉" text="No fines! You're all clear." /> : (
        <div className="card">
          <div className="card-header">Fine History</div>
          <div className="card-body">
            {fines.map(f => (
              <div className="list-row" key={f.id}>
                <div className="lr-main">
                  <div className="lr-title">₹{f.amount.toFixed(2)}</div>
                  <div className="lr-sub">{f.days_late} days late · {f.created_at?.slice(0, 10)}</div>
                </div>
                <div className="lr-actions">
                  {f.status === "unpaid"
                    ? <button className="btn btn-primary btn-sm" onClick={() => pay(f.id)}>Pay Now</button>
                    : <span className="badge badge-green">{f.status}</span>}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ===== Notifications =====
function Notifications({ token }) {
  const [items, setItems] = useState([]);
  useEffect(() => { apiGet("/api/v1/notifications", token).then(setItems).catch(() => {}); /* eslint-disable-next-line */ }, []);
  const markAll = async () => {
    try { await apiPost("/api/v1/notifications/read-all", {}, token); setItems(items.map(n => ({ ...n, is_read: true }))); } catch (e) {}
  };
  return (
    <div>
      <h2 className="page-title">🔔 Notifications</h2>
      <p className="page-subtitle">{items.filter(n => !n.is_read).length} unread</p>
      {items.length === 0 ? <EmptyState emoji="🔔" text="No notifications yet" /> : (
        <div className="card">
          <div className="card-header">
            <span>Recent ({items.length})</span>
            {items.some(n => !n.is_read) && <button className="btn btn-sm" onClick={markAll}>Mark all read</button>}
          </div>
          <div className="card-body">
            {items.map(n => (
              <div className="list-row" key={n.id}>
                <div className="lr-main">
                  <div className="lr-title">{n.title}</div>
                  <div className="lr-sub">{n.message}</div>
                </div>
                {!n.is_read ? <span className="badge badge-yellow">New</span> : <span className="badge badge-blue">{n.type}</span>}
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ===== Librarian Dashboard =====
function Dashboard({ token }) {
  const [overview, setOverview] = useState(null);
  const [popular, setPopular] = useState([]);
  const [cats, setCats] = useState([]);
  const [fines, setFines] = useState([]);

  useEffect(() => {
    apiGet("/api/v1/smart/reports/overview", token).then(setOverview).catch(() => {});
    apiGet("/api/v1/smart/reports/popular-books", token).then(setPopular).catch(() => {});
    apiGet("/api/v1/smart/reports/category-distribution", token).then(setCats).catch(() => {});
    apiGet("/api/v1/smart/reports/top-fines", token).then(setFines).catch(() => {});
  }, [token]);

  if (!overview) return <EmptyState emoji="📊" text="Loading dashboard..." />;

  const maxCat = Math.max(...cats.map(c => c.books), 1);

  return (
    <div>
      <h2 className="page-title">📊 Library Dashboard</h2>
      <p className="page-subtitle">Overview of library operations and analytics.</p>

      <div className="stats-grid">
        <div className="stat-card issued"><div className="stat-icon">📚</div><div className="stat-body"><div className="num">{overview.total_book_copies}</div><div className="label">Total Copies</div></div></div>
        <div className="stat-card borrowed"><div className="stat-icon">✅</div><div className="stat-body"><div className="num">{overview.available_copies}</div><div className="label">Available</div></div></div>
        <div className="stat-card fine"><div className="stat-icon">📖</div><div className="stat-body"><div className="num">{overview.active_issues}</div><div className="label">Active Issues</div></div></div>
        <div className="stat-card overdue"><div className="stat-icon">⏰</div><div className="stat-body"><div className="num" style={{ color: "var(--red)" }}>{overview.overdue_issues}</div><div className="label">Overdue</div></div></div>
        <div className="stat-card fine"><div className="stat-icon">💰</div><div className="stat-body"><div className="num">₹{overview.unpaid_fines_total}</div><div className="label">Unpaid Fines</div></div></div>
        <div className="stat-card borrowed"><div className="stat-icon">🎓</div><div className="stat-body"><div className="num">{overview.students}</div><div className="label">Students</div></div></div>
      </div>

      <div className="card">
        <div className="card-header">🏆 Most Borrowed Books</div>
        <div className="card-body">
          {popular.length === 0 ? <div className="muted" style={{ padding: 10 }}>No data yet</div> : popular.map((b, i) => (
            <div className="list-row" key={b.book_id}>
              <div className="lr-main">
                <div className="lr-title">#{i + 1} {b.title}</div>
                <div className="lr-sub">⭐ {b.avg_rating} avg rating</div>
              </div>
              <span className="badge badge-blue">{b.borrows} borrows</span>
            </div>
          ))}
        </div>
      </div>

      <div className="card">
        <div className="card-header">📂 Books by Category</div>
        <div className="card-body">
          {cats.map(c => (
            <div className="list-row" key={c.category}>
              <div className="lr-main">
                <div className="lr-title">{c.category}</div>
                <div className="match-bar" style={{ marginTop: 4, width: "60%" }}>
                  <div className="match-fill" style={{ width: `${(c.books / maxCat) * 100}%`, background: "var(--amazon)" }}></div>
                </div>
              </div>
              <span className="badge badge-green">{c.books} books</span>
            </div>
          ))}
        </div>
      </div>

      {fines.length > 0 && (
        <div className="card">
          <div className="card-header">⚠️ Top Fine Defaulters</div>
          <div className="card-body">
            {fines.map(f => (
              <div className="list-row" key={f.student_id}>
                <div className="lr-main">
                  <div className="lr-title">{f.name}</div>
                  <div className="lr-sub">{f.roll_no || "—"}</div>
                </div>
                <span className="badge badge-red">₹{f.total_due}</span>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ===== Auth screen =====
function AuthScreen({ onLogin }) {
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ email: "", password: "", full_name: "", roll_no: "" });
  const [err, setErr] = useState("");

  const submit = async (e) => {
    e.preventDefault();
    setErr("");
    try {
      if (mode === "login") {
        const r = await login(form.email, form.password);
        onLogin(r.access_token, r.role);
      } else {
        await register({ ...form, role: "student" });
        const r = await login(form.email, form.password);
        onLogin(r.access_token, r.role);
      }
    } catch (e) { setErr(e.message); }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-header">
          <div className="logo">📚 Smart Library</div>
          <div className="tagline">Cloud-Native Library Management</div>
        </div>
        <div className="auth-tabs">
          <div className={`auth-tab ${mode === "login" ? "active" : ""}`} onClick={() => setMode("login")}>Sign In</div>
          <div className={`auth-tab ${mode === "register" ? "active" : ""}`} onClick={() => setMode("register")}>Register</div>
        </div>
        <div className="auth-body">
          {err && <div className="error-banner">{err}</div>}
          <form onSubmit={submit}>
            {mode === "register" && (
              <>
                <label>Full Name</label>
                <input value={form.full_name} onChange={e => setForm({ ...form, full_name: e.target.value })} required />
                <label>Roll No</label>
                <input value={form.roll_no} onChange={e => setForm({ ...form, roll_no: e.target.value })} />
              </>
            )}
            <label>Email</label>
            <input type="email" value={form.email} onChange={e => setForm({ ...form, email: e.target.value })} required />
            <label>Password</label>
            <input type="password" value={form.password} onChange={e => setForm({ ...form, password: e.target.value })} required />
            <button className="btn btn-primary" type="submit">{mode === "login" ? "Sign In" : "Create Account"}</button>
          </form>
          <div className="auth-demo">
            <strong>Demo accounts:</strong><br />
            📧 librarian@library.in<br />
            📧 rahul@student.in<br />
            🔑 Password: password123
          </div>
        </div>
      </div>
    </div>
  );
}

// ===== Student Management (librarian) =====
function StudentManagement({ token }) {
  const [students, setStudents] = useState([]);
  const [q, setQ] = useState("");
  const [err, setErr] = useState("");
  const [selected, setSelected] = useState(null);
  const [stats, setStats] = useState(null);

  const load = async () => {
    try { setStudents(await apiGet(`/api/v1/students?q=${encodeURIComponent(q)}`, token)); }
    catch (e) { setErr(e.message); }
  };
  useEffect(() => { load(); /* eslint-disable-next-line */ }, []);

  const toggleActive = async (id) => {
    try {
      await apiPatch(`/api/v1/students/${id}/toggle-active`, {}, token);
      load();
      if (selected && selected.id === id) setSelected(null);
    } catch (e) { setErr(e.message); }
  };

  const viewStats = async (s) => {
    setSelected(s);
    try {
      const data = await apiGet(`/api/v1/students/${s.id}/history`, token);
      setStats(data);
    } catch (e) { setStats(null); }
  };

  return (
    <div>
      <h2 className="page-title">🎓 Student Management</h2>
      <p className="page-subtitle">View registered students, their activity, and toggle account access.</p>
      {err && <div className="error-banner">{err}</div>}
      <div className="flex-gap" style={{ marginBottom: 16 }}>
        <input style={{ flex: 1, padding: "9px 14px", border: "1px solid var(--border)", borderRadius: 6, fontSize: ".85rem" }}
               placeholder="Search by name or roll no…" value={q} onChange={e => setQ(e.target.value)} onKeyDown={e => e.key === "Enter" && load()} />
        <button className="btn" onClick={load}>Search</button>
      </div>

      {selected && (
        <div className="card" style={{ borderLeft: "4px solid var(--amazon)" }}>
          <div className="card-header">
            <span>👤 {selected.full_name}</span>
            <button className="btn btn-sm btn-ghost" onClick={() => setSelected(null)}>✕ Close</button>
          </div>
          <div className="card-body">
            <div className="list-row"><div className="lr-sub">Email</div><div className="lr-title">{selected.email}</div></div>
            <div className="list-row"><div className="lr-sub">Roll No</div><div className="lr-title">{selected.roll_no || "—"}</div></div>
            <div className="list-row"><div className="lr-sub">Phone</div><div className="lr-title">{selected.phone || "—"}</div></div>
            <div className="list-row">
              <div className="lr-sub">Status</div>
              {selected.is_active
                ? <span className="badge badge-green">Active</span>
                : <span className="badge badge-red">Deactivated</span>}
            </div>
            {stats && (
              <>
                <div className="list-row"><div className="lr-sub">Total Issues</div><div className="lr-title">{stats.issues}</div></div>
                <div className="list-row"><div className="lr-sub">Active Issues</div><div className="lr-title">{stats.active_issues}</div></div>
                <div className="list-row"><div className="lr-sub">Unpaid Fines</div><div className="lr-title">{stats.unpaid_fines}</div></div>
                <div className="list-row"><div className="lr-sub">Reservations</div><div className="lr-title">{stats.reservations}</div></div>
              </>
            )}
          </div>
        </div>
      )}

      {students.length === 0 ? <EmptyState emoji="🎓" text="No students found" /> : (
        <div className="card">
          <div className="card-header">Registered Students ({students.length})</div>
          <div className="card-body">
            {students.map(s => (
              <div className="list-row" key={s.id}>
                <div className="lr-main">
                  <div className="lr-title">{s.full_name}</div>
                  <div className="lr-sub">{s.email} · {s.roll_no || "No roll no"} · Joined {s.created_at?.slice(0, 10)}</div>
                </div>
                <div className="lr-actions">
                  {s.is_active
                    ? <span className="badge badge-green">Active</span>
                    : <span className="badge badge-red">Inactive</span>}
                  <button className="btn btn-sm" onClick={() => viewStats(s)}>View</button>
                  <button className={`btn btn-sm ${s.is_active ? "btn-ghost" : "btn-primary"}`} onClick={() => toggleActive(s.id)}>
                    {s.is_active ? "Deactivate" : "Activate"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}

// ===== Book Management (librarian — add / edit / delete) =====
function BookManagement({ token }) {
  const [books, setBooks] = useState([]);
  const [authors, setAuthors] = useState([]);
  const [categories, setCategories] = useState([]);
  const [err, setErr] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState(null);
  const [form, setForm] = useState({ title: "", isbn: "", publisher: "", edition: "", description: "", tags: "", location_rack: "", total_copies: 1, author_ids: [], category_ids: [] });

  const load = async () => {
    try {
      setBooks(await apiGet("/api/v1/books", token));
      setAuthors(await apiGet("/api/v1/books/authors", token));
      setCategories(await apiGet("/api/v1/books/categories", token));
    } catch (e) { setErr(e.message); }
  };
  useEffect(() => { load(); /* eslint-disable-next-line */ }, []);

  const resetForm = () => {
    setForm({ title: "", isbn: "", publisher: "", edition: "", description: "", tags: "", location_rack: "", total_copies: 1, author_ids: [], category_ids: [] });
    setEditing(null);
    setShowForm(false);
  };

  const startEdit = (book) => {
    setEditing(book);
    setForm({
      title: book.title || "", isbn: book.isbn || "", publisher: book.publisher || "",
      edition: book.edition || "", description: book.description || "", tags: book.tags || "",
      location_rack: book.location_rack || "", total_copies: book.total_copies || 1,
      author_ids: book.authors?.map(a => a.author.id) || [],
      category_ids: book.categories?.map(c => c.category.id) || [],
    });
    setShowForm(true);
  };

  const save = async (e) => {
    e.preventDefault();
    setErr("");
    try {
      const payload = { ...form, total_copies: parseInt(form.total_copies) || 1 };
      if (editing) {
        await apiPatch(`/api/v1/books/${editing.id}`, payload, token);
      } else {
        await apiPost("/api/v1/books", payload, token);
      }
      resetForm();
      load();
    } catch (e) { setErr(e.message); }
  };

  const remove = async (id) => {
    if (!confirm("Delete this book and all its copies?")) return;
    try { await apiDelete(`/api/v1/books/${id}`, token); load(); }
    catch (e) { setErr(e.message); }
  };

  const toggleArr = (arr, val) => arr.includes(val) ? arr.filter(x => x !== val) : [...arr, val];

  return (
    <div>
      <h2 className="page-title">📝 Manage Books</h2>
      <p className="page-subtitle">Add new books, update information, or remove books from the catalog.</p>
      {err && <div className="error-banner">{err}</div>}

      {!showForm ? (
        <button className="btn btn-primary" style={{ marginBottom: 16 }} onClick={() => { resetForm(); setShowForm(true); }}>+ Add New Book</button>
      ) : (
        <div className="card" style={{ borderLeft: "4px solid var(--amazon)" }}>
          <div className="card-header">
            <span>{editing ? `Edit: ${editing.title}` : "Add New Book"}</span>
            <button className="btn btn-sm btn-ghost" onClick={resetForm}>✕ Cancel</button>
          </div>
          <div className="card-body">
            <form onSubmit={save}>
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
                <div><label style={{ fontSize: ".78rem", fontWeight: 600, display: "block", marginBottom: 4 }}>Title *</label><input className="input" style={{ width: "100%", padding: "8px", border: "1px solid var(--border)", borderRadius: 6 }} value={form.title} onChange={e => setForm({ ...form, title: e.target.value })} required /></div>
                <div><label style={{ fontSize: ".78rem", fontWeight: 600, display: "block", marginBottom: 4 }}>ISBN</label><input className="input" style={{ width: "100%", padding: "8px", border: "1px solid var(--border)", borderRadius: 6 }} value={form.isbn} onChange={e => setForm({ ...form, isbn: e.target.value })} /></div>
                <div><label style={{ fontSize: ".78rem", fontWeight: 600, display: "block", marginBottom: 4 }}>Publisher</label><input className="input" style={{ width: "100%", padding: "8px", border: "1px solid var(--border)", borderRadius: 6 }} value={form.publisher} onChange={e => setForm({ ...form, publisher: e.target.value })} /></div>
                <div><label style={{ fontSize: ".78rem", fontWeight: 600, display: "block", marginBottom: 4 }}>Edition</label><input className="input" style={{ width: "100%", padding: "8px", border: "1px solid var(--border)", borderRadius: 6 }} value={form.edition} onChange={e => setForm({ ...form, edition: e.target.value })} /></div>
                <div><label style={{ fontSize: ".78rem", fontWeight: 600, display: "block", marginBottom: 4 }}>Tags (comma-separated)</label><input className="input" style={{ width: "100%", padding: "8px", border: "1px solid var(--border)", borderRadius: 6 }} placeholder="ai,python,machine learning" value={form.tags} onChange={e => setForm({ ...form, tags: e.target.value })} /></div>
                <div><label style={{ fontSize: ".78rem", fontWeight: 600, display: "block", marginBottom: 4 }}>Location / Rack</label><input className="input" style={{ width: "100%", padding: "8px", border: "1px solid var(--border)", borderRadius: 6 }} value={form.location_rack} onChange={e => setForm({ ...form, location_rack: e.target.value })} /></div>
                <div><label style={{ fontSize: ".78rem", fontWeight: 600, display: "block", marginBottom: 4 }}>Copies {!editing && "*"}</label><input type="number" min="1" className="input" style={{ width: "100%", padding: "8px", border: "1px solid var(--border)", borderRadius: 6 }} value={form.total_copies} onChange={e => setForm({ ...form, total_copies: e.target.value })} disabled={!!editing} /></div>
              </div>
              <div style={{ marginTop: 12 }}><label style={{ fontSize: ".78rem", fontWeight: 600, display: "block", marginBottom: 4 }}>Description</label><textarea style={{ width: "100%", padding: "8px", border: "1px solid var(--border)", borderRadius: 6, minHeight: 60 }} value={form.description} onChange={e => setForm({ ...form, description: e.target.value })} /></div>
              <div style={{ marginTop: 12 }}>
                <label style={{ fontSize: ".78rem", fontWeight: 600, display: "block", marginBottom: 6 }}>Authors</label>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                  {authors.map(a => (
                    <label key={a.id} style={{ display: "flex", alignItems: "center", gap: 4, fontSize: ".78rem", cursor: "pointer", background: "var(--bg)", padding: "4px 10px", borderRadius: 999, border: "1px solid var(--border)" }}>
                      <input type="checkbox" checked={form.author_ids.includes(a.id)} onChange={() => setForm({ ...form, author_ids: toggleArr(form.author_ids, a.id) })} style={{ accentColor: "var(--amazon)" }} />
                      {a.name}
                    </label>
                  ))}
                </div>
              </div>
              <div style={{ marginTop: 12 }}>
                <label style={{ fontSize: ".78rem", fontWeight: 600, display: "block", marginBottom: 6 }}>Categories</label>
                <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
                  {categories.map(c => (
                    <label key={c.id} style={{ display: "flex", alignItems: "center", gap: 4, fontSize: ".78rem", cursor: "pointer", background: "var(--bg)", padding: "4px 10px", borderRadius: 999, border: "1px solid var(--border)" }}>
                      <input type="checkbox" checked={form.category_ids.includes(c.id)} onChange={() => setForm({ ...form, category_ids: toggleArr(form.category_ids, c.id) })} style={{ accentColor: "var(--amazon)" }} />
                      {c.name}
                    </label>
                  ))}
                </div>
              </div>
              <div style={{ marginTop: 16, display: "flex", gap: 8 }}>
                <button className="btn btn-primary" type="submit">{editing ? "Update Book" : "Add Book"}</button>
                <button className="btn btn-ghost" type="button" onClick={resetForm}>Cancel</button>
              </div>
            </form>
          </div>
        </div>
      )}

      <div className="card" style={{ marginTop: 16 }}>
        <div className="card-header">All Books ({books.length})</div>
        <div className="card-body">
          {books.map(b => (
            <div className="list-row" key={b.id}>
              <div className="lr-main">
                <div className="lr-title">{b.title}</div>
                <div className="lr-sub">{b.authors?.map(a => a.author.name).join(", ") || "—"} · {b.available_copies}/{b.total_copies} copies · 📍 {b.location_rack || "—"}</div>
              </div>
              <div className="lr-actions">
                <button className="btn btn-sm" onClick={() => startEdit(b)}>Edit</button>
                <button className="btn btn-sm btn-ghost" style={{ color: "var(--red)" }} onClick={() => remove(b.id)}>Delete</button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function EmptyState({ emoji, text }) {
  return <div className="empty-state"><div className="emoji">{emoji}</div><div>{text}</div></div>;
}
