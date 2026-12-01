import { useEffect, useMemo, useRef, useState } from "react";
import "./App.css";

const API_URL = "http://localhost:8080/api";

const TEMPLATES = [
  "Create a program that reads two integers using Scanner and prints their sum.",
  "Write a Java method that checks whether a string is a palindrome.",
  "Implement binary search on a sorted int array and print the index.",
  "Create a program that prints the first N Fibonacci numbers.",
];

const KEYWORDS = "public|private|protected|static|final|class|void|int|long|double|float|boolean|char|String|new|return|if|else|for|while|do|switch|case|break|continue|import|package|try|catch|throw|throws|extends|implements|interface|true|false|null|this";
const TOKEN_RE = new RegExp(`(\\/\\/.*$)|("(?:[^"\\\\]|\\\\.)*")|\\b(${KEYWORDS})\\b|\\b(\\d+(?:\\.\\d+)?)\\b|\\b([A-Z]\\w*)\\b`, "g");

function parseResponse(value) {
  if (!value) return {};
  if (typeof value === "object") return value;
  try { return JSON.parse(value); } catch { return { raw: value }; }
}

function cleanCode(code = "") {
  return code.replace(/```(?:java)?/gi, "").trim();
}

function getTestSummary(value) {
  if (!value) return null;
  const text = typeof value === "string" ? value : JSON.stringify(value);
  const total = text.match(/Total Test Cases:\s*(\d+)/i);
  const passed = text.match(/Passed:\s*(\d+)/i);
  const failed = text.match(/Failed:\s*(\d+)/i);
  if (!total && !passed && !failed) return null;
  return { total: Number(total?.[1] ?? 0), passed: Number(passed?.[1] ?? 0), failed: Number(failed?.[1] ?? 0) };
}

function highlight(line) {
  const out = []; let last = 0; let m; TOKEN_RE.lastIndex = 0;
  while ((m = TOKEN_RE.exec(line))) {
    if (m.index > last) out.push(line.slice(last, m.index));
    const cls = m[1] ? "tk-com" : m[2] ? "tk-str" : m[3] ? "tk-kw" : m[4] ? "tk-num" : "tk-type";
    out.push(<span key={m.index} className={cls}>{m[0]}</span>);
    last = m.index + m[0].length;
  }
  if (last < line.length) out.push(line.slice(last));
  return out;
}

const fmt = (v) => (v ? (typeof v === "string" ? v : JSON.stringify(v, null, 2)) : "");

function Ring({ value, total, size = 120 }) {
  const r = size / 2 - 10, c = 2 * Math.PI * r;
  const pct = total ? value / total : 0;
  return (
    <svg className="ring" width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      <circle cx={size / 2} cy={size / 2} r={r} className="ring-bg" />
      <circle cx={size / 2} cy={size / 2} r={r} className="ring-fg" strokeDasharray={`${c * pct} ${c}`} transform={`rotate(-90 ${size / 2} ${size / 2})`} />
      <text x="50%" y="50%" textAnchor="middle" dy=".1em" className="ring-num">{total ? Math.round(pct * 100) : "—"}{total ? "%" : ""}</text>
      <text x="50%" y="50%" textAnchor="middle" dy="1.9em" className="ring-sub">{total ? `${value}/${total} passed` : "no tests"}</text>
    </svg>
  );
}

function App() {
  const [theme, setTheme] = useState("dark");
  const [task, setTask] = useState("");
  const [loading, setLoading] = useState(false);
  const [liveStage, setLiveStage] = useState(0);
  const [elapsed, setElapsed] = useState(0);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const [history, setHistory] = useState([]);
  const [view, setView] = useState("run");
  const [tab, setTab] = useState("overview");
  const [open, setOpen] = useState({});
  const [toast, setToast] = useState("");
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("all");
  const timers = useRef([]);

  const flash = (msg) => { setToast(msg); setTimeout(() => setToast(""), 1800); };

  async function loadHistory() {
    setHistoryLoading(true);
    try {
      const response = await fetch(`${API_URL}/tasks`);
      if (!response.ok) throw new Error("Unable to load task history");
      const data = await response.json();
      setHistory(Array.isArray(data) ? data : Array.isArray(data.value) ? data.value : []);
    } catch (err) { setError(err.message); }
    finally { setHistoryLoading(false); }
  }
  useEffect(() => { loadHistory(); }, []);

  useEffect(() => {
    const onKey = (e) => { if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && view === "run") document.getElementById("run-form")?.requestSubmit(); };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  function startTrace() {
    setLiveStage(0); setElapsed(0);
    const t0 = Date.now();
    timers.current = [
      setInterval(() => setElapsed(Math.floor((Date.now() - t0) / 1000)), 500),
      setInterval(() => setLiveStage((s) => Math.min(s + 1, 4)), 4000),
    ];
  }
  const stopTrace = () => { timers.current.forEach(clearInterval); timers.current = []; };
  useEffect(() => stopTrace, []);

  async function executeTask(event) {
    event.preventDefault();
    if (!task.trim()) { setError("Enter a coding task to run."); return; }
    setLoading(true); setError(""); setResult(null); setTab("overview"); startTrace();
    try {
      const response = await fetch(`${API_URL}/task`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ task: task.trim() }) });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail || data.message || "Task execution failed");
      setResult({ ...data, response: parseResponse(data.response) });
      loadHistory();
    } catch (err) { setError(`${err.message}. Check that Spring Boot is running on port 8080.`); }
    finally { stopTrace(); setLoading(false); }
  }

  function openHistory(item) {
    setError(""); setResult({ ...item, response: parseResponse(item.response) }); setTab("overview"); setView("run");
  }

  const agent = result?.response || {};
  const code = cleanCode(agent.generated_code);
  const summary = getTestSummary(agent.testing_result);
  const status = agent.execution_status || result?.status || "COMPLETED";
  const failed = String(status).toLowerCase().includes("fail");

  const stages = [
    { key: "plan", name: "Planner", icon: "◈", output: agent.plan, desc: "Breaks the task into steps" },
    { key: "code", name: "Coder", icon: "⌘", output: agent.generated_code, desc: "Writes the Java source" },
    { key: "tool", name: "Tool selector", icon: "⚙", output: agent.selected_tool, desc: "Picks the right capability" },
    { key: "test", name: "Tester", icon: "✓", output: agent.testing_result, desc: "Compiles and runs test cases" },
    { key: "review", name: "Reviewer", icon: "◎", output: agent.review_result, desc: "Checks quality and style" },
  ];
  const has = (s) => s.output !== undefined && s.output !== null && s.output !== "";

  const stats = useMemo(() => {
    const rows = history.map((h) => getTestSummary(parseResponse(h.response)?.testing_result));
    const withTests = rows.filter(Boolean);
    const passed = withTests.reduce((a, s) => a + s.passed, 0);
    const total = withTests.reduce((a, s) => a + s.total, 0);
    const failedRuns = history.filter((h) => String(h.status || "").toLowerCase().includes("fail")).length;
    return { rows, passed, total, failedRuns, rate: total ? Math.round((passed / total) * 100) : null };
  }, [history]);

  const shown = history.filter((h) => {
    const bad = String(h.status || "").toLowerCase().includes("fail");
    if (filter === "ok" && bad) return false;
    if (filter === "fail" && !bad) return false;
    return `${h.task || ""} ${h.id || ""}`.toLowerCase().includes(search.toLowerCase());
  });
  const recent = history.slice(0, 12).reverse();

  async function copyCode() {
    try { await navigator.clipboard.writeText(code); flash("Code copied"); } catch { setError("Unable to copy code."); }
  }
  function downloadCode() {
    const url = URL.createObjectURL(new Blob([code], { type: "text/x-java" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: "Main.java" });
    a.click(); URL.revokeObjectURL(url); flash("Main.java downloaded");
  }

  const nav = [["run", "▶", "Run a task"], ["analytics", "▦", "Analytics"], ["history", "◷", "History"]];

  return (
    <div className="app" data-theme={theme}>
      <aside className="rail">
        <div className="logo"><span>✦</span><b>Multiagent</b></div>
        <nav>
          {nav.map(([k, i, l]) => (
            <button key={k} className={view === k ? "on" : ""} onClick={() => setView(k)} title={l}>
              <span className="ni">{i}</span><span className="nl">{l}</span>
              {k === "history" && <em>{history.length}</em>}
            </button>
          ))}
        </nav>
        <div className="grow" />
        <div className="svc">
          <div className="svc-h"><i className="dot" /> Services</div>
          {["Spring Boot", "FastAPI", "Ollama", "MySQL"].map((s) => <div key={s} className="svc-row"><span>{s}</span><i className="dot sm" /></div>)}
        </div>
      </aside>

      <main>
        <header className="top">
          <div>
            <h1>{view === "run" ? "Run a task" : view === "analytics" ? "Analytics" : "Execution history"}</h1>
            <p>Plan, generate, test and review Java code with five cooperating agents.</p>
          </div>
          <div className="top-r">
            <kbd>Ctrl</kbd><kbd>Enter</kbd><span className="hint">to run</span>
            <button className="icon-btn" onClick={() => setTheme(theme === "dark" ? "light" : "dark")} aria-label="Toggle theme">{theme === "dark" ? "☀" : "☾"}</button>
          </div>
        </header>

        <div className="page">
          <section className="strip">
            <div><small>Executions</small><b>{history.length}</b></div>
            <div><small>Test pass rate</small><b>{stats.rate === null ? "—" : `${stats.rate}%`}</b></div>
            <div><small>Failed runs</small><b>{stats.failedRuns}</b></div>
            <div><small>Last correction rounds</small><b>{agent.correction_attempts ?? "—"}</b></div>
            <div className="spark" aria-label="Recent pass rates">
              {recent.map((h, i) => {
                const s = getTestSummary(parseResponse(h.response)?.testing_result);
                const pct = s?.total ? (s.passed / s.total) * 100 : 8;
                return <i key={h.id ?? i} style={{ height: `${Math.max(pct, 8)}%` }} className={s?.failed ? "bad" : ""} title={`#${h.id}`} />;
              })}
            </div>
          </section>

          {view === "run" && (
            <>
              <section className="panel composer">
                <form id="run-form" onSubmit={executeTask}>
                  <label htmlFor="task">Describe what the agents should build</label>
                  <textarea id="task" value={task} onChange={(e) => setTask(e.target.value)} rows={4} disabled={loading}
                    placeholder="e.g. Create a program that reads two integers using Scanner and prints their sum." />
                  <div className="chips">
                    {TEMPLATES.map((t) => <button type="button" key={t} className="chip" disabled={loading} onClick={() => setTask(t)}>{t.length > 44 ? t.slice(0, 44) + "…" : t}</button>)}
                  </div>
                  <div className="row">
                    <span className="hint">{task.length} characters</span>
                    <button className="primary" type="submit" disabled={loading}>{loading ? <><i className="spin" /> Agents running</> : "Run agents"}</button>
                  </div>
                </form>
                {error && <div className="err" role="alert">{error}</div>}
              </section>

              {loading && (
                <section className="panel trace">
                  <div className="row"><h3>Live run trace</h3><span className="timer">{String(Math.floor(elapsed / 60)).padStart(2, "0")}:{String(elapsed % 60).padStart(2, "0")}</span></div>
                  <ol className="flow">
                    {stages.map((s, i) => (
                      <li key={s.key} className={i < liveStage ? "done" : i === liveStage ? "active" : ""}>
                        <span className="node">{i < liveStage ? "✓" : s.icon}</span>
                        <b>{s.name}</b><small>{i < liveStage ? "Finished" : i === liveStage ? "Working…" : "Queued"}</small>
                      </li>
                    ))}
                  </ol>
                  <div className="bar"><i style={{ width: `${((liveStage + 0.5) / 5) * 100}%` }} /></div>
                  <p className="hint">Stage progress is estimated while the backend works. Final outputs appear when the run completes.</p>
                </section>
              )}

              {result && (
                <section className="panel result">
                  <div className="row top-row">
                    <div>
                      <small className="lbl">Task #{result.id}</small>
                      <p className="task-text">{result.task}</p>
                    </div>
                    <span className={`pill ${failed ? "bad" : "good"}`}><i />{status}</span>
                  </div>
                  <div className="tabs" role="tablist">
                    {[["overview", "Overview"], ["workflow", "Agent outputs"], ["code", "Code"], ["testing", "Tests and review"]].map(([k, l]) => (
                      <button key={k} role="tab" aria-selected={tab === k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{l}</button>
                    ))}
                  </div>

                  {tab === "overview" && (
                    <div className="grid2">
                      <ol className="flow vertical">
                        {stages.map((s) => (
                          <li key={s.key} className={has(s) ? "done" : ""}>
                            <span className="node">{has(s) ? "✓" : s.icon}</span>
                            <div><b>{s.name}</b><small>{s.desc}</small></div>
                            <em>{has(s) ? "Output received" : "No output"}</em>
                          </li>
                        ))}
                      </ol>
                      <div className="side">
                        <Ring value={summary?.passed ?? 0} total={summary?.total ?? 0} />
                        <dl>
                          <dt>Selected tool</dt><dd>{agent.selected_tool || "Not available"}</dd>
                          <dt>Review</dt><dd>{agent.review_result ? "Returned" : "Not available"}</dd>
                          <dt>Corrections</dt><dd>{agent.correction_attempts ?? "—"}</dd>
                        </dl>
                      </div>
                    </div>
                  )}

                  {tab === "workflow" && (
                    <div className="acc">
                      {stages.map((s) => (
                        <article key={s.key}>
                          <button className="acc-h" onClick={() => setOpen({ ...open, [s.key]: !open[s.key] })} aria-expanded={!!open[s.key]}>
                            <span className="node sm">{s.icon}</span>
                            <span><b>{s.name}</b><small>{s.desc}</small></span>
                            <em className={has(s) ? "good" : ""}>{has(s) ? "Received" : "Pending"}</em>
                            <span className="chev">{open[s.key] ? "−" : "+"}</span>
                          </button>
                          {open[s.key] && <pre className="out">{fmt(s.output) || "No output returned for this stage."}</pre>}
                        </article>
                      ))}
                    </div>
                  )}

                  {tab === "code" && (code ? (
                    <div className="editor">
                      <div className="ed-bar">
                        <span className="dot sm" /> <b>Main.java</b><span className="grow" />
                        <button onClick={copyCode}>Copy</button><button onClick={downloadCode}>Download</button>
                      </div>
                      <pre><code>{code.split("\n").map((ln, i) => <div className="ln" key={i}><span>{i + 1}</span><span>{highlight(ln) || " "}</span></div>)}</code></pre>
                    </div>
                  ) : <div className="empty">This run did not return any code.</div>)}

                  {tab === "testing" && (
                    <div>
                      {summary && (
                        <div className="tests">
                          <div><b>{summary.total}</b><small>Total</small></div>
                          <div className="g"><b>{summary.passed}</b><small>Passed</small></div>
                          <div className="r"><b>{summary.failed}</b><small>Failed</small></div>
                        </div>
                      )}
                      <h4>Tester report</h4>
                      <pre className="out">{fmt(agent.testing_result) || "No testing output."}</pre>
                      <h4>Reviewer report</h4>
                      <pre className="out">{fmt(agent.review_result) || "No review output."}</pre>
                    </div>
                  )}
                </section>
              )}

              {!result && !loading && (
                <section className="panel empty-run">
                  <h3>Five agents, one pipeline</h3>
                  <ol className="flow">
                    {stages.map((s) => <li key={s.key}><span className="node">{s.icon}</span><b>{s.name}</b><small>{s.desc}</small></li>)}
                  </ol>
                </section>
              )}
            </>
          )}

          {view === "analytics" && (
            <section className="grid3">
              <div className="panel center"><h3>Overall test pass rate</h3><Ring value={stats.passed} total={stats.total} size={150} /></div>
              <div className="panel wide">
                <h3>Pass rate by execution</h3>
                {recent.length === 0 ? <div className="empty">Run a task to see trends.</div> : (
                  <div className="bars">
                    {recent.map((h, i) => {
                      const s = getTestSummary(parseResponse(h.response)?.testing_result);
                      const pct = s?.total ? Math.round((s.passed / s.total) * 100) : 0;
                      return <div key={h.id ?? i}><i style={{ height: `${Math.max(pct, 3)}%` }} className={pct < 100 ? "bad" : ""} /><small>#{h.id}</small><span>{s?.total ? `${pct}%` : "–"}</span></div>;
                    })}
                  </div>
                )}
              </div>
            </section>
          )}

          {(view === "history" || view === "run") && (
            <section className="panel">
              <div className="row">
                <h3>{view === "run" ? "Recent executions" : "All executions"}</h3>
                <button className="ghost" onClick={loadHistory} disabled={historyLoading}>{historyLoading ? "Refreshing…" : "Refresh"}</button>
              </div>
              <div className="tools">
                <input value={search} onChange={(e) => setSearch(e.target.value)} placeholder="Search by task or ID" aria-label="Search history" />
                <div className="seg">{[["all", "All"], ["ok", "Passed"], ["fail", "Failed"]].map(([k, l]) => <button key={k} className={filter === k ? "on" : ""} onClick={() => setFilter(k)}>{l}</button>)}</div>
              </div>
              {shown.length === 0 ? <div className="empty">No executions match. Run a task to create the first one.</div> : (
                <div className="list">
                  {(view === "run" ? shown.slice(0, 5) : shown).map((h) => {
                    const bad = String(h.status || "").toLowerCase().includes("fail");
                    return (
                      <button key={h.id} className={`item ${result?.id === h.id ? "sel" : ""}`} onClick={() => openHistory(h)}>
                        <span className="node sm">⌘</span>
                        <span className="it-main"><b>Task #{h.id}</b><small>{h.task}</small></span>
                        <span className="it-date">{h.createdAt ? new Date(h.createdAt).toLocaleString() : "—"}</span>
                        <span className={`pill sm ${bad ? "bad" : "good"}`}>{h.status || "COMPLETED"}</span>
                      </button>
                    );
                  })}
                </div>
              )}
            </section>
          )}
        </div>
      </main>
      {toast && <div className="toast" role="status">{toast}</div>}
    </div>
  );
}

export default App;
