import { useState, useRef } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getTaskTemplates, createTaskTemplate, deleteTaskTemplate, uploadTaskVideo } from "../api/tasks";
import { toast } from "sonner";

const TASK_TYPES = [
  { value: "exercise", label: "🏃 Exercise", color: "emerald" },
  { value: "general", label: "📋 General Task", color: "violet" },
];

function TemplateCard({ tpl, onDelete, onUploadVideo }) {
  const videoInputRef = useRef(null);
  const [uploading, setUploading] = useState(false);

  const handleVideoChange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      await onUploadVideo(tpl.id, file);
      toast.success("Video uploaded successfully!");
    } catch {
      toast.error("Failed to upload video.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.96 }}
      className="bg-white border border-slate-100 rounded-2xl p-5 flex flex-col gap-3"
    >
      <div className="flex items-start justify-between">
        <div className="flex items-center gap-3">
          <div className={`w-9 h-9 rounded-xl flex items-center justify-center text-lg ${
            tpl.task_type === "exercise" ? "bg-emerald-50" : "bg-violet-50"
          }`}>
            {tpl.task_type === "exercise" ? "🏃" : "📋"}
          </div>
          <div>
            <p className="text-slate-900 font-semibold text-sm">{tpl.name}</p>
            <p className="text-slate-400 text-xs capitalize">{tpl.task_type}</p>
          </div>
        </div>
        <button
          onClick={() => onDelete(tpl.id)}
          className="text-slate-300 hover:text-red-400 transition p-1"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
          </svg>
        </button>
      </div>

      {tpl.description && (
        <p className="text-slate-500 text-xs leading-relaxed">{tpl.description}</p>
      )}

      {(tpl.default_sets || tpl.default_reps) && (
        <div className="flex gap-3">
          {tpl.default_sets && (
            <span className="text-xs bg-slate-50 text-slate-600 px-2.5 py-1 rounded-lg">
              {tpl.default_sets} sets
            </span>
          )}
          {tpl.default_reps && (
            <span className="text-xs bg-slate-50 text-slate-600 px-2.5 py-1 rounded-lg">
              {tpl.default_reps} reps
            </span>
          )}
        </div>
      )}

      {tpl.default_instructions && (
        <p className="text-amber-700 text-xs bg-amber-50 border border-amber-100 rounded-xl px-3 py-2 italic">
          💡 {tpl.default_instructions}
        </p>
      )}

      {/* Video Section */}
      <div className="border-t border-slate-50 pt-3">
        {tpl.video_filename ? (
          <div className="flex items-center gap-2">
            <span className="text-emerald-600 text-xs font-medium flex items-center gap-1">
              <svg className="w-3 h-3" fill="currentColor" viewBox="0 0 24 24">
                <path d="M8 5v14l11-7z" />
              </svg>
              Instruction video uploaded
            </span>
            <button
              onClick={() => videoInputRef.current?.click()}
              className="text-slate-400 text-xs hover:text-slate-600 transition"
            >
              Replace
            </button>
          </div>
        ) : (
          <button
            onClick={() => videoInputRef.current?.click()}
            disabled={uploading}
            className="flex items-center gap-2 text-blue-500 text-xs font-medium hover:text-blue-600 transition"
          >
            <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-8l-4-4m0 0L8 8m4-4v12" />
            </svg>
            {uploading ? "Uploading..." : "Upload instruction video (2–5 min)"}
          </button>
        )}
        <input
          ref={videoInputRef}
          type="file"
          accept="video/mp4,video/quicktime,video/webm"
          className="hidden"
          onChange={handleVideoChange}
        />
      </div>
    </motion.div>
  );
}

function CreateTemplateModal({ onClose, onCreate }) {
  const [form, setForm] = useState({
    task_type: "exercise",
    name: "",
    description: "",
    default_sets: "",
    default_reps: "",
    default_instructions: "",
  });

  const handleChange = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const handleSubmit = (e) => {
    e.preventDefault();
    onCreate({
      ...form,
      default_sets: form.default_sets ? parseInt(form.default_sets) : null,
      default_reps: form.default_reps ? parseInt(form.default_reps) : null,
    });
  };

  return (
    <motion.div
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      className="fixed inset-0 bg-black/30 backdrop-blur-sm z-50 flex items-center justify-center p-4"
    >
      <motion.div
        initial={{ opacity: 0, scale: 0.95, y: 20 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.95 }}
        className="bg-white rounded-2xl p-6 w-full max-w-md shadow-xl"
      >
        <div className="flex items-center justify-between mb-5">
          <h2 className="text-lg font-semibold text-slate-900">New Task Template</h2>
          <button onClick={onClose} className="text-slate-400 hover:text-slate-600">✕</button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Task Type */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">Type</label>
            <div className="flex gap-2">
              {TASK_TYPES.map(t => (
                <button
                  key={t.value}
                  type="button"
                  onClick={() => handleChange("task_type", t.value)}
                  className={`flex-1 py-2 rounded-xl text-sm font-medium border transition ${
                    form.task_type === t.value
                      ? t.value === "exercise"
                        ? "bg-emerald-500 border-emerald-500 text-white"
                        : "bg-violet-500 border-violet-500 text-white"
                      : "border-slate-200 text-slate-600 hover:bg-slate-50"
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">Name *</label>
            <input
              required
              type="text"
              placeholder="e.g. Seated Knee Extension"
              value={form.name}
              onChange={e => handleChange("name", e.target.value)}
              className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">Description</label>
            <textarea
              rows={2}
              placeholder="Brief description of the task..."
              value={form.description}
              onChange={e => handleChange("description", e.target.value)}
              className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition resize-none"
            />
          </div>

          {form.task_type === "exercise" && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Default Sets</label>
                <input
                  type="number"
                  min="1"
                  placeholder="e.g. 3"
                  value={form.default_sets}
                  onChange={e => handleChange("default_sets", e.target.value)}
                  className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Default Reps</label>
                <input
                  type="number"
                  min="1"
                  placeholder="e.g. 12"
                  value={form.default_reps}
                  onChange={e => handleChange("default_reps", e.target.value)}
                  className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
                />
              </div>
            </div>
          )}

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">Default Instructions</label>
            <textarea
              rows={2}
              placeholder="e.g. Keep back straight. Slow and controlled movements."
              value={form.default_instructions}
              onChange={e => handleChange("default_instructions", e.target.value)}
              className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition resize-none"
            />
          </div>

          <div className="flex gap-3 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="flex-1 border border-slate-200 text-slate-600 text-sm py-2.5 rounded-xl hover:bg-slate-50 transition"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="flex-1 bg-blue-500 hover:bg-blue-600 text-white text-sm font-medium py-2.5 rounded-xl transition"
            >
              Create Template
            </button>
          </div>
        </form>
      </motion.div>
    </motion.div>
  );
}

export default function Tasks() {
  const queryClient = useQueryClient();
  const [showCreate, setShowCreate] = useState(false);

  const { data: templates = [], isLoading } = useQuery({
    queryKey: ["taskTemplates"],
    queryFn: getTaskTemplates,
  });

  const createMutation = useMutation({
    mutationFn: createTaskTemplate,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["taskTemplates"] });
      toast.success("Task template created!");
      setShowCreate(false);
    },
    onError: () => toast.error("Failed to create template."),
  });

  const deleteMutation = useMutation({
    mutationFn: deleteTaskTemplate,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["taskTemplates"] });
      toast.success("Template deleted.");
    },
    onError: () => toast.error("Failed to delete template."),
  });

  const uploadMutation = useMutation({
    mutationFn: ({ id, file }) => uploadTaskVideo(id, file),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["taskTemplates"] }),
  });

  const handleDelete = (id) => {
    if (window.confirm("Delete this template and its video?")) {
      deleteMutation.mutate(id);
    }
  };

  const exerciseTemplates = templates.filter(t => t.task_type === "exercise");
  const generalTemplates = templates.filter(t => t.task_type === "general");

  return (
    <div className="p-8 max-w-5xl">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Task Library</h1>
          <p className="text-slate-400 text-sm mt-1">Manage reusable exercise and task templates for your patients</p>
        </div>
        <button
          onClick={() => setShowCreate(true)}
          className="flex items-center gap-2 bg-blue-500 hover:bg-blue-600 text-white text-sm font-medium px-4 py-2.5 rounded-xl transition"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          New Template
        </button>
      </div>

      {isLoading ? (
        <div className="text-slate-400 text-sm">Loading templates...</div>
      ) : templates.length === 0 ? (
        <div className="bg-white border border-slate-100 border-dashed rounded-2xl p-16 text-center">
          <div className="w-14 h-14 bg-slate-50 rounded-full flex items-center justify-center mx-auto mb-4 text-2xl">📚</div>
          <p className="text-slate-600 font-medium mb-1">No templates yet</p>
          <p className="text-slate-400 text-sm mb-4">Create your first task template to reuse across patients</p>
          <button
            onClick={() => setShowCreate(true)}
            className="bg-blue-500 hover:bg-blue-600 text-white text-sm font-medium px-5 py-2 rounded-xl transition"
          >
            Create First Template
          </button>
        </div>
      ) : (
        <div className="space-y-8">
          {exerciseTemplates.length > 0 && (
            <div>
              <h2 className="text-sm font-semibold text-slate-500 uppercase tracking-wider mb-4">
                Exercise Templates ({exerciseTemplates.length})
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <AnimatePresence>
                  {exerciseTemplates.map(tpl => (
                    <TemplateCard
                      key={tpl.id}
                      tpl={tpl}
                      onDelete={handleDelete}
                      onUploadVideo={(id, file) => uploadMutation.mutate({ id, file })}
                    />
                  ))}
                </AnimatePresence>
              </div>
            </div>
          )}
          {generalTemplates.length > 0 && (
            <div>
              <h2 className="text-sm font-semibold text-slate-500 uppercase tracking-wider mb-4">
                General Tasks ({generalTemplates.length})
              </h2>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <AnimatePresence>
                  {generalTemplates.map(tpl => (
                    <TemplateCard
                      key={tpl.id}
                      tpl={tpl}
                      onDelete={handleDelete}
                      onUploadVideo={(id, file) => uploadMutation.mutate({ id, file })}
                    />
                  ))}
                </AnimatePresence>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Create Modal */}
      <AnimatePresence>
        {showCreate && (
          <CreateTemplateModal
            onClose={() => setShowCreate(false)}
            onCreate={(data) => createMutation.mutate(data)}
          />
        )}
      </AnimatePresence>
    </div>
  );
}
