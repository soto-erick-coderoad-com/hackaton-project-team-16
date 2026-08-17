"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { Plus, Trash2, Globe, Briefcase, X } from "lucide-react";
import { api } from "@/lib/api";
import { AppShell } from "@/components/layout/AppShell";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";

const CATEGORIES = [
  { value: "soft_skills", label: "Soft Skills" },
  { value: "company_culture", label: "Company Culture" },
  { value: "behavioral", label: "Behavioral" },
  { value: "leadership", label: "Leadership" },
  { value: "communication", label: "Communication" },
  { value: "problem_solving", label: "Problem Solving" },
  { value: "general", label: "General" },
];

export default function TemplatesPage() {
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [filterCategory, setFilterCategory] = useState("");

  // Form state
  const [questionText, setQuestionText] = useState("");
  const [category, setCategory] = useState("soft_skills");
  const [scope, setScope] = useState("global");
  const [positionTitle, setPositionTitle] = useState("");
  const [difficulty, setDifficulty] = useState("medium");
  const [intent, setIntent] = useState("");

  const { data: templates, isLoading } = useQuery({
    queryKey: ["templates", filterCategory],
    queryFn: () => api.listTemplates(filterCategory ? { category: filterCategory } : undefined),
  });

  const createMutation = useMutation({
    mutationFn: (data: Parameters<typeof api.createTemplate>[0]) => api.createTemplate(data),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["templates"] });
      resetForm();
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => api.deleteTemplate(id),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["templates"] }),
  });

  const resetForm = () => {
    setShowForm(false);
    setQuestionText("");
    setCategory("soft_skills");
    setScope("global");
    setPositionTitle("");
    setDifficulty("medium");
    setIntent("");
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    createMutation.mutate({
      question_text: questionText,
      category,
      scope,
      position_title: scope === "position" ? positionTitle : undefined,
      difficulty,
      intent: intent || undefined,
    });
  };

  return (
    <AppShell requiredRoles={["admin", "recruiter"]}>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-bold">Question Templates</h1>
            <p className="text-slate-400 mt-1">
              Define mandatory questions that are always included in interviews
            </p>
          </div>
          <Button onClick={() => setShowForm(true)}>
            <Plus className="h-4 w-4 mr-2" />
            New Template
          </Button>
        </div>

        {/* Create form */}
        {showForm && (
          <div className="bg-white/5 border border-white/10 rounded-xl p-6">
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold">New Template Question</h2>
              <button onClick={resetForm} className="text-slate-400 hover:text-white">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSubmit} className="space-y-4">
              <div>
                <label className="block text-sm text-slate-300 mb-1">Question</label>
                <textarea
                  value={questionText}
                  onChange={(e) => setQuestionText(e.target.value)}
                  placeholder="E.g., Tell me about a time you had a conflict with a team member and how you resolved it."
                  className="w-full bg-white/5 border border-white/10 rounded-lg p-3 text-white text-sm placeholder:text-slate-500 min-h-[80px]"
                  required
                  minLength={10}
                />
              </div>

              <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div>
                  <label className="block text-sm text-slate-300 mb-1">Category</label>
                  <select
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-white text-sm"
                  >
                    {CATEGORIES.map((c) => (
                      <option key={c.value} value={c.value}>{c.label}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="block text-sm text-slate-300 mb-1">Scope</label>
                  <select
                    value={scope}
                    onChange={(e) => setScope(e.target.value)}
                    className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-white text-sm"
                  >
                    <option value="global">All positions</option>
                    <option value="position">Specific position</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm text-slate-300 mb-1">Difficulty</label>
                  <select
                    value={difficulty}
                    onChange={(e) => setDifficulty(e.target.value)}
                    className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-white text-sm"
                  >
                    <option value="easy">Easy</option>
                    <option value="medium">Medium</option>
                    <option value="hard">Hard</option>
                  </select>
                </div>

                {scope === "position" && (
                  <div>
                    <label className="block text-sm text-slate-300 mb-1">Position</label>
                    <input
                      type="text"
                      value={positionTitle}
                      onChange={(e) => setPositionTitle(e.target.value)}
                      placeholder="e.g. Senior Backend Engineer"
                      className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-white text-sm placeholder:text-slate-500"
                      required
                    />
                  </div>
                )}
              </div>

              <div>
                <label className="block text-sm text-slate-300 mb-1">Intent (optional)</label>
                <input
                  type="text"
                  value={intent}
                  onChange={(e) => setIntent(e.target.value)}
                  placeholder="What are you trying to learn from this question?"
                  className="w-full bg-white/5 border border-white/10 rounded-lg px-3 py-2 text-white text-sm placeholder:text-slate-500"
                />
              </div>

              <div className="flex justify-end gap-3">
                <Button type="button" variant="outline" onClick={resetForm}>
                  Cancel
                </Button>
                <Button type="submit" disabled={createMutation.isPending}>
                  {createMutation.isPending ? "Creating..." : "Create Template"}
                </Button>
              </div>
            </form>
          </div>
        )}

        {/* Category filter */}
        <div className="flex gap-2 flex-wrap">
          <button
            onClick={() => setFilterCategory("")}
            className={`px-3 py-1.5 rounded-full text-xs font-medium transition-colors ${
              !filterCategory ? "bg-blue-600 text-white" : "bg-white/5 text-slate-400 hover:text-white"
            }`}
          >
            All
          </button>
          {CATEGORIES.map((c) => (
            <button
              key={c.value}
              onClick={() => setFilterCategory(c.value)}
              className={`px-3 py-1.5 rounded-full text-xs font-medium transition-colors ${
                filterCategory === c.value ? "bg-blue-600 text-white" : "bg-white/5 text-slate-400 hover:text-white"
              }`}
            >
              {c.label}
            </button>
          ))}
        </div>

        {/* Templates list */}
        {isLoading ? (
          <div className="text-slate-400">Loading templates...</div>
        ) : templates && templates.length > 0 ? (
          <div className="space-y-3">
            {templates.map((template: any) => (
              <div
                key={template.id}
                className="bg-white/5 border border-white/10 rounded-xl p-4 flex items-start justify-between gap-4"
              >
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-white">{template.question_text}</p>
                  <div className="flex items-center gap-2 mt-2 flex-wrap">
                    <Badge variant="outline" className="text-xs border-blue-500/50 text-blue-400">
                      {CATEGORIES.find((c) => c.value === template.category)?.label || template.category}
                    </Badge>
                    <Badge
                      variant="outline"
                      className={`text-xs ${
                        template.scope === "global"
                          ? "border-green-500/50 text-green-400"
                          : "border-yellow-500/50 text-yellow-400"
                      }`}
                    >
                      {template.scope === "global" ? (
                        <><Globe className="w-3 h-3 mr-1" /> All positions</>
                      ) : (
                        <><Briefcase className="w-3 h-3 mr-1" /> {template.position_title}</>
                      )}
                    </Badge>
                    <Badge variant="outline" className="text-xs border-slate-500/50 text-slate-400">
                      {template.difficulty}
                    </Badge>
                    {template.intent && (
                      <span className="text-xs text-slate-500 italic">
                        Intent: {template.intent}
                      </span>
                    )}
                  </div>
                </div>
                <button
                  onClick={() => {
                    if (confirm("Delete this template?")) {
                      deleteMutation.mutate(template.id);
                    }
                  }}
                  className="p-2 text-slate-500 hover:text-red-400 hover:bg-red-500/10 rounded transition-colors shrink-0"
                >
                  <Trash2 className="w-4 h-4" />
                </button>
              </div>
            ))}
          </div>
        ) : (
          <div className="text-center py-16 bg-white/5 border border-white/10 rounded-xl">
            <p className="text-slate-400">No templates yet. Create one to get started.</p>
          </div>
        )}
      </div>
    </AppShell>
  );
}
