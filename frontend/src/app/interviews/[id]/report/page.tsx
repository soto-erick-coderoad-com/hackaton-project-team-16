"use client";

import { useQuery } from "@tanstack/react-query";
import { useParams } from "next/navigation";
import Link from "next/link";
import {
  ArrowLeft,
  BrainCircuit,
  CheckCircle2,
  XCircle,
  AlertCircle,
  TrendingUp,
  Shield,
} from "lucide-react";
import { api } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/progress";

export default function ReportPage() {
  const params = useParams();
  const interviewId = params.id as string;

  const { data: report, isLoading } = useQuery({
    queryKey: ["report", interviewId],
    queryFn: () => api.getReport(interviewId),
  });

  const { data: transcriptData } = useQuery({
    queryKey: ["transcript", interviewId],
    queryFn: () => api.getTranscript(interviewId),
  });

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-brand-600" />
      </div>
    );
  }

  if (!report) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <p className="text-gray-500">Report not available yet.</p>
      </div>
    );
  }

  const recommendationColors: Record<string, string> = {
    strong_match: "bg-green-100 text-green-800 border-green-200",
    match: "bg-blue-100 text-blue-800 border-blue-200",
    further_validation: "bg-yellow-100 text-yellow-800 border-yellow-200",
    not_recommended: "bg-red-100 text-red-800 border-red-200",
  };

  const recommendationLabels: Record<string, string> = {
    strong_match: "Strong Match",
    match: "Match",
    further_validation: "Further Validation Needed",
    not_recommended: "Not Recommended",
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto max-w-7xl px-6 py-4 flex items-center gap-4">
          <Link
            href={`/interviews/${interviewId}`}
            className="text-gray-400 hover:text-gray-600"
          >
            <ArrowLeft className="h-5 w-5" />
          </Link>
          <div className="flex items-center gap-2">
            <BrainCircuit className="h-7 w-7 text-brand-600" />
            <span className="text-lg font-semibold text-gray-900">
              Interview Report
            </span>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-10">
        {/* Header Section */}
        <div className="mb-8 flex items-start justify-between">
          <div>
            <h1 className="text-2xl font-bold text-gray-900">
              {report.candidate_name}
            </h1>
            <p className="text-gray-500 mt-1">{report.position}</p>
          </div>
          <div
            className={`px-4 py-2 rounded-lg border font-medium ${
              recommendationColors[report.recommendation] || "bg-gray-100"
            }`}
          >
            {recommendationLabels[report.recommendation] || report.recommendation}
          </div>
        </div>

        {/* Score Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
          <ScoreCard
            label="Overall Match"
            score={report.overall_match_score}
            color="brand"
          />
          <ScoreCard
            label="Technical"
            score={report.technical_score}
            color="blue"
          />
          <ScoreCard
            label="Problem Solving"
            score={report.problem_solving_score}
            color="purple"
          />
          <ScoreCard
            label="Communication"
            score={report.communication_score}
            color="green"
          />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Skill Evaluations */}
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Skill Assessment</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-gray-200">
                      <th className="text-left py-3 px-2 font-medium text-gray-500">
                        Skill
                      </th>
                      <th className="text-center py-3 px-2 font-medium text-gray-500">
                        Score
                      </th>
                      <th className="text-center py-3 px-2 font-medium text-gray-500">
                        Confidence
                      </th>
                      <th className="text-center py-3 px-2 font-medium text-gray-500">
                        Demonstrated
                      </th>
                      <th className="text-left py-3 px-2 font-medium text-gray-500">
                        Evidence
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {(report.skill_evaluations || []).map((skill: any) => (
                      <tr
                        key={skill.skill}
                        className="border-b border-gray-100"
                      >
                        <td className="py-3 px-2 font-medium text-gray-900">
                          {skill.skill}
                        </td>
                        <td className="py-3 px-2 text-center">
                          <span
                            className={`inline-flex items-center justify-center w-10 h-6 rounded text-xs font-medium ${
                              skill.score >= 80
                                ? "bg-green-100 text-green-700"
                                : skill.score >= 60
                                ? "bg-yellow-100 text-yellow-700"
                                : "bg-red-100 text-red-700"
                            }`}
                          >
                            {skill.score}
                          </span>
                        </td>
                        <td className="py-3 px-2 text-center">
                          <span className="text-gray-600">
                            {Math.round(skill.confidence * 100)}%
                          </span>
                        </td>
                        <td className="py-3 px-2 text-center">
                          {skill.demonstrated ? (
                            <CheckCircle2 className="h-4 w-4 text-green-500 mx-auto" />
                          ) : (
                            <XCircle className="h-4 w-4 text-red-400 mx-auto" />
                          )}
                        </td>
                        <td className="py-3 px-2 text-gray-600">
                          {(skill.evidence || []).join(", ")}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </CardContent>
          </Card>

          {/* Strengths */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <TrendingUp className="h-5 w-5 text-green-600" />
                Strengths
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="space-y-2">
                {(report.strengths || []).map((s: string, i: number) => (
                  <li key={i} className="flex items-start gap-2">
                    <CheckCircle2 className="h-4 w-4 text-green-500 mt-0.5 shrink-0" />
                    <span className="text-sm text-gray-700">{s}</span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>

          {/* Knowledge Gaps */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5 text-orange-500" />
                Knowledge Gaps
              </CardTitle>
            </CardHeader>
            <CardContent>
              <ul className="space-y-2">
                {(report.knowledge_gaps || []).map((g: string, i: number) => (
                  <li key={i} className="flex items-start gap-2">
                    <XCircle className="h-4 w-4 text-orange-400 mt-0.5 shrink-0" />
                    <span className="text-sm text-gray-700">{g}</span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>

          {/* Interview Summary */}
          <Card className="lg:col-span-2">
            <CardHeader>
              <CardTitle>Interview Summary</CardTitle>
            </CardHeader>
            <CardContent>
              <p className="text-sm text-gray-700 leading-relaxed">
                {report.interview_summary}
              </p>
            </CardContent>
          </Card>

          {/* Interview Q&A Transcript */}
          {transcriptData?.transcript && transcriptData.transcript.length > 0 && (
            <Card className="lg:col-span-2">
              <CardHeader>
                <CardTitle>Interview Questions & Answers</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-6">
                  {transcriptData.transcript.map((item: any, idx: number) => (
                    <div key={item.question_id} className="border-b border-gray-100 pb-5 last:border-0 last:pb-0">
                      <div className="flex items-start gap-3">
                        <span className="shrink-0 w-7 h-7 rounded-full bg-brand-100 text-brand-700 flex items-center justify-center text-xs font-bold">
                          {idx + 1}
                        </span>
                        <div className="flex-1">
                          <div className="flex items-center gap-2 mb-1">
                            <Badge className="text-xs bg-gray-100 text-gray-600">
                              {item.skill}
                            </Badge>
                            <Badge className="text-xs bg-gray-100 text-gray-500">
                              {item.difficulty}
                            </Badge>
                          </div>
                          <p className="text-sm font-medium text-gray-900 mb-2">
                            {item.question}
                          </p>
                          {item.answer ? (
                            <div className="bg-gray-50 rounded-lg p-3 border border-gray-100">
                              <p className="text-xs font-medium text-gray-500 mb-1">Candidate Answer:</p>
                              <p className="text-sm text-gray-700">{item.answer}</p>
                            </div>
                          ) : (
                            <p className="text-sm text-gray-400 italic">No answer recorded</p>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          )}

          {/* Disclaimer */}
          <Card className="lg:col-span-2 border-amber-200 bg-amber-50">
            <CardContent className="flex items-start gap-3 py-4">
              <Shield className="h-5 w-5 text-amber-600 shrink-0 mt-0.5" />
              <p className="text-sm text-amber-800">{report.disclaimer}</p>
            </CardContent>
          </Card>
        </div>
      </main>
    </div>
  );
}

function ScoreCard({
  label,
  score,
  color,
}: {
  label: string;
  score: number;
  color: string;
}) {
  const colorMap: Record<string, string> = {
    brand: "text-brand-600",
    blue: "text-blue-600",
    purple: "text-purple-600",
    green: "text-green-600",
  };

  return (
    <Card>
      <CardContent className="pt-6">
        <p className="text-sm text-gray-500">{label}</p>
        <div className="mt-2 flex items-end gap-1">
          <span className={`text-3xl font-bold ${colorMap[color]}`}>
            {Math.round(score)}
          </span>
          <span className="text-sm text-gray-400 mb-1">/100</span>
        </div>
        <Progress value={score} className="mt-3 h-1.5" />
      </CardContent>
    </Card>
  );
}
