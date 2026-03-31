import { useParams, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import client from "../api/client";

export default function ComplianceReport() {
  const { id } = useParams();
  const navigate = useNavigate();

  const { data: report, isLoading } = useQuery({
    queryKey: ["compliance-report", id],
    queryFn: () => client.get(`/api/patients/${id}/report`).then(r => r.data),
  });

  if (isLoading) return <div className="p-8 text-slate-400">Generating report...</div>;
  if (!report) return <div className="p-8 text-slate-400">Report data not found</div>;

  const { patient, summary, exercises, recent_records } = report;

  return (
    <div className="p-8 max-w-4xl mx-auto bg-white min-h-screen shadow-sm print:shadow-none print:p-0">
      {/* Header / Branding */}
      <div className="flex items-center justify-between border-b pb-8 mb-8">
        <div>
          <h1 className="text-3xl font-bold text-slate-900">Clinical Compliance Report</h1>
          <p className="text-slate-500 mt-1">MedCompanion AI — Patient Adherence Summary</p>
        </div>
        <div className="text-right">
          <p className="text-sm font-semibold text-slate-900">Report ID: {id.slice(0, 8).toUpperCase()}</p>
          <p className="text-xs text-slate-400 mt-0.5">Generated: {new Date().toLocaleDateString()}</p>
          <button 
            onClick={() => window.print()}
            className="mt-4 px-4 py-2 bg-slate-900 text-white rounded-xl text-sm font-medium hover:bg-slate-800 transition print:hidden"
          >
            Download PDF / Print
          </button>
        </div>
      </div>

      {/* Patient Profile */}
      <section className="mb-10">
        <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Patient Profile</h2>
        <div className="grid grid-cols-2 gap-8 bg-slate-50 rounded-2xl p-6 border border-slate-100">
          <div>
            <p className="text-xs text-slate-400">Full Name</p>
            <p className="text-base font-semibold text-slate-900">{patient.name}</p>
          </div>
          <div>
            <p className="text-xs text-slate-400">Condition</p>
            <p className="text-base font-semibold text-slate-900">{patient.condition}</p>
          </div>
          <div>
            <p className="text-xs text-slate-400">Overall Compliance Score</p>
            <p className={`text-base font-bold ${patient.score >= 80 ? 'text-emerald-600' : 'text-amber-600'}`}>
              {patient.score}%
            </p>
          </div>
          <div>
            <p className="text-xs text-slate-400">Program Start</p>
            <p className="text-base font-semibold text-slate-900">{new Date(patient.joined).toLocaleDateString()}</p>
          </div>
        </div>
      </section>

      {/* Summary Statistics */}
      <section className="mb-10">
        <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Executive Summary</h2>
        <div className="grid grid-cols-4 gap-4">
          <div className="p-4 border border-slate-100 rounded-2xl bg-white shadow-sm">
            <p className="text-xs text-slate-400">Total Tasks</p>
            <p className="text-2xl font-bold text-slate-900">{summary.total_tasks}</p>
          </div>
          <div className="p-4 border border-slate-100 rounded-2xl bg-white shadow-sm">
            <p className="text-xs text-slate-400">Compliant</p>
            <p className="text-2xl font-bold text-emerald-600">{summary.compliant_tasks}</p>
          </div>
          <div className="p-4 border border-slate-100 rounded-2xl bg-white shadow-sm">
            <p className="text-xs text-slate-400">Compliance %</p>
            <p className="text-2xl font-bold text-slate-900">{summary.compliance_percentage}%</p>
          </div>
          <div className="p-4 border border-slate-100 rounded-2xl bg-white shadow-sm">
            <p className="text-xs text-slate-400">Avg Form Score</p>
            <p className="text-2xl font-bold text-blue-600">{summary.avg_form_score}/100</p>
          </div>
        </div>
      </section>

      {/* Exercise Breakdown */}
      <section className="mb-10">
        <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Exercise Performance Breakdown</h2>
        <div className="border border-slate-100 rounded-2xl overflow-hidden">
          <table className="w-full text-left">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-100">
                <th className="px-6 py-4 text-xs font-semibold text-slate-500 uppercase">Exercise</th>
                <th className="px-6 py-4 text-xs font-semibold text-slate-500 uppercase text-center">Total Reps</th>
                <th className="px-6 py-4 text-xs font-semibold text-slate-500 uppercase text-center">Compliance</th>
                <th className="px-6 py-4 text-xs font-semibold text-slate-500 uppercase text-right">Avg Form Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 font-medium">
              {exercises.map((ex, i) => (
                <tr key={i} className="hover:bg-slate-50/50 transition">
                  <td className="px-6 py-4 text-slate-900">{ex.name}</td>
                  <td className="px-6 py-4 text-slate-600 text-center">{ex.total}</td>
                  <td className="px-6 py-4 text-center">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${ex.compliance_rate >= 80 ? 'bg-emerald-50 text-emerald-600' : 'bg-amber-50 text-amber-600'}`}>
                      {ex.compliance_rate}%
                    </span>
                  </td>
                  <td className="px-6 py-4 text-right text-blue-600 font-bold">{ex.avg_score}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Clinical Notes */}
      <section className="mb-10">
        <h2 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-4">Clinical Observations (Last 10 Records)</h2>
        <div className="space-y-3">
          {recent_records.map((r, i) => (
            <div key={i} className="p-4 bg-white border border-slate-100 rounded-xl flex items-start justify-between gap-4">
              <div className="min-w-0">
                <div className="flex items-center gap-2 mb-1">
                  <span className="text-sm font-semibold text-slate-900">{r.task}</span>
                  <span className="text-xs text-slate-400">— {new Date(r.date).toLocaleDateString()}</span>
                </div>
                <p className="text-sm text-slate-500 italic">
                  {r.doctor_notes || "No clinical notes provided for this session."}
                </p>
              </div>
              <div className="text-right flex-shrink-0">
                <p className={`text-sm font-bold ${r.score >= 80 ? 'text-emerald-500' : 'text-amber-500'}`}>
                   Form: {r.score ?? 'N/A'}
                </p>
                <p className="text-[10px] text-slate-400 uppercase font-bold mt-1">{r.status}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* Footer / Signature Area */}
      <div className="border-t pt-10 mt-20 hidden print:block">
        <div className="flex justify-between items-end">
          <div className="w-64 border-b border-slate-900 pb-2">
            <p className="text-xs font-bold text-slate-900 mb-10 italic">Dr. Signature</p>
          </div>
          <div className="text-right">
            <p className="text-xs font-medium text-slate-500">Report generated by MedCompanion AI Analysis Engine</p>
            <p className="text-[10px] text-slate-400 mt-1">This report is for clinical reference only and should be interpreted by a medical professional.</p>
          </div>
        </div>
      </div>
    </div>
  );
}
