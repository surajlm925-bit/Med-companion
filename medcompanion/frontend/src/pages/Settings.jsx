import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { getPatients, deletePatient } from "../api/patients";
import { resetDatabase } from "../api/admin";
import { toast } from "sonner";
import { motion } from "framer-motion";

export default function Settings() {
  const queryClient = useQueryClient();
  const [isResetting, setIsResetting] = useState(false);
  const [deletingId, setDeletingId] = useState(null);

  const { data: patients = [], isLoading } = useQuery({
    queryKey: ["patients"],
    queryFn: getPatients,
  });

  const deleteMutation = useMutation({
    mutationFn: deletePatient,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["patients"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      toast.success("Patient successfully deleted");
      setDeletingId(null);
    },
    onError: (error) => {
      console.error(error);
      toast.error("Failed to delete patient");
      setDeletingId(null);
    },
  });

  const handleReset = async () => {
    if (
      !window.confirm(
        "🚨 WARNING: This will permanently delete ALL patients, schedules, reminders, and compliance records from the database. This action cannot be undone.\n\nAre you absolutely sure?"
      )
    ) {
      return;
    }
    
    setIsResetting(true);
    try {
      await resetDatabase();
      queryClient.invalidateQueries();
      toast.success("Database has been completely reset to factory settings");
    } catch (err) {
      console.error(err);
      toast.error("Failed to reset database");
    } finally {
      setIsResetting(false);
    }
  };

  return (
    <div className="p-8 max-w-4xl">
      <h1 className="text-2xl font-semibold text-slate-900 mb-1">System Settings</h1>
      <p className="text-slate-400 text-sm mb-8">Manage application data and admin operations</p>

      {/* Patient Management */}
      <div className="bg-white border border-slate-100 rounded-2xl p-6 mb-8">
        <h2 className="text-lg font-medium text-slate-900 mb-4">Manage Patients</h2>
        
        {isLoading ? (
          <div className="text-sm text-slate-400 py-4">Loading patients...</div>
        ) : patients.length === 0 ? (
          <div className="text-sm text-slate-400 py-4 bg-slate-50 border border-slate-100 rounded-xl px-4 text-center">
            No patients found in the database.
          </div>
        ) : (
          <div className="space-y-3">
            {patients.map((p) => (
              <motion.div
                key={p.id}
                initial={{ opacity: 0, y: 5 }}
                animate={{ opacity: 1, y: 0 }}
                className="flex items-center justify-between bg-slate-50 border border-slate-100 p-4 rounded-xl"
              >
                <div>
                  <p className="font-medium text-slate-800 text-sm">{p.name}</p>
                  <p className="text-xs text-slate-400 mt-0.5">
                    ID: {p.id.split("-")[0]}... | {p.condition}
                  </p>
                </div>
                
                {deletingId === p.id ? (
                  <div className="flex items-center gap-2">
                    <span className="text-xs text-slate-400 pr-2">Are you sure?</span>
                    <button
                      onClick={() => setDeletingId(null)}
                      className="px-3 py-1.5 text-xs font-medium text-slate-600 bg-white border border-slate-200 rounded-lg hover:bg-slate-100 transition"
                    >
                      Cancel
                    </button>
                    <button
                      onClick={() => deleteMutation.mutate(p.id)}
                      className="px-3 py-1.5 text-xs font-medium text-white bg-red-500 rounded-lg hover:bg-red-600 transition"
                    >
                      Confirm Delete
                    </button>
                  </div>
                ) : (
                  <button
                    onClick={() => setDeletingId(p.id)}
                    className="px-3 py-1.5 text-xs font-medium text-red-600 hover:text-red-700 hover:bg-red-50 rounded-lg transition"
                  >
                    Delete
                  </button>
                )}
              </motion.div>
            ))}
          </div>
        )}
      </div>

      {/* Danger Zone */}
      <div className="bg-red-50 border border-red-100 rounded-2xl p-6">
        <h2 className="text-lg font-medium text-red-900 mb-2 flex items-center gap-2">
          <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
          </svg>
          Danger Zone
        </h2>
        <p className="text-red-700/80 text-sm mb-6 max-w-2xl">
          The following operations are destructive and cannot be reversed. Resetting the database will permanently delete all patient profiles, schedules, tasks, and alerts stored locally.
        </p>

        <div className="flex items-center justify-between bg-white/50 border border-red-200/50 p-4 rounded-xl">
          <div>
            <p className="font-medium text-red-900 text-sm">Factory Reset Database</p>
            <p className="text-xs text-red-700/70 mt-0.5">Wipe all application data to start fresh</p>
          </div>
          <button
            onClick={handleReset}
            disabled={isResetting}
            className="px-4 py-2 text-sm font-medium text-white bg-red-500 rounded-xl hover:bg-red-600 focus:ring-4 focus:ring-red-500/20 transition disabled:opacity-50"
          >
            {isResetting ? "Resetting..." : "Reset Database"}
          </button>
        </div>
      </div>
    </div>
  );
}
