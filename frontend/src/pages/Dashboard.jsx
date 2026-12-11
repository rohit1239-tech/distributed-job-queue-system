
import { useCallback, useEffect, useState } from "react";
import {
  Activity,
  RefreshCw,
  Plus,
  LogOut,
  User,
  BriefcaseBusiness,
  CheckCircle2,
  Clock,
  XCircle,
  Ban,
  Download,
  FileSpreadsheet,
} from "lucide-react";

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";

import { useAuth } from "../context/AuthContext";
import api from "../lib/api";

const statuses = [
  "PENDING",
  "QUEUED",
  "RUNNING",
  "COMPLETED",
  "FAILED",
  "CANCELLED",
  "RETRYING",
];

const defaultRows = [
  { product: "Laptop", quantity: 5, price: 50000 },
  { product: "Mouse", quantity: 10, price: 500 },
  { product: "Keyboard", quantity: 7, price: 1200 },
];

export default function Dashboard() {
  const { user, logout } = useAuth();

  const [jobs, setJobs] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const [statusFilter, setStatusFilter] = useState("");
  const [taskFilter, setTaskFilter] = useState("");

  const [taskName, setTaskName] = useState("add_numbers");

  const [a, setA] = useState("10");
  const [b, setB] = useState("20");

  const [filename, setFilename] = useState("sales_report.csv");
  const [csvRows, setCsvRows] = useState(
    JSON.stringify(defaultRows, null, 2)
  );

  const [priority, setPriority] = useState("5");
  const [maxRetries, setMaxRetries] = useState("3");
  const [scheduledAt, setScheduledAt] = useState("");
  const [creating, setCreating] = useState(false);

  const [downloading, setDownloading] = useState("");

  const activeJobIds = jobs
    .filter((job) =>
      ["PENDING", "QUEUED", "RUNNING", "RETRYING"].includes(job.status)
    )
    .map((job) => job.id)
    .join(",");

  const loadJobs = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.get("/jobs", {
        params: {
          skip: 0,
          limit: 100,
          ...(statusFilter && { job_status: statusFilter }),
          ...(taskFilter && { task_name: taskFilter }),
        },
      });

      setJobs(response.data.jobs);
      setTotal(response.data.total);
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to load jobs."
      );
    } finally {
      setLoading(false);
    }
  }, [statusFilter, taskFilter]);

  useEffect(() => {
    loadJobs();
  }, [loadJobs]);

  useEffect(() => {
    const token = sessionStorage.getItem("access_token");

    if (!token || !activeJobIds) return;

    const apiBaseUrl =
      import.meta.env.VITE_API_BASE_URL ||
      "http://localhost:8000/api/v1";

    const wsBaseUrl = apiBaseUrl
      .replace(/^http/, "ws")
      .replace(/\/api\/v1\/?$/, "");

    const sockets = activeJobIds.split(",").map((jobId) => {
      const socket = new WebSocket(
        `${wsBaseUrl}/ws/jobs/${jobId}?token=${encodeURIComponent(token)}`
      );

      socket.onmessage = () => {
        loadJobs();
      };

      socket.onerror = () => {
        socket.close();
      };

      return socket;
    });

    return () => {
      sockets.forEach((socket) => socket.close());
    };
  }, [activeJobIds, loadJobs]);

  const createJob = async (e) => {
    e.preventDefault();

    setCreating(true);
    setError("");
    setSuccess("");

    try {
      let payloadData;

      if (
        taskName === "add_numbers" ||
        taskName === "multiply_numbers"
      ) {
        payloadData = {
          a: Number(a),
          b: Number(b),
        };
      } else {
        let rows;

        try {
          rows = JSON.parse(csvRows);
        } catch {
          throw new Error("CSV rows must contain valid JSON.");
        }

        if (!Array.isArray(rows) || rows.length === 0) {
          throw new Error("Provide at least one CSV data row.");
        }

        const columns = Object.keys(rows[0] || {});

        if (!columns.length) {
          throw new Error("CSV rows must contain at least one column.");
        }

        payloadData = {
          filename,
          columns,
          rows,
        };
      }

      await api.post("/jobs", {
        task_name: taskName,
        payload: payloadData,
        priority: Number(priority),
        max_retries: Number(maxRetries),
        scheduled_at: scheduledAt
          ? new Date(scheduledAt).toISOString()
          : null,
      });

      setSuccess("Job submitted successfully!");

      setA("10");
      setB("20");
      setScheduledAt("");

      await loadJobs();
    } catch (err) {
      const detail = err.response?.data?.detail;

      setError(
        Array.isArray(detail)
          ? detail.map((item) => item.msg).join(", ")
          : detail || err.message || "Failed to create job."
      );
    } finally {
      setCreating(false);
    }
  };

  const cancelJob = async (jobId) => {
    setError("");
    setSuccess("");

    try {
      await api.patch(`/jobs/${jobId}/cancel`);
      setSuccess("Job cancelled successfully.");
      await loadJobs();
    } catch (err) {
      setError(
        err.response?.data?.detail || "Unable to cancel job."
      );
    }
  };

  const downloadReport = async (job) => {
    setError("");
    setDownloading(job.id);

    try {
      const response = await api.get(
        `/jobs/${job.id}/download`,
        { responseType: "blob" }
      );

      const blob = new Blob([response.data], {
        type: "text/csv",
      });

      const url = window.URL.createObjectURL(blob);
      const link = document.createElement("a");

      link.href = url;
      link.download = job.result?.filename || "report.csv";

      document.body.appendChild(link);
      link.click();
      link.remove();

      window.URL.revokeObjectURL(url);

      setSuccess("Report downloaded successfully.");
    } catch (err) {
      setError("Unable to download the report.");
    } finally {
      setDownloading("");
    }
  };

  const countStatus = (status) =>
    jobs.filter((job) => job.status === status).length;

  const chartData = statuses.map((status) => ({
    status,
    count: countStatus(status),
  }));

  const formatDate = (date) => {
    if (!date) return "—";
    return new Date(date).toLocaleString();
  };

  const canCancel = (status) =>
    ["PENDING", "QUEUED", "RETRYING"].includes(status);

  const isCsvTask = taskName === "generate_csv_report";

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <div className="dashboard-brand">
          <Activity size={25} />
          <h2>QueueFlow</h2>
        </div>

        <div className="user-section">
          <User size={18} />
          <span>{user?.email}</span>

          <button onClick={logout} className="logout-button">
            <LogOut size={17} />
            Logout
          </button>
        </div>
      </header>

      <main className="dashboard-content">
        <div className="page-heading">
          <div>
            <h1>Job Dashboard</h1>
            <p>Monitor and manage your background jobs.</p>
          </div>

          <span className="live-indicator">
            <span className="live-dot"></span>
            Live updates enabled
          </span>

          <button
            className="refresh-button"
            onClick={loadJobs}
            disabled={loading}
          >
            <RefreshCw size={16} />
            Refresh
          </button>
        </div>

        {error && (
          <div className="dashboard-alert error-message">
            {error}
          </div>
        )}

        {success && (
          <div className="dashboard-alert success-message">
            {success}
          </div>
        )}

        <section className="stats-grid">
          <StatCard
            icon={<BriefcaseBusiness />}
            label="Total Jobs"
            value={total}
          />

          <StatCard
            icon={<Clock />}
            label="Running"
            value={countStatus("RUNNING")}
          />

          <StatCard
            icon={<CheckCircle2 />}
            label="Completed"
            value={countStatus("COMPLETED")}
          />

          <StatCard
            icon={<XCircle />}
            label="Failed"
            value={countStatus("FAILED")}
          />
        </section>

        <section className="dashboard-panel">
          <h2>Job Status Overview</h2>

          <div className="chart-container">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid
                  strokeDasharray="3 3"
                  stroke="#334155"
                />

                <XAxis
                  dataKey="status"
                  tick={{ fill: "#94a3b8", fontSize: 10 }}
                  angle={-20}
                  textAnchor="end"
                  height={55}
                />

                <YAxis
                  allowDecimals={false}
                  tick={{ fill: "#94a3b8" }}
                />

                <Tooltip
                  contentStyle={{
                    background: "#151f32",
                    border: "1px solid #334155",
                    borderRadius: "8px",
                  }}
                />

                <Bar
                  dataKey="count"
                  fill="#3b82f6"
                  radius={[5, 5, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </section>

        <section className="dashboard-panel">
          <div className="panel-heading">
            <h2>Create New Job</h2>
            <Plus size={20} />
          </div>

          <form onSubmit={createJob} className="job-form">
            <div className="form-field">
              <label>Task type</label>

              <select
                value={taskName}
                onChange={(e) => setTaskName(e.target.value)}
              >
                <option value="add_numbers">Add Numbers</option>
                <option value="multiply_numbers">
                  Multiply Numbers
                </option>
                <option value="generate_csv_report">
                  Generate CSV Report
                </option>
              </select>
            </div>

            {!isCsvTask ? (
              <>
                <div className="form-field">
                  <label>First number (a)</label>

                  <input
                    type="number"
                    value={a}
                    onChange={(e) => setA(e.target.value)}
                    required
                  />
                </div>

                <div className="form-field">
                  <label>Second number (b)</label>

                  <input
                    type="number"
                    value={b}
                    onChange={(e) => setB(e.target.value)}
                    required
                  />
                </div>
              </>
            ) : (
              <>
                <div className="form-field">
                  <label>Report filename</label>

                  <input
                    type="text"
                    value={filename}
                    onChange={(e) => setFilename(e.target.value)}
                    placeholder="sales_report.csv"
                    required
                  />
                </div>

                <div className="form-field csv-editor">
                  <label>
                    <FileSpreadsheet size={16} />
                    CSV data (JSON rows)
                  </label>

                  <textarea
                    rows={10}
                    value={csvRows}
                    onChange={(e) => setCsvRows(e.target.value)}
                    placeholder='[{"product":"Laptop","quantity":5}]'
                    required
                  />

                  <small>
                    Each object becomes one CSV row. All rows must
                    have the same columns.
                  </small>
                </div>
              </>
            )}

            <div className="form-field">
              <label>Priority (1–10)</label>

              <input
                type="number"
                min="1"
                max="10"
                value={priority}
                onChange={(e) => setPriority(e.target.value)}
                required
              />
            </div>

            <div className="form-field">
              <label>Maximum retries</label>

              <input
                type="number"
                min="0"
                max="10"
                value={maxRetries}
                onChange={(e) => setMaxRetries(e.target.value)}
                required
              />
            </div>

            <div className="form-field">
              <label>Schedule (optional)</label>

              <input
                type="datetime-local"
                value={scheduledAt}
                onChange={(e) => setScheduledAt(e.target.value)}
              />
            </div>

            <button
              className="primary-button create-button"
              type="submit"
              disabled={creating}
            >
              <Plus size={17} />
              {creating ? "Submitting..." : "Submit Job"}
            </button>
          </form>
        </section>

        <section className="dashboard-panel">
          <div className="panel-heading">
            <h2>Recent Jobs ({total})</h2>
            <Ban size={20} />
          </div>

          <div className="filters">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              <option value="">All statuses</option>

              {statuses.map((status) => (
                <option key={status} value={status}>
                  {status}
                </option>
              ))}
            </select>

            <select
              value={taskFilter}
              onChange={(e) => setTaskFilter(e.target.value)}
            >
              <option value="">All task types</option>
              <option value="add_numbers">Add Numbers</option>
              <option value="multiply_numbers">
                Multiply Numbers
              </option>
              <option value="generate_csv_report">
                CSV Reports
              </option>
            </select>
          </div>

          {loading ? (
            <p className="table-message">Loading jobs...</p>
          ) : jobs.length === 0 ? (
            <p className="table-message">No jobs found.</p>
          ) : (
            <div className="table-scroll">
              <table className="jobs-table">
                <thead>
                  <tr>
                    <th>Job ID</th>
                    <th>Task</th>
                    <th>Input</th>
                    <th>Result</th>
                    <th>Status</th>
                    <th>Created</th>
                    <th>Action</th>
                  </tr>
                </thead>

                <tbody>
                  {jobs.map((job) => (
                    <tr key={job.id}>
                      <td title={job.id}>
                        {job.id.slice(0, 8)}...
                      </td>

                      <td>{job.task_name}</td>

                      <td>
                        {job.task_name === "generate_csv_report"
                          ? job.payload?.filename
                          : `${job.payload?.a ?? ""}, ${job.payload?.b ?? ""}`}
                      </td>

                      <td>
                        {job.result == null
                          ? "—"
                          : job.task_name === "generate_csv_report"
                            ? `${job.result.row_count ?? 0} rows`
                            : JSON.stringify(job.result)}
                      </td>

                      <td>
                        <span
                          className={`status-badge status-${job.status.toLowerCase()}`}
                        >
                          {job.status}
                        </span>
                      </td>

                      <td>{formatDate(job.created_at)}</td>

                      <td>
                        {job.task_name === "generate_csv_report" &&
                        job.status === "COMPLETED" ? (
                          <button
                            className="refresh-button"
                            onClick={() => downloadReport(job)}
                            disabled={downloading === job.id}
                          >
                            <Download size={15} />
                            {downloading === job.id
                              ? "Downloading..."
                              : "Download"}
                          </button>
                        ) : canCancel(job.status) ? (
                          <button
                            className="cancel-button"
                            onClick={() => cancelJob(job.id)}
                          >
                            Cancel
                          </button>
                        ) : (
                          "—"
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

function StatCard({ icon, label, value }) {
  return (
    <div className="stat-card">
      <div className="stat-icon">{icon}</div>

      <div>
        <p>{label}</p>
        <h2>{value}</h2>
      </div>
    </div>
  );
}
