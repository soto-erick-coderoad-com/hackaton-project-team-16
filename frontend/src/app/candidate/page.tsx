"use client";

import { useQuery } from "@tanstack/react-query";
import { AppShell } from "@/components/layout/AppShell";
import { api } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { FileText, Mic } from "lucide-react";
import Link from "next/link";

export default function CandidateDashboard() {
  const { data: interviews, isLoading } = useQuery({
    queryKey: ["candidate-interviews"],
    queryFn: () => api.candidateListInterviews(),
  });

  return (
    <AppShell requiredRoles={["interviewed"]}>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold">My Interviews</h1>
          <p className="text-slate-400 mt-1">
            View and participate in your assigned interviews
          </p>
        </div>

        {isLoading ? (
          <div className="text-slate-400">Loading...</div>
        ) : !interviews?.length ? (
          <div className="text-center py-12 bg-white/5 rounded-xl border border-white/10">
            <Mic className="w-12 h-12 text-slate-600 mx-auto mb-4" />
            <p className="text-slate-400">No interviews assigned yet.</p>
            <p className="text-slate-500 text-sm mt-1">
              You will see your interviews here once a recruiter assigns one to you.
            </p>
          </div>
        ) : (
          <div className="grid gap-4">
            {interviews.map((interview: any) => (
              <Link
                key={interview.id}
                href={`/candidate/interview/${interview.id}`}
                className="block bg-white/5 border border-white/10 rounded-xl p-6 hover:bg-white/10 transition-colors"
              >
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="font-semibold text-lg">
                      {interview.title || "Technical Interview"}
                    </h3>
                    {interview.job_title && (
                      <p className="text-slate-400 text-sm mt-1">
                        Position: {interview.job_title}
                      </p>
                    )}
                  </div>
                  <Badge
                    variant="outline"
                    className={
                      interview.status === "ready" || interview.status === "in_progress"
                        ? "border-green-500/50 text-green-400"
                        : interview.status === "completed" || interview.status === "report_ready"
                        ? "border-blue-500/50 text-blue-400"
                        : "border-slate-500/50 text-slate-400"
                    }
                  >
                    {interview.status?.replace(/_/g, " ")}
                  </Badge>
                </div>
              </Link>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
