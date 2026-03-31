import { useState } from "react";
import { motion } from "framer-motion";

const statusConfig = {
  completed: { label: "Completed", class: "bg-emerald-100 text-emerald-700" },
  missed: { label: "Missed", class: "bg-red-100 text-red-600" },
  completed_late: { label: "Completed Late", class: "bg-amber-100 text-amber-700" },
  partial: { label: "Partial", class: "bg-orange-100 text-orange-600" },
  unclear: { label: "Unclear", class: "bg-slate-100 text-slate-500" },
};

export default function TaskModal({ record, onClose }) {
  const [notes, setNotes] = useState(record.doctor_notes || "");
  const [override, setOverride] = useState("");
  const sc = statusConfig[record.status] || statusConfig.unclear;

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 bg-black/30 backdrop-blur-sm z-50 flex items-center justify-center p-4"
      onClick={onClose}
    >
      <motion.div
        initial={{ opacity: 0, scale: 0.96, y: 10 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.96, y: 10 }}
        transition={{ duration: 0.2 }}
        onClick={e => e.stopPropagation()}
        className="bg-white rounded-2xl shadow-xl w-full max-w-lg overflow-hidden"
      >
        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-slate-100">
          <div>
            <h2 className="text-slate-900 font-semibold text-base">{record.task_name}</h2>
            <p className="text-slate-400 text-xs mt-0.5">
              Scheduled {record.scheduled_time}{record.completed_at ? ` · Completed ${record.completed_at}` : ""}
            </p>
          </div>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600 transition">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="px-6 py-5 space-y-5">
          {/* Status row */}
          <div className="flex items-center gap-3">
            <span className={`text-xs font-medium px-3 py-1.5 rounded-full ${sc.class}`}>{sc.label}</span>
            {record.delay_minutes > 0 && (
              <span className="text-slate-400 text-xs">{record.delay_minutes} min delay</span>
            )}
          </div>

          {/* Video placeholder */}
          {record.video_url ? (
            <div className="bg-slate-900 rounded-xl aspect-video flex items-center justify-center">
              <div className="text-center">
                <div className="w-12 h-12 rounded-full bg-white/10 flex items-center justify-center mx-auto mb-2">
                  <svg className="w-6 h-6 text-white" fill="currentColor" viewBox="0 0 24 24">
                    <path d="M8 5v14l11-7z" />
                  </svg>
                </div>
                <p className="text-white/50 text-xs">Patient video</p>
              </div>
            </div>
          ) : (
            <div className="bg-slate-50 border border-slate-100 rounded-xl p-6 text-center">
              <p className="text-slate-400 text-sm">No video submitted</p>
            </div>
          )}

          {/* AI Analysis */}
          {record.ai_analysis && (
            <div className="bg-blue-50 border border-blue-100 rounded-xl p-4 space-y-3">
              <p className="text-blue-700 text-xs font-semibold uppercase tracking-wide">AI Analysis</p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <p className="text-slate-500 text-xs">Person Detected</p>
                  <p className="text-slate-800 text-sm font-medium mt-0.5">{record.ai_analysis.person_detected ? "✅ Yes" : "❌ No"}</p>
                </div>
                <div>
                  <p className="text-slate-500 text-xs">Action Detected</p>
                  <p className="text-slate-800 text-sm font-medium mt-0.5">{record.ai_analysis.action_detected ? "✅ Yes" : "❌ No"}</p>
                </div>
                <div>
                  <p className="text-slate-500 text-xs">Confidence</p>
                  <p className="text-slate-800 text-sm font-medium mt-0.5">{Math.round(record.ai_analysis.confidence * 100)}%</p>
                </div>
                {record.ai_analysis.reps_completed !== undefined && (
                  <div>
                    <p className="text-slate-500 text-xs">Reps Counted</p>
                    <p className="text-slate-800 text-sm font-medium mt-0.5">{record.ai_analysis.reps_completed}</p>
                  </div>
                )}
                {record.ai_analysis.form_score !== undefined && (
                  <div className="col-span-2">
                    <p className="text-slate-500 text-xs">Form Score</p>
                    <div className="flex items-center gap-2 mt-0.5">
                      <p className="text-slate-800 text-sm font-semibold">{record.ai_analysis.form_score}/100</p>
                      <div className="flex-1 bg-blue-100 rounded-full h-1.5">
                        <div className="h-1.5 bg-blue-400 rounded-full" style={{ width: `${record.ai_analysis.form_score}%` }} />
                      </div>
                    </div>
                    {record.ai_analysis.form_feedback && (
                      <p className="text-slate-500 text-xs mt-1 italic">{record.ai_analysis.form_feedback}</p>
                    )}
                  </div>
                )}
              </div>
            </div>
          )}

          {/* Recording Instructions (Shown to the doctor for reference) */}
          {record.recording_instructions && (
            <div className="bg-slate-50 border border-slate-100 rounded-xl p-4">
              <p className="text-slate-400 text-[10px] font-bold uppercase tracking-wider mb-2">Patient Recording Instructions</p>
              <p className="text-slate-600 text-xs leading-relaxed">{record.recording_instructions}</p>
            </div>
          )}

          {/* Doctor Override */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">Override Status</label>
            <select
              value={override}
              onChange={e => setOverride(e.target.value)}
              className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
            >
              <option value="">Keep AI result</option>
              <option value="completed">Completed</option>
              <option value="completed_late">Completed Late</option>
              <option value="partial">Partial</option>
              <option value="missed">Missed</option>
            </select>
          </div>

          {/* Notes */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">Doctor Notes</label>
            <textarea
              rows={2}
              value={notes}
              onChange={e => setNotes(e.target.value)}
              placeholder="Add clinical notes..."
              className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition resize-none"
            />
          </div>
        </div>

        <div className="px-6 py-4 border-t border-slate-100 flex gap-3">
          <button onClick={onClose} className="flex-1 border border-slate-200 text-slate-600 text-sm py-2.5 rounded-xl hover:bg-slate-50 transition">
            Cancel
          </button>
          <button onClick={onClose} className="flex-1 bg-blue-500 hover:bg-blue-600 text-white text-sm font-medium py-2.5 rounded-xl transition">
            Save Notes
          </button>
        </div>
      </motion.div>
    </motion.div>
  );
}