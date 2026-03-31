import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { motion } from "framer-motion";
import { createPatient } from "../api/patients";
import { toast } from "sonner";

export default function NewPatient() {
  const navigate = useNavigate();
  const [form, setForm] = useState({ name: "", age: "", phone: "", telegram_username: "", condition: "", notes: "" });
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);
  const [onboardingCode, setOnboardingCode] = useState("");

  const handleChange = (k, v) => setForm(f => ({ ...f, [k]: v }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      // Convert age to number expected by backend
      const payload = { ...form, age: parseInt(form.age, 10) || 0 };
      const res = await createPatient(payload);
      setOnboardingCode(res.onboarding_code);
      setSubmitted(true);
      toast.success("Patient created successfully!");
    } catch (error) {
      console.error("Failed to create patient:", error);
      toast.error("Failed to create patient. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  if (submitted) {
    return (
      <div className="p-8 max-w-xl">
        <motion.div
          initial={{ opacity: 0, scale: 0.97 }}
          animate={{ opacity: 1, scale: 1 }}
          className="bg-white border border-slate-100 rounded-2xl p-8 text-center"
        >
          <div className="w-14 h-14 rounded-full bg-emerald-50 flex items-center justify-center mx-auto mb-4">
            <svg className="w-7 h-7 text-emerald-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
            </svg>
          </div>
          <h2 className="text-xl font-semibold text-slate-900 mb-1">Patient Created</h2>
          <p className="text-slate-500 text-sm mb-6">Share this onboarding link with your patient on Telegram</p>

          <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 mb-6">
            <p className="text-xs text-slate-400 mb-1.5">Onboarding Link</p>
            <p className="text-slate-700 font-mono text-sm break-all">t.me/Med_C_bot?start={onboardingCode}</p>
          </div>

          <div className="bg-blue-50 border border-blue-100 rounded-xl p-4 mb-6 text-left">
            <p className="text-blue-700 text-sm mb-2">
              📱 Ask <strong>{form.name}</strong> to:
            </p>
            <ol className="list-decimal list-inside text-blue-700 text-sm space-y-1">
              <li>Click the link above to open Telegram</li>
              <li>Press <strong>START</strong> at the bottom of the chat</li>
            </ol>
            <p className="text-blue-700 text-xs mt-3 opacity-90">
              *If the link doesn't open the app automatically, they can search for <strong>@Med_C_bot</strong> and send the message carefully: <code className="bg-blue-100 px-1 rounded">/start {onboardingCode}</code>
            </p>
          </div>

          <div className="flex gap-3">
            <button
              onClick={() => { setSubmitted(false); setForm({ name: "", age: "", phone: "", telegram_username: "", condition: "", notes: "" }); }}
              className="flex-1 border border-slate-200 text-slate-600 text-sm py-2.5 rounded-xl hover:bg-slate-50 transition"
            >
              Add Another
            </button>
            <button
              onClick={() => navigate("/patients")}
              className="flex-1 bg-blue-500 hover:bg-blue-600 text-white text-sm py-2.5 rounded-xl transition"
            >
              View All Patients
            </button>
          </div>
        </motion.div>
      </div>
    );
  }

  return (
    <div className="p-8 max-w-2xl">
      {/* Breadcrumb */}
      <div className="flex items-center gap-2 text-sm text-slate-400 mb-6">
        <Link to="/patients" className="hover:text-slate-600 transition">Patients</Link>
        <span>›</span>
        <span className="text-slate-700">New Patient</span>
      </div>

      <h1 className="text-2xl font-semibold text-slate-900 mb-1">Add Patient</h1>
      <p className="text-slate-400 text-sm mb-8">Create a new patient profile to start tracking compliance</p>

      <motion.div
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        className="bg-white border border-slate-100 rounded-2xl p-8"
      >
        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="grid grid-cols-2 gap-5">
            <div className="col-span-2">
              <label className="block text-sm font-medium text-slate-700 mb-1.5">Full Name</label>
              <input
                type="text"
                required
                placeholder="e.g. John Doe"
                value={form.name}
                onChange={e => handleChange("name", e.target.value)}
                className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1.5">Age</label>
              <input
                type="number"
                required
                placeholder="e.g. 45"
                value={form.age}
                onChange={e => handleChange("age", e.target.value)}
                className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1.5">Phone Number</label>
              <input
                type="tel"
                placeholder="+1 (555) 000-0000"
                value={form.phone}
                onChange={e => handleChange("phone", e.target.value)}
                className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
              />
            </div>
            <div className="col-span-2">
              <label className="block text-sm font-medium text-slate-700 mb-1.5">Telegram Username</label>
              <input
                type="text"
                placeholder="@username"
                value={form.telegram_username}
                onChange={e => handleChange("telegram_username", e.target.value)}
                className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
              />
            </div>
            <div className="col-span-2">
              <label className="block text-sm font-medium text-slate-700 mb-1.5">Condition / Diagnosis</label>
              <input
                type="text"
                required
                placeholder="e.g. Type 2 Diabetes, Hypertension"
                value={form.condition}
                onChange={e => handleChange("condition", e.target.value)}
                className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
              />
            </div>
            <div className="col-span-2">
              <label className="block text-sm font-medium text-slate-700 mb-1.5">Clinical Notes <span className="text-slate-400 font-normal">(optional)</span></label>
              <textarea
                rows={3}
                placeholder="Any relevant clinical notes, allergies, or special considerations..."
                value={form.notes}
                onChange={e => handleChange("notes", e.target.value)}
                className="w-full border border-slate-200 rounded-xl px-4 py-2.5 text-sm text-slate-800 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition resize-none"
              />
            </div>
          </div>
          <div className="flex gap-3 pt-2">
            <Link
              to="/patients"
              className="flex-1 text-center border border-slate-200 text-slate-600 text-sm py-2.5 rounded-xl hover:bg-slate-50 transition"
            >
              Cancel
            </Link>
            <button
              type="submit"
              disabled={loading}
              className="flex-1 bg-blue-500 hover:bg-blue-600 disabled:opacity-50 text-white text-sm font-medium py-2.5 rounded-xl transition"
            >
              {loading ? "Creating..." : "Create Patient"}
            </button>
          </div>
        </form>
      </motion.div>
    </div>
  );
}