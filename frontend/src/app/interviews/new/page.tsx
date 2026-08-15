"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { useMutation } from "@tanstack/react-query";
import {
  ArrowLeft,
  Upload,
  Link2,
  FileText,
  CheckCircle2,
  UserPlus,
} from "lucide-react";
import { api } from "@/lib/api";
import { AppShell } from "@/components/layout/AppShell";
import { Button } from "@/components/ui/button";
import Link from "next/link";

type Step = "title" | "jd" | "assign" | "done";

export default function NewInterviewPage() {
  const router = useRouter();
  const [step, setStep] = useState<Step>("title");
  const [title, setTitle] = useState("");
  const [numQuestions, setNumQuestions] = useState(10);
  const [voiceGender, setVoiceGender] = useState("female");
  const [minimumMatch, setMinimumMatch] = useState<number | null>(null);
  const [interviewId, setInterviewId] = useState<string | null>(null);
  const [jdMode, setJdMode] = useState<"url" | "file">("url");
  const [greenhouseUrl, setGreenhouseUrl] = useState("");
  const [jdFile, setJdFile] = useState<File | null>(null);
  const [candidateEmail, setCandidateEmail] = useState("");
  const [candidateName, setCandidateName] = useState("");
  const [error, setError] = useState("");

  const createMutation = useMutation({
    mutationFn: async () => {
      const data = await api.createInterview(title, numQuestions);
      // Save interview configuration (voice, question distribution, etc.)
      await api.upsertInterviewConfig(data.id, {
        total_questions: numQuestions,
        jd_question_percentage: 60,
        cv_question_percentage: 40,
        show_question_text: true,
        voice_gender: voiceGender,
        allow_candidate_voice_selection: false,
        use_mandatory_questions: true,
        reuse_approved_questions: true,
        generate_only_when_needed: true,
        minimum_match_percentage: minimumMatch,
      });
      return data;
    },
    onSuccess: (data) => {
      setInterviewId(data.id);
      setStep("jd");
      setError("");
    },
    onError: (e: any) => setError(e.message),
  });

  const uploadJdUrlMutation = useMutation({
    mutationFn: () =>
      api.fetchJobDescriptionFromUrl(interviewId!, greenhouseUrl),
    onSuccess: () => {
      setStep("assign");
      setError("");
    },
    onError: (e: any) => setError(e.message),
  });

  const uploadJdFileMutation = useMutation({
    mutationFn: (file: File) => api.uploadJobDescription(interviewId!, file),
    onSuccess: () => {
      setStep("assign");
      setError("");
    },
    onError: (e: any) => setError(e.message),
  });

  const assignCandidateMutation = useMutation({
    mutationFn: () =>
      api.assignCandidate(interviewId!, candidateEmail, candidateName),
    onSuccess: () => {
      setStep("done");
      setError("");
    },
    onError: (e: any) => setError(e.message),
  });

  const steps: { key: Step; label: string }[] = [
    { key: "title", label: "Title" },
    { key: "jd", label: "Job Description" },
    { key: "assign", label: "Assign Candidate" },
    { key: "done", label: "Done" },
  ];

  const currentStepIndex = steps.findIndex((s) => s.key === step);

  return (
    <AppShell requiredRoles={["admin", "recruiter"]}>
      <div className="max-w-2xl mx-auto">
        {/* Back link */}
        <Link
          href="/interviews"
          className="inline-flex items-center gap-1 text-slate-400 hover:text-white text-sm mb-6"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Interviews
        </Link>

        <h1 className="text-2xl font-bold mb-6">Create New Interview</h1>

        {/* Progress */}
        <div className="flex items-center gap-2 mb-8">
          {steps.map((s, idx) => (
            <div key={s.key} className="flex items-center gap-2">
              <div
                className={`h-8 w-8 rounded-full flex items-center justify-center text-xs font-medium ${
                  idx < currentStepIndex
                    ? "bg-green-500 text-white"
                    : idx === currentStepIndex
                    ? "bg-blue-600 text-white"
                    : "bg-white/10 text-slate-400"
                }`}
              >
                {idx < currentStepIndex ? (
                  <CheckCircle2 className="w-4 h-4" />
                ) : (
                  idx + 1
                )}
              </div>
              {idx < steps.length - 1 && (
                <div
                  className={`w-8 h-0.5 ${
                    idx < currentStepIndex ? "bg-green-500" : "bg-white/10"
                  }`}
                />
              )}
            </div>
          ))}
        </div>

        {/* Error */}
        {error && (
          <div className="mb-4 p-3 bg-red-500/10 border border-red-500/20 rounded-lg text-red-400 text-sm">
            {error}
          </div>
        )}

        {/* Step: Title */}
        {step === "title" && (
          <div className="bg-white/5 border border-white/10 rounded-xl p-6 space-y-4">
            <h2 className="text-lg font-semibold">Interview Title</h2>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Senior QA Automation Engineer"
              className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500/50"
            />

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Number of Questions
              </label>
              <div className="flex items-center gap-4">
                <input
                  type="range"
                  min={3}
                  max={20}
                  value={numQuestions}
                  onChange={(e) => setNumQuestions(parseInt(e.target.value))}
                  className="flex-1 accent-blue-500"
                />
                <span className="text-lg font-bold text-blue-400 w-8 text-center">
                  {numQuestions}
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-1">
                Default: 10 questions (~30 min). Range: 3–20.
              </p>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Interviewer Voice
              </label>
              <div className="flex gap-3">
                <button
                  onClick={() => setVoiceGender("female")}
                  className={`flex-1 p-3 rounded-lg border text-sm font-medium transition-colors ${
                    voiceGender === "female"
                      ? "bg-blue-500/10 border-blue-500/50 text-blue-400"
                      : "bg-white/5 border-white/10 text-slate-400"
                  }`}
                >
                  👩 Female
                </button>
                <button
                  onClick={() => setVoiceGender("male")}
                  className={`flex-1 p-3 rounded-lg border text-sm font-medium transition-colors ${
                    voiceGender === "male"
                      ? "bg-blue-500/10 border-blue-500/50 text-blue-400"
                      : "bg-white/5 border-white/10 text-slate-400"
                  }`}
                >
                  👨 Male
                </button>
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-300 mb-2">
                Minimum Match Threshold (%)
              </label>
              <div className="flex items-center gap-4">
                <input
                  type="number"
                  min={0}
                  max={100}
                  value={minimumMatch ?? ""}
                  onChange={(e) => setMinimumMatch(e.target.value ? parseInt(e.target.value) : null)}
                  placeholder="No minimum"
                  className="w-32 bg-white/5 border border-white/10 rounded-lg px-4 py-2 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500/50"
                />
                <span className="text-xs text-slate-500">
                  Candidates below this score will be automatically rejected after CV analysis.
                </span>
              </div>
            </div>

            <Button
              onClick={() => createMutation.mutate()}
              disabled={!title.trim() || createMutation.isPending}
            >
              {createMutation.isPending ? "Creating..." : "Continue"}
            </Button>
          </div>
        )}

        {/* Step: Job Description */}
        {step === "jd" && (
          <div className="bg-white/5 border border-white/10 rounded-xl p-6 space-y-4">
            <h2 className="text-lg font-semibold">Job Description</h2>
            <p className="text-slate-400 text-sm">
              Provide the job description via Greenhouse URL or PDF upload.
            </p>

            {/* Mode toggle */}
            <div className="flex gap-2">
              <button
                onClick={() => setJdMode("url")}
                className={`flex-1 p-3 rounded-lg border text-sm font-medium transition-colors ${
                  jdMode === "url"
                    ? "bg-blue-500/10 border-blue-500/50 text-blue-400"
                    : "bg-white/5 border-white/10 text-slate-400"
                }`}
              >
                <Link2 className="w-4 h-4 inline mr-2" />
                Greenhouse URL
              </button>
              <button
                onClick={() => setJdMode("file")}
                className={`flex-1 p-3 rounded-lg border text-sm font-medium transition-colors ${
                  jdMode === "file"
                    ? "bg-blue-500/10 border-blue-500/50 text-blue-400"
                    : "bg-white/5 border-white/10 text-slate-400"
                }`}
              >
                <Upload className="w-4 h-4 inline mr-2" />
                Upload PDF
              </button>
            </div>

            {jdMode === "url" ? (
              <div className="space-y-3">
                <input
                  type="url"
                  value={greenhouseUrl}
                  onChange={(e) => setGreenhouseUrl(e.target.value)}
                  placeholder="https://boards.greenhouse.io/company/jobs/123456"
                  className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500/50"
                />
                <Button
                  onClick={() => uploadJdUrlMutation.mutate()}
                  disabled={
                    !greenhouseUrl.trim() || uploadJdUrlMutation.isPending
                  }
                >
                  {uploadJdUrlMutation.isPending
                    ? "Fetching..."
                    : "Fetch & Analyze"}
                </Button>
              </div>
            ) : (
              <div className="space-y-3">
                <label className="block">
                  <div className="border-2 border-dashed border-white/10 rounded-lg p-8 text-center cursor-pointer hover:border-blue-500/30 transition-colors">
                    <FileText className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                    <p className="text-sm text-slate-400">
                      {jdFile ? jdFile.name : "Click to select PDF"}
                    </p>
                    <input
                      type="file"
                      accept=".pdf"
                      className="hidden"
                      onChange={(e) => setJdFile(e.target.files?.[0] || null)}
                    />
                  </div>
                </label>
                <Button
                  onClick={() => jdFile && uploadJdFileMutation.mutate(jdFile)}
                  disabled={!jdFile || uploadJdFileMutation.isPending}
                >
                  {uploadJdFileMutation.isPending
                    ? "Uploading..."
                    : "Upload & Analyze"}
                </Button>
              </div>
            )}
          </div>
        )}

        {/* Step: Assign Candidate */}
        {step === "assign" && (
          <div className="bg-white/5 border border-white/10 rounded-xl p-6 space-y-4">
            <h2 className="text-lg font-semibold">Assign Candidate</h2>
            <p className="text-slate-400 text-sm">
              The candidate will receive access to this interview and can upload
              their CV and start the session.
            </p>
            <input
              type="text"
              value={candidateName}
              onChange={(e) => setCandidateName(e.target.value)}
              placeholder="Candidate name"
              className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500/50"
            />
            <input
              type="email"
              value={candidateEmail}
              onChange={(e) => setCandidateEmail(e.target.value)}
              placeholder="candidate@email.com"
              className="w-full bg-white/5 border border-white/10 rounded-lg px-4 py-3 text-white placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-blue-500/50"
            />
            <Button
              onClick={() => assignCandidateMutation.mutate()}
              disabled={
                !candidateEmail.trim() || assignCandidateMutation.isPending
              }
            >
              <UserPlus className="w-4 h-4 mr-2" />
              {assignCandidateMutation.isPending
                ? "Assigning..."
                : "Assign Candidate"}
            </Button>
          </div>
        )}

        {/* Step: Done */}
        {step === "done" && (
          <div className="bg-white/5 border border-white/10 rounded-xl p-8 text-center space-y-4">
            <CheckCircle2 className="w-12 h-12 text-green-400 mx-auto" />
            <h2 className="text-lg font-semibold">Interview Created!</h2>
            <p className="text-slate-400 text-sm">
              The candidate has been assigned. They can now log in, upload their
              CV, and start the interview.
            </p>
            <div className="flex gap-3 justify-center pt-2">
              <Button onClick={() => router.push(`/interviews/${interviewId}`)}>
                View Interview
              </Button>
              <Button
                variant="outline"
                onClick={() => router.push("/interviews")}
              >
                Back to List
              </Button>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
