import { motion } from "framer-motion";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { getPatients } from "../api/patients";
import { getAlerts } from "../api/alerts";
import { getDashboardOverview } from "../api/dashboard";

const statusColors = {
  completed: "bg-emerald-100 text-emerald-700",
  missed: "bg-red-100 text-red-600",
  pending: "bg-slate-100 text-slate-500",
  completed_late: "bg-amber-100 text-amber-700",
  partial: "bg-orange-100 text-orange-600",
};

function ScoreBadge({ score }) {
  if (score >= 80) return <span className="text-emerald-600 font-semibold">{score}%</span>;
  if (score >= 50) return <span className="text-amber-500 font-semibold">{score}%</span>;
  return <span className="text-red-500 font-semibold">{score}%</span>;
}

function ScoreBar({ score }) {
  const color = score >= 80 ? "bg-emerald-400" : score >= 50 ? "bg-amber-400" : "bg-red-400";
  return (
    <div className="w-full bg-slate-100 rounded-full h-1.5 mt-2">
      <div className={`h-1.5 rounded-full transition-all duration-700 ${color}`} style={{ width: `${score}%` }} />
    </div>
  );
}

function TrendArrow({ trend }) {
  if (trend === "up") return <span className="text-emerald-500 text-xs">↑</span>;
  if (trend === "down") return <span className="text-red-500 text-xs">↓</span>;
  return <span className="text-slate-400 text-xs">→</span>;
}

export default function Dashboard() {
  const { data: patients = [], isLoading: isLoadingPatients } = useQuery({
    queryKey: ["patients"],
    queryFn: getPatients,
  });

  const { data: alerts = [], isLoading: isLoadingAlerts } = useQuery({
    queryKey: ["alerts"],
    queryFn: getAlerts,
  });

  const { data: overview, isLoading: isLoadingOverview } = useQuery({
    queryKey: ["dashboard", "overview"],
    queryFn: getDashboardOverview,
    refetchInterval: 60000,
  });

  const now = new Date();
  const dateString = now.toLocaleDateString("en-US", {
    weekday: "long",
    year: "numeric",
    month: "long",
    day: "numeric",
  });
  const hour = now.getHours();
  const greeting = hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening";

  const activePatients = [...patients]
    .filter(p => p.status === "active")
    .sort((a, b) => a.overall_compliance_score - b.overall_compliance_score);

  const todayStats = {
    total: overview?.total_active_patients ?? activePatients.length,
    tasksToday: overview?.tasks_today ?? 0,
    completed: overview?.completed_today ?? 0,
    missed: overview?.missed_today ?? 0,
  };

  const unreadAlerts = alerts.filter(a => !a.is_read);

  if (isLoadingPatients || isLoadingAlerts || isLoadingOverview) {
    return <div className="p-8 text-slate-400">Loading dashboard...</div>;
  }

  return (
    <div className="p-8">
      {/* Header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="mb-8"
      >
        <p className="text-slate-400 text-sm">{dateString}</p>
        <h1 className="text-2xl font-semibold text-slate-900 mt-0.5">{greeting}, Dr. Chen</h1>
      </motion.div>

      {/* Stats Row */}
      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.05 }}
        className="grid grid-cols-4 gap-4 mb-8"
      >
        {[
          { label: "Active Patients", value: todayStats.total, icon: "👤", color: "bg-blue-50 border-blue-100" },
          { label: "Tasks Today", value: todayStats.tasksToday, icon: "📋", color: "bg-slate-50 border-slate-100" },
          { label: "Completed", value: todayStats.completed, icon: "✅", color: "bg-emerald-50 border-emerald-100" },
          { label: "Missed", value: todayStats.missed, icon: "⚠️", color: "bg-red-50 border-red-100" },
        ].map((stat, i) => (
          <motion.div
            key={stat.label}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.05 + i * 0.05 }}
            className={`${stat.color} border rounded-2xl p-5`}
          >
            <p className="text-2xl mb-2">{stat.icon}</p>
            <p className="text-3xl font-bold text-slate-900">{stat.value}</p>
            <p className="text-slate-500 text-sm mt-0.5">{stat.label}</p>
          </motion.div>
        ))}
      </motion.div>

      <div className="grid grid-cols-3 gap-6">
        {/* Patient Cards */}
        <div className="col-span-2">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-800">Patients by Compliance</h2>
            <Link to="/patients" className="text-blue-500 text-sm hover:text-blue-600 transition">View all →</Link>
          </div>
          <div className="space-y-3">
            {activePatients.map((patient, i) => (
              <motion.div
                key={patient.id}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.1 + i * 0.05 }}
              >
                <Link to={`/patients/${patient.id}`}>
                  <div className="bg-white border border-slate-100 rounded-2xl p-5 hover:border-blue-200 hover:shadow-sm transition-all duration-200 cursor-pointer group">
                    <div className="flex items-start justify-between">
                      <div className="flex items-center gap-3">
                        <div className="w-9 h-9 rounded-full bg-gradient-to-br from-slate-200 to-slate-300 flex items-center justify-center text-slate-600 text-xs font-bold flex-shrink-0">
                          {patient.name.split(" ").map(n => n[0]).join("")}
                        </div>
                        <div>
                          <p className="text-slate-900 font-medium text-sm group-hover:text-blue-600 transition">{patient.name}</p>
                          <p className="text-slate-400 text-xs mt-0.5">{patient.condition}</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <div className="flex items-center gap-1 justify-end">
                          <ScoreBadge score={patient.overall_compliance_score} />
                          <TrendArrow trend={patient.trend} />
                        </div>
                        <p className="text-slate-400 text-[11px] mt-0.5">{patient.last_activity}</p>
                      </div>
                    </div>
                    <ScoreBar score={patient.overall_compliance_score} />
                  </div>
                </Link>
              </motion.div>
            ))}
          </div>
        </div>

        {/* Alerts Panel */}
        <div>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-slate-800">Recent Alerts</h2>
            <Link to="/alerts" className="text-blue-500 text-sm hover:text-blue-600 transition">View all →</Link>
          </div>
          <div className="space-y-3">
            {unreadAlerts.slice(0, 4).map((alert, i) => (
              <motion.div
                key={alert.id}
                initial={{ opacity: 0, x: 10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.1 + i * 0.06 }}
                className="bg-white border border-slate-100 rounded-2xl p-4"
              >
                <div className="flex items-start gap-2.5">
                  <div className={`w-1.5 h-1.5 rounded-full mt-1.5 flex-shrink-0 ${alert.severity === "high" ? "bg-red-500" : alert.severity === "medium" ? "bg-amber-400" : "bg-slate-300"}`} />
                  <div className="min-w-0">
                    <p className="text-slate-800 text-xs font-medium leading-snug">{alert.title}</p>
                    <p className="text-slate-400 text-[11px] mt-0.5 truncate">{alert.patient_name}</p>
                    <p className="text-slate-500 text-[11px] mt-1 leading-snug line-clamp-2">{alert.message}</p>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}