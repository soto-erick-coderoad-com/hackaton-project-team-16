"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { BrainCircuit, Mic, BarChart3, Shield } from "lucide-react";
import { Button } from "@/components/ui/button";
import Link from "next/link";

export default function HomePage() {
  const { user, isAuthenticated, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && isAuthenticated && user) {
      switch (user.role) {
        case "admin":
          router.push("/admin");
          break;
        case "recruiter":
          router.push("/interviews");
          break;
        case "interviewed":
          router.push("/candidate");
          break;
      }
    }
  }, [isLoading, isAuthenticated, user, router]);

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-900">
        <div className="animate-pulse text-slate-400">Loading...</div>
      </div>
    );
  }

  if (isAuthenticated) {
    return null; // Will redirect
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 text-white">
      {/* Hero */}
      <div className="max-w-5xl mx-auto px-4 py-20 text-center">
        <div className="flex justify-center mb-6">
          <div className="p-4 bg-blue-500/20 rounded-2xl">
            <BrainCircuit className="w-12 h-12 text-blue-400" />
          </div>
        </div>
        <h1 className="text-4xl sm:text-5xl font-bold mb-4">
          AI Technical Interview Agent
        </h1>
        <p className="text-xl text-slate-400 max-w-2xl mx-auto mb-8">
          Intelligent, adaptive technical interviews powered by AI.
          Personalized questions, real-time voice interaction, and
          evidence-based evaluation.
        </p>
        <Link href="/login">
          <Button size="lg" className="bg-blue-600 hover:bg-blue-700 text-lg px-8 py-6">
            Sign In
          </Button>
        </Link>
      </div>

      {/* Features */}
      <div className="max-w-5xl mx-auto px-4 pb-20">
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <FeatureCard
            icon={Mic}
            title="Real-Time Voice"
            description="Natural voice interviews with Deepgram STT and ElevenLabs TTS. No scripted questions — truly adaptive."
          />
          <FeatureCard
            icon={BarChart3}
            title="Evidence-Based Reports"
            description="Skill matrix, needs validation, English evaluation, and hiring recommendation backed by interview evidence."
          />
          <FeatureCard
            icon={Shield}
            title="Secure & Fair"
            description="Candidates never see future questions or evaluation criteria. AI focuses on job-relevant skills only."
          />
        </div>
      </div>
    </div>
  );
}

function FeatureCard({
  icon: Icon,
  title,
  description,
}: {
  icon: any;
  title: string;
  description: string;
}) {
  return (
    <div className="bg-white/5 border border-white/10 rounded-xl p-6">
      <Icon className="w-8 h-8 text-blue-400 mb-3" />
      <h3 className="font-semibold text-lg mb-2">{title}</h3>
      <p className="text-slate-400 text-sm">{description}</p>
    </div>
  );
}
