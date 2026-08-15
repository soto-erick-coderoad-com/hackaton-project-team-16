"use client";

import { useState, useEffect } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Save, Loader2 } from "lucide-react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

interface InterviewConfig {
  total_questions: number;
  jd_question_percentage: number;
  cv_question_percentage: number;
  show_question_text: boolean;
  voice_gender: string;
  allow_candidate_voice_selection: boolean;
  categories_config: Record<string, boolean> | null;
  use_mandatory_questions: boolean;
  reuse_approved_questions: boolean;
  generate_only_when_needed: boolean;
  minimum_match_percentage: number | null;
}

const DEFAULT_CONFIG: InterviewConfig = {
  total_questions: 12,
  jd_question_percentage: 60,
  cv_question_percentage: 40,
  show_question_text: true,
  voice_gender: "female",
  allow_candidate_voice_selection: false,
  categories_config: {
    technical: true,
    behavioral: true,
    problem_solving: true,
    communication: true,
    leadership: false,
    cultural_fit: false,
  },
  use_mandatory_questions: true,
  reuse_approved_questions: true,
  generate_only_when_needed: true,
  minimum_match_percentage: null,
};

export default function InterviewConfigPage() {
  const params = useParams();
  const queryClient = useQueryClient();
  const interviewId = params.id as string;
  const [config, setConfig] = useState<InterviewConfig>(DEFAULT_CONFIG);

  const { data: existingConfig, isLoading } = useQuery({
    queryKey: ["interview-config", interviewId],
    queryFn: () => api.getInterviewConfig(interviewId).catch(() => null),
  });

  useEffect(() => {
    if (existingConfig) {
      setConfig(existingConfig);
    }
  }, [existingConfig]);

  const saveMutation = useMutation({
    mutationFn: () => api.upsertInterviewConfig(interviewId, config),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["interview-config", interviewId] }),
  });

  const handleJdPctChange = (value: number) => {
    const jd = Math.max(0, Math.min(100, value));
    setConfig({ ...config, jd_question_percentage: jd, cv_question_percentage: 100 - jd });
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader2 className="h-8 w-8 animate-spin text-brand-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto max-w-7xl px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href={`/interviews/${interviewId}`} className="text-gray-400 hover:text-gray-600">
              <ArrowLeft className="h-5 w-5" />
            </Link>
            <h1 className="text-lg font-semibold text-gray-900">Interview Configuration</h1>
          </div>
          <Button onClick={() => saveMutation.mutate()} disabled={saveMutation.isPending}>
            {saveMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin mr-1" /> : <Save className="h-4 w-4 mr-1" />}
            Save Configuration
          </Button>
        </div>
      </header>

      <main className="mx-auto max-w-3xl px-6 py-6 space-y-6">
        {saveMutation.isSuccess && (
          <div className="bg-green-50 border border-green-200 rounded p-3 text-sm text-green-700">
            Configuration saved successfully.
          </div>
        )}

        {/* Question Count & Distribution */}
        <Card>
          <CardHeader><CardTitle>Question Distribution</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Total Questions</label>
              <input
                type="number"
                min={3}
                max={30}
                className="border rounded px-3 py-2 w-24 text-sm"
                value={config.total_questions}
                onChange={(e) => setConfig({ ...config, total_questions: parseInt(e.target.value) || 12 })}
              />
            </div>
            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Job Description %</label>
                <input
                  type="number"
                  min={0}
                  max={100}
                  className="border rounded px-3 py-2 w-24 text-sm"
                  value={config.jd_question_percentage}
                  onChange={(e) => handleJdPctChange(parseInt(e.target.value) || 60)}
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Candidate CV %</label>
                <input
                  type="number"
                  className="border rounded px-3 py-2 w-24 text-sm bg-gray-50"
                  value={config.cv_question_percentage}
                  readOnly
                />
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-1">Minimum Match Threshold (%)</label>
              <div className="flex items-center gap-3">
                <input
                  type="number"
                  min={0}
                  max={100}
                  className="border rounded px-3 py-2 w-24 text-sm"
                  value={config.minimum_match_percentage ?? ""}
                  placeholder="None"
                  onChange={(e) => setConfig({ ...config, minimum_match_percentage: e.target.value ? parseInt(e.target.value) : null })}
                />
                <span className="text-xs text-gray-500">Candidates below this score will be auto-rejected</span>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Question Display & Voice */}
        <Card>
          <CardHeader><CardTitle>Presentation</CardTitle></CardHeader>
          <CardContent className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Question Text</label>
              <div className="flex gap-4">
                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="radio"
                    checked={config.show_question_text}
                    onChange={() => setConfig({ ...config, show_question_text: true })}
                  />
                  Show to candidate
                </label>
                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="radio"
                    checked={!config.show_question_text}
                    onChange={() => setConfig({ ...config, show_question_text: false })}
                  />
                  Audio only
                </label>
              </div>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">Interviewer Voice</label>
              <div className="flex gap-4">
                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="radio"
                    checked={config.voice_gender === "female"}
                    onChange={() => setConfig({ ...config, voice_gender: "female" })}
                  />
                  Female
                </label>
                <label className="flex items-center gap-2 text-sm">
                  <input
                    type="radio"
                    checked={config.voice_gender === "male"}
                    onChange={() => setConfig({ ...config, voice_gender: "male" })}
                  />
                  Male
                </label>
              </div>
            </div>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={config.allow_candidate_voice_selection}
                onChange={(e) => setConfig({ ...config, allow_candidate_voice_selection: e.target.checked })}
              />
              Allow candidate to choose voice
            </label>
          </CardContent>
        </Card>

        {/* Categories */}
        <Card>
          <CardHeader><CardTitle>Question Categories</CardTitle></CardHeader>
          <CardContent>
            <div className="grid grid-cols-2 gap-3">
              {["technical", "behavioral", "problem_solving", "communication", "leadership", "cultural_fit"].map((cat) => (
                <label key={cat} className="flex items-center gap-2 text-sm capitalize">
                  <input
                    type="checkbox"
                    checked={config.categories_config?.[cat] ?? false}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        categories_config: { ...config.categories_config, [cat]: e.target.checked },
                      })
                    }
                  />
                  {cat.replace("_", " ")}
                </label>
              ))}
            </div>
          </CardContent>
        </Card>

        {/* Question Bank Settings */}
        <Card>
          <CardHeader><CardTitle>Question Bank</CardTitle></CardHeader>
          <CardContent className="space-y-3">
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={config.use_mandatory_questions}
                onChange={(e) => setConfig({ ...config, use_mandatory_questions: e.target.checked })}
              />
              Use profile mandatory questions
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={config.reuse_approved_questions}
                onChange={(e) => setConfig({ ...config, reuse_approved_questions: e.target.checked })}
              />
              Reuse approved questions from bank
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={config.generate_only_when_needed}
                onChange={(e) => setConfig({ ...config, generate_only_when_needed: e.target.checked })}
              />
              Generate new questions only when necessary
            </label>
          </CardContent>
        </Card>
      </main>
    </div>
  );
}
