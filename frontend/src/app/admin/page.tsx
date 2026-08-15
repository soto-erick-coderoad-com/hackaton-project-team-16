"use client";

import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/AppShell";
import { api } from "@/lib/api";
import { Users, FileText, BarChart3, Activity } from "lucide-react";

export default function AdminDashboard() {
  const { data: stats, isLoading } = useQuery({
    queryKey: ["admin-stats"],
    queryFn: () => api.adminGetStats(),
  });

  return (
    <AppShell requiredRoles={["admin"]}>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold">Admin Dashboard</h1>
          <p className="text-slate-400 mt-1">
            System overview and management
          </p>
        </div>

        {isLoading ? (
          <div className="text-slate-400">Loading stats...</div>
        ) : (
          <>
            {/* Stats cards */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              <StatCard
                label="Total Users"
                value={stats?.total_users || 0}
                icon={Users}
                color="blue"
              />
              <StatCard
                label="Total Interviews"
                value={stats?.total_interviews || 0}
                icon={FileText}
                color="green"
              />
              <StatCard
                label="Completed"
                value={stats?.interviews_by_status?.report_ready || 0}
                icon={BarChart3}
                color="purple"
              />
              <StatCard
                label="In Progress"
                value={stats?.interviews_by_status?.in_progress || 0}
                icon={Activity}
                color="yellow"
              />
            </div>

            {/* Users by role */}
            <div className="bg-white/5 border border-white/10 rounded-xl p-6">
              <h2 className="font-semibold mb-4">Users by Role</h2>
              <div className="space-y-3">
                {stats?.users_by_role &&
                  Object.entries(stats.users_by_role).map(
                    ([role, count]: [string, any]) => (
                      <div
                        key={role}
                        className="flex items-center justify-between"
                      >
                        <span className="text-slate-300 capitalize">
                          {role === "interviewed" ? "Candidate" : role}
                        </span>
                        <span className="text-white font-mono">{count}</span>
                      </div>
                    )
                  )}
              </div>
            </div>

            {/* Interviews by status */}
            <div className="bg-white/5 border border-white/10 rounded-xl p-6">
              <h2 className="font-semibold mb-4">Interviews by Status</h2>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
                {stats?.interviews_by_status &&
                  Object.entries(stats.interviews_by_status).map(
                    ([s, count]: [string, any]) => (
                      <div
                        key={s}
                        className="bg-white/5 rounded-lg p-3 text-center"
                      >
                        <div className="text-lg font-bold text-white">
                          {count}
                        </div>
                        <div className="text-xs text-slate-400 capitalize">
                          {s.replace(/_/g, " ")}
                        </div>
                      </div>
                    )
                  )}
              </div>
            </div>
          </>
        )}
      </div>
    </AppShell>
  );
}

function StatCard({
  label,
  value,
  icon: Icon,
  color,
}: {
  label: string;
  value: number;
  icon: any;
  color: string;
}) {
  const colors: Record<string, string> = {
    blue: "bg-blue-500/10 text-blue-400 border-blue-500/20",
    green: "bg-green-500/10 text-green-400 border-green-500/20",
    purple: "bg-purple-500/10 text-purple-400 border-purple-500/20",
    yellow: "bg-yellow-500/10 text-yellow-400 border-yellow-500/20",
  };

  return (
    <div className={`border rounded-xl p-5 ${colors[color]}`}>
      <div className="flex items-center gap-3">
        <Icon className="w-5 h-5" />
        <div>
          <div className="text-2xl font-bold text-white">{value}</div>
          <div className="text-xs opacity-80">{label}</div>
        </div>
      </div>
    </div>
  );
}
