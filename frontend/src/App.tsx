import { FormEvent, useCallback, useEffect, useMemo, useState } from "react";

const API = import.meta.env.VITE_API_URL || (import.meta.env.DEV ? "http://localhost:8000" : "");

type User = { id: string; email: string; full_name: string; skills: string[] };
type Internship = {
  id: string; company_name: string; title: string; description?: string;
  location?: string; work_mode: string; stipend_min?: number; stipend_max?: number;
  stipend_currency: string; duration?: string; application_url: string;
  source_name: string; deadline?: string; created_at: string;
};

async function request<T>(path: string, token?: string, options: RequestInit = {}): Promise<T> {
  const response = await fetch(API + path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || "Something went wrong. Please try again.");
  }
  return response.json();
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem("buddy_token") || localStorage.getItem("internly_token") || "");
  const [user, setUser] = useState<User | null>(null);
  const [items, setItems] = useState<Internship[]>([]);
  const [savedItems, setSavedItems] = useState<Internship[]>([]);
  const [saved, setSaved] = useState<string[]>([]);
  const [query, setQuery] = useState("");
  const [location, setLocation] = useState("");
  const [mode, setMode] = useState("");
  const [minStipend, setMinStipend] = useState("");
  const [page, setPage] = useState<"discover" | "saved">("discover");
  const [authMode, setAuthMode] = useState<"login" | "register">("register");
  const [authOpen, setAuthOpen] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  const loadItems = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (query.trim()) params.set("q", query.trim());
      if (location.trim()) params.set("location", location.trim());
      if (mode) params.set("work_mode", mode);
      if (minStipend.trim()) params.set("min_stipend", minStipend.trim());
      params.set("page_size", "100");
      const data = await request<Internship[]>(`/internships?${params.toString()}`);
      setItems(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load internships");
    } finally {
      setLoading(false);
    }
  }, [query, location, mode, minStipend]);

  useEffect(() => { void loadItems(); }, [loadItems]);

  useEffect(() => {
    if (!token) { setUser(null); setSaved([]); setSavedItems([]); return; }
    Promise.all([
      request<User>("/users/me", token),
      request<Internship[]>("/users/me/saved", token),
    ]).then(([profile, savedItems]) => {
      setUser(profile);
      setSavedItems(savedItems);
      setSaved(savedItems.map((item) => item.id));
    }).catch(() => {
      localStorage.removeItem("buddy_token");
      localStorage.removeItem("internly_token");
      setToken("");
    });
  }, [token]);

  const visibleItems = useMemo(
    () => page === "saved" ? savedItems : items,
    [items, page, savedItems]
  );

  async function authenticate(event: FormEvent) {
    event.preventDefault();
    setBusy(true); setError("");
    try {
      const path = authMode === "register" ? "/auth/register" : "/auth/login";
      const body = authMode === "register" ? { email, password, full_name: fullName } : { email, password };
      const result = await request<{ access_token: string; user: User }>(path, undefined, {
        method: "POST", body: JSON.stringify(body),
      });
      localStorage.setItem("buddy_token", result.access_token);
      localStorage.removeItem("internly_token");
      setToken(result.access_token);
      setUser(result.user);
      setAuthOpen(false);
      setPassword("");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Authentication failed");
    } finally { setBusy(false); }
  }

  async function toggleSave(id: string) {
    if (!token) { setAuthOpen(true); return; }
    try {
      const result = await request<{ saved: boolean }>(`/internships/${id}/save`, token, { method: "POST" });
      setSaved((old) => result.saved ? [...old, id] : old.filter((x) => x !== id));
      if (result.saved) {
        const newlySaved = items.find((item) => item.id === id);
        if (newlySaved) setSavedItems((old) => [...old, newlySaved]);
      } else {
        setSavedItems((old) => old.filter((item) => item.id !== id));
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not save internship");
    }
  }

  function logout() {
    localStorage.removeItem("buddy_token");
      localStorage.removeItem("internly_token");
    setToken(""); setUser(null); setSaved([]); setSavedItems([]); setPage("discover");
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <a className="brand" href="#" onClick={() => setPage("discover")}><span className="brand-mark">b</span> buddy</a>
        <nav>
          <button className={page === "discover" ? "nav-link active" : "nav-link"} onClick={() => setPage("discover")}>Discover</button>
          <button className={page === "saved" ? "nav-link active" : "nav-link"} onClick={() => { if (!token) setAuthOpen(true); else setPage("saved"); }}>Saved</button>
        </nav>
        <div className="account">
          {user ? <><span className="welcome">Hi, {user.full_name?.split(" ")[0] || "there"}</span><button className="outline-btn" onClick={logout}>Log out</button></> :
            <button className="primary-btn small" onClick={() => { setAuthMode("login"); setAuthOpen(true); }}>Sign in</button>}
        </div>
      </header>

      <main>
        <section className="hero">
          <div className="hero-copy">
            <div className="eyebrow"><span className="pulse" /> YOUR NEXT CHAPTER STARTS HERE</div>
            <h1>Find the work that<br /><em>moves you forward.</em></h1>
            <p>Discover internships from company career pages and trusted hiring platforms, all in one place.</p>
            <div className="hero-note"><span>✦</span> India-first · Student-focused · Always growing</div>
          </div>
          <div className="hero-art" aria-hidden="true">
            <div className="orbit orbit-one" /><div className="orbit orbit-two" />
            <div className="art-card"><span className="art-icon">↗</span><div className="art-lines"><i /><i /><i /></div><b>Opportunity awaits</b><small>Make your next move count.</small></div>
            <span className="spark spark-a">✳</span><span className="spark spark-b">✦</span>
          </div>
        </section>

        <section className="search-panel">
          <div className="search-field"><span>⌕</span><input value={query} onChange={(e) => setQuery(e.target.value)} placeholder="Role, skill or company (e.g. Python intern)" onKeyDown={(e) => e.key === "Enter" && void loadItems()} /></div>
          <div className="search-field location-field"><span>⌖</span><input value={location} onChange={(e) => setLocation(e.target.value)} placeholder="City or remote" onKeyDown={(e) => e.key === "Enter" && void loadItems()} /></div>
          <select value={mode} onChange={(e) => setMode(e.target.value)} aria-label="Work mode">
            <option value="">All work modes</option><option value="remote">Remote</option><option value="hybrid">Hybrid</option><option value="onsite">On-site</option>
          </select>
          <div className="search-field stipend-field"><span>₹</span><input type="number" min="0" value={minStipend} onChange={(e) => setMinStipend(e.target.value)} placeholder="Min stipend" aria-label="Minimum monthly stipend in INR" /></div>
          <button className="primary-btn search-btn" onClick={() => void loadItems()}>Search internships <span>→</span></button>
        </section>

        <section className="results-section">
          <div className="section-heading">
            <div><div className="eyebrow muted">CURATED OPPORTUNITIES</div><h2>{page === "saved" ? "Your saved roles" : "Explore internships"}</h2><p>Find a role that fits your skills and ambitions.</p></div>
            <span className="result-count">{visibleItems.length} opportunities</span>
          </div>
          {error && <div className="error-banner">{error}<button onClick={() => setError("")}>×</button></div>}
          {loading ? <div className="empty-state"><div className="loader" />Finding opportunities...</div> :
            visibleItems.length === 0 ? <div className="empty-state"><div className="empty-icon">✳</div><h3>{page === "saved" ? "Nothing saved yet" : "Your next opportunity is on its way"}</h3><p>{page === "saved" ? "Save internships you like and they will appear here." : "Try another search, or check back as new internships are added."}</p></div> :
            <div className="job-grid">{visibleItems.map((item) => (
              <article className="job-card" key={item.id}>
                <div className="card-top"><div className="company-avatar">{item.company_name.slice(0, 1).toUpperCase()}</div><button className={saved.includes(item.id) ? "save-btn saved" : "save-btn"} onClick={() => void toggleSave(item.id)} aria-label="Save internship">{saved.includes(item.id) ? "♥" : "♡"}</button></div>
                <div className="company-name">{item.company_name}</div><h3>{item.title}</h3>
                <div className="tags"><span>{item.work_mode || "On-site"}</span>{item.location && <span>{item.location}</span>}{item.duration && <span>{item.duration}</span>}</div>
                <p className="job-description">{item.description?.replace(/<[^>]*>/g, " ").slice(0, 150) || "Explore this internship opportunity and view the full details on the original application page."}</p>
                <div className="card-bottom"><div className="stipend">{item.stipend_min || item.stipend_max ? `${item.stipend_currency} ${item.stipend_min ?? "—"} – ${item.stipend_max ?? "—"}` : "Stipend not listed"}<small> {item.source_name}</small></div><a className="apply-btn" href={item.application_url} target="_blank" rel="noreferrer">Apply <span>↗</span></a></div>
              </article>
            ))}</div>}
        </section>
      </main>
      <footer><a className="brand" href="#"><span className="brand-mark">b</span> buddy</a><span>Helping students find what comes next.</span><span>Applications happen on the original source website.</span></footer>

      {authOpen && <div className="modal-backdrop" onClick={() => setAuthOpen(false)}><div className="auth-modal" onClick={(e) => e.stopPropagation()}>
        <button className="modal-close" onClick={() => setAuthOpen(false)}>×</button>
        <div className="eyebrow muted">WELCOME TO BUDDY</div><h2>{authMode === "register" ? "Create your account" : "Welcome back"}</h2><p>Save roles and keep your search organized.</p>
        <form onSubmit={authenticate}>
          {authMode === "register" && <label>Full name<input required minLength={2} value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Your name" /></label>}
          <label>Email address<input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></label>
          <label>Password<input required minLength={8} type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="At least 8 characters" /></label>
          {error && <div className="form-error">{error}</div>}
          <button className="primary-btn submit-btn" disabled={busy}>{busy ? "Please wait..." : authMode === "register" ? "Create account →" : "Sign in →"}</button>
        </form>
        <div className="switch-auth">{authMode === "register" ? "Already have an account?" : "New to BUDDY?"} <button onClick={() => { setAuthMode(authMode === "register" ? "login" : "register"); setError(""); }}> {authMode === "register" ? "Sign in" : "Create account"}</button></div>
      </div></div>}
    </div>
  );
}
