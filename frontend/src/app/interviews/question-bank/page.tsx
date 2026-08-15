"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { ArrowLeft, Plus, Upload, Search, Star, Check, X, Loader2, ThumbsUp } from "lucide-react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export default function QuestionBankPage() {
  const queryClient = useQueryClient();
  const [filters, setFilters] = useState<Record<string, string>>({});
  const [searchText, setSearchText] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [feedbackTarget, setFeedbackTarget] = useState<string | null>(null);
  const [feedbackRating, setFeedbackRating] = useState(5);
  const [feedbackComment, setFeedbackComment] = useState("");
  const [newQuestion, setNewQuestion] = useState({
    question_text: "",
    profile: "",
    technology: "",
    seniority: "",
    category: "technical",
    difficulty: "medium",
    mandatory: false,
  });

  const { data, isLoading } = useQuery({
    queryKey: ["question-bank", filters],
    queryFn: () => api.listQuestions({ ...filters, ...(searchText ? { search_text: searchText } : {}) }),
  });

  const createMutation = useMutation({
    mutationFn: (data: any) => api.createQuestion(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["question-bank"] });
      setShowCreate(false);
      setNewQuestion({ question_text: "", profile: "", technology: "", seniority: "", category: "technical", difficulty: "medium", mandatory: false });
    },
  });

  const approveMutation = useMutation({
    mutationFn: (id: string) => api.approveQuestion(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["question-bank"] }),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.deleteQuestion(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["question-bank"] }),
  });

  const feedbackMutation = useMutation({
    mutationFn: ({ id, data }: { id: string; data: any }) => api.addQuestionFeedback(id, data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["question-bank"] });
      setFeedbackTarget(null);
      setFeedbackComment("");
      setFeedbackRating(5);
    },
  });

  const uploadMutation = useMutation({
    mutationFn: (file: File) => api.uploadQuestionsCsv(file),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["question-bank"] }),
  });

  const questions = data?.questions || [];
  const total = data?.total || 0;

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto max-w-7xl px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/interviews" className="text-gray-400 hover:text-gray-600">
              <ArrowLeft className="h-5 w-5" />
            </Link>
            <h1 className="text-lg font-semibold text-gray-900">Question Bank</h1>
            <Badge variant="secondary">{total} questions</Badge>
          </div>
          <div className="flex gap-2">
            <label className="cursor-pointer">
              <input
                type="file"
                accept=".csv"
                className="hidden"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) uploadMutation.mutate(file);
                }}
              />
              <Button variant="outline" size="sm" asChild>
                <span><Upload className="h-4 w-4 mr-1" /> CSV Upload</span>
              </Button>
            </label>
            <Button size="sm" onClick={() => setShowCreate(true)}>
              <Plus className="h-4 w-4 mr-1" /> Add Question
            </Button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-6 space-y-4">
        {/* Filters */}
        <Card>
          <CardContent className="pt-4">
            <div className="flex flex-wrap gap-3">
              <div className="flex items-center gap-2 flex-1 min-w-[200px]">
                <Search className="h-4 w-4 text-gray-400" />
                <input
                  type="text"
                  placeholder="Search questions..."
                  className="w-full border rounded px-3 py-1.5 text-sm"
                  value={searchText}
                  onChange={(e) => setSearchText(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter") {
                      setFilters({ ...filters, search_text: searchText });
                    }
                  }}
                />
              </div>
              <select
                className="border rounded px-3 py-1.5 text-sm"
                onChange={(e) => setFilters({ ...filters, category: e.target.value || "" })}
              >
                <option value="">All Categories</option>
                <option value="technical">Technical</option>
                <option value="behavioral">Behavioral</option>
                <option value="leadership">Leadership</option>
                <option value="problem_solving">Problem Solving</option>
                <option value="cultural_fit">Cultural Fit</option>
              </select>
              <select
                className="border rounded px-3 py-1.5 text-sm"
                onChange={(e) => setFilters({ ...filters, difficulty: e.target.value || "" })}
              >
                <option value="">All Difficulties</option>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
                <option value="expert">Expert</option>
              </select>
              <select
                className="border rounded px-3 py-1.5 text-sm"
                onChange={(e) => setFilters({ ...filters, seniority: e.target.value || "" })}
              >
                <option value="">All Seniority</option>
                <option value="junior">Junior</option>
                <option value="mid">Mid</option>
                <option value="senior">Senior</option>
                <option value="lead">Lead</option>
              </select>
            </div>
          </CardContent>
        </Card>

        {/* Create Form */}
        {showCreate && (
          <Card>
            <CardHeader><CardTitle>Add New Question</CardTitle></CardHeader>
            <CardContent className="space-y-3">
              <textarea
                className="w-full border rounded px-3 py-2 text-sm"
                rows={3}
                placeholder="Question text..."
                value={newQuestion.question_text}
                onChange={(e) => setNewQuestion({ ...newQuestion, question_text: e.target.value })}
              />
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                <input className="border rounded px-3 py-1.5 text-sm" placeholder="Profile" value={newQuestion.profile} onChange={(e) => setNewQuestion({ ...newQuestion, profile: e.target.value })} />
                <input className="border rounded px-3 py-1.5 text-sm" placeholder="Technology" value={newQuestion.technology} onChange={(e) => setNewQuestion({ ...newQuestion, technology: e.target.value })} />
                <input className="border rounded px-3 py-1.5 text-sm" placeholder="Seniority" value={newQuestion.seniority} onChange={(e) => setNewQuestion({ ...newQuestion, seniority: e.target.value })} />
                <select className="border rounded px-3 py-1.5 text-sm" value={newQuestion.category} onChange={(e) => setNewQuestion({ ...newQuestion, category: e.target.value })}>
                  <option value="technical">Technical</option>
                  <option value="behavioral">Behavioral</option>
                  <option value="leadership">Leadership</option>
                  <option value="problem_solving">Problem Solving</option>
                  <option value="cultural_fit">Cultural Fit</option>
                </select>
              </div>
              <div className="flex gap-3 items-center">
                <label className="flex items-center gap-1 text-sm">
                  <input type="checkbox" checked={newQuestion.mandatory} onChange={(e) => setNewQuestion({ ...newQuestion, mandatory: e.target.checked })} />
                  Mandatory
                </label>
                <div className="flex-1" />
                <Button variant="outline" size="sm" onClick={() => setShowCreate(false)}>Cancel</Button>
                <Button size="sm" onClick={() => createMutation.mutate(newQuestion)} disabled={createMutation.isPending || newQuestion.question_text.length < 10}>
                  {createMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : "Save"}
                </Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Upload result */}
        {uploadMutation.isSuccess && (
          <div className="bg-green-50 border border-green-200 rounded p-3 text-sm text-green-800">
            Uploaded: {(uploadMutation.data as any)?.created} questions created, {(uploadMutation.data as any)?.errors?.length || 0} errors
          </div>
        )}

        {/* Question List */}
        {isLoading ? (
          <div className="flex justify-center py-12"><Loader2 className="h-8 w-8 animate-spin text-brand-600" /></div>
        ) : questions.length === 0 ? (
          <div className="text-center py-12 text-gray-500">No questions found. Add questions or upload a CSV.</div>
        ) : (
          <div className="space-y-3">
            {questions.map((q: any) => (
              <Card key={q.id}>
                <CardContent className="py-4">
                  <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                      <p className="text-sm text-gray-900 font-medium">{q.question_text}</p>
                      <div className="flex flex-wrap gap-2 mt-2">
                        <Badge variant="secondary">{q.category}</Badge>
                        <Badge variant="outline">{q.difficulty}</Badge>
                        {q.technology && <Badge variant="outline">{q.technology}</Badge>}
                        {q.profile && <Badge variant="outline">{q.profile}</Badge>}
                        {q.seniority && <Badge variant="outline">{q.seniority}</Badge>}
                        {q.mandatory && <Badge className="bg-red-100 text-red-700">Mandatory</Badge>}
                        {q.human_approved && <Badge className="bg-green-100 text-green-700">Approved</Badge>}
                        {q.source && <Badge variant="outline" className="text-xs">{q.source}</Badge>}
                      </div>
                      <div className="flex gap-4 mt-2 text-xs text-gray-500">
                        {q.average_rating && <span className="flex items-center gap-0.5"><Star className="h-3 w-3" /> {q.average_rating.toFixed(1)}</span>}
                        <span>Used: {q.usage_count}x</span>
                        <span>v{q.version}</span>
                      </div>
                    </div>
                    <div className="flex gap-1">
                      <Button variant="outline" size="sm" onClick={() => setFeedbackTarget(feedbackTarget === q.id ? null : q.id)} title="Give Feedback">
                        <ThumbsUp className="h-4 w-4 text-blue-500" />
                      </Button>
                      {!q.human_approved && (
                        <Button variant="outline" size="sm" onClick={() => approveMutation.mutate(q.id)} title="Approve">
                          <Check className="h-4 w-4 text-green-600" />
                        </Button>
                      )}
                      <Button variant="outline" size="sm" onClick={() => deleteMutation.mutate(q.id)} title="Deactivate">
                        <X className="h-4 w-4 text-red-500" />
                      </Button>
                    </div>
                  </div>
                  {feedbackTarget === q.id && (
                    <div className="mt-3 pt-3 border-t space-y-2">
                      <div className="flex items-center gap-3">
                        <label className="text-xs text-gray-500">Rating:</label>
                        <div className="flex gap-1">
                          {[1, 2, 3, 4, 5].map((n) => (
                            <button key={n} onClick={() => setFeedbackRating(n)} className={`text-lg ${n <= feedbackRating ? "text-yellow-400" : "text-gray-300"}`}>★</button>
                          ))}
                        </div>
                      </div>
                      <input
                        className="w-full border rounded px-3 py-1.5 text-sm"
                        placeholder="Optional comment..."
                        value={feedbackComment}
                        onChange={(e) => setFeedbackComment(e.target.value)}
                      />
                      <div className="flex gap-2">
                        <Button size="sm" variant="outline" onClick={() => feedbackMutation.mutate({ id: q.id, data: { rating: feedbackRating, approved: true, comment: feedbackComment || undefined } })}>
                          👍 Good
                        </Button>
                        <Button size="sm" variant="outline" onClick={() => feedbackMutation.mutate({ id: q.id, data: { rating: feedbackRating, approved: false, comment: feedbackComment || undefined } })}>
                          👎 Poor
                        </Button>
                        <Button size="sm" variant="outline" onClick={() => setFeedbackTarget(null)}>Cancel</Button>
                      </div>
                    </div>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}
