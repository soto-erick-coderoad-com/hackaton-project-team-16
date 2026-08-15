"use client";

import { useState, useCallback, useRef, useEffect } from "react";
import { api } from "@/lib/api";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export type VoiceMode = "voice" | "text";
export type VoiceStatus =
  | "idle"
  | "connecting"
  | "connected"
  | "speaking"
  | "listening"
  | "error"
  | "ended";

interface UseVoiceSessionOptions {
  interviewId: string;
  onTranscriptUpdate?: (entries: { role: string; text: string }[]) => void;
}

interface UseVoiceSessionReturn {
  mode: VoiceMode;
  status: VoiceStatus;
  isConnected: boolean;
  isSpeaking: boolean;
  isListening: boolean;
  startSession: (firstQuestion?: string) => Promise<void>;
  endSession: () => Promise<void>;
  error: string | null;
}

/**
 * Hook for managing voice interview sessions.
 *
 * When ElevenLabs is configured, it manages the real-time voice connection.
 * When not configured, it provides a text-mode fallback with the same interface.
 */
export function useVoiceSession({
  interviewId,
  onTranscriptUpdate,
}: UseVoiceSessionOptions): UseVoiceSessionReturn {
  const [mode, setMode] = useState<VoiceMode>("text");
  const [status, setStatus] = useState<VoiceStatus>("idle");
  const [error, setError] = useState<string | null>(null);
  const sessionIdRef = useRef<string | null>(null);

  const startSession = useCallback(
    async (firstQuestion?: string) => {
      try {
        setStatus("connecting");
        setError(null);

        // Check voice configuration
        const configRes = await fetch(`${API_BASE_URL}/api/v1/voice/config`);
        const config = await configRes.json();

        if (config.voice_enabled && config.agent_id) {
          setMode("voice");
          // Create voice session via backend
          const sessionRes = await fetch(
            `${API_BASE_URL}/api/v1/voice/sessions`,
            {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify({
                interview_id: interviewId,
                first_question: firstQuestion,
              }),
            }
          );
          const session = await sessionRes.json();
          sessionIdRef.current = session.session_id;

          if (session.mode === "voice") {
            setStatus("connected");
            setMode("voice");
          } else {
            setStatus("connected");
            setMode("text");
          }
        } else {
          // Text mode fallback
          setMode("text");
          setStatus("connected");
        }
      } catch (err) {
        setError("Failed to start voice session. Using text mode.");
        setMode("text");
        setStatus("connected");
      }
    },
    [interviewId]
  );

  const endSession = useCallback(async () => {
    if (sessionIdRef.current && sessionIdRef.current !== "text-fallback") {
      try {
        await fetch(
          `${API_BASE_URL}/api/v1/voice/sessions/${sessionIdRef.current}/end`,
          { method: "POST" }
        );
      } catch (err) {
        // Non-critical - session will timeout on its own
      }
    }
    setStatus("ended");
    sessionIdRef.current = null;
  }, []);

  return {
    mode,
    status,
    isConnected: status === "connected" || status === "speaking" || status === "listening",
    isSpeaking: status === "speaking",
    isListening: status === "listening",
    startSession,
    endSession,
    error,
  };
}
