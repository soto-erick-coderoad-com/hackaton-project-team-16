"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import { useAuth } from "@/contexts/AuthContext";
import { api } from "@/lib/api";
import { getStoredToken } from "@/lib/auth";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Mic, MicOff, Phone, PhoneOff, Volume2 } from "lucide-react";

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

  const wsRef = useRef<WebSocket | null>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const audioContextRef = useRef<AudioContext | null>(null);

  // Connect WebSocket
  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    // Fetch interview config to check show_question_text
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
      .catch(() => {}); // Gracefully ignore — default to showing text

    const wsUrl = api.getVoiceWebSocketUrl(interviewId);
    const ws = new WebSocket(wsUrl);
    wsRef.current = ws;

    ws.onopen = () => {
      // Send auth message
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
        // Only show error if it wasn't a normal close and we're not already complete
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
        setProgress(msg.progress || 0);
        setTotalQuestions(msg.total_questions || 0);
        if (msg.question) {
          setTranscript((prev) => [
            ...prev,
            { role: "interviewer", text: msg.question },
          ]);
        }
        break;

      case "audio":
        // Play received audio
        playAudio(msg.data, msg.format || "audio/mpeg");
        break;

      case "listening":
        setStatus("ready");
        if (msg.progress !== undefined) setProgress(msg.progress);
        if (msg.current_index !== undefined) setCurrentIndex(msg.current_index);
        break;

      case "processing":
        setStatus("processing");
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
        setTranscript((prev) => [
          ...prev,
          { role: "interviewer", text: msg.text },
        ]);
        break;

      case "interview_complete":
        setStatus("complete");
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

      audio.onended = () => {
        URL.revokeObjectURL(url);
        setStatus("ready");
        // Auto-start recording after AI finishes speaking
        setTimeout(() => {
          startRecordingRef.current();
        }, 500);
      };

      setStatus("speaking");
      await audio.play();
    } catch (e) {
      // If audio playback fails, just move to ready state and auto-record
      setStatus("ready");
      setTimeout(() => {
        startRecordingRef.current();
      }, 500);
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

        // Build the complete audio blob from all chunks
        const blob = new Blob(audioChunksRef.current, { type: mediaRecorder.mimeType });

        if (blob.size < 1000) {
          // Too short — ignore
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

        // Send audio to backend
        const ws = wsRef.current;
        if (ws && ws.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "audio", data: base64 }));
          ws.send(JSON.stringify({ type: "end_speech" }));
        }

        setIsRecording(false);
        setStatus("processing");
      };

      mediaRecorderRef.current = mediaRecorder;
      mediaRecorder.start(1000); // Collect chunks every 1s
      setIsRecording(true);
      setStatus("listening");
      setError("");
    } catch (e) {
      setError("Could not access microphone. Please grant permission.");
    }
  }, []);

  // Keep ref in sync
  startRecordingRef.current = startRecording;

  const stopRecording = useCallback(() => {
    const mediaRecorder = mediaRecorderRef.current;
    if (mediaRecorder && mediaRecorder.state !== "inactive") {
      mediaRecorder.stop(); // This triggers onstop which handles everything
    }
  }, []);

  // Toggle recording on click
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
  }, []);

  // Calculate progress percentage
  const progressPercent = totalQuestions > 0 ? (currentIndex / totalQuestions) * 100 : 0;

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-slate-800 to-slate-900 flex flex-col">
      {/* Header */}
      <header className="border-b border-white/10 p-4">
        <div className="max-w-2xl mx-auto flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Volume2 className="w-5 h-5 text-blue-400" />
            <h1 className="font-semibold text-white">AI Technical Interview</h1>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={endInterview}
            className="border-red-500/50 text-red-400 hover:bg-red-500/10"
          >
            <PhoneOff className="w-4 h-4 mr-1" />
            End
          </Button>
        </div>
      </header>

      {/* Main content */}
      <div className="flex-1 max-w-2xl mx-auto w-full p-4 flex flex-col">
        {/* Progress */}
        <div className="mb-6">
          <div className="flex justify-between text-xs text-slate-400 mb-2">
            <span>
              Question {currentIndex + 1} of {totalQuestions || "?"}
            </span>
            <span>{Math.round(progressPercent)}% complete</span>
          </div>
          <Progress value={progressPercent} className="h-1.5" />
        </div>

        {/* Status indicator */}
        <div className="text-center mb-6">
          <StatusIndicator status={status} />
        </div>

        {/* Transcript */}
        <div className="flex-1 overflow-y-auto space-y-4 mb-6 min-h-[200px]">
          {transcript.map((entry, i) => (
            <div
              key={i}
              className={`p-4 rounded-xl ${
                entry.role === "interviewer"
                  ? "bg-blue-500/10 border border-blue-500/20 mr-8"
                  : "bg-green-500/10 border border-green-500/20 ml-8"
              }`}
            >
              <div className="text-xs text-slate-400 mb-1 font-medium">
                {entry.role === "interviewer" ? "AI Interviewer" : "You"}
              </div>
              {entry.role === "interviewer" && !showQuestionText ? (
                <p className="text-sm text-slate-400 italic">🔊 Listen to the question</p>
              ) : entry.role === "interviewer" ? (
                <p
                  className="text-sm text-slate-200"
                  style={{ userSelect: "none", WebkitUserSelect: "none" }}
                  onCopy={(e) => e.preventDefault()}
                  onCut={(e) => e.preventDefault()}
                  onContextMenu={(e) => e.preventDefault()}
                >
                  {entry.text}
                </p>
              ) : (
                <p className="text-sm text-slate-200">{entry.text}</p>
              )}
            </div>
          ))}
        </div>

        {/* Error message */}
        {error && (
          <div className="mb-4 p-3 bg-red-500/10 border border-red-500/20 rounded-lg text-red-400 text-sm text-center">
            {error}
          </div>
        )}

        {/* Controls */}
        <div className="flex justify-center pb-4">
          {status === "complete" ? (
            <div className="text-center">
              <p className="text-green-400 font-medium mb-2">
                Interview Complete
              </p>
              <p className="text-slate-400 text-sm">
                Thank you! Your responses are being evaluated.
              </p>
              <Button
                className="mt-4"
                onClick={() => router.push("/candidate")}
              >
                Return to Dashboard
              </Button>
            </div>
          ) : status === "error" ? (
            <Button onClick={() => window.location.reload()}>
              Reconnect
            </Button>
          ) : (
            <button
              onClick={toggleRecording}
              disabled={status === "processing" || status === "speaking" || status === "connecting"}
              className={`w-20 h-20 rounded-full flex items-center justify-center transition-all ${
                isRecording
                  ? "bg-red-500 scale-110 animate-pulse"
                  : status === "ready"
                  ? "bg-blue-600 hover:bg-blue-700 hover:scale-105"
                  : "bg-slate-700 cursor-not-allowed"
              }`}
            >
              {isRecording ? (
                <MicOff className="w-8 h-8 text-white" />
              ) : (
                <Mic className="w-8 h-8 text-white" />
              )}
            </button>
          )}
        </div>

        {status === "ready" && !isRecording && (
          <p className="text-center text-slate-400 text-xs">
            Click to start speaking, click again to send
          </p>
        )}
        {isRecording && (
          <p className="text-center text-red-400 text-xs">
            Recording... Click to stop and send your answer
          </p>
        )}
        {status === "speaking" && (
          <p className="text-center text-blue-400 text-xs">
            Listening to AI... Recording starts automatically after
          </p>
        )}
      </div>
    </div>
  );
}

function StatusIndicator({ status }: { status: SessionStatus }) {
  const configs: Record<SessionStatus, { label: string; color: string }> = {
    connecting: { label: "Connecting...", color: "text-yellow-400" },
    ready: { label: "Listening", color: "text-green-400" },
    listening: { label: "Recording...", color: "text-red-400" },
    processing: { label: "Processing...", color: "text-yellow-400" },
    speaking: { label: "AI Speaking", color: "text-blue-400" },
    complete: { label: "Complete", color: "text-green-400" },
    error: { label: "Error", color: "text-red-400" },
  };

  const config = configs[status];

  return (
    <div className="flex items-center justify-center gap-2">
      <div
        className={`w-2 h-2 rounded-full ${
          status === "listening" || status === "speaking"
            ? "animate-pulse"
            : ""
        } ${config.color.replace("text-", "bg-")}`}
      />
      <span className={`text-sm font-medium ${config.color}`}>
        {config.label}
      </span>
    </div>
  );
}
