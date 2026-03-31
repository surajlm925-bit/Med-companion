import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getAlerts, markAlertRead as apiMarkAlertRead, markAllAlertsRead as apiMarkAllRead } from "../api/alerts";

const severityConfig = {
  high: { label: "High", class: "bg-red-100 text-red-600", dot: "bg-red-500" },
  medium: { label: "Medium", class: "bg-amber-100 text-amber-700", dot: "bg-amber-400" },
  low: { label: "Low", class: "bg-slate-100 text-slate-500", dot: "bg-slate-300" },
};

const typeConfig = {
  missed_task: { label: "Missed Task", icon: "⏰" },
  low_compliance: { label: "Low Compliance", icon: "📉" },
  side_effect: { label: "Side Effect", icon: "⚠️" },
  medicine_completed: { label: "Medicine Completed", icon: "💊" },
  medicine_unclear: { label: "Medicine Unclear", icon: "🤔" },
  medicine_analysis_failed: { label: "Medicine Error", icon: "⚠️" },
  exercise_completed: { label: "Exercise Completed", icon: "💪" },
  exercise_no_person: { label: "No Person Detected", icon: "🎥" },
  exercise_no_movement: { label: "No Movement Detected", icon: "🏋️" },
  exercise_analysis_failed: { label: "Exercise Error", icon: "⚠️" },
  back_exercise_completed: { label: "Back Exercise Done", icon: "🏋️" },
};

function timeAgo(isoString) {
  const diff = Date.now() - new Date(isoString).getTime();
  const h = Math.floor(diff / 3600000);
  const d = Math.floor(h / 24);
  if (d > 0) return `${d}d ago`;
  if (h > 0) return `${h}h ago`;
  return "Just now";
}

export default function Alerts() {
  const queryClient = useQueryClient();

  const { data: alerts = [], isLoading } = useQuery({
    queryKey: ["alerts"],
    queryFn: getAlerts,
  });

  const markReadMutation = useMutation({
    mutationFn: apiMarkAlertRead,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
    },
  });

  const markAllReadMutation = useMutation({
    mutationFn: apiMarkAllRead,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["alerts"] });
    },
  });

  const markRead = (id) => {
    markReadMutation.mutate(id);
  };

  const markAllRead = () => {
    markAllReadMutation.mutate();
  };

  const unread = alerts.filter(a => !a.is_read).length;

  if (isLoading) {
    return <div className="p-8 text-slate-400">Loading alerts...</div>;
  }

  return (
    <div className="p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Alerts</h1>
          <p className="text-slate-400 text-sm mt-0.5">
            {unread > 0 ? `${unread} unread alert${unread > 1 ? "s" : ""}` : "All caught up"}
          </p>
        </div>
        {unread > 0 && (
          <button
            onClick={markAllRead}
            className="text-sm text-slate-500 hover:text-slate-700 border border-slate-200 px-4 py-2 rounded-xl hover:bg-slate-50 transition"
          >
            Mark all as read
          </button>
        )}
      </div>

      <div className="space-y-3 max-w-3xl">
        {alerts.map((alert, i) => {
          const sv = severityConfig[alert.severity] || severityConfig.low;
          const tp = typeConfig[alert.type] || { label: alert.type || "Alert", icon: "🔔" };
          return (
            <motion.div
              key={alert.id}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: i * 0.05 }}
              className={`bg-white border rounded-2xl p-5 transition-all duration-200 ${
                alert.is_read ? "border-slate-100 opacity-60" : "border-slate-200 shadow-sm"
              }`}
            >
              <div className="flex items-start gap-4">
                {/* Severity dot */}
                <div className={`w-2 h-2 rounded-full mt-1.5 flex-shrink-0 ${sv.dot}`} />

                {/* Content */}
                <div className="flex-1 min-w-0">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <span className="text-base">{tp.icon}</span>
                        <p className="text-slate-900 font-medium text-sm">{alert.title}</p>
                        {!alert.is_read && (
                          <span className="w-1.5 h-1.5 rounded-full bg-blue-500 flex-shrink-0" />
                        )}
                      </div>
                      <Link
                        to={`/patients/${alert.patient_id}`}
                        className="text-blue-500 text-xs hover:text-blue-600 transition font-medium"
                      >
                        {alert.patient_name} →
                      </Link>
                      <p className="text-slate-500 text-sm mt-2 leading-relaxed">{alert.message}</p>
                    </div>
                    <div className="text-right flex-shrink-0">
                      <p className="text-slate-400 text-xs">{timeAgo(alert.created_at)}</p>
                      <span className={`inline-block mt-1.5 text-xs font-medium px-2.5 py-0.5 rounded-full ${sv.class}`}>
                        {sv.label}
                      </span>
                    </div>
                  </div>

                  {!alert.is_read && (
                    <button
                      onClick={() => markRead(alert.id)}
                      className="mt-3 text-xs text-slate-400 hover:text-slate-600 transition"
                    >
                      Mark as read
                    </button>
                  )}
                </div>
              </div>
            </motion.div>
          );
        })}
      </div>

      {alerts.every(a => a.is_read) && (
        <div className="text-center py-16 text-slate-400">
          <p className="text-3xl mb-3">✅</p>
          <p className="font-medium text-slate-600">All alerts reviewed</p>
          <p className="text-sm mt-1">You're up to date with all patient alerts</p>
        </div>
      )}
    </div>
  );
}