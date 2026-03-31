import { useState, useRef } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getPatient } from "../api/patients";
import { createSchedule } from "../api/schedules";
import { getTaskTemplates } from "../api/tasks";
import { analyzePrescription } from "../api/agent";
import { toast } from "sonner";

const MEDICINE_RECORDING_TIPS = `📹 Recording instructions for medicine:
• Hold your phone steady and ensure good lighting
• Show the medicine label clearly, then take the medicine in view
• Record for 10–20 seconds — no need for audio
• Make sure your face is visible at least briefly for verification`;

const EXERCISE_RECORDING_TIPS = (name) =>
  `📹 Recording instructions for "${name}":
• Wear comfortable clothing and ensure adequate space
• Record from an angle where full movement is visible
• Complete all sets and reps as instructed — record the full session
• Good lighting preferred`;

export default function NewSchedule() {
  const { id } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const imageInputRef = useRef(null);

  const { data: patient, isLoading } = useQuery({
    queryKey: ["patient", id],
    queryFn: () => getPatient(id),
  });

  const { data: templates = [] } = useQuery({
    queryKey: ["taskTemplates"],
    queryFn: getTaskTemplates,
  });

  const [taskType, setTaskType] = useState("medicine");
  const [showLibrary, setShowLibrary] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [prescriptionResult, setPrescriptionResult] = useState(null); // AI-detected medications
  const [form, setForm] = useState({
    task_name: "",
    dosage: "",
    special_instructions: "",
    target_sets: "",
    target_reps: "",
    instruction_video_url: "",
    task_template_id: null,
    start_date: new Date().toISOString().split("T")[0],
    end_date: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString().split("T")[0],
    times: ["08:00"],
  });

  const createMutation = useMutation({
    mutationFn: (data) => createSchedule(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["schedules", id] });
      toast.success("Schedule created successfully");
      navigate(`/patients/${id}`);
    },
    onError: (err) => {
      console.error(err);
      toast.error("Failed to create schedule");
    },
  });

  const handleChange = (k, v) => setForm(f => ({ ...f, [k]: v }));
  const addTime = () => setForm(f => ({ ...f, times: [...f.times, "12:00"] }));
  const updateTime = (i, v) => setForm(f => ({ ...f, times: f.times.map((t, idx) => idx === i ? v : t) }));
  const removeTime = (i) => setForm(f => ({ ...f, times: f.times.filter((_, idx) => idx !== i) }));

  // Load from Task Library
  const loadFromTemplate = (tpl) => {
    setTaskType(tpl.task_type === "general" ? "exercise" : tpl.task_type);
    setForm(f => ({
      ...f,
      task_name: tpl.name,
      special_instructions: tpl.description || tpl.default_instructions || "",
      target_sets: tpl.default_sets ? String(tpl.default_sets) : "",
      target_reps: tpl.default_reps ? String(tpl.default_reps) : "",
      instruction_video_url: tpl.instruction_video_url || "",
      task_template_id: tpl.id,
    }));
    setShowLibrary(false);
    toast.success(`Loaded "${tpl.name}" from library`);
  };

  // Load AI-detected medication into form
  const applyMedication = (med) => {
    setTaskType("medicine");
    setForm(f => ({
      ...f,
      task_name: med.medicine_name,
      dosage: med.dosage || "",
      special_instructions: med.instructions || "",
      times: med.times?.length > 0 ? med.times : ["08:00"],
    }));
    setPrescriptionResult(null);
  };

  // AI Prescription Scan
  const handlePrescriptionUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    e.target.value = "";

    // Convert to base64
    const reader = new FileReader();
    reader.onload = async (ev) => {
      setScanning(true);
      try {
        const result = await analyzePrescription(ev.target.result);
        if (!result.medications.length) {
          toast.error("No medications detected. Try a clearer image.");
          return;
        }
        setPrescriptionResult(result.medications);
        toast.success(`Found ${result.medications.length} medication(s)!`);
      } catch (err) {
        console.error(err);
        toast.error("AI scan failed. Check your API key configuration.");
      } finally {
        setScanning(false);
      }
    };
    reader.readAsDataURL(file);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    const payload = {
      ...form,
      task_type: taskType,
      target_sets: form.target_sets ? parseInt(form.target_sets) : null,
      target_reps: form.target_reps ? parseInt(form.target_reps) : null,
      times: form.times,
    };
    createMutation.mutate(payload);
  };

  if (isLoading) return <div className="p-8 text-slate-400">Loading patient details...</div>;
  if (!patient) return <div className="p-8 text-slate-400">Patient not found</div>;

  const exerciseTemplates = templates.filter(t => t.task_type === "exercise" || t.task_type === "general");

  return (
    <div className="p-8 max-w-2xl">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-sm text-slate-400 mb-6">
        <Link to="/patients" className="hover:text-slate-600 transition">Patients</Link>
        <span>›</span>
        <Link to={`/patients/${patient.id}`} className="hover:text-slate-600 transition">{patient.name}</Link>
        <span>›</span>
        <span className="text-slate-700">New Schedule</span>
      </div>

      <h1 className="text-2xl font-semibold text-slate-900 mb-1">Add Schedule</h1>
      <p className="text-slate-400 text-sm mb-6">Create a new medicine or exercise schedule for {patient.name}</p>

      {/* ── AI Prescription Result Panel ─────────────────────────── */}
      <AnimatePresence>
        {prescriptionResult && (
          <motion.div
            initial={{ opacity: 0, y: -8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            className="bg-blue-50 border border-blue-200 rounded-2xl p-5 mb-6"
          >
            <div className="flex items-center justify-between mb-3">
              <p className="text-blue-900 font-semibold text-sm">🤖 AI detected {prescriptionResult.length} medication(s)</p>
              <button onClick={() => setPrescriptionResult(null)} className="text-blue-400 hover:text-blue-600 text-xs">Dismiss</button>
            </div>
            <div className="space-y-2">
              {prescriptionResult.map((med, i) => (
                <div key={i} className="bg-white border border-blue-100 rounded-xl px-4 py-3 flex items-center justify-between">
                  <div>
                    <p className="text-slate-900 text-sm font-medium">💊 {med.medicine_name}</p>
                    <p className="text-slate-500 text-xs">{med.dosage} — {med.times?.join(", ")}</p>
                    {med.instructions && <p className="text-slate-400 text-xs italic">{med.instructions}</p>}
                  </div>
                  <button
                    onClick={() => applyMedication(med)}
                    className="ml-4 flex-shrink-0 bg-blue-500 hover:bg-blue-600 text-white text-xs font-medium px-3 py-1.5 rounded-lg transition"
                  >
                    Load
                  </button>
                </div>
              ))}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-white border border-slate-100 rounded-2xl p-8"
      >
        {/* Task Type Toggle + Action Buttons */}
        <div className="mb-6">
          <div className="flex items-center justify-between mb-3">
            <label className="block text-sm font-medium text-slate-700">Task Type</label>
            <div className="flex items-center gap-2">
              {/* Scan Prescription */}
              <button
                type="button"
                onClick={() => imageInputRef.current?.click()}
                disabled={scanning}
                className="flex items-center gap-1.5 text-xs text-purple-600 font-medium bg-purple-50 hover:bg-purple-100 border border-purple-200 px-3 py-1.5 rounded-lg transition"
              >
                {scanning ? (
                  <svg className="w-3 h-3 animate-spin" fill="none" viewBox="0 0 24 24"><circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" /><path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z" /></svg>
                ) : (
                  <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 9a2 2 0 012-2h.93a2 2 0 001.664-.89l.812-1.22A2 2 0 0110.07 4h3.86a2 2 0 011.664.89l.812 1.22A2 2 0 0018.07 7H19a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2V9z" /><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 13a3 3 0 11-6 0 3 3 0 016 0z" /></svg>
                )}
                {scanning ? "Scanning..." : "Scan Prescription"}
              </button>
              <input ref={imageInputRef} type="file" accept="image/*" className="hidden" onChange={handlePrescriptionUpload} />

              {/* Load from Library */}
              {exerciseTemplates.length > 0 && (
                <button
                  type="button"
                  onClick={() => setShowLibrary(!showLibrary)}
                  className="flex items-center gap-1.5 text-xs text-emerald-700 font-medium bg-emerald-50 hover:bg-emerald-100 border border-emerald-200 px-3 py-1.5 rounded-lg transition"
                >
                  <svg className="w-3 h-3" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253" /></svg>
                  Load from Library
                </button>
              )}
            </div>
          </div>

          {/* Library Picker */}
          <AnimatePresence>
            {showLibrary && (
              <motion.div
                initial={{ opacity: 0, height: 0 }}
                animate={{ opacity: 1, height: "auto" }}
                exit={{ opacity: 0, height: 0 }}
                className="mb-4 border border-slate-100 rounded-xl overflow-hidden"
              >
                <div className="max-h-48 overflow-y-auto divide-y divide-slate-50">
                  {exerciseTemplates.map(tpl => (
                    <button
                      key={tpl.id}
                      type="button"
                      onClick={() => loadFromTemplate(tpl)}
                      className="w-full flex items-center gap-3 px-4 py-3 hover:bg-slate-50 transition text-left"
                    >
                      <span className="text-base">{tpl.task_type === "exercise" ? "🏃" : "📋"}</span>
                      <div>
                        <p className="text-sm font-medium text-slate-800">{tpl.name}</p>
                        {tpl.default_sets && <p className="text-xs text-slate-400">{tpl.default_sets} sets × {tpl.default_reps} reps</p>}
                      </div>
                    </button>
                  ))}
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          <div className="flex gap-3">
            {["medicine", "exercise"].map(type => (
              <button
                key={type}
                type="button"
                onClick={() => setTaskType(type)}
                className={`flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-medium border transition ${
                  taskType === type
                    ? type === "medicine"
                      ? "bg-blue-500 border-blue-500 text-white"
                      : "bg-emerald-500 border-emerald-500 text-white"
                    : "border-slate-200 text-slate-600 hover:bg-slate-50"
                }`}
              >
                {type === "medicine" ? "💊" : "🏃"} {type.charAt(0).toUpperCase() + type.slice(1)}
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1.5">
              {taskType === "medicine" ? "Medicine Name" : "Task/Exercise Name"}
            </label>
            <input
              type="text"
              required
              minLength={3}
              placeholder={taskType === "medicine" ? "e.g. Lisinopril 10mg" : "e.g. Resistance Band Workout"}
              value={form.task_name}
              onChange={e => handleChange("task_name", e.target.value)}
              className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
            />
          </div>

          {taskType === "medicine" ? (
            <div className="grid grid-cols-2 gap-5">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Dosage</label>
                <input
                  type="text"
                  placeholder="e.g. 1 tablet, 5mg"
                  value={form.dosage}
                  onChange={e => handleChange("dosage", e.target.value)}
                  className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Special Instructions</label>
                <input
                  type="text"
                  placeholder="e.g. Take with food"
                  value={form.special_instructions}
                  onChange={e => handleChange("special_instructions", e.target.value)}
                  className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
                />
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-5">
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Target Sets</label>
                <input
                  type="number"
                  placeholder="e.g. 3"
                  value={form.target_sets}
                  onChange={e => handleChange("target_sets", e.target.value)}
                  className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Target Reps</label>
                <input
                  type="number"
                  placeholder="e.g. 12"
                  value={form.target_reps}
                  onChange={e => handleChange("target_reps", e.target.value)}
                  className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
                />
              </div>
              <div className="col-span-2">
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Instruction Video URL <span className="text-slate-400 font-normal">(optional)</span></label>
                <input
                  type="url"
                  placeholder="https://... or auto-set from library video"
                  value={form.instruction_video_url}
                  onChange={e => handleChange("instruction_video_url", e.target.value)}
                  className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
                />
              </div>
              <div className="col-span-2">
                <label className="block text-sm font-medium text-slate-700 mb-1.5">Instructions</label>
                <textarea
                  rows={2}
                  placeholder="e.g. Keep back straight. Slow and controlled movements."
                  value={form.special_instructions}
                  onChange={e => handleChange("special_instructions", e.target.value)}
                  className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition resize-none"
                />
              </div>
            </div>
          )}

          {/* Recording Instructions Preview */}
          <div className="bg-slate-50 border border-slate-100 rounded-xl px-4 py-3">
            <p className="text-slate-500 text-xs leading-relaxed whitespace-pre-line">
              {taskType === "medicine"
                ? MEDICINE_RECORDING_TIPS
                : EXERCISE_RECORDING_TIPS(form.task_name || "this task")}
            </p>
          </div>

          {/* Reminder Times */}
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-2">Reminder Times</label>
            <div className="space-y-2">
              {form.times.map((t, i) => (
                <div key={i} className="flex items-center gap-2">
                  <input
                    type="time"
                    value={t}
                    onChange={e => updateTime(i, e.target.value)}
                    className="border border-slate-200 rounded-xl px-4 py-2 text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition font-mono"
                  />
                  {form.times.length > 1 && (
                    <button type="button" onClick={() => removeTime(i)} className="text-slate-400 hover:text-red-400 transition">
                      <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                      </svg>
                    </button>
                  )}
                </div>
              ))}
              <button
                type="button"
                onClick={addTime}
                className="flex items-center gap-1.5 text-blue-500 text-sm hover:text-blue-600 transition mt-1"
              >
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
                </svg>
                Add time
              </button>
            </div>
          </div>

          {/* Date Range */}
          <div className="grid grid-cols-2 gap-5">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1.5">Start Date</label>
              <input
                type="date"
                required
                value={form.start_date}
                onChange={e => handleChange("start_date", e.target.value)}
                className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1.5">End Date</label>
              <input
                type="date"
                required
                value={form.end_date}
                onChange={e => handleChange("end_date", e.target.value)}
                className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
              />
            </div>
          </div>

          <div className="flex gap-3 pt-2">
            <Link
              to={`/patients/${patient.id}`}
              className="flex-1 text-center border border-slate-200 text-slate-600 text-sm py-2.5 rounded-xl hover:bg-slate-50 transition"
            >
              Cancel
            </Link>
            <button
              type="submit"
              disabled={createMutation.isPending}
              className={`flex-1 text-white text-sm font-medium py-2.5 rounded-xl transition ${createMutation.isPending ? "opacity-50 cursor-not-allowed" : ""} ${taskType === "medicine" ? "bg-blue-500 hover:bg-blue-600" : "bg-emerald-500 hover:bg-emerald-600"}`}
            >
              {createMutation.isPending ? "Creating..." : "Create Schedule"}
            </button>
          </div>
        </form>
      </motion.div>
    </div>
  );
}