"use client";

import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  BrainCircuit,
  FileText,
  Target,
  ClipboardList,
  BarChart3,
  Loader2,
  RotateCcw,
} from "lucide-react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  getStatusColor,
  getStatusLabel,
  getMatchLevelColor,
  getMatchLevelLabel,
} from "@/lib/utils";

export default function InterviewDetailPage() {
  const params = useParams();
  const router = useRouter();
  const queryClient = useQueryClient();
  const interviewId = params.id as string;

  const { data: interview, isLoading } = useQuery({
    queryKey: ["interview", interviewId],
    queryFn: () => api.getInterview(interviewId),
    refetchInterval: 5000,
  });

  const analyzeMutation = useMutation({
    mutationFn: () => api.analyzeInterview(interviewId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["interview", interviewId] }),
  });

  const planMutation = useMutation({
    mutationFn: () => api.generatePlan(interviewId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["interview", interviewId] }),
  });

  const resetMutation = useMutation({
    mutationFn: (targetStatus: string) => api.resetInterview(interviewId, targetStatus),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["interview", interviewId] }),
  });

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-brand-600" />
      </div>
    );
  }

  if (!interview) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <p className="text-gray-500">Interview not found</p>
      </div>
    );
  }

  const status = interview.status;
  const canAnalyze = status === "documents_uploaded";
  const canPlan = status === "analysis_ready";
  const canStart = status === "ready";
  const hasReport = status === "report_ready";

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto max-w-7xl px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/interviews" className="text-gray-400 hover:text-gray-600">
              <ArrowLeft className="h-5 w-5" />
            </Link>
            <div>
              <h1 className="text-lg font-semibold text-gray-900">
                {interview.title || "Interview"}
              </h1>
              <div className="flex items-center gap-2 mt-0.5">
                <Badge className={getStatusColor(status)}>
                  {getStatusLabel(status)}
                </Badge>
                {interview.candidate_name && (
                  <span className="text-sm text-gray-500">
                    {interview.candidate_name}
                  </span>
                )}
              </div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {canAnalyze && (
              <Button
                onClick={() => analyzeMutation.mutate()}
                disabled={analyzeMutation.isPending}
              >
                {analyzeMutation.isPending && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
                <Target className="h-4 w-4 mr-2" />
                Analyze Candidate
              </Button>
            )}
            {canPlan && (
              <Button
                onClick={() => planMutation.mutate()}
                disabled={planMutation.isPending}
              >
                {planMutation.isPending && <Loader2 className="h-4 w-4 mr-2 animate-spin" />}
                <ClipboardList className="h-4 w-4 mr-2" />
                Generate Interview Plan
              </Button>
            )}
            {canStart && (
              <Badge className="bg-green-100 text-green-700 border-green-200 px-3 py-1.5">
                Ready — Waiting for candidate to start
              </Badge>
            )}
            {(status === "in_progress") && (
              <Badge className="bg-purple-100 text-purple-700 border-purple-200 px-3 py-1.5">
                Interview in progress
              </Badge>
            )}
            {(status === "completed" || status === "evaluating") && (
              <Badge className="bg-yellow-100 text-yellow-700 border-yellow-200 px-3 py-1.5">
                Generating report...
              </Badge>
            )}
            {hasReport && (
              <Link href={`/interviews/${interviewId}/report`}>
                <Button>
                  <BarChart3 className="h-4 w-4 mr-2" />
                  View Report
                </Button>
              </Link>
            )}
            {(status === "in_progress" || status === "completed" || status === "evaluating" || status === "report_ready" || status === "failed") && (
              <Button
                variant="outline"
                onClick={() => {
                  if (confirm("Reset this interview? The candidate will be able to start fresh. All answers and evaluations will be deleted.")) {
                    resetMutation.mutate("ready");
                  }
                }}
                disabled={resetMutation.isPending}
              >
                {resetMutation.isPending ? <Loader2 className="h-4 w-4 mr-2 animate-spin" /> : <RotateCcw className="h-4 w-4 mr-2" />}
                Reset Interview
              </Button>
            )}
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-10">
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Candidate Profile */}
          {interview.candidate_profile && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <FileText className="h-5 w-5 text-brand-600" />
                  Candidate Profile
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <InfoRow label="Name" value={interview.candidate_profile.name} />
                  <InfoRow
                    label="Experience"
                    value={`${interview.candidate_profile.years_of_experience} years`}
                  />
                  <InfoRow label="Current Role" value={interview.candidate_profile.current_role} />
                  <div>
                    <span className="text-xs font-medium text-gray-500 uppercase">Skills</span>
                    <div className="mt-1 flex flex-wrap gap-1.5">
                      {(interview.candidate_profile.technical_skills || []).map(
                        (skill: string) => (
                          <Badge key={skill} variant="secondary">
                            {skill}
                          </Badge>
                        )
                      )}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Job Profile */}
          {interview.job_profile && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <ClipboardList className="h-5 w-5 text-brand-600" />
                  Job Requirements
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  <InfoRow label="Title" value={interview.job_profile.title} />
                  <InfoRow label="Seniority" value={interview.job_profile.seniority} />
                  <InfoRow
                    label="Experience Required"
                    value={`${interview.job_profile.required_experience_years}+ years`}
                  />
                  <div>
                    <span className="text-xs font-medium text-gray-500 uppercase">
                      Required Skills
                    </span>
                    <div className="mt-1 flex flex-wrap gap-1.5">
                      {(interview.job_profile.required_skills || []).map(
                        (skill: string) => (
                          <Badge key={skill} variant="default">
                            {skill}
                          </Badge>
                        )
                      )}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Skill Gap Analysis */}
          {interview.skill_gap_data && (
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Target className="h-5 w-5 text-brand-600" />
                  Skill Gap Analysis
                  <Badge variant="secondary" className="ml-2">
                    {interview.skill_gap_data.overall_match_score}% Match
                  </Badge>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                  <div>
                    <h4 className="text-sm font-medium text-gray-700 mb-3">
                      Skill Matches
                    </h4>
                    <div className="space-y-2">
                      {(interview.skill_gap_data.skill_matches || []).map(
                        (match: any) => (
                          <div
                            key={match.skill}
                            className="flex items-center justify-between py-1.5"
                          >
                            <span className="text-sm text-gray-700">{match.skill}</span>
                            <Badge className={getMatchLevelColor(match.level)}>
                              {getMatchLevelLabel(match.level)}
                            </Badge>
                          </div>
                        )
                      )}
                    </div>
                  </div>
                  <div>
                    <h4 className="text-sm font-medium text-gray-700 mb-3">
                      Gaps & Validation Areas
                    </h4>
                    <div className="space-y-2">
                      {(interview.skill_gap_data.skill_gaps || []).map(
                        (gap: any) => (
                          <div
                            key={gap.skill}
                            className="flex items-center justify-between py-1.5"
                          >
                            <span className="text-sm text-gray-700">{gap.skill}</span>
                            <Badge className={getMatchLevelColor(gap.level)}>
                              {getMatchLevelLabel(gap.level)}
                            </Badge>
                          </div>
                        )
                      )}
                    </div>
                  </div>
                </div>
              </CardContent>
            </Card>
          )}

          {/* Interview Plan */}
          {interview.interview_plan && (
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <BrainCircuit className="h-5 w-5 text-brand-600" />
                  Interview Plan
                  <Badge variant="secondary" className="ml-2">
                    {interview.interview_plan.total_questions} questions
                  </Badge>
                  <Badge variant="secondary">
                    ~{interview.interview_plan.estimated_duration_minutes} min
                  </Badge>
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {(interview.interview_plan.questions || []).map(
                    (q: any, idx: number) => (
                      <div
                        key={q.question_id}
                        className="flex items-start gap-3 p-3 rounded-lg bg-gray-50"
                      >
                        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-brand-100 text-xs font-medium text-brand-700">
                          {idx + 1}
                        </span>
                        <div className="flex-1">
                          <p className="text-sm text-gray-900">{q.question}</p>
                          <div className="mt-1.5 flex items-center gap-2">
                            <Badge variant="outline">{q.skill}</Badge>
                            <Badge variant="secondary">{q.difficulty}</Badge>
                            <Badge variant="secondary">{q.category.replace(/_/g, " ")}</Badge>
                          </div>
                        </div>
                      </div>
                    )
                  )}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </main>
    </div>
  );
}

function InfoRow({ label, value }: { label: string; value: string | number | undefined }) {
  if (!value) return null;
  return (
    <div>
      <span className="text-xs font-medium text-gray-500 uppercase">{label}</span>
      <p className="text-sm text-gray-900">{value}</p>
    </div>
  );
}
