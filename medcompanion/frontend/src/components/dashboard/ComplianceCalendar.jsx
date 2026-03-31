const statusToColor = (tasks) => {
  if (!tasks || tasks.length === 0) return "bg-slate-100";
  const statuses = tasks.map(t => t.status);
  if (statuses.every(s => s === "completed")) return "bg-emerald-400";
  if (statuses.some(s => s === "missed")) return statuses.some(s => s === "completed") ? "bg-amber-300" : "bg-red-400";
  if (statuses.some(s => s === "completed_late")) return "bg-amber-300";
  if (statuses.some(s => s === "partial")) return "bg-orange-300";
  if (statuses.some(s => s === "completed")) return "bg-emerald-300";
  return "bg-slate-100";
};

// Generate last 30 days
function getLast30Days() {
  const days = [];
  for (let i = 29; i >= 0; i--) {
    const d = new Date();
    d.setDate(d.getDate() - i);
    days.push(d.toISOString().split("T")[0]);
  }
  return days;
}

export default function ComplianceCalendar({ compliance }) {
  const days = getLast30Days();
  const complianceMap = {};
  (compliance || []).forEach(c => { complianceMap[c.date] = c.tasks; });

  return (
    <div className="bg-white border border-slate-100 rounded-2xl p-5">
      <div className="grid grid-cols-7 gap-1.5">
        {["S", "M", "T", "W", "T", "F", "S"].map((d, i) => (
          <div key={i} className="text-center text-[10px] text-slate-400 font-medium pb-1">{d}</div>
        ))}
        {days.map(date => {
          const tasks = complianceMap[date];
          const color = statusToColor(tasks);
          const isToday = date === new Date().toISOString().split("T")[0];
          return (
            <div
              key={date}
              title={date}
              className={`aspect-square rounded-md ${color} ${isToday ? "ring-2 ring-offset-1 ring-blue-400" : ""} transition-all duration-150 hover:opacity-80 cursor-default`}
            />
          );
        })}
      </div>

      {/* Legend */}
      <div className="flex items-center gap-3 mt-4 pt-3 border-t border-slate-100 flex-wrap">
        {[
          { color: "bg-emerald-400", label: "All done" },
          { color: "bg-amber-300", label: "Partial / Late" },
          { color: "bg-red-400", label: "Missed" },
          { color: "bg-slate-100", label: "No data" },
        ].map(({ color, label }) => (
          <div key={label} className="flex items-center gap-1">
            <div className={`w-2.5 h-2.5 rounded-sm ${color}`} />
            <span className="text-[10px] text-slate-400">{label}</span>
          </div>
        ))}
      </div>
    </div>
  );
}