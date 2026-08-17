"use client";

import { useState, useMemo } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import {
  Plus,
  FileText,
  Clock,
  Pencil,
  Trash2,
  X,
  Check,
  Users,
  ChevronDown,
  ChevronRight,
  Briefcase,
} from "lucide-react";
import { api } from "@/lib/api";
import { AppShell } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";

interface Interview {
  id: string;
  title: string;
  status: string;
  candidate_name: string | null;
  job_title: string | null;
  created_at: string | null;
}

interface PositionGroup {
  position: string;
  interviews: Interview[];
}

export default function InterviewsPage() {
  const queryClient = useQueryClient();
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [collapsedPositions, setCollapsedPositions] = useState<Set<string>>(new Set());
  const [addingToPosition, setAddingToPosition] = useState<string | null>(null);
  const [candidateEmail, setCandidateEmail] = useState("");
  const [candidateName, setCandidateName] = useState("");

  const { data: interviews, isLoading } = useQuery({
    queryKey: ["interviews"],
    queryFn: () => api.listInterviews(),
  });

  // Group interviews by position (title)
  const positionGroups = useMemo((): PositionGroup[] => {
    if (!interviews) return [];

    const groups: Record<string, Interview[]> = {};
    for (const interview of interviews) {
      const position = interview.title || "Untitled Position";
      if (!groups[position]) {
        groups[position] = [];
      }
      groups[position].push(interview);
    }

    return Object.entries(groups)
      .map(([position, items]) => ({ position, interviews: items }))
      .sort((a, b) => {
        // Sort by most recent interview in the group
        const aDate = a.interviews[0]?.created_at || "";
        const bDate = b.interviews[0]?.created_at || "";
        return bDate.localeCompare(aDate);
      });
  }, [interviews]);

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.deleteInterview(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["interviews"] }),
  });

  const updateMutation = useMutation({
    mutationFn: ({ id, title }: { id: string; title: string }) =>
      api.updateInterview(id, { title }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["interviews"] });
      setEditingId(null);
    },
  });

  const addCandidateMutation = useMutation({
    mutationFn: async ({ position, email, name }: { position: string; email: string; name: string }) => {
      // Create a new interview for this position, then assign the candidate
      const interview = await api.createInterview(position);
      await api.assignCandidate(interview.id, email, name);
      return interview;
    },
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["interviews"] });
      setAddingToPosition(null);
      setCandidateEmail("");
      setCandidateName("");
    },
  });

  const handleAddCandidate = (group: PositionGroup) => {
    if (!candidateEmail) return;
    addCandidateMutation.mutate({
      position: group.position,
      email: candidateEmail,
      name: candidateName || candidateEmail.split("@")[0],
    });
  };

  const handleDelete = (id: string, title: string) => {
    if (confirm(`Delete interview "${title}"? This cannot be undone.`)) {
      deleteMutation.mutate(id);
    }
  };

  const handleDeletePosition = (position: string, interviews: Interview[]) => {
    if (
      confirm(
        `Delete position "${position}" and all ${interviews.length} interview(s) under it? This cannot be undone.`
      )
    ) {
      // Delete all interviews in this position
      interviews.forEach((interview) => {
        deleteMutation.mutate(interview.id);
      });
    }
  };

  const togglePosition = (position: string) => {
    setCollapsedPositions((prev) => {
      const next = new Set(prev);
      if (next.has(position)) {
        next.delete(position);
      } else {
        next.add(position);
      }
      return next;
    });
  };

  return (
    <AppShell requiredRoles={["admin", "recruiter"]}>
      <div className="space-y-6">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold">Interviews</h1>
            <p className="text-slate-400 mt-1">
              Organized by position — manage candidates and track progress
            </p>
          </div>
          <Link href="/interviews/new">
            <Button>
              <Plus className="h-4 w-4 mr-2" />
              New Interview
            </Button>
          </Link>
        </div>

        {isLoading ? (
          <div className="text-slate-400">Loading interviews...</div>
        ) : positionGroups.length > 0 ? (
          <div className="space-y-4">
            {positionGroups.map((group) => {
              const isCollapsed = collapsedPositions.has(group.position);
              const totalCandidates = group.interviews.length;
              const completedCount = group.interviews.filter(
                (i) => i.status === "report_ready" || i.status === "completed"
              ).length;

              return (
                <div
                  key={group.position}
                  className="bg-white/5 border border-white/10 rounded-xl overflow-hidden"
                >
                  {/* Position header */}
                  <button
                    onClick={() => togglePosition(group.position)}
                    className="w-full flex items-center justify-between p-5 hover:bg-white/5 transition-colors text-left"
                  >
                    <div className="flex items-center gap-3">
                      {isCollapsed ? (
                        <ChevronRight className="w-4 h-4 text-slate-400" />
                      ) : (
                        <ChevronDown className="w-4 h-4 text-slate-400" />
                      )}
                      <div className="p-2 bg-blue-500/10 rounded-lg">
                        <Briefcase className="w-5 h-5 text-blue-400" />
                      </div>
                      <div>
                        <h2 className="font-semibold text-white">
                          {group.position}
                        </h2>
                        <p className="text-xs text-slate-400 mt-0.5">
                          {totalCandidates} candidate{totalCandidates !== 1 ? "s" : ""} 
                          {completedCount > 0 && ` · ${completedCount} completed`}
                        </p>
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="flex items-center gap-2">
                        <Users className="w-4 h-4 text-slate-500" />
                        <span className="text-sm text-slate-400 font-mono">
                          {totalCandidates}
                        </span>
                      </div>
                      <button
                        onClick={(e) => {
                          e.stopPropagation();
                          handleDeletePosition(group.position, group.interviews);
                        }}
                        className="p-1.5 text-slate-500 hover:text-red-400 hover:bg-red-500/10 rounded transition-colors"
                        title="Delete all interviews for this position"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>
                  </button>

                  {/* Candidate list */}
                  {!isCollapsed && (
                    <div className="border-t border-white/5">
                      {group.interviews.map((interview) => (
                        <div
                          key={interview.id}
                          className="flex items-center justify-between px-5 py-3 hover:bg-white/5 transition-colors border-b border-white/5 last:border-0"
                        >
                          <Link
                            href={`/interviews/${interview.id}`}
                            className="flex items-center gap-3 flex-1 min-w-0"
                          >
                            <div className="w-8 h-8 rounded-full bg-white/10 flex items-center justify-center text-xs font-medium text-slate-300">
                              {(interview.candidate_name || "?")[0].toUpperCase()}
                            </div>
                            <div className="min-w-0">
                              {editingId === interview.id ? (
                                <div
                                  className="flex items-center gap-2"
                                  onClick={(e) => e.preventDefault()}
                                >
                                  <input
                                    type="text"
                                    value={editTitle}
                                    onChange={(e) => setEditTitle(e.target.value)}
                                    className="bg-white/10 border border-white/20 rounded px-2 py-1 text-white text-sm w-48"
                                    autoFocus
                                    onClick={(e) => e.stopPropagation()}
                                  />
                                  <button
                                    onClick={(e) => {
                                      e.preventDefault();
                                      e.stopPropagation();
                                      updateMutation.mutate({
                                        id: interview.id,
                                        title: editTitle,
                                      });
                                    }}
                                    className="text-green-400 hover:text-green-300"
                                  >
                                    <Check className="w-4 h-4" />
                                  </button>
                                  <button
                                    onClick={(e) => {
                                      e.preventDefault();
                                      e.stopPropagation();
                                      setEditingId(null);
                                    }}
                                    className="text-slate-400 hover:text-white"
                                  >
                                    <X className="w-4 h-4" />
                                  </button>
                                </div>
                              ) : (
                                <p className="text-sm text-white font-medium truncate">
                                  {interview.candidate_name || "No candidate assigned"}
                                </p>
                              )}
                              {interview.created_at && (
                                <p className="text-xs text-slate-500">
                                  {new Date(interview.created_at).toLocaleDateString()}
                                </p>
                              )}
                            </div>
                          </Link>

                          <div className="flex items-center gap-2 shrink-0 ml-3">
                            <Badge
                              variant="outline"
                              className={getStatusStyle(interview.status)}
                            >
                              {getStatusLabel(interview.status)}
                            </Badge>
                            <button
                              onClick={() => {
                                setEditingId(interview.id);
                                setEditTitle(interview.title || "");
                              }}
                              className="p-1.5 text-slate-500 hover:text-white hover:bg-white/10 rounded transition-colors"
                              title="Edit"
                            >
                              <Pencil className="w-3 h-3" />
                            </button>
                            <button
                              onClick={() =>
                                handleDelete(interview.id, interview.title)
                              }
                              className="p-1.5 text-slate-500 hover:text-red-400 hover:bg-red-500/10 rounded transition-colors"
                              title="Delete"
                            >
                              <Trash2 className="w-3 h-3" />
                            </button>
                          </div>
                        </div>
                      ))}

                      {/* Add candidate form */}
                      {addingToPosition === group.position ? (
                        <div className="px-5 py-3 border-t border-white/5 bg-white/[0.02]">
                          <div className="flex items-center gap-2">
                            <input
                              type="email"
                              placeholder="Candidate email"
                              value={candidateEmail}
                              onChange={(e) => setCandidateEmail(e.target.value)}
                              className="flex-1 bg-white/10 border border-white/20 rounded px-3 py-1.5 text-white text-sm placeholder:text-slate-500"
                              autoFocus
                            />
                            <input
                              type="text"
                              placeholder="Name (optional)"
                              value={candidateName}
                              onChange={(e) => setCandidateName(e.target.value)}
                              className="w-36 bg-white/10 border border-white/20 rounded px-3 py-1.5 text-white text-sm placeholder:text-slate-500"
                            />
                            <button
                              onClick={() => handleAddCandidate(group)}
                              disabled={!candidateEmail || addCandidateMutation.isPending}
                              className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 disabled:bg-slate-700 text-white text-sm rounded transition-colors"
                            >
                              {addCandidateMutation.isPending ? "Adding..." : "Add"}
                            </button>
                            <button
                              onClick={() => {
                                setAddingToPosition(null);
                                setCandidateEmail("");
                                setCandidateName("");
                              }}
                              className="p-1.5 text-slate-400 hover:text-white"
                            >
                              <X className="w-4 h-4" />
                            </button>
                          </div>
                          {addCandidateMutation.isError && (
                            <p className="text-xs text-red-400 mt-1">
                              Failed to add candidate. They may already be assigned.
                            </p>
                          )}
                        </div>
                      ) : (
                        <button
                          onClick={() => setAddingToPosition(group.position)}
                          className="w-full px-5 py-2.5 text-left text-sm text-slate-400 hover:text-blue-400 hover:bg-white/5 transition-colors flex items-center gap-2 border-t border-white/5"
                        >
                          <Plus className="w-3.5 h-3.5" />
                          Add candidate by email
                        </button>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        ) : (
          <div className="text-center py-16 bg-white/5 border border-white/10 rounded-xl">
            <Briefcase className="h-12 w-12 text-slate-600 mx-auto mb-4" />
            <h3 className="text-lg font-medium">No interviews yet</h3>
            <p className="text-slate-400 text-sm mt-1">
              Create your first interview to get started.
            </p>
            <Link href="/interviews/new" className="mt-4 inline-block">
              <Button>
                <Plus className="h-4 w-4 mr-2" />
                Create Interview
              </Button>
            </Link>
          </div>
        )}
      </div>
    </AppShell>
  );
}

function getStatusStyle(status: string): string {
  switch (status) {
    case "draft":
    case "job_analyzed":
      return "border-slate-500/50 text-slate-400";
    case "ready":
    case "analysis_ready":
      return "border-green-500/50 text-green-400";
    case "in_progress":
      return "border-yellow-500/50 text-yellow-400";
    case "completed":
    case "report_ready":
      return "border-blue-500/50 text-blue-400";
    case "failed":
      return "border-red-500/50 text-red-400";
    default:
      return "border-slate-500/50 text-slate-400";
  }
}

function getStatusLabel(status: string): string {
  const labels: Record<string, string> = {
    draft: "Draft",
    job_analyzed: "JD Ready",
    candidate_assigned: "Assigned",
    documents_uploaded: "CV Uploaded",
    analyzing: "Analyzing",
    analysis_ready: "Analyzed",
    planning: "Planning",
    ready: "Ready",
    in_progress: "In Progress",
    completed: "Completed",
    evaluating: "Evaluating",
    report_ready: "Report Ready",
    failed: "Failed",
  };
  return labels[status] || status;
}
