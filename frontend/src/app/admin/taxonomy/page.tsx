"use client";

import { useState } from "react";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import Link from "next/link";
import { ArrowLeft, Plus, Loader2 } from "lucide-react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

type TabType = "skills" | "technologies" | "roles" | "acronyms";

export default function TaxonomyAdminPage() {
  const queryClient = useQueryClient();
  const [activeTab, setActiveTab] = useState<TabType>("technologies");
  const [showAdd, setShowAdd] = useState(false);
  const [newItem, setNewItem] = useState({ canonical_name: "", synonyms: "", category: "", expansion: "", acronym: "", related_skills: "", job_family: "" });

  const { data: skills } = useQuery({ queryKey: ["taxonomy-skills"], queryFn: () => api.listTaxonomySkills() });
  const { data: technologies } = useQuery({ queryKey: ["taxonomy-technologies"], queryFn: () => api.listTaxonomyTechnologies() });
  const { data: roles } = useQuery({ queryKey: ["taxonomy-roles"], queryFn: () => api.listTaxonomyRoles() });
  const { data: acronyms } = useQuery({ queryKey: ["taxonomy-acronyms"], queryFn: () => api.listTaxonomyAcronyms() });

  const createSkillMutation = useMutation({
    mutationFn: (data: any) => api.createTaxonomySkill(data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["taxonomy-skills"] }); setShowAdd(false); },
  });
  const createTechMutation = useMutation({
    mutationFn: (data: any) => api.createTaxonomyTechnology(data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["taxonomy-technologies"] }); setShowAdd(false); },
  });
  const createRoleMutation = useMutation({
    mutationFn: (data: any) => api.createTaxonomyRole(data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["taxonomy-roles"] }); setShowAdd(false); },
  });
  const createAcronymMutation = useMutation({
    mutationFn: (data: any) => api.createTaxonomyAcronym(data),
    onSuccess: () => { queryClient.invalidateQueries({ queryKey: ["taxonomy-acronyms"] }); setShowAdd(false); },
  });

  const handleCreate = () => {
    const synonymsList = newItem.synonyms ? newItem.synonyms.split(",").map((s) => s.trim()).filter(Boolean) : [];
    if (activeTab === "skills") {
      createSkillMutation.mutate({ canonical_name: newItem.canonical_name, synonyms: synonymsList, category: newItem.category || undefined });
    } else if (activeTab === "technologies") {
      const relatedSkills = newItem.related_skills ? newItem.related_skills.split(",").map((s) => s.trim()).filter(Boolean) : [];
      createTechMutation.mutate({ canonical_name: newItem.canonical_name, synonyms: synonymsList, related_skills: relatedSkills, category: newItem.category || undefined });
    } else if (activeTab === "roles") {
      createRoleMutation.mutate({ canonical_name: newItem.canonical_name, synonyms: synonymsList, job_family: newItem.job_family || undefined });
    } else if (activeTab === "acronyms") {
      createAcronymMutation.mutate({ acronym: newItem.acronym, expansion: newItem.expansion, synonyms: synonymsList });
    }
    setNewItem({ canonical_name: "", synonyms: "", category: "", expansion: "", acronym: "", related_skills: "", job_family: "" });
  };

  const getItems = () => {
    if (activeTab === "skills") return skills || [];
    if (activeTab === "technologies") return technologies || [];
    if (activeTab === "roles") return roles || [];
    if (activeTab === "acronyms") return acronyms || [];
    return [];
  };

  return (
    <div className="min-h-screen bg-gray-50">
      <header className="border-b border-gray-200 bg-white">
        <div className="mx-auto max-w-7xl px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <Link href="/admin" className="text-gray-400 hover:text-gray-600">
              <ArrowLeft className="h-5 w-5" />
            </Link>
            <h1 className="text-lg font-semibold text-gray-900">Taxonomy Management</h1>
          </div>
          <Button size="sm" onClick={() => setShowAdd(true)}>
            <Plus className="h-4 w-4 mr-1" /> Add {activeTab.slice(0, -1)}
          </Button>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-6 space-y-4">
        {/* Tabs */}
        <div className="flex gap-1 border-b">
          {(["technologies", "skills", "roles", "acronyms"] as TabType[]).map((tab) => (
            <button
              key={tab}
              onClick={() => { setActiveTab(tab); setShowAdd(false); }}
              className={`px-4 py-2 text-sm font-medium border-b-2 capitalize ${activeTab === tab ? "border-brand-600 text-brand-600" : "border-transparent text-gray-500 hover:text-gray-700"}`}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* Add Form */}
        {showAdd && (
          <Card>
            <CardHeader><CardTitle>Add {activeTab.slice(0, -1)}</CardTitle></CardHeader>
            <CardContent className="space-y-3">
              {activeTab === "acronyms" ? (
                <div className="grid grid-cols-2 gap-3">
                  <input className="border rounded px-3 py-2 text-sm" placeholder="Acronym (e.g. CI)" value={newItem.acronym} onChange={(e) => setNewItem({ ...newItem, acronym: e.target.value })} />
                  <input className="border rounded px-3 py-2 text-sm" placeholder="Expansion (e.g. Continuous Integration)" value={newItem.expansion} onChange={(e) => setNewItem({ ...newItem, expansion: e.target.value })} />
                </div>
              ) : (
                <input className="w-full border rounded px-3 py-2 text-sm" placeholder="Canonical name" value={newItem.canonical_name} onChange={(e) => setNewItem({ ...newItem, canonical_name: e.target.value })} />
              )}
              <input className="w-full border rounded px-3 py-2 text-sm" placeholder="Synonyms (comma-separated)" value={newItem.synonyms} onChange={(e) => setNewItem({ ...newItem, synonyms: e.target.value })} />
              {activeTab === "technologies" && (
                <input className="w-full border rounded px-3 py-2 text-sm" placeholder="Related skills (comma-separated)" value={newItem.related_skills} onChange={(e) => setNewItem({ ...newItem, related_skills: e.target.value })} />
              )}
              {(activeTab === "skills" || activeTab === "technologies") && (
                <input className="w-full border rounded px-3 py-2 text-sm" placeholder="Category" value={newItem.category} onChange={(e) => setNewItem({ ...newItem, category: e.target.value })} />
              )}
              {activeTab === "roles" && (
                <input className="w-full border rounded px-3 py-2 text-sm" placeholder="Job family" value={newItem.job_family} onChange={(e) => setNewItem({ ...newItem, job_family: e.target.value })} />
              )}
              <div className="flex gap-2 justify-end">
                <Button variant="outline" size="sm" onClick={() => setShowAdd(false)}>Cancel</Button>
                <Button size="sm" onClick={handleCreate}>Create</Button>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Items List */}
        <div className="space-y-2">
          {getItems().map((item: any) => (
            <Card key={item.id}>
              <CardContent className="py-3">
                <div className="flex items-center justify-between">
                  <div>
                    <span className="font-medium text-sm text-gray-900">
                      {activeTab === "acronyms" ? item.acronym : item.canonical_name}
                    </span>
                    {activeTab === "acronyms" && (
                      <span className="ml-2 text-sm text-gray-500">= {item.expansion}</span>
                    )}
                    {item.category && <Badge variant="outline" className="ml-2 text-xs">{item.category}</Badge>}
                    {item.job_family && <Badge variant="outline" className="ml-2 text-xs">{item.job_family}</Badge>}
                  </div>
                </div>
                {item.synonyms && item.synonyms.length > 0 && (
                  <div className="flex flex-wrap gap-1 mt-1">
                    {item.synonyms.map((s: string, i: number) => (
                      <Badge key={i} variant="secondary" className="text-xs">{s}</Badge>
                    ))}
                  </div>
                )}
                {item.related_skills && item.related_skills.length > 0 && (
                  <div className="flex flex-wrap gap-1 mt-1">
                    {item.related_skills.map((s: string, i: number) => (
                      <Badge key={i} variant="outline" className="text-xs">{s}</Badge>
                    ))}
                  </div>
                )}
              </CardContent>
            </Card>
          ))}
          {getItems().length === 0 && (
            <div className="text-center py-8 text-gray-500 text-sm">No {activeTab} found. Add some to get started.</div>
          )}
        </div>
      </main>
    </div>
  );
}
