"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { api } from "@/lib/api";
import { getStoredToken } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { Mic, MicOff, Phone, PhoneOff } from "lucide-react";
import { AIOrb } from "@/components/voice/AIOrb";
import { ProgressiveText } from "@/components/voice/ProgressiveText";

type SessionStatus = "connecting" | "ready" | "listening" | "processing" | "speaking" | "complete" | "error";

interface TranscriptEntry {
  role: "interviewer" | "candidate";
  text: string;
}

export default function CandidateVoiceSession() {
  const params = useParams();
  const router = useRouter();
  const { user } = useAuth();
  const interviewId = params.id as string;

  const [status, setStatus] = useState<SessionStatus>("connecting");
  const [transcript, setTranscript] = useState<TranscriptEntry[]>([]);
  const [progress, setProgress] = useState(0);
  const [totalQuestions, setTotalQuestions] = useState(0);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [isRecording, setIsRecording] = useState(false);
  const [error, setError] = useState("");
  const [showQuestionText, setShowQuestionText] = useState(true);
  const [currentAIText, setCurrentAIText] = useState("");
  const [isAudioPlaying, setIsAudioPlaying] = useState(false);
  const [isCallActive, setIsCallActive] = useState(false);

  const wsRef = useRef<WebSocket | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);

  // Connect WebSocket
  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    // Fetch interview config
    fetch(
      `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/v1/interview-config/${interviewId}`,
      { headers: { Authorization: `Bearer ${token}` } }
    )
      .then((res) => res.ok ? res.json() : null)
      .then((config) => {
        if (config && config.show_question_text !== undefined) {
          setShowQuestionText(config.show_question_text);
        }
      })
      .catch(() => {});

    const wsUrl = api.getVoiceWebSocketUrl(interviewId);
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      ws.send(JSON.stringify({ type: "auth", token }));
    };

    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      handleServerMessage(msg);
    };

    ws.onerror = () => {
      setError("Connection error. Please check your network.");
      setStatus("error");
    };

    ws.onclose = (event) => {
      if (event.code === 4001) {
        setError("Authentication failed.");
        router.push("/login");
      } else if (event.code === 4003) {
        setError("Access denied to this interview.");
      } else if (event.code !== 1000 && status !== "complete") {
        setError("Connection closed unexpectedly.");
      }
    };

    return () => {
      ws.close();
      stopRecording();
    };
  }, [interviewId]);

  const handleServerMessage = useCallback((msg: any) => {
    switch (msg.type) {
      case "session_start":
        setStatus("speaking");
        setError("");
        setIsCallActive(true);
        setProgress(msg.progress || 0);
        setTotalQuestions(msg.total_questions || 0);
        if (msg.question) {
          setCurrentAIText(msg.question);
          setTranscript((prev) => [
            ...prev,
            { role: "interviewer", text: msg.question },
          ]);
        }
        break;

      case "audio":
        playAudio(msg.data, msg.format || "audio/mpeg");
        break;

      case "listening":
        setStatus("ready");
        setCurrentAIText("");
        if (msg.progress !== undefined) setProgress(msg.progress);
        if (msg.current_index !== undefined) setCurrentIndex(msg.current_index);
        break;

      case "processing":
        setStatus("processing");
        setCurrentAIText("");
        break;

      case "transcript":
        if (msg.role === "candidate") {
          setTranscript((prev) => [
            ...prev,
            { role: "candidate", text: msg.text },
          ]);
        }
        break;

      case "response":
        setStatus("speaking");
        setCurrentAIText(msg.text);
        setTranscript((prev) => [
          ...prev,
          { role: "interviewer", text: msg.text },
        ]);
        break;

      case "interview_complete":
        setStatus("complete");
        setCurrentAIText("");
        setIsCallActive(false);
        break;

      case "error":
        setError(msg.message || "An error occurred");
        setStatus("error");
        break;

      case "timeout":
        setError("Session timed out due to inactivity.");
        setStatus("error");
        break;
    }
  }, []);

  const startRecordingRef = useRef<() => void>(() => {});

  const playAudio = useCallback(async (base64Data: string, format: string) => {
    try {
      const audioBytes = Uint8Array.from(atob(base64Data), (c) => c.charCodeAt(0));
      const blob = new Blob([audioBytes], { type: format });
      const url = URL.createObjectURL(blob);
      const audio = new Audio(url);

      // Only start revealing text when audio actually begins playing
      audio.onplay = () => {
        setIsAudioPlaying(true);
      };

      audio.onended = () => {
        URL.revokeObjectURL(url);
        setIsAudioPlaying(false);
        setStatus("ready");
        setTimeout(() => {
          startRecordingRef.current();
        }, 500);
      };

      setStatus("speaking");
      await audio.play();
    } catch (e) {
      // If audio fails, reveal text immediately and move to ready
      setIsAudioPlaying(true);
      setTimeout(() => {
        setIsAudioPlaying(false);
        setStatus("ready");
        startRecordingRef.current();
      }, 2000);
    }
  }, []);

  const startRecording = useCallback(async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mediaRecorder = new MediaRecorder(stream, {
        mimeType: MediaRecorder.isTypeSupported("audio/webm;codecs=opus")
          ? "audio/webm;codecs=opus"
          : "audio/webm",
      });

      audioChunksRef.current = [];

      mediaRecorder.ondataavailable = (event) => {
        if (event.data.size > 0) {
          audioChunksRef.current.push(event.data);
        }
      };

      mediaRecorder.onstop = async () => {
        stream.getTracks().forEach((track) => track.stop());

        const blob = new Blob(audioChunksRef.current, { type: mediaRecorder.mimeType });

        if (blob.size < 1000) {
          setIsRecording(false);
          setStatus("ready");
          return;
        }

        const arrayBuffer = await blob.arrayBuffer();
        const bytes = new Uint8Array(arrayBuffer);
        let binary = "";
        for (let i = 0; i < bytes.length; i++) {
          binary += String.fromCharCode(bytes[i]);
        }
        const base64 = btoa(binary);

        const ws = wsRef.current;
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "audio", data: base64 }));
          ws.send(JSON.stringify({ type: "end_speech" }));
        }

        setIsRecording(false);
        setStatus("processing");
      };

      mediaRecorderRef.current = mediaRecorder;
      mediaRecorder.start(1000);
      setIsRecording(true);
      setStatus("listening");
      setError("");
    } catch (e) {
      setError("Could not access microphone. Please grant permission.");
    }
  }, []);

  startRecordingRef.current = startRecording;

  const stopRecording = useCallback(() => {
    const mediaRecorder = mediaRecorderRef.current;
    if (mediaRecorder && mediaRecorder.state !== "inactive") {
      mediaRecorder.stop();
    }
  }, []);

  const toggleRecording = useCallback(() => {
    if (isRecording) {
      stopRecording();
    } else {
      startRecording();
    }
  }, [isRecording, startRecording, stopRecording]);

  const endInterview = useCallback(() => {
    const ws = wsRef.current;
    if (ws && ws.readyState === WebSocket.OPEN) {
      ws.send(JSON.stringify({ type: "end_interview" }));
    }
    setIsCallActive(false);
  }, []);

  // Map session status to orb state
  const orbState = status === "speaking"
    ? "speaking"
    : status === "listening" || isRecording
    ? "listening"
    : status === "processing"
    ? "processing"
    : "idle";

  const progressPercent = totalQuestions > 0 ? (currentIndex / totalQuestions) * 100 : 0;

  // Get the latest candidate transcript entry for display
  const lastCandidateText = transcript.filter(t => t.role === "candidate").slice(-1)[0]?.text || "";

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 flex flex-col items-center justify-between relative overflow-hidden">
      {/* Subtle diagonal lines background */}
      <div
        className="absolute inset-0 opacity-[0.03]"
        style={{
          backgroundImage: "repeating-linear-gradient(45deg, transparent, transparent 10px, rgba(255,255,255,0.5) 10px, rgba(255,255,255,0.5) 11px)",
        }}
      />

      {/* Top bar - minimal */}
      <header className="w-full p-4 relative z-10">
        <div className="max-w-lg mx-auto flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className={`w-2 h-2 rounded-full ${isCallActive ? "bg-green-400 animate-pulse" : "bg-slate-500"}`} />
            <span className="text-sm text-slate-400 font-medium">
              {isCallActive
                ? `Question ${currentIndex + 1} of ${totalQuestions || "..."}`
                : status === "complete" ? "Interview Complete" : "Connecting..."}
            </span>
          </div>
          {isCallActive && (
            <button
              onClick={endInterview}
              className="text-xs text-red-400 hover:text-red-300 transition-colors"
            >
              End Interview
            </button>
          )}
        </div>
      </header>

      {/* Center - Orb + Text */}
      <main className="flex-1 flex flex-col items-center justify-center relative z-10 w-full max-w-lg px-6">
        {status === "complete" ? (
          <div className="text-center space-y-6">
            <div className="w-20 h-20 mx-auto rounded-full bg-green-500/20 border border-green-500/30 flex items-center justify-center">
              <svg className="w-10 h-10 text-green-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
              </svg>
            </div>
            <div>
              <h2 className="text-xl font-semibold text-white mb-2">Interview Complete</h2>
              <p className="text-slate-400 text-sm">
                Thank you for your time. Your responses are being evaluated.
              </p>
            </div>
            <Button
              onClick={() => router.push("/candidate")}
              className="bg-blue-600 hover:bg-blue-700"
            >
              Return to Dashboard
            </Button>
          </div>
        ) : (
          <>
            {/* The AI Orb */}
            <div className="mb-8">
              <AIOrb state={orbState} size={260} />
            </div>

            {/* Progressive text caption - synced with audio playback */}
            {showQuestionText && currentAIText && status === "speaking" && (
              <div className="w-full min-h-[80px] flex items-center justify-center">
                <ProgressiveText
                  text={currentAIText}
                  isRevealing={isAudioPlaying}
                  speed={100}
                  className="px-4"
                />
              </div>
            )}

            {/* Status text when not speaking */}
            {status === "ready" && !isRecording && (
              <p className="text-slate-400 text-sm text-center mt-4">
                Your turn — tap the mic to respond
              </p>
            )}
            {isRecording && (
              <p className="text-red-400 text-sm text-center mt-4 animate-pulse">
                Listening... tap again when you&apos;re done
              </p>
            )}
            {status === "processing" && (
              <p className="text-yellow-400 text-sm text-center mt-4">
                Processing your answer...
              </p>
            )}
            {status === "connecting" && (
              <p className="text-slate-400 text-sm text-center mt-4">
                Setting up your session...
              </p>
            )}

            {/* Last candidate answer (subtle) */}
            {lastCandidateText && status !== "speaking" && (
              <div className="mt-6 w-full max-w-sm">
                <p className="text-xs text-slate-500 text-center truncate">
                  You said: &ldquo;{lastCandidateText.slice(0, 80)}{lastCandidateText.length > 80 ? "..." : ""}&rdquo;
                </p>
              </div>
            )}
          </>
        )}

        {/* Error */}
        {error && (
          <div className="mt-4 p-3 bg-red-500/10 border border-red-500/20 rounded-lg text-red-400 text-sm text-center max-w-sm">
            {error}
            <button
              onClick={() => window.location.reload()}
              className="block mx-auto mt-2 text-xs underline text-red-300"
            >
              Reconnect
            </button>
          </div>
        )}
      </main>

      {/* Bottom - Call controls */}
      <footer className="w-full p-8 relative z-10">
        <div className="flex items-center justify-center gap-6">
          {/* Progress arc (subtle) */}
          {isCallActive && (
            <div className="absolute bottom-24 left-1/2 -translate-x-1/2">
              <div className="flex gap-1">
                {Array.from({ length: totalQuestions || 5 }).map((_, i) => (
                  <div
                    key={i}
                    className={`w-1.5 h-1.5 rounded-full transition-all ${
                      i < currentIndex ? "bg-blue-400" : i === currentIndex ? "bg-blue-400 scale-125" : "bg-slate-600"
                    }`}
                  />
                ))}
              </div>
            </div>
          )}

          {/* Mic button */}
          {status !== "complete" && status !== "error" && (
            <button
              onClick={toggleRecording}
              disabled={status === "processing" || status === "speaking" || status === "connecting"}
              className={`w-16 h-16 rounded-full flex items-center justify-center transition-all duration-300 ${
                isRecording
                  ? "bg-red-500 scale-110 shadow-[0_0_30px_rgba(239,68,68,0.4)]"
                  : status === "ready"
                  ? "bg-blue-600 hover:bg-blue-500 hover:scale-105 shadow-[0_0_20px_rgba(59,130,246,0.3)]"
                  : "bg-slate-700/50 cursor-not-allowed"
              }`}
            >
              {isRecording ? (
                <MicOff className="w-6 h-6 text-white" />
              ) : (
                <Mic className="w-6 h-6 text-white" />
              )}
            </button>
          )}

          {/* End call button */}
          {isCallActive && (
            <button
              onClick={endInterview}
              className="w-12 h-12 rounded-full bg-red-600/80 hover:bg-red-600 flex items-center justify-center transition-all hover:scale-105"
            >
              <PhoneOff className="w-5 h-5 text-white" />
            </button>
          )}
        </div>
      </footer>
    </div>
  );
}
