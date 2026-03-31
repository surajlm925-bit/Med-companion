import { useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { useQuery } from "@tanstack/react-query";
import { getPatients } from "../api/patients";

const statusConfig = {
  active: { label: "Active", class: "bg-emerald-100 text-emerald-700" },
  pending_onboarding: { label: "Pending Onboarding", class: "bg-amber-100 text-amber-700" },
  paused: { label: "Paused", class: "bg-slate-100 text-slate-500" },
};

export default function Patients() {
  const [search, setSearch] = useState("");

  const { data: patients = [], isLoading } = useQuery({
    queryKey: ["patients"],
    queryFn: getPatients,
  });

  const filtered = patients.filter(p =>
    p.name.toLowerCase().includes(search.toLowerCase()) ||
    p.condition.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="p-8">
      {/* Header */}
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Patients</h1>
          <p className="text-slate-400 text-sm mt-0.5">{patients.length} patients under your care</p>
        </div>
        <Link
          to="/patients/new"
          className="flex items-center gap-2 bg-blue-500 hover:bg-blue-600 text-white text-sm font-medium px-4 py-2.5 rounded-xl transition"
        >
          <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
          </svg>
          Add Patient
        </Link>
      </div>

      {/* Search */}
      <div className="relative mb-6">
        <svg className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
        </svg>
        <input
          type="text"
          placeholder="Search patients by name or condition..."
          value={search}
          onChange={e => setSearch(e.target.value)}
          className="w-full max-w-md pl-10 pr-4 py-2.5 bg-white border border-slate-200 rounded-xl text-sm text-slate-700 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/30 focus:border-blue-400 transition"
        />
      </div>

      {/* Table */}
      <div className="bg-white border border-slate-100 rounded-2xl overflow-hidden">
        <table className="w-full">
          <thead>
            <tr className="border-b border-slate-100">
              <th className="text-left text-xs font-medium text-slate-400 uppercase tracking-wide px-6 py-4">Patient</th>
              <th className="text-left text-xs font-medium text-slate-400 uppercase tracking-wide px-6 py-4">Condition</th>
              <th className="text-left text-xs font-medium text-slate-400 uppercase tracking-wide px-6 py-4">Compliance</th>
              <th className="text-left text-xs font-medium text-slate-400 uppercase tracking-wide px-6 py-4">Status</th>
              <th className="text-left text-xs font-medium text-slate-400 uppercase tracking-wide px-6 py-4">Last Activity</th>
              <th className="px-6 py-4" />
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-50">
            {isLoading ? (
              <tr>
                <td colSpan="6" className="px-6 py-8 text-center text-slate-400 text-sm">Loading patients...</td>
              </tr>
            ) : filtered.map((patient, i) => {
              const sc = statusConfig[patient.status];
              const score = patient.overall_compliance_score;
              const scoreColor = score >= 80 ? "text-emerald-600" : score >= 50 ? "text-amber-500" : "text-red-500";
              const barColor = score >= 80 ? "bg-emerald-400" : score >= 50 ? "bg-amber-400" : "bg-red-400";
              return (
                <motion.tr
                  key={String(patient.id)}
                  initial={{ opacity: 0 }}
                  animate={{ opacity: 1 }}
                  transition={{ delay: i * 0.04 }}
                  className="hover:bg-slate-50/50 transition-colors"
                >
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-3">
                      <div className="w-8 h-8 rounded-full bg-gradient-to-br from-slate-200 to-slate-300 flex items-center justify-center text-slate-600 text-xs font-bold flex-shrink-0">
                        {patient.name.split(" ").map(n => n[0]).join("")}
                      </div>
                      <div>
                        <p className="text-slate-900 text-sm font-medium">{patient.name}</p>
                        <p className="text-slate-400 text-xs">Age {patient.age}</p>
                      </div>
                    </div>
                  </td>
                  <td className="px-6 py-4">
                    <p className="text-slate-600 text-sm">{patient.condition}</p>
                  </td>
                  <td className="px-6 py-4">
                    <div className="flex items-center gap-3">
                      <span className={`text-sm font-semibold ${scoreColor}`}>{score}%</span>
                      <div className="w-20 bg-slate-100 rounded-full h-1.5">
                        <div className={`h-1.5 rounded-full ${barColor}`} style={{ width: `${score}%` }} />
                      </div>
                    </div>
                  </td>
                  <td className="px-6 py-4">
                    <span className={`text-xs font-medium px-2.5 py-1 rounded-full ${sc?.class || "bg-slate-100 text-slate-500"}`}>{sc?.label || patient.status}</span>
                  </td>
                  <td className="px-6 py-4">
                    <p className="text-slate-400 text-sm">{patient.last_activity}</p>
                  </td>
                  <td className="px-6 py-4 text-right">
                    <Link
                      to={`/patients/${patient.id}`}
                      className="text-blue-500 text-sm hover:text-blue-600 font-medium transition"
                    >
                      View →
                    </Link>
                  </td>
                </motion.tr>
              );
            })}
          </tbody>
        </table>
        {(!isLoading && filtered.length === 0) && (
          <div className="text-center py-16 text-slate-400">
            <p className="text-sm">No patients match your search</p>
          </div>
        )}
      </div>
    </div>
  );
}