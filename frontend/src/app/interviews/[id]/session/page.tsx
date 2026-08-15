"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { useParams, useRouter } from "next/navigation";
import { useMutation, useQuery } from "@tanstack/react-query";
import {
  Mic,
  MicOff,
  Phone,
  BrainCircuit,
  Send,
  Volume2,
  VolumeX,
} from "lucide-react";
import { api } from "@/lib/api";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { Badge } from "@/components/ui/badge";

interface Question {
  question_id: string;
  question: string;
  skill: string;
  difficulty: string;
  category: string;
}

export default function InterviewSessionPage() {
  const params = useParams();
  const router = useRouter();
  const interviewId = params.id as string;

  const [currentQuestion, setCurrentQuestion] = useState<Question | null>(null);
  const [answer, setAnswer] = useState("");
  const [progress, setProgress] = useState(0);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [totalQuestions, setTotalQuestions] = useState(0);
  const [isComplete, setIsComplete] = useState(false);
  const [transcript, setTranscript] = useState<{ role: string; text: string }[]>([]);
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [isListening, setIsListening] = useState(false);
  const [voiceEnabled, setVoiceEnabled] = useState(false);

  const recognitionRef = useRef<any>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  // Start interview and get first question
  const { data: startData } = useQuery({
    queryKey: ["interview-session", interviewId],
    queryFn: () => api.startInterview(interviewId),
    staleTime: Infinity,
  });

  useEffect(() => {
    if (startData) {
      setCurrentQuestion(startData.question);
      setProgress(startData.progress || 0);
      setCurrentIndex(startData.current_index || 0);
      setTotalQuestions(startData.total_questions || 0);
      if (startData.question) {
        setTranscript((prev) => [
          ...prev,
          { role: "interviewer", text: startData.question.question },
        ]);
      }
    }
  }, [startData]);

  // Text-to-Speech using browser SpeechSynthesis
  const speakQuestion = useCallback((text: string) => {
    if (!voiceEnabled) return;
    
    // Cancel any ongoing speech
    window.speechSynthesis.cancel();
    
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 0.95;
    utterance.pitch = 1.0;
    utterance.volume = 1.0;
    
    // Try to use a good English voice
    const voices = window.speechSynthesis.getVoices();
    const preferredVoice = voices.find(v => 
      v.name.includes("Samantha") || v.name.includes("Daniel") || v.name.includes("Google")
    );
    if (preferredVoice) utterance.voice = preferredVoice;

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => {
      setIsSpeaking(false);
      // Auto-start listening after speaking
      startListening();
    };
    
    window.speechSynthesis.speak(utterance);
  }, [voiceEnabled]);

  // Speech-to-Text using Web Speech API
  const startListening = useCallback(() => {
    if (!voiceEnabled) return;
    
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
    if (!SpeechRecognition) {
      console.warn("Speech recognition not supported");
      return;
    }

    const recognition = new SpeechRecognition();
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.lang = "en-US";

    recognition.onstart = () => setIsListening(true);
    
    recognition.onresult = (event: any) => {
      let finalTranscript = "";
      for (let i = event.resultIndex; i < event.results.length; i++) {
        const transcript = event.results[i][0].transcript;
        if (event.results[i].isFinal) {
          finalTranscript += transcript;
        }
      }
      if (finalTranscript) {
        setAnswer((prev) => prev + " " + finalTranscript);
      }
    };

    recognition.onerror = (event: any) => {
      console.error("Speech recognition error:", event.error);
      setIsListening(false);
    };

    recognition.onend = () => setIsListening(false);

    recognitionRef.current = recognition;
    recognition.start();
  }, [voiceEnabled]);

  const stopListening = useCallback(() => {
    if (recognitionRef.current) {
      recognitionRef.current.stop();
      recognitionRef.current = null;
    }
    setIsListening(false);
  }, []);

  // Enable voice mode
  const enableVoice = useCallback(() => {
    setVoiceEnabled(true);
    // Speak the current question
    if (currentQuestion) {
      setTimeout(() => {
        const utterance = new SpeechSynthesisUtterance(currentQuestion.question);
        utterance.rate = 0.95;
        utterance.onstart = () => setIsSpeaking(true);
        utterance.onend = () => {
          setIsSpeaking(false);
          // Start listening after speaking
          const SR = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;
          if (SR) {
            const recognition = new SR();
            recognition.continuous = true;
            recognition.interimResults = true;
            recognition.lang = "en-US";
            recognition.onstart = () => setIsListening(true);
            recognition.onresult = (event: any) => {
              let finalTranscript = "";
              for (let i = event.resultIndex; i < event.results.length; i++) {
                if (event.results[i].isFinal) {
                  finalTranscript += event.results[i][0].transcript;
                }
              }
              if (finalTranscript) {
                setAnswer((prev) => (prev + " " + finalTranscript).trim());
              }
            };
            recognition.onerror = () => setIsListening(false);
            recognition.onend = () => setIsListening(false);
            recognitionRef.current = recognition;
            recognition.start();
          }
        };
        window.speechSynthesis.speak(utterance);
      }, 300);
    }
  }, [currentQuestion]);

  // Speak new questions when they arrive
  useEffect(() => {
    if (voiceEnabled && currentQuestion) {
      stopListening();
      setTimeout(() => speakQuestion(currentQuestion.question), 500);
    }
  }, [currentQuestion, voiceEnabled]);

  const submitMutation = useMutation({
    mutationFn: () =>
      api.submitAnswer(interviewId, currentQuestion!.question_id, answer.trim(), 0),
    onSuccess: (data) => {
      stopListening();
      setTranscript((prev) => [...prev, { role: "candidate", text: answer.trim() }]);
      setAnswer("");
      nextQuestionMutation.mutate();
    },
  });

  const nextQuestionMutation = useMutation({
    mutationFn: () => api.getNextQuestion(interviewId),
    onSuccess: (data) => {
      if (data.is_complete) {
        setIsComplete(true);
      } else {
        setCurrentQuestion(data.question);
        setProgress(data.progress || 0);
        setCurrentIndex(data.current_index || 0);
        if (data.question) {
          setTranscript((prev) => [
            ...prev,
            { role: "interviewer", text: data.question.question },
          ]);
        }
      }
    },
  });

  const completeMutation = useMutation({
    mutationFn: () => api.completeInterview(interviewId),
    onSuccess: () => router.push(`/interviews/${interviewId}/report`),
  });

  const handleSubmit = () => {
    if (answer.trim() && currentQuestion) {
      stopListening();
      submitMutation.mutate();
    }
  };

  return (
    <div className="min-h-screen bg-gray-900 text-white flex flex-col">
      {/* Header */}
      <header className="border-b border-gray-800 px-6 py-4">
        <div className="flex items-center justify-between max-w-5xl mx-auto">
          <div className="flex items-center gap-3">
            <BrainCircuit className="h-6 w-6 text-brand-400" />
            <span className="font-medium">AI Technical Interview</span>
          </div>
          <div className="flex items-center gap-3">
            <Badge
              className={
                voiceEnabled
                  ? "bg-green-900 text-green-300"
                  : "bg-gray-800 text-gray-400"
              }
            >
              {voiceEnabled ? "Voice Mode" : "Text Mode"}
            </Badge>
            <Badge className="bg-gray-800 text-gray-300">
              Question {currentIndex + 1} of {totalQuestions}
            </Badge>
            {currentQuestion && (
              <Badge className="bg-brand-900 text-brand-300">
                {currentQuestion.skill}
              </Badge>
            )}
          </div>
        </div>
      </header>

      {/* Main Interview Area */}
      <main className="flex-1 flex flex-col max-w-5xl mx-auto w-full px-6 py-8">
        {/* Progress */}
        <div className="mb-8">
          <Progress value={progress * 100} className="h-1.5 bg-gray-800" />
          <p className="text-xs text-gray-500 mt-2">
            Interview Progress: {Math.round(progress * 100)}%
          </p>
        </div>

        <div className="flex-1 flex flex-col items-center justify-center">
          {!isComplete ? (
            <>
              {/* AI Avatar */}
              <div className="relative mb-8">
                <div
                  className={`h-24 w-24 rounded-full bg-gradient-to-br from-brand-500 to-brand-700 flex items-center justify-center ${
                    isSpeaking ? "animate-pulse" : ""
                  }`}
                >
                  {isSpeaking ? (
                    <Volume2 className="h-10 w-10 text-white" />
                  ) : (
                    <Volume2 className="h-10 w-10 text-white opacity-60" />
                  )}
                </div>
                <div className="absolute -bottom-2 left-1/2 -translate-x-1/2">
                  <Badge className={`text-xs ${
                    isSpeaking 
                      ? "bg-blue-900 text-blue-300" 
                      : isListening 
                      ? "bg-green-900 text-green-300"
                      : "bg-gray-800 text-gray-400"
                  }`}>
                    {isSpeaking ? "Speaking" : isListening ? "Listening..." : "Ready"}
                  </Badge>
                </div>
              </div>

              {/* Current Question */}
              {currentQuestion && (
                <div className="max-w-2xl text-center mb-6">
                  <p className="text-lg text-gray-200 leading-relaxed">
                    {currentQuestion.question}
                  </p>
                  <div className="mt-3 flex items-center justify-center gap-2">
                    <Badge className="bg-gray-800 text-gray-400">
                      {currentQuestion.difficulty}
                    </Badge>
                    <Badge className="bg-gray-800 text-gray-400">
                      {currentQuestion.category.replace(/_/g, " ")}
                    </Badge>
                  </div>
                </div>
              )}

              {/* Voice Control */}
              <div className="mb-6">
                {!voiceEnabled ? (
                  <Button
                    onClick={enableVoice}
                    variant="outline"
                    className="gap-2 border-green-700 text-green-400 hover:bg-green-900"
                  >
                    <Mic className="h-4 w-4" />
                    Enable Voice Mode
                  </Button>
                ) : (
                  <div className="flex items-center gap-3">
                    {isListening ? (
                      <Button
                        onClick={stopListening}
                        variant="outline"
                        className="gap-2 border-red-700 text-red-400 hover:bg-red-900"
                      >
                        <MicOff className="h-4 w-4" />
                        Stop Listening
                      </Button>
                    ) : (
                      <Button
                        onClick={startListening}
                        variant="outline"
                        className="gap-2 border-green-700 text-green-400 hover:bg-green-900"
                        disabled={isSpeaking}
                      >
                        <Mic className="h-4 w-4" />
                        Start Listening
                      </Button>
                    )}
                  </div>
                )}
              </div>

              {/* Answer Input */}
              <div className="w-full max-w-2xl">
                <textarea
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                  placeholder={
                    isListening
                      ? "Listening... speak your answer"
                      : "Type your answer here..."
                  }
                  className="w-full min-h-[120px] rounded-xl bg-gray-800 border border-gray-700 px-4 py-3 text-gray-200 placeholder-gray-500 focus:border-brand-500 focus:ring-1 focus:ring-brand-500 outline-none resize-none"
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && e.metaKey) handleSubmit();
                  }}
                />
                <div className="mt-4 flex items-center justify-between">
                  <span className="text-xs text-gray-500">
                    {isListening ? "🎙 Listening — speak your answer" : "Press Cmd+Enter to submit"}
                  </span>
                  <Button
                    onClick={handleSubmit}
                    disabled={!answer.trim() || submitMutation.isPending}
                    className="gap-2"
                  >
                    <Send className="h-4 w-4" />
                    {submitMutation.isPending ? "Evaluating..." : "Submit Answer"}
                  </Button>
                </div>
              </div>
            </>
          ) : (
            <div className="text-center">
              <div className="h-20 w-20 rounded-full bg-green-900 flex items-center justify-center mx-auto mb-6">
                <Phone className="h-8 w-8 text-green-400" />
              </div>
              <h2 className="text-2xl font-semibold text-white mb-2">
                Interview Complete
              </h2>
              <p className="text-gray-400 mb-8">
                Generating your assessment report...
              </p>
              <Button
                onClick={() => completeMutation.mutate()}
                disabled={completeMutation.isPending}
                size="lg"
              >
                {completeMutation.isPending ? "Generating Report..." : "Generate Report"}
              </Button>
            </div>
          )}
        </div>

        {/* Transcript */}
        {transcript.length > 0 && (
          <div className="mt-8 border-t border-gray-800 pt-6">
            <h3 className="text-sm font-medium text-gray-500 mb-3">Transcript</h3>
            <div className="space-y-3 max-h-48 overflow-y-auto">
              {transcript.map((entry, idx) => (
                <div key={idx} className="flex gap-3">
                  <span className={`text-xs font-medium shrink-0 w-16 ${
                    entry.role === "interviewer" ? "text-brand-400" : "text-green-400"
                  }`}>
                    {entry.role === "interviewer" ? "AI" : "You"}
                  </span>
                  <p className="text-sm text-gray-400">{entry.text}</p>
                </div>
              ))}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
