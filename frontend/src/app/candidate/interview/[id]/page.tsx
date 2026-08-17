"use client";

import { useState, useEffect } from "react";
import { useParams, useRouter } from "next/navigation";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useAuth } from "@/contexts/AuthContext";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import {
  FileText,
  Upload,
  CheckCircle2,
  Loader2,
  Mic,
  BrainCircuit,
  ArrowLeft,
} from "lucide-react";
import Link from "next/link";

type InterviewStep = "loading" | "view_job" | "upload_cv" | "preparing" | "ready" | "in_progress" | "completed" | "rejected";

export default function CandidateInterviewPage() {
  const params = useParams();
  const router = useRouter();
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const interviewId = params.id as string;

  const [currentStep, setCurrentStep] = useState<InterviewStep>("loading");
  const [cvFile, setCvFile] = useState<File | null>(null);
  const [prepStatus, setPrepStatus] = useState("");

  // Fetch interview status
  const { data: interview, isLoading, refetch } = useQuery({
    queryKey: ["candidate-interview", interviewId],
    queryFn: () => api.candidateGetCurrentQuestion(interviewId).catch(() => null),
    retry: false,
  });

  // Fetch job description
  const { data: jobData } = useQuery({
    queryKey: ["candidate-job", interviewId],
    queryFn: () => api.candidateGetJob(interviewId),
  });

  // Determine step from interview status
  useEffect(() => {
    if (isLoading) {
      setCurrentStep("loading");
      return;
    }

    // Use a direct status check
    checkStatus();
  }, [isLoading, interview]);

  const checkStatus = async () => {
    try {
      const res = await fetch(
        `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/v1/candidate/interviews`,
        {
          headers: {
            Authorization: `Bearer ${localStorage.getItem("interview_agent_token")}`,
          },
        }
      );
      const interviews = await res.json();
      const current = interviews.find((i: any) => i.id === interviewId);

      if (!current) {
        setCurrentStep("view_job");
        return;
      }

      const status = current.status;

      if (status === "draft" || status === "job_analyzed" || status === "candidate_assigned") {
        setCurrentStep("view_job");
      } else if (status === "documents_uploaded") {
        setCurrentStep("preparing");
        // Auto-trigger analysis
        runPreparation();
      } else if (status === "analyzing" || status === "analysis_ready" || status === "planning") {
        setCurrentStep("preparing");
      } else if (status === "ready") {
        setCurrentStep("ready");
      } else if (status === "in_progress") {
        setCurrentStep("in_progress");
      } else if (status === "completed" || status === "evaluating" || status === "report_ready") {
        setCurrentStep("completed");
      } else if (status === "failed") {
        setCurrentStep("rejected");
      } else {
        setCurrentStep("view_job");
      }
    } catch {
      setCurrentStep("view_job");
    }
  };

  // Upload CV mutation
  const uploadCvMutation = useMutation({
    mutationFn: (file: File) => api.candidateUploadResume(interviewId, file),
    onSuccess: () => {
      setCurrentStep("preparing");
      runPreparation();
    },
  });

  // Run analysis + plan generation
  const runPreparation = async () => {
    const token = localStorage.getItem("interview_agent_token");
    const baseUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
    const headers = {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    };

    try {
      setPrepStatus("Analyzing your profile and generating personalized questions...");
      await fetch(`${baseUrl}/api/v1/candidate/interviews/${interviewId}/prepare`, {
        method: "POST",
        headers,
      });

      setPrepStatus("Ready!");
      setCurrentStep("ready");
    } catch (e: any) {
      setPrepStatus("Preparation complete.");
      setTimeout(checkStatus, 1000);
    }
  };

  // Start interview
  const startMutation = useMutation({
    mutationFn: () => api.candidateStartInterview(interviewId),
    onSuccess: () => {
      router.push(`/candidate/interview/${interviewId}/session`);
    },
  });

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-white">
      {/* Header */}
      <header className="border-b border-white/10 p-4">
        <div className="max-w-3xl mx-auto flex items-center justify-between">
          <Link
            href="/candidate"
            className="flex items-center gap-1 text-slate-400 hover:text-white text-sm"
          >
            <ArrowLeft className="w-4 h-4" />
            Back
          </Link>
          <div className="flex items-center gap-2">
            <BrainCircuit className="w-5 h-5 text-blue-400" />
            <span className="font-semibold text-sm">AI Technical Interview</span>
          </div>
          <div />
        </div>
      </header>

      <div className="max-w-3xl mx-auto p-6">
        {/* Progress stepper */}
        <div className="flex items-center justify-center gap-3 mb-8">
          <StepDot active={currentStep === "view_job"} done={stepDone("view_job")} label="Job Description" />
          <StepLine done={stepDone("view_job")} />
          <StepDot active={currentStep === "upload_cv"} done={stepDone("upload_cv")} label="Upload CV" />
          <StepLine done={stepDone("upload_cv")} />
          <StepDot active={currentStep === "preparing"} done={stepDone("preparing")} label="Preparation" />
          <StepLine done={stepDone("preparing")} />
          <StepDot active={currentStep === "ready" || currentStep === "in_progress"} done={currentStep === "completed"} label="Interview" />
        </div>

        {/* Loading */}
        {currentStep === "loading" && (
          <div className="text-center py-12">
            <Loader2 className="w-8 h-8 animate-spin text-blue-400 mx-auto" />
            <p className="text-slate-400 mt-3">Loading interview...</p>
          </div>
        )}

        {/* Step 1: View Job Description */}
        {currentStep === "view_job" && (
          <div className="space-y-6">
            <div className="bg-white/5 border border-white/10 rounded-xl p-6">
              <h2 className="text-xl font-semibold mb-4 flex items-center gap-2">
                <FileText className="w-5 h-5 text-blue-400" />
                Job Description
              </h2>
              {jobData ? (
                <div className="space-y-4 text-slate-300">
                  <div>
                    <h3 className="font-semibold text-white text-lg">
                      {jobData.title}
                    </h3>
                    {jobData.seniority && (
                      <span className="text-xs bg-blue-500/20 text-blue-300 px-2 py-0.5 rounded mt-1 inline-block">
                        {jobData.seniority}
                      </span>
                    )}
                  </div>

                  {jobData.summary && (
                    <p className="text-sm">{jobData.summary}</p>
                  )}

                  {jobData.responsibilities?.length > 0 && (
                    <div>
                      <h4 className="font-medium text-white text-sm mb-2">Responsibilities</h4>
                      <ul className="list-disc list-inside space-y-1 text-sm">
                        {jobData.responsibilities.map((r: string, i: number) => (
                          <li key={i}>{r}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {jobData.required_skills?.length > 0 && (
                    <div>
                      <h4 className="font-medium text-white text-sm mb-2">Required Skills</h4>
                      <ul className="list-disc list-inside space-y-1 text-sm">
                        {jobData.required_skills.map((s: string, i: number) => (
                          <li key={i}>{s}</li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {jobData.preferred_skills?.length > 0 && (
                    <div>
                      <h4 className="font-medium text-white text-sm mb-2">Nice to Have</h4>
                      <ul className="list-disc list-inside space-y-1 text-sm text-slate-400">
                        {jobData.preferred_skills.map((s: string, i: number) => (
                          <li key={i}>{s}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              ) : (
                <p className="text-slate-400">Loading job description...</p>
              )}
            </div>

            <div className="text-center">
              <Button
                size="lg"
                onClick={() => setCurrentStep("upload_cv")}
                className="bg-blue-600 hover:bg-blue-700"
              >
                Continue — Upload My CV
              </Button>
            </div>
          </div>
        )}

        {/* Step 2: Upload CV */}
        {currentStep === "upload_cv" && (
          <div className="space-y-6">
            <div className="bg-white/5 border border-white/10 rounded-xl p-8 text-center">
              <Upload className="w-12 h-12 text-blue-400 mx-auto mb-4" />
              <h2 className="text-xl font-semibold mb-2">Upload Your CV</h2>
              <p className="text-slate-400 text-sm mb-6">
                Upload your resume in PDF format. The AI will analyze your experience
                and tailor the interview questions to your background.
              </p>

              <label className="block cursor-pointer">
                <div className="border-2 border-dashed border-white/20 rounded-xl p-8 hover:border-blue-500/40 transition-colors">
                  {cvFile ? (
                    <div className="flex items-center justify-center gap-2 text-green-400">
                      <CheckCircle2 className="w-5 h-5" />
                      <span className="font-medium">{cvFile.name}</span>
                    </div>
                  ) : (
                    <div>
                      <FileText className="w-8 h-8 text-slate-500 mx-auto mb-2" />
                      <p className="text-slate-400 text-sm">
                        Click to select a PDF file
                      </p>
                    </div>
                  )}
                  <input
                    type="file"
                    accept=".pdf"
                    className="hidden"
                    onChange={(e) => setCvFile(e.target.files?.[0] || null)}
                  />
                </div>
              </label>

              {uploadCvMutation.isError && (
                <p className="text-red-400 text-sm mt-3">
                  {(uploadCvMutation.error as any)?.message || "Upload failed. Please try again."}
                </p>
              )}

              <Button
                size="lg"
                onClick={() => cvFile && uploadCvMutation.mutate(cvFile)}
                disabled={!cvFile || uploadCvMutation.isPending}
                className="mt-6 bg-blue-600 hover:bg-blue-700"
              >
                {uploadCvMutation.isPending ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Uploading & Analyzing...
                  </>
                ) : (
                  "Upload & Continue"
                )}
              </Button>
            </div>
          </div>
        )}

        {/* Step 3: Preparing */}
        {currentStep === "preparing" && (
          <div className="text-center py-12 space-y-6">
            <div className="bg-white/5 border border-white/10 rounded-xl p-8">
              <Loader2 className="w-10 h-10 animate-spin text-blue-400 mx-auto mb-4" />
              <h2 className="text-xl font-semibold mb-2">
                Preparing Your Interview
              </h2>
              <p className="text-slate-400 text-sm mb-4">
                The AI is analyzing your profile and generating personalized
                interview questions. This may take a moment.
              </p>
              {prepStatus && (
                <p className="text-blue-300 text-sm font-medium">{prepStatus}</p>
              )}
            </div>
          </div>
        )}

        {/* Step 4: Ready to start */}
        {(currentStep === "ready" || currentStep === "in_progress") && (
          <div className="text-center py-12 space-y-6">
            <div className="bg-white/5 border border-white/10 rounded-xl p-8">
              <div className="w-16 h-16 bg-green-500/20 rounded-full flex items-center justify-center mx-auto mb-4">
                <Mic className="w-8 h-8 text-green-400" />
              </div>
              <h2 className="text-xl font-semibold mb-2">
                {currentStep === "in_progress" ? "Interview In Progress" : "Ready to Start"}
              </h2>
              <p className="text-slate-400 text-sm mb-2">
                Your personalized technical interview is ready. The AI interviewer
                will ask questions tailored to your background and the job requirements.
              </p>
              <div className="bg-white/5 rounded-lg p-4 text-left text-sm text-slate-300 my-4 max-w-md mx-auto">
                <p className="font-medium text-white mb-2">Tips:</p>
                <ul className="space-y-1 list-disc list-inside">
                  <li>Find a quiet environment</li>
                  <li>Allow microphone access when prompted</li>
                  <li>Press and hold the mic button to speak</li>
                  <li>Take your time answering — quality over speed</li>
                </ul>
              </div>

              <Button
                size="lg"
                onClick={() => {
                  if (currentStep === "ready") {
                    startMutation.mutate();
                  } else {
                    router.push(`/candidate/interview/${interviewId}/session`);
                  }
                }}
                disabled={startMutation.isPending}
                className="bg-green-600 hover:bg-green-700 text-lg px-8"
              >
                {startMutation.isPending ? (
                  <>
                    <Loader2 className="w-4 h-4 mr-2 animate-spin" />
                    Starting...
                  </>
                ) : currentStep === "in_progress" ? (
                  <>
                    <Mic className="w-5 h-5 mr-2" />
                    Continue Interview
                  </>
                ) : (
                  <>
                    <Mic className="w-5 h-5 mr-2" />
                    Start Voice Interview
                  </>
                )}
              </Button>
            </div>
          </div>
        )}

        {/* Completed */}
        {currentStep === "completed" && (
          <div className="text-center py-12">
            <div className="bg-white/5 border border-white/10 rounded-xl p-8">
              <CheckCircle2 className="w-12 h-12 text-green-400 mx-auto mb-4" />
              <h2 className="text-xl font-semibold mb-2">Interview Complete</h2>
              <p className="text-slate-400 text-sm">
                Thank you for completing the interview! Your responses are being
                evaluated. The recruiter will review your assessment.
              </p>
              <Button
                className="mt-6"
                onClick={() => router.push("/candidate")}
              >
                Back to Dashboard
              </Button>
            </div>
          </div>
        )}

        {/* Rejected - below minimum match */}
        {currentStep === "rejected" && (
          <div className="text-center py-12">
            <div className="bg-white/5 border border-red-500/20 rounded-xl p-8">
              <div className="w-12 h-12 rounded-full bg-red-500/10 flex items-center justify-center mx-auto mb-4">
                <svg className="w-6 h-6 text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                </svg>
              </div>
              <h2 className="text-xl font-semibold mb-2">Application Not Proceeding</h2>
              <p className="text-slate-400 text-sm">
                Based on the initial profile assessment, your background does not meet
                the minimum requirements for this position at this time. Thank you for
                your interest.
              </p>
              <Button
                className="mt-6"
                variant="outline"
                onClick={() => router.push("/candidate")}
              >
                Back to Dashboard
              </Button>
            </div>
          </div>
        )}
      </div>
    </div>
  );

  function stepDone(step: InterviewStep): boolean {
    const order: InterviewStep[] = ["view_job", "upload_cv", "preparing", "ready", "in_progress", "completed"];
    const currentIdx = order.indexOf(currentStep);
    const stepIdx = order.indexOf(step);
    return currentIdx > stepIdx;
  }
}

function StepDot({
  active,
  done,
  label,
}: {
  active: boolean;
  done: boolean;
  label: string;
}) {
  return (
    <div className="flex flex-col items-center gap-1">
      <div
        className={`w-3 h-3 rounded-full ${
          done
            ? "bg-green-500"
            : active
            ? "bg-blue-500"
            : "bg-white/20"
        }`}
      />
      <span className="text-[10px] text-slate-400">{label}</span>
    </div>
  );
}

function StepLine({ done }: { done: boolean }) {
  return (
    <div
      className={`w-12 h-0.5 mb-4 ${done ? "bg-green-500" : "bg-white/10"}`}
    />
  );
}
