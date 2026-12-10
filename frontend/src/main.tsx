import React, { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  ShieldCheck,
  LayoutDashboard,
  Boxes,
  ScanLine,
  ListChecks,
  KeyRound,
  Radio,
  ScrollText,
  FileDown,
  Settings,
  LogOut,
  ChevronRight,
} from "lucide-react";
import { api, asText, RecordData as R } from "./api";
import { Chart, Field, Table } from "./components";
import "./style.css";

const pages = [
  "Security Overview",
  "Identity Inventory",
  "Risk Assessment",
  "Security Findings",
  "Credential Lifecycle",
  "Runtime Access",
  "Audit Logs",
  "Reports",
  "Settings",
];
const icons = [
  LayoutDashboard,
  Boxes,
  ScanLine,
  ListChecks,
  KeyRound,
  Radio,
  ScrollText,
  FileDown,
  Settings,
];
const descriptions = [
  "Identity posture and review priorities across the local inventory.",
  "Inspect ownership, provenance and lifecycle state.",
  "Review weighted contributions and excluded evidence for each identity.",
  "Investigate signals and record review decisions.",
  "Inspect credential dates and metadata.",
  "Enroll local agents and inspect their access decisions.",
  "Review recorded administrative actions.",
  "Export the current governance record.",
  "Manage the versioned assessment policy.",
];
const kinds = [
  "AI agent",
  "Service account",
  "Bot",
  "Application",
  "Automation workload",
  "API integration",
];
type Run = (fn: () => Promise<void>) => void;
function Login({ signed }: { signed: (u: R) => void }) {
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  return (
    <div className="login">
      <section className="panel">
        <div className="brand">
          <ShieldCheck />
          NHI-Sentinel
        </div>
        <h1>Sign in</h1>
        <p className="hint">Local governance console</p>
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            const data = Object.fromEntries(new FormData(e.currentTarget));
            setBusy(true);
            try {
              signed(await api("login", data));
            } catch (err) {
              setError(String(err));
            } finally {
              setBusy(false);
            }
          }}
        >
          <Field
            label="Username"
            name="username"
            autoComplete="username"
            required
          />
          <Field
            label="Password"
            type="password"
            name="password"
            autoComplete="current-password"
            required
          />
          <button className="primary" disabled={busy}>
            Sign in
          </button>
          {error && <p role="alert">{error}</p>}
        </form>
      </section>
    </div>
  );
}
function InventoryForm({
  record,
  onSave,
}: {
  record?: R;
  onSave: (v: R) => void;
}) {
  const fields = [
    "source",
    "source_id",
    "name",
    "owner",
    "department",
    "purpose",
    "environment",
    "privilege",
    "credential_type",
    "issued",
    "expires",
    "last_seen",
    "verified_at",
  ];
  return (
    <form
      className="form"
      onSubmit={(e) => {
        e.preventDefault();
        const v: R = Object.fromEntries(new FormData(e.currentTarget));
        for (const k of fields) if (!v[k]) v[k] = null;
        if (v.privilege !== null) v.privilege = Number(v.privilege);
        for (const k of ["issued", "expires", "last_seen", "verified_at"])
          if (v[k]) v[k] = new Date(v[k]).toISOString();
        onSave(v);
      }}
    >
      {fields.map((k) => (
        <Field
          key={k}
          label={k.replaceAll("_", " ")}
          name={k}
          readOnly={!!record && ["source", "source_id"].includes(k)}
          required={[
            "source",
            "source_id",
            "name",
            "purpose",
            "environment",
            "credential_type",
          ].includes(k)}
          defaultValue={
            record?.[k] ??
            (
              {
                source: "manual",
                environment: "Local",
                purpose: "Reporting",
                credential_type: "Certificate",
              } as R
            )[k] ??
            ""
          }
          placeholder={
            ["issued", "expires", "last_seen", "verified_at"].includes(k)
              ? "YYYY-MM-DDTHH:mm:ssZ"
              : undefined
          }
          type={k === "privilege" ? "number" : "text"}
          min={0}
          max={4}
        />
      ))}
      <label>
        Identity type
        <select name="kind" defaultValue={record?.kind}>
          {kinds.map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
      </label>
      <label>
        Activity evidence
        <select
          name="activity_reliable"
          defaultValue={String(record?.activity_reliable ?? true)}
        >
          <option value="true">Reliable observation</option>
          <option value="false">Unverified observation</option>
        </select>
      </label>
      <label>
        Lifecycle status
        <select name="status" defaultValue={record?.status ?? "Active"}>
          {["Active", "Disabled", "Revoked"].map((k) => (
            <option key={k}>{k}</option>
          ))}
        </select>
      </label>
      <button className="primary">Save identity</button>
    </form>
  );
}
function Runtime({
  run,
  refresh,
  admin,
}: {
  run: Run;
  refresh: () => void;
  admin: boolean;
}) {
  const [agent, setAgent] = useState(""),
    [key, setKey] = useState<CryptoKey>(),
    [token, setToken] = useState(""),
    [message, setMessage] = useState("");
  const b64 = (raw: ArrayBuffer) =>
    btoa(String.fromCharCode(...new Uint8Array(raw)));
  return (
    <section className="panel">
      <h3>Local cryptographic demonstration</h3>
      {admin && (
        <form
          className="form"
          onSubmit={(e) => {
            e.preventDefault();
            const f = Object.fromEntries(new FormData(e.currentTarget));
            run(async () => {
              const pair = (await crypto.subtle.generateKey(
                { name: "Ed25519" },
                false,
                ["sign", "verify"],
              )) as CryptoKeyPair;
              const public_key = b64(
                await crypto.subtle.exportKey("raw", pair.publicKey),
              );
              const r = await api("runtime/agents", { ...f, public_key });
              setAgent(r.identity);
              setKey(pair.privateKey);
              setToken("");
              setMessage(
                "Agent enrolled. The browser holds the private key for this demonstration.",
              );
              refresh();
            });
          }}
        >
          <Field label="Agent identifier" name="source_id" required />
          <Field label="Sponsor" name="sponsor" required />
          <button>Enroll agent</button>
        </form>
      )}
      {agent && (
        <div className="actions">
          <button
            onClick={() =>
              run(async () => {
                const c = await api("runtime/challenge/" + agent, {});
                const sig = await crypto.subtle.sign(
                  "Ed25519",
                  key!,
                  new TextEncoder().encode(c.challenge),
                );
                const r = await api("runtime/token", {
                  identity: agent,
                  challenge: c.challenge,
                  signature: b64(sig),
                });
                setToken(r.token);
                setMessage("Signature verified. Token expires in 30 seconds.");
                refresh();
              })
            }
          >
            Request token
          </button>
          <button
            disabled={!token}
            onClick={() =>
              run(async () => {
                setMessage((await apiResource(token)).message);
                refresh();
              })
            }
          >
            Read local resource
          </button>
          <button
            onClick={() =>
              run(async () => {
                await api("runtime/revoke/" + agent, {});
                setMessage("Agent revoked.");
                refresh();
              })
            }
          >
            Revoke agent
          </button>
        </div>
      )}
      <p role="status">{message}</p>
    </section>
  );
}
async function apiResource(token: string) {
  const r = await fetch("/api/runtime/resource", {
    headers: { Authorization: "Bearer " + token },
  });
  const v = await r.json();
  if (!r.ok) throw Error(v.detail);
  return v;
}
function App() {
  const [user, setUser] = useState<R | null | undefined>(undefined),
    [page, setPage] = useState(pages[0]),
    [data, setData] = useState<any>(null),
    [item, setItem] = useState<R | null>(null),
    [hist, setHist] = useState<R[]>([]),
    [query, setQuery] = useState(""),
    [status, setStatus] = useState(""),
    [offset, setOffset] = useState(0),
    [revision, setRevision] = useState(0),
    [msg, setMsg] = useState(""),
    [edit, setEdit] = useState(false);
  const refresh = () => setRevision((n) => n + 1);
  const run: Run = async (fn) => {
    setMsg("");
    try {
      await fn();
    } catch (err) {
      setMsg(String(err));
    }
  };
  useEffect(() => {
    api("me")
      .then(setUser)
      .catch(() => setUser(null));
    const expired = () => setUser(null);
    window.addEventListener("session-expired", expired);
    return () => window.removeEventListener("session-expired", expired);
  }, []);
  const isAdmin = user?.role === "Administrator",
    canReview = user?.role !== "Read-only Auditor";
  const collection = (
    {
      "Security Findings": "findings",
      "Audit Logs": "audit",
      "Runtime Access": "activity",
      "Risk Assessment": "assessments",
    } as R
  )[page];
  useEffect(() => {
    if (!user) return;
    let active = true;
    setData(null);
    const args = new URLSearchParams({
      q: query,
      status,
      offset: String(offset),
      limit: "25",
    });
    const path = collection
      ? "records/" + collection + "?" + args
      : page === "Settings"
        ? "policy"
        : page === "Reports"
          ? canReview
            ? "reports/json"
            : "me"
          : page === "Security Overview"
            ? "dashboard"
            : "identities?" + args;
    api(path)
      .then((v) => {
        if (active) setData(v);
      })
      .catch((e) => {
        if (active) setMsg(String(e));
      });
    return () => {
      active = false;
    };
  }, [user, page, query, status, offset, revision]);
  const nav = (p: string) => {
    if (page !== p) setData(null);
    setPage(p);
    setItem(null);
    setEdit(false);
    setOffset(0);
    setQuery("");
    setStatus("");
    setMsg("");
  };
  const openId = (id: string, assessmentId?: string) =>
    run(async () => {
      setItem(
        await api(
          "identities/" +
            id +
            (assessmentId ? "?assessment_id=" + assessmentId : ""),
        ),
      );
      setEdit(false);
    });
  const openFinding = (r: R) =>
    run(async () => {
      const h = await api("findings/" + r.id + "/reviews");
      setItem(r);
      setHist(h);
    });
  if (user === undefined) return <p className="empty">Opening console…</p>;
  if (!user)
    return (
      <Login
        signed={(u) => {
          nav(pages[0]);
          setUser(u);
        }}
      />
    );
  const title = item?.identity?.name ? "Identity Details" : page;
  return (
    <div className="shell">
      <aside>
        <div className="brand">
          <ShieldCheck size={27} />
          NHI-Sentinel
        </div>
        {pages.map((p, i) => {
          const Icon = icons[i];
          return (
            <button
              key={p}
              className={"nav " + (p === page ? "active" : "")}
              onClick={() => nav(p)}
            >
              <Icon size={17} />
              {p}
            </button>
          );
        })}
        <div className="account">
          <strong>{user.username}</strong>
          {user.role}
          <button
            onClick={() =>
              run(async () => {
                await api("logout", {});
                setUser(null);
              })
            }
          >
            <LogOut size={14} /> Sign out
          </button>
        </div>
      </aside>
      <main>
        <header>
          <span>Workspace　/　Governance</span>
          <span className="dot">●　Local environment</span>
        </header>
        <div className="content">
          <h1>{title}</h1>
          <p className="sub">
            {item?.identity?.name ?? descriptions[pages.indexOf(page)]}
          </p>
          {msg && (
            <div className="notice" role="status">
              {msg}
            </div>
          )}
          {item?.identity?.name ? (
            <>
              <button onClick={() => setItem(null)}>← Back to list</button>
              <section className="panel">
                <h3>{item.identity.name}</h3>
                <div className="split">
                  {Object.entries(item.identity).map(([k, v]) => (
                    <p key={k}>
                      <small>{k}　</small>
                      {asText(v)}
                    </p>
                  ))}
                </div>
                {isAdmin && (
                  <details>
                    <summary>Edit inventory metadata</summary>
                    <InventoryForm
                      record={item.identity}
                      onSave={(v) =>
                        run(async () => {
                          await api("identities/" + item.identity.id, v, "PUT");
                          setItem(await api("identities/" + item.identity.id));
                          refresh();
                        })
                      }
                    />
                  </details>
                )}
              </section>
              <section className="panel">
                <h3>
                  Review priority　{item.assessment?.score} / 100 ·{" "}
                  {item.assessment?.band}
                </h3>
                <p>
                  Policy {item.assessment?.version} · {item.assessment?.at}
                </p>
                {item.factors.map((f: R) => (
                  <div className="detail" key={f.id}>
                    <strong>
                      {f.name}　
                      {f.evidence.known
                        ? "+" + f.evidence.points
                        : "Unknown · excluded"}
                    </strong>
                    <code className="evidence">
                      {JSON.stringify(f.evidence)}
                    </code>
                  </div>
                ))}
              </section>
              <Table
                rows={item.findings}
                columns={["description", "severity", "status"]}
              />
            </>
          ) : (
            <>
              {page === "Runtime Access" && (
                <Runtime run={run} admin={isAdmin} refresh={refresh} />
              )}
              {page === "Identity Inventory" && (
                <>
                  <div className="actions">
                    <input
                      aria-label="Search identities"
                      placeholder="Search identities…"
                      value={query}
                      onChange={(e) => {
                        setOffset(0);
                        setQuery(e.target.value);
                      }}
                    />
                    <select
                      aria-label="Lifecycle filter"
                      value={status}
                      onChange={(e) => {
                        setOffset(0);
                        setStatus(e.target.value);
                      }}
                    >
                      {["", "Active", "Disabled", "Revoked"].map((k) => (
                        <option key={k} value={k}>
                          {k || "All lifecycle states"}
                        </option>
                      ))}
                    </select>
                    {isAdmin && (
                      <button
                        className="primary"
                        onClick={() => setEdit(!edit)}
                      >
                        Add identity
                      </button>
                    )}
                  </div>
                  {edit && (
                    <section className="panel">
                      <InventoryForm
                        onSave={(v) =>
                          run(async () => {
                            const i = await api("identities", v);
                            setEdit(false);
                            setItem(await api("identities/" + i.id));
                            refresh();
                          })
                        }
                      />
                    </section>
                  )}
                  {isAdmin && (
                    <details>
                      <summary>Import CSV or JSON</summary>
                      <input
                        aria-label="Import inventory file"
                        type="file"
                        accept=".csv,.json"
                        onChange={(e) => {
                          const f = e.target.files?.[0];
                          if (f)
                            run(async () => {
                              const r = await api("imports", {
                                format: f.name.toLowerCase().endsWith(".csv")
                                  ? "csv"
                                  : "json",
                                content: await f.text(),
                              });
                              setMsg(JSON.stringify(r));
                              refresh();
                            });
                        }}
                      />
                    </details>
                  )}
                </>
              )}
              {page === "Risk Assessment" && canReview && (
                <div className="actions">
                  <button
                    onClick={() =>
                      run(async () => {
                        const r = await api("assess", {});
                        setMsg("Assessed " + r.assessed + " identities");
                        refresh();
                      })
                    }
                  >
                    Assess all identities
                  </button>
                </div>
              )}
              {!data ? (
                <p className="empty">Loading records…</p>
              ) : page === "Security Overview" ? (
                <>
                  <div className="metrics">
                    {Object.entries(data.metrics).map(([k, v]) => (
                      <div className="metric" key={k}>
                        <small>{k}</small>
                        <strong>{String(v)}</strong>
                      </div>
                    ))}
                  </div>
                  <div className="charts">
                    {[
                      ["Risk severity", "severity"],
                      ["Findings by rule", "rules"],
                      ["Credential expiry", "expiry"],
                      ["Identity types", "types"],
                      ["Recorded authentication activity", "activity"],
                    ].map(([label, k]) => (
                      <Chart
                        key={k}
                        title={label}
                        data={data[k]}
                        area={k === "activity"}
                      />
                    ))}
                  </div>
                </>
              ) : page === "Reports" ? (
                canReview ? (
                  <>
                    <div className="actions">
                      <a className="btn" href="/api/reports/csv" download>
                        Download CSV
                      </a>
                      <button onClick={() => window.print()}>
                        Print report
                      </button>
                    </div>
                    <section className="panel">
                      <h3>Governance report · {data.generated}</h3>
                      {["metrics", "severity", "workflow", "rules"].map((k) => (
                        <section key={k}>
                          <h3>{k}</h3>
                          <Table
                            rows={Object.entries(data[k]).map(
                              ([name, count]) => ({ name, count }),
                            )}
                            columns={["name", "count"]}
                          />
                        </section>
                      ))}
                      <h3>High-priority identities</h3>
                      <Table
                        rows={data.priority}
                        columns={["name", "score", "band"]}
                      />
                      <h3>Ownership gaps</h3>
                      <p>{data.ownership_gaps.join(", ") || "None"}</p>
                      <h3>Credential issues</h3>
                      <Table
                        rows={data.credential_issues}
                        columns={["name", "category", "expires"]}
                      />
                      <h3>Recent audit events</h3>
                      <Table
                        rows={data.audit}
                        columns={["action", "actor", "at"]}
                      />
                    </section>
                  </>
                ) : (
                  <p>
                    Report exports require an administrator or security analyst
                    account.
                  </p>
                )
              ) : page === "Settings" ? (
                <section className="panel">
                  <h3>Assessment policy · version {data.id}</h3>
                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      const text = String(
                        new FormData(e.currentTarget).get("policy"),
                      );
                      run(async () => {
                        await api("policy", JSON.parse(text));
                        setMsg("Policy saved. Run an assessment to apply it.");
                        refresh();
                      });
                    }}
                  >
                    <label>
                      Policy parameters
                      <textarea
                        key={data.id}
                        name="policy"
                        readOnly={!isAdmin}
                        defaultValue={JSON.stringify(data.config, null, 2)}
                        rows={14}
                      />
                    </label>
                    {isAdmin && <button>Save new version</button>}
                  </form>
                </section>
              ) : (
                <section className="panel">
                  <Table
                    rows={data}
                    columns={
                      page === "Identity Inventory"
                        ? ["name", "kind", "owner", "privilege", "status"]
                        : page === "Credential Lifecycle"
                          ? ["name", "credential_type", "issued", "expires"]
                          : page === "Security Findings"
                            ? [
                                "description",
                                "rule",
                                "severity",
                                "status",
                                "assignee",
                              ]
                            : page === "Risk Assessment"
                              ? ["identity", "score", "band", "version", "at"]
                              : page === "Runtime Access"
                                ? ["kind", "identity", "at"]
                                : ["action", "actor", "subject", "at"]
                    }
                    select={
                      page === "Security Findings"
                        ? openFinding
                        : [
                              "Identity Inventory",
                              "Credential Lifecycle",
                              "Risk Assessment",
                            ].includes(page)
                          ? (r) =>
                              openId(
                                r.identity ?? r.id,
                                page === "Risk Assessment" ? r.id : undefined,
                              )
                          : undefined
                    }
                  />
                  <div className="actions">
                    <button
                      disabled={!offset}
                      onClick={() => setOffset(offset - 25)}
                    >
                      Previous
                    </button>
                    <span>Page {1 + offset / 25}</span>
                    <button
                      disabled={data.length < 25}
                      onClick={() => setOffset(offset + 25)}
                    >
                      Next <ChevronRight size={12} />
                    </button>
                  </div>
                </section>
              )}
              {page === "Security Findings" && item && (
                <section className="panel">
                  <h3>{item.description}</h3>
                  <p>{item.action}</p>
                  <p className="evidence">{JSON.stringify(item.evidence)}</p>
                  <p>
                    Detected {item.at} · {item.rule} · policy {item.version}
                  </p>
                  {canReview && (
                    <form
                      className="form"
                      onSubmit={(e) => {
                        e.preventDefault();
                        const v: R = Object.fromEntries(
                          new FormData(e.currentTarget),
                        );
                        for (const k of [
                          "assignee",
                          "recommendation",
                          "review_date",
                        ])
                          if (!v[k]) v[k] = null;
                        if (v.review_date)
                          v.review_date = new Date(v.review_date).toISOString();
                        run(async () => {
                          setItem(
                            await api("findings/" + item.id + "/reviews", v),
                          );
                          setHist(
                            await api("findings/" + item.id + "/reviews"),
                          );
                          refresh();
                        });
                      }}
                    >
                      <label>
                        Workflow status
                        <select name="status" defaultValue={item.status}>
                          {[
                            "Open",
                            "Under Review",
                            "Exception Accepted",
                            "Resolved",
                          ].map((s) => (
                            <option key={s}>{s}</option>
                          ))}
                        </select>
                      </label>
                      <Field
                        label="Assigned reviewer"
                        name="assignee"
                        defaultValue={item.assignee}
                      />
                      <Field
                        label="Investigation note or exception rationale"
                        name="note"
                        required
                      />
                      <Field
                        label="Remediation recommendation"
                        name="recommendation"
                      />
                      <Field
                        label="Exception review date"
                        name="review_date"
                        type="datetime-local"
                      />
                      <button>Record review</button>
                    </form>
                  )}
                  <h3>Review history</h3>
                  <Table rows={hist} columns={["at", "reviewer", "details"]} />
                </section>
              )}
            </>
          )}
        </div>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
