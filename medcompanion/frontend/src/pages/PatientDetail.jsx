import { useState } from "react";
import { useParams, Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getPatient, deletePatient, getPatientRemindersToday } from "../api/patients";
import { getSchedules } from "../api/schedules";
import { getComplianceCalendar } from "../api/compliance";
import { toast } from "sonner";
import { useNavigate } from "react-router-dom";
import ComplianceCalendar from "../components/dashboard/ComplianceCalendar";
import TaskModal from "../components/dashboard/TaskModal";

const statusConfig = {
  completed: { label: "Completed", class: "bg-emerald-100 text-emerald-700", dot: "bg-emerald-500" },
  missed: { label: "Missed", class: "bg-red-100 text-red-600", dot: "bg-red-500" },
  completed_late: { label: "Late", class: "bg-amber-100 text-amber-700", dot: "bg-amber-500" },
  partial: { label: "Partial", class: "bg-orange-100 text-orange-600", dot: "bg-orange-400" },
  pending: { label: "Pending", class: "bg-slate-100 text-slate-500", dot: "bg-slate-300" },
};

export default function PatientDetail() {
  const { id } = useParams();
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const [isDeleting, setIsDeleting] = useState(false);
  
  const { data: patient, isLoading: loadingPatient } = useQuery({
    queryKey: ["patient", id],
    queryFn: () => getPatient(id),
  });

  const { data: schedules = [], isLoading: loadingSchedules } = useQuery({
    queryKey: ["schedules", id],
    queryFn: () => getSchedules(id),
  });

  const { data: todayReminders = [], isLoading: loadingReminders } = useQuery({
    queryKey: ["reminders", "today", id],
    queryFn: () => getPatientRemindersToday(id),
    refetchInterval: 30000, // Refresh every 30s
  });

  // Fetch real compliance calendar data (last 30 days)
  const calendarStart = new Date();
  calendarStart.setDate(calendarStart.getDate() - 30);
  const calendarEnd = new Date();
  const { data: complianceData = [] } = useQuery({
    queryKey: ["compliance", "calendar", id],
    queryFn: () =>
      getComplianceCalendar(
        id,
        calendarStart.toISOString().split("T")[0],
        calendarEnd.toISOString().split("T")[0]
      ),
    refetchInterval: 60000,
  });

  const deleteMutation = useMutation({
    mutationFn: deletePatient,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["patients"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Patient successfully deleted");
      navigate("/patients");
    },
    onError: (err) => {
      console.error(err);
      toast.error("Failed to delete patient");
      setIsDeleting(false);
    },
  });

  const handleDelete = () => {
    if (window.confirm("Are you sure you want to permanently delete this patient and all of their schedules/records?")) {
      setIsDeleting(true);
      deleteMutation.mutate(id);
    }
  };

  const compliance = complianceData;
  const todayTasks = todayReminders.map(r => ({
    task: r.task_name,
    time: r.scheduled_time
      ? new Date(r.scheduled_time).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false })
      : r.scheduled_for
        ? new Date(r.scheduled_for).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", hour12: false })
        : "",
    status: r.status === "sent" ? "pending" : r.status === "responded" ? "completed" : r.status,
  }));
  const [selectedRecord, setSelectedRecord] = useState(null);

  if (loadingPatient || loadingSchedules || loadingReminders) {
    return <div className="p-8 text-slate-400">Loading patient...</div>;
  }

  if (!patient) {
    return <div className="p-8 text-slate-400">Patient not found</div>;
  }

  const score = patient.overall_compliance_score || 0;
  const scoreColor = score >= 80 ? "text-emerald-500" : score >= 50 ? "text-amber-500" : "text-red-500";
  const ringColor = score >= 80 ? "stroke-emerald-400" : score >= 50 ? "stroke-amber-400" : "stroke-red-400";

  return (
    <div className="p-8">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-sm text-slate-400 mb-6">
        <Link to="/patients" className="hover:text-slate-600 transition">Patients</Link>
        <span>›</span>
        <span className="text-slate-700">{patient.name}</span>
      </div>

      {/* Patient Header */}
      <motion.div
        initial={{ opacity: 0, y: -10 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-white border border-slate-100 rounded-2xl p-6 mb-6"
      >
        <div className="flex items-start justify-between">
          <div className="flex items-center gap-4">
            <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-blue-100 to-slate-200 flex items-center justify-center text-slate-600 font-bold text-base">
              {patient.name.split(" ").map(n => n[0]).join("")}
            </div>
            <div>
              <h1 className="text-xl font-semibold text-slate-900">{patient.name}</h1>
              <p className="text-slate-500 text-sm mt-0.5">{patient.condition}</p>
              <div className="flex items-center gap-3 mt-2">
                <span className="text-slate-400 text-xs">Age {patient.age}</span>
                <span className="text-slate-200">|</span>
                <span className="text-slate-400 text-xs">{patient.phone}</span>
                <span className="text-slate-200">|</span>
                <span className="text-slate-400 text-xs">{patient.telegram_username}</span>
              </div>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <div className="text-center">
              <svg viewBox="0 0 36 36" className="w-16 h-16 -rotate-90">
                <circle cx="18" cy="18" r="15.9" fill="none" stroke="#f1f5f9" strokeWidth="2.5" />
                <circle
                  cx="18" cy="18" r="15.9"
                  fill="none"
                  className={ringColor}
                  strokeWidth="2.5"
                  strokeDasharray={`${score} ${100 - score}`}
                  strokeLinecap="round"
                />
              </svg>
              <p className={`text-lg font-bold -mt-12 ${scoreColor}`}>{score}%</p>
              <p className="text-slate-400 text-[10px] mt-8">Compliance</p>
            </div>
            <button
              onClick={() => navigate(`/patients/${patient.id}/report`)}
              className="flex items-center gap-2 bg-white border border-slate-200 hover:bg-slate-50 text-slate-700 text-sm font-medium px-4 py-2 rounded-xl transition"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
              </svg>
              Generate Report
            </button>
            <Link
              to={`/patients/${patient.id}/schedules/new`}
              className="flex items-center gap-2 bg-blue-500 hover:bg-blue-600 text-white text-sm font-medium px-4 py-2 rounded-xl transition"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
              </svg>
              Add Schedule
            </Link>
            <button
              onClick={handleDelete}
              disabled={isDeleting}
              className="flex items-center gap-2 bg-white border border-red-200 hover:bg-red-50 text-red-600 text-sm font-medium px-4 py-2 rounded-xl transition disabled:opacity-50"
            >
              <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
              </svg>
              {isDeleting ? "Deleting..." : "Delete"}
            </button>
          </div>
        </div>
        {patient.notes && (
          <div className="mt-4 bg-amber-50 border border-amber-100 rounded-xl p-3">
            <p className="text-amber-700 text-xs">📝 {patient.notes}</p>
          </div>
        )}
      </motion.div>

      <div className="grid grid-cols-3 gap-6">
        {/* Left: Schedules + Today's Tasks */}
        <div className="col-span-2 space-y-6">
          {/* Today's Tasks */}
          <div>
            <h2 className="text-base font-semibold text-slate-800 mb-3">Today's Tasks</h2>
            <div className="space-y-2">
              {todayTasks.length > 0 ? todayTasks.map((task, i) => {
                const sc = statusConfig[task.status] || statusConfig.pending;
                return (
                  <motion.div
                    key={i}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: i * 0.06 }}
                    className="w-full bg-white border border-slate-100 rounded-xl px-5 py-4 flex items-center justify-between text-left"
                  >
                    <div className="flex items-center gap-3">
                      <div className={`w-2 h-2 rounded-full ${sc.dot}`} />
                      <span className="text-slate-700 text-sm font-medium">{task.task}</span>
                    </div>
                    <div className="flex items-center gap-3">
                      {task.time && <span className="text-slate-400 text-xs">{task.time}</span>}
                      <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${sc.class}`}>{sc.label}</span>
                    </div>
                  </motion.div>
                );
              }) : (
                <div className="bg-slate-50 border border-slate-100 border-dashed rounded-xl p-8 text-center">
                  <p className="text-slate-400 text-sm">No tasks scheduled for today</p>
                </div>
              )}
            </div>
          </div>

          {/* Active Schedules */}
          <div>
            <h2 className="text-base font-semibold text-slate-800 mb-3">Active Schedules</h2>
            <div className="space-y-3">
              {schedules.length > 0 ? schedules.map((s, i) => (
                <motion.div
                  key={s.id}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: 0.1 + i * 0.06 }}
                  className="bg-white border border-slate-100 rounded-2xl p-5"
                >
                  <div className="flex items-start justify-between">
                    <div className="flex items-start gap-3">
                      <div className={`w-8 h-8 rounded-lg flex items-center justify-center text-base flex-shrink-0 ${s.task_type === "medicine" ? "bg-blue-50" : "bg-emerald-50"}`}>
                        {s.task_type === "medicine" ? "💊" : "🏃"}
                      </div>
                      <div>
                        <p className="text-slate-900 font-medium text-sm">{s.task_name}</p>
                        <p className="text-slate-400 text-xs mt-0.5">
                          {s.task_type === "medicine" ? s.dosage : `${s.target_sets} sets × ${s.target_reps} reps`}
                        </p>
                        {s.special_instructions && (
                          <p className="text-slate-400 text-xs mt-0.5 italic">{s.special_instructions}</p>
                        )}
                      </div>
                    </div>
                    <div className="text-right">
                      <div className="flex items-center gap-1 justify-end flex-wrap">
                        {s.times?.map(t => (
                          <span key={t} className="bg-slate-100 text-slate-600 text-xs px-2 py-0.5 rounded-md font-mono">{t}</span>
                        ))}
                      </div>
                    </div>
                  </div>
                </motion.div>
              )) : (
                <div className="bg-white border border-slate-100 border-dashed rounded-2xl p-10 text-center">
                  <div className="w-12 h-12 bg-slate-50 rounded-full flex items-center justify-center mx-auto mb-3">
                    <svg className="w-6 h-6 text-slate-300" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6v6m0 0v6m0-6h6m-6 0H6" />
                    </svg>
                  </div>
                  <p className="text-slate-400 text-sm">No active schedules yet</p>
                  <Link
                    to={`/patients/${patient.id}/schedules/new`}
                    className="text-blue-500 text-xs font-medium hover:text-blue-600 mt-2 block"
                  >
                    + Create First Schedule
                  </Link>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Right: Compliance Calendar */}
        <div>
          <h2 className="text-base font-semibold text-slate-800 mb-3">Compliance Calendar</h2>
          <ComplianceCalendar compliance={compliance} />
        </div>
      </div>

      {/* Task Modal */}
      <AnimatePresence>
        {selectedRecord && (
          <TaskModal record={selectedRecord} onClose={() => setSelectedRecord(null)} />
        )}
      </AnimatePresence>
    </div>
  );
}