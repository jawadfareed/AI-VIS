import React, { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  PieChart,
  Pie,
  Cell,
  ResponsiveContainer,
  Legend,
} from "recharts";
import {
  Loader2,
  ChevronLeft,
  Award,
  BarChart3,
  Clock,
  MessageSquare,
  Mic,
  Video,
  FileText,
  Smile,
  Star,
  CheckCircle,
  BookOpen,
} from "lucide-react";
import { Button } from "../../components/ui/Button";
import toast from "react-hot-toast";
import api from "../../api";
import { useAuthStore } from "../../store/authStore";

interface QuestionResult {
  order: number;
  question: string;
  answer: string;
  content_score: number; // 0–10
  audio_score: number; // 0–10
  video_score: number; // 0–10
}

interface InterviewResultData {
  interview_id: string;
  application_id: string;
  question_results: QuestionResult[];
  avg_content_score: number; // 0–10
  avg_voice_score: number; // 0–10
  avg_facial_score: number; // 0–10
  final_combined_score: number; // 0–10
  created_at: string;
}

const COLORS = ["#4338CA", "#8B5CF6", "#3B82F6"];

// Enhanced color palette for the bar chart
const BAR_COLORS = {
  content: {
    primary: "#6366F1",
    secondary: "#8B5CF6",
    light: "#C7D2FE",
    bg: "#F0F4FF",
  },
  voice: {
    primary: "#059669",
    secondary: "#10B981",
    light: "#A7F3D0",
    bg: "#ECFDF5",
  },
  facial: {
    primary: "#DC2626",
    secondary: "#F59E0B",
    light: "#FED7AA",
    bg: "#FEF3C7",
  },
};

export function InterviewProgress() {
  const { user } = useAuthStore();

  const { interviewId } = useParams<{ interviewId: string }>();
  const navigate = useNavigate();
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [results, setResults] = useState<InterviewResultData | null>(null);
  const [activeTab, setActiveTab] = useState<"overview" | "details">(
    "overview"
  );
  const [selectedFeedbacks, setSelectedFeedbacks] = useState<string[]>([]);
  const [isSubmittingFeedback, setIsSubmittingFeedback] = useState(false);

  useEffect(() => {
    async function fetchResult() {
      try {
        const res = await api.get<InterviewResultData>(
          `/interviews/${interviewId}/result/`,
          { withCredentials: true }
        );
        setResults(res.data);
      } catch (err: any) {
        console.error(err);
        setError(
          err.response?.data?.error || "Failed to load interview results"
        );
        toast.error("Could not fetch results");
      } finally {
        setIsLoading(false);
      }
    }
    fetchResult();
  }, [interviewId]);

  // Convert scores 0–10 into percentages
  const pct = (val: number) => Math.round(val * 10);

  const getScoreColor = (score: number) => {
    if (score >= 90) return "text-green-600";
    if (score >= 80) return "text-emerald-500";
    if (score >= 70) return "text-amber-500";
    return "text-red-500";
  };

  // Custom tooltip for the bar chart
  const CustomTooltip = ({ active, payload, label }: any) => {
    if (active && payload && payload.length) {
      return (
        <div className="bg-white p-4 rounded-xl shadow-2xl border border-gray-200 backdrop-blur-sm">
          <p className="font-semibold text-gray-800 mb-2">{`Question ${label.replace(
            "Q",
            ""
          )}`}</p>
          <div className="space-y-2">
            {payload.map((entry: any, index: number) => (
              <div
                key={index}
                className="flex items-center justify-between min-w-[120px]"
              >
                <div className="flex items-center">
                  <div
                    className="w-3 h-3 rounded-full mr-2"
                    style={{ backgroundColor: entry.color }}
                  />
                  <span className="text-sm font-medium text-gray-600">
                    {entry.dataKey}
                  </span>
                </div>
                <span className="text-sm font-bold text-gray-800">
                  {entry.value}%
                </span>
              </div>
            ))}
          </div>
        </div>
      );
    }
    return null;
  };

  const toggleFeedback = (feedback: string) => {
    if (selectedFeedbacks.includes(feedback)) {
      setSelectedFeedbacks(selectedFeedbacks.filter((f) => f !== feedback));
    } else {
      setSelectedFeedbacks([...selectedFeedbacks, feedback]);
    }
  };

  const handleFeedbackSubmit = async () => {
    if (selectedFeedbacks.length === 0) {
      toast.error("Please select at least one feedback option");
      return;
    }

    setIsSubmittingFeedback(true);
    try {
      await api.post(
        `/interviews/${interviewId}/feedback/`,
        { feedbacks: selectedFeedbacks },
        { withCredentials: true }
      );
      toast.success("Feedback submitted successfully!");
      setSelectedFeedbacks([]);
    } catch (err: any) {
      console.error("Feedback submission error:", err);
      toast.error(err.response?.data?.error || "Failed to submit feedback");
    } finally {
      setIsSubmittingFeedback(false);
    }
  };

  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center h-screen bg-gradient-to-br from-indigo-50 to-blue-50">
        <div className="p-8 bg-white/80 backdrop-blur-md rounded-xl shadow-lg flex flex-col items-center">
          <Loader2 className="h-12 w-12 animate-spin text-indigo-600 mb-4" />
          <p className="text-indigo-800 font-medium">
            Processing your interview results...
          </p>
          <p className="text-indigo-500 text-sm mt-2">This may take a moment</p>
        </div>
      </div>
    );
  }

  if (error || !results) {
    return (
      <div className="p-8">
        <p className="text-red-600">{error || "No data available."}</p>
        <Button onClick={() => navigate(-1)} className="mt-4">
          <ChevronLeft className="mr-2 h-4 w-4" /> Back
        </Button>
      </div>
    );
  }

  const overviewPie = [
    { name: "Content", value: pct(results.avg_content_score) },
    { name: "Voice", value: pct(results.avg_voice_score) },
    { name: "Facial", value: pct(results.avg_facial_score) },
  ];

  const chartData = results.question_results.map((qr, i) => ({
    question: `Q${i + 1}`,
    content: pct(qr.content_score),
    voice: pct(qr.audio_score),
    facial: pct(qr.video_score),
  }));

  const getPieChartGradient = (index: number) => {
    const gradients = [
      ["#4338CA", "#6366F1"],
      ["#0EA5E9", "#22D3EE"],
      ["#8B5CF6", "#A855F7"],
    ];
    return gradients[index % gradients.length];
  };

  const getScoreLabel = (score: number) => {
    if (score >= 90) return "Exceptional";
    if (score >= 80) return "Excellent";
    if (score >= 70) return "Good";
    if (score >= 60) return "Satisfactory";
    return "Needs Improvement";
  };

  const QUICK_FEEDBACK_OPTIONS = [
    "The questions were relevant",
    "Technical issues during interview",
    "Needed more time for answers",
    "Clear instructions provided",
    "Good pacing throughout",
    "Would recommend to others",
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-indigo-50 to-blue-50 relative overflow-hidden">
      {/* Background elements */}
      <div className="absolute top-0 left-0 w-full h-full pointer-events-none">
        <div className="absolute top-20 left-20 w-48 h-48 bg-purple-200 rounded-full mix-blend-multiply filter blur-3xl opacity-10 animate-float"></div>
        <div className="absolute bottom-20 right-20 w-64 h-64 bg-indigo-200 rounded-full mix-blend-multiply filter blur-3xl opacity-10 animate-float-delayed"></div>
        <div className="absolute top-1/3 right-1/4 w-56 h-56 bg-blue-200 rounded-full mix-blend-multiply filter blur-3xl opacity-10 animate-float"></div>
      </div>

      <header className="bg-white/90 backdrop-blur-md border-b border-indigo-100 sticky top-0 z-50 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="flex items-center justify-between h-14 sm:h-16">
            <div className="flex items-center gap-2 sm:gap-3 min-w-0 flex-1">
              <div className="p-1.5 sm:p-2 rounded-lg shadow-sm border border-gray-200 bg-indigo-50 flex-shrink-0">
                <FileText className="h-5 w-5 sm:h-7 sm:w-7 text-blue-600" />
              </div>
              <div className="min-w-0 flex-1">
                <h1 className="text-lg sm:text-xl font-semibold text-blue-700 truncate">
                  Interview Results
                </h1>
                <div className="flex items-center text-xs text-gray-500">
                  <Clock className="h-3 w-3 mr-1 flex-shrink-0" />
                  <span className="truncate">
                    Completed {new Date(results.created_at).toLocaleString()}
                  </span>
                </div>
              </div>
            </div>
            <Button
              onClick={() => navigate(`/candidate/${user?.id}/dashboard`)}
              variant="outline"
              className="flex items-center bg-white hover:bg-gray-50 border border-gray-200 text-blue-700 shadow-sm text-sm sm:text-base px-3 sm:px-4 py-2 flex-shrink-0"
            >
              <ChevronLeft className="h-3 w-3 sm:h-4 sm:w-4 mr-1" />
              <span className="hidden sm:inline">Dashboard</span>
            </Button>
          </div>
        </div>
      </header>

      {/* Tab Navigation */}
      <div className="sticky top-14 sm:top-16 z-40 bg-white/80 backdrop-blur-md border-b border-indigo-100 shadow-sm">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <nav className="flex space-x-1 overflow-x-auto">
            <button
              onClick={() => setActiveTab("overview")}
              className={`flex items-center px-3 sm:px-4 py-2 sm:py-3 text-xs sm:text-sm font-medium transition-all whitespace-nowrap flex-shrink-0
                ${
                  activeTab === "overview"
                    ? "text-blue-700 border-b-2 border-blue-700"
                    : "text-gray-600 hover:text-indigo-600 hover:bg-indigo-50/50"
                }`}
            >
              <Award className="h-3 w-3 sm:h-4 sm:w-4 mr-1 sm:mr-2" />
              Overview
            </button>
            <button
              onClick={() => setActiveTab("details")}
              className={`flex items-center px-3 sm:px-4 py-2 sm:py-3 text-xs sm:text-sm font-medium transition-all whitespace-nowrap flex-shrink-0
                ${
                  activeTab === "details"
                    ? "text-blue-700 border-b-2 border-blue-700"
                    : "text-gray-600 hover:text-indigo-600 hover:bg-indigo-50/50"
                }`}
            >
              <BarChart3 className="h-3 w-3 sm:h-4 sm:w-4 mr-1 sm:mr-2" />
              <span className="hidden sm:inline">Detailed Analysis</span>
              <span className="sm:hidden">Details</span>
            </button>
          </nav>
        </div>
      </div>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6 sm:py-8 relative z-10">
        {activeTab === "overview" && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-6 sm:space-y-8"
          >
            {/* Overall Score Card */}
            <div className="bg-gradient-to-r from-blue-600 to-indigo-700 rounded-2xl shadow-xl p-4 sm:p-6 text-white">
              <div className="flex flex-col sm:flex-row items-center justify-between">
                <div className="text-center sm:text-left">
                  <h2 className="text-lg sm:text-xl font-bold flex items-center justify-center sm:justify-start">
                    <Star className="h-5 w-5 sm:h-6 sm:w-6 mr-2" fill="white" />
                    Final Score
                  </h2>
                  <p className="text-blue-100 mt-2 text-sm sm:text-base">
                    Your overall performance score
                  </p>
                </div>
                <div className="mt-4 sm:mt-0 text-center">
                  <div className="text-4xl sm:text-5xl font-bold">
                    {pct(results.final_combined_score)}%
                  </div>
                  <div
                    className={`mt-1 text-xs sm:text-sm font-medium ${getScoreColor(
                      pct(results.final_combined_score)
                    )}`}
                  >
                    {getScoreLabel(pct(results.final_combined_score))}
                  </div>
                </div>
              </div>
            </div>

            {/* Stat cards */}
            {/* <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              <div className="bg-white p-6 rounded-xl shadow border border-indigo-100">
                <div className="flex items-center mb-3">
                  <BookOpen className="h-5 w-5 text-indigo-600 mr-2" />
                  <h3 className="text-lg font-semibold text-gray-800">
                    Content
                  </h3>
                </div>
                <div className="flex items-baseline">
                  <div
                    className={`text-3xl font-bold ${getScoreColor(
                      pct(results.avg_content_score)
                    )}`}
                  >
                    {pct(results.avg_content_score)}%
                  </div>
                  <div className="ml-2 text-sm text-gray-500">
                    Average Score
                  </div>
                </div>
                <p className="mt-2 text-gray-600 text-sm">
                  Quality of your answers and technical accuracy
                </p>
              </div>

              <div className="bg-white p-6 rounded-xl shadow border border-indigo-100">
                <div className="flex items-center mb-3">
                  <Mic className="h-5 w-5 text-emerald-600 mr-2" />
                  <h3 className="text-lg font-semibold text-gray-800">Voice</h3>
                </div>
                <div className="flex items-baseline">
                  <div
                    className={`text-3xl font-bold ${getScoreColor(
                      pct(results.avg_voice_score)
                    )}`}
                  >
                    {pct(results.avg_voice_score)}%
                  </div>
                  <div className="ml-2 text-sm text-gray-500">
                    Average Score
                  </div>
                </div>
                <p className="mt-2 text-gray-600 text-sm">
                  Speech clarity, tone, and articulation
                </p>
              </div>

              <div className="bg-white p-6 rounded-xl shadow border border-indigo-100">
                <div className="flex items-center mb-3">
                  <Video className="h-5 w-5 text-amber-600 mr-2" />
                  <h3 className="text-lg font-semibold text-gray-800">
                    Facial
                  </h3>
                </div>
                <div className="flex items-baseline">
                  <div
                    className={`text-3xl font-bold ${getScoreColor(
                      pct(results.avg_facial_score)
                    )}`}
                  >
                    {pct(results.avg_facial_score)}%
                  </div>
                  <div className="ml-2 text-sm text-gray-500">
                    Average Score
                  </div>
                </div>
                <p className="mt-2 text-gray-600 text-sm">
                  Eye contact, expressions, and engagement
                </p>
              </div>
            </div> */}

            <div className="relative z-10 mt-6 sm:mt-8 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-6">
              <motion.div
                className="group bg-gradient-to-br from-indigo-50 via-purple-50 to-indigo-100 p-4 sm:p-6 rounded-2xl border border-indigo-200/50 shadow-lg hover:shadow-xl transition-all duration-300 cursor-pointer"
                whileHover={{ scale: 1.02, y: -2 }}
                whileTap={{ scale: 0.98 }}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center min-w-0 flex-1">
                    <div className="p-2 sm:p-3 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl shadow-lg group-hover:scale-110 transition-transform duration-300 flex-shrink-0">
                      <BookOpen className="h-4 w-4 sm:h-6 sm:w-6 text-white" />
                    </div>
                    <div className="ml-3 sm:ml-4 min-w-0 flex-1">
                      <span className="font-bold text-gray-800 text-sm sm:text-lg block truncate">
                        Content
                      </span>
                      <p className="text-xs sm:text-sm text-gray-600 mt-1 truncate">
                        Technical Quality
                      </p>
                    </div>
                  </div>
                  <div className="text-right flex-shrink-0 ml-2">
                    <span
                      className={`text-xl sm:text-2xl font-bold ${getScoreColor(
                        pct(results.avg_content_score)
                      )}`}
                    >
                      {pct(results.avg_content_score)}%
                    </span>
                    <div className="text-xs text-gray-500 mt-1 font-medium">
                      {getScoreLabel(pct(results.avg_content_score))}
                    </div>
                  </div>
                </div>

                {/* Mini Progress Bar */}
                <div className="mt-3 sm:mt-4 w-full bg-white/60 rounded-full h-1.5 sm:h-2 shadow-inner">
                  <div
                    className="h-1.5 sm:h-2 rounded-full bg-gradient-to-r from-indigo-500 to-purple-600 shadow-sm transition-all duration-1000 ease-out"
                    style={{ width: `${pct(results.avg_content_score)}%` }}
                  ></div>
                </div>
              </motion.div>

              <motion.div
                className="group bg-gradient-to-br from-emerald-50 via-teal-50 to-emerald-100 p-4 sm:p-6 rounded-2xl border border-emerald-200/50 shadow-lg hover:shadow-xl transition-all duration-300 cursor-pointer"
                whileHover={{ scale: 1.02, y: -2 }}
                whileTap={{ scale: 0.98 }}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center min-w-0 flex-1">
                    <div className="p-2 sm:p-3 bg-gradient-to-br from-emerald-500 to-teal-600 rounded-xl shadow-lg group-hover:scale-110 transition-transform duration-300 flex-shrink-0">
                      <Mic className="h-4 w-4 sm:h-6 sm:w-6 text-white" />
                    </div>
                    <div className="ml-3 sm:ml-4 min-w-0 flex-1">
                      <span className="font-bold text-gray-800 text-sm sm:text-lg block truncate">
                        Voice
                      </span>
                      <p className="text-xs sm:text-sm text-gray-600 mt-1 truncate">
                        Speech Clarity
                      </p>
                    </div>
                  </div>
                  <div className="text-right flex-shrink-0 ml-2">
                    <span
                      className={`text-xl sm:text-2xl font-bold ${getScoreColor(
                        pct(results.avg_voice_score)
                      )}`}
                    >
                      {pct(results.avg_voice_score)}%
                    </span>
                    <div className="text-xs text-gray-500 mt-1 font-medium">
                      {getScoreLabel(pct(results.avg_voice_score))}
                    </div>
                  </div>
                </div>

                <div className="mt-3 sm:mt-4 w-full bg-white/60 rounded-full h-1.5 sm:h-2 shadow-inner">
                  <div
                    className="h-1.5 sm:h-2 rounded-full bg-gradient-to-r from-emerald-500 to-teal-600 shadow-sm transition-all duration-1000 ease-out"
                    style={{ width: `${pct(results.avg_voice_score)}%` }}
                  ></div>
                </div>
              </motion.div>

              <motion.div
                className="group bg-gradient-to-br from-rose-50 via-orange-50 to-rose-100 p-4 sm:p-6 rounded-2xl border border-rose-200/50 shadow-lg hover:shadow-xl transition-all duration-300 cursor-pointer sm:col-span-2 lg:col-span-1"
                whileHover={{ scale: 1.02, y: -2 }}
                whileTap={{ scale: 0.98 }}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center min-w-0 flex-1">
                    <div className="p-2 sm:p-3 bg-gradient-to-br from-rose-500 to-orange-500 rounded-xl shadow-lg group-hover:scale-110 transition-transform duration-300 flex-shrink-0">
                      <Video className="h-4 w-4 sm:h-6 sm:w-6 text-white" />
                    </div>
                    <div className="ml-3 sm:ml-4 min-w-0 flex-1">
                      <span className="font-bold text-gray-800 text-sm sm:text-lg block truncate">
                        Facial
                      </span>
                      <p className="text-xs sm:text-sm text-gray-600 mt-1 truncate">
                        Engagement
                      </p>
                    </div>
                  </div>
                  <div className="text-right flex-shrink-0 ml-2">
                    <span
                      className={`text-xl sm:text-2xl font-bold ${getScoreColor(
                        pct(results.avg_facial_score)
                      )}`}
                    >
                      {pct(results.avg_facial_score)}%
                    </span>
                    <div className="text-xs text-gray-500 mt-1 font-medium">
                      {getScoreLabel(pct(results.avg_facial_score))}
                    </div>
                  </div>
                </div>

                <div className="mt-3 sm:mt-4 w-full bg-white/60 rounded-full h-1.5 sm:h-2 shadow-inner">
                  <div
                    className="h-1.5 sm:h-2 rounded-full bg-gradient-to-r from-rose-500 to-orange-500 shadow-sm transition-all duration-1000 ease-out"
                    style={{ width: `${pct(results.avg_facial_score)}%` }}
                  ></div>
                </div>
              </motion.div>
            </div>
            {/* Performance Overview */}
            {/* Enhanced Performance Breakdown */}
            <div className="bg-white rounded-3xl shadow-2xl border border-indigo-100 overflow-hidden">
              <div className="bg-gradient-to-r from-indigo-600 via-purple-600 to-blue-600 px-8 py-6 border-b border-indigo-200 relative overflow-hidden">
                <div className="absolute inset-0 bg-black/10"></div>
                <div className="absolute top-0 right-0 w-32 h-32 bg-white/10 rounded-full -translate-y-16 translate-x-16"></div>
                <div className="absolute bottom-0 left-0 w-24 h-24 bg-white/5 rounded-full translate-y-12 -translate-x-12"></div>
                <div className="relative z-10">
                  <h2 className="text-2xl font-bold text-white flex items-center">
                    <div className="p-2 bg-white/20 rounded-xl mr-3 backdrop-blur-sm">
                      <Award className="h-6 w-6 text-white" />
                    </div>
                    Performance Breakdown
                  </h2>
                  <p className="text-indigo-100 mt-2 font-medium">
                    Comprehensive analysis of your interview performance across
                    all metrics
                  </p>
                </div>
              </div>

              <div className="p-8 lg:p-12">
                <div className="grid grid-cols-1 xl:grid-cols-2 gap-12 items-center">
                  {/* Enhanced Pie Chart Section */}
                  <div className="relative">
                    <div className="absolute inset-0 bg-gradient-to-br from-indigo-50 to-purple-50 rounded-3xl transform rotate-1"></div>
                    <div className="relative bg-white/80 backdrop-blur-sm rounded-3xl p-8 border border-indigo-100 shadow-lg">
                      <div className="text-center mb-6">
                        <h3 className="text-xl font-bold text-gray-800 mb-2">
                          Score Distribution
                        </h3>
                        <p className="text-gray-600 text-sm">
                          Visual breakdown of your performance metrics
                        </p>
                      </div>

                      <div className="h-80 relative">
                        <ResponsiveContainer width="100%" height="100%">
                          <PieChart>
                            <defs>
                              {overviewPie.map((_, idx) => {
                                const gradients = [
                                  {
                                    id: "contentGrad",
                                    colors: ["#4F46E5", "#7C3AED", "#9333EA"],
                                  },
                                  {
                                    id: "voiceGrad",
                                    colors: ["#059669", "#10B981", "#34D399"],
                                  },
                                  {
                                    id: "facialGrad",
                                    colors: ["#DC2626", "#F59E0B", "#FBB042"],
                                  },
                                ];
                                const grad = gradients[idx];
                                return (
                                  <linearGradient
                                    key={grad.id}
                                    id={grad.id}
                                    x1="0"
                                    y1="0"
                                    x2="1"
                                    y2="1"
                                  >
                                    <stop
                                      offset="0%"
                                      stopColor={grad.colors[0]}
                                      stopOpacity={1}
                                    />
                                    <stop
                                      offset="50%"
                                      stopColor={grad.colors[1]}
                                      stopOpacity={0.9}
                                    />
                                    <stop
                                      offset="100%"
                                      stopColor={grad.colors[2]}
                                      stopOpacity={0.8}
                                    />
                                  </linearGradient>
                                );
                              })}

                              {/* Glow effect for pie chart */}
                              <filter id="pieGlow">
                                <feGaussianBlur
                                  stdDeviation="3"
                                  result="coloredBlur"
                                />
                                <feMerge>
                                  <feMergeNode in="coloredBlur" />
                                  <feMergeNode in="SourceGraphic" />
                                </feMerge>
                              </filter>
                            </defs>

                            <Pie
                              data={overviewPie}
                              dataKey="value"
                              cx="50%"
                              cy="50%"
                              innerRadius={70}
                              outerRadius={110}
                              paddingAngle={3}
                              strokeWidth={2}
                              stroke="#ffffff"
                              filter="url(#pieGlow)"
                            >
                              {overviewPie.map((entry, index) => (
                                <Cell
                                  key={`cell-${index}`}
                                  fill={`url(#${
                                    ["contentGrad", "voiceGrad", "facialGrad"][
                                      index
                                    ]
                                  })`}
                                />
                              ))}
                            </Pie>

                            <Tooltip
                              formatter={(value, name) => [
                                <span className="font-bold text-gray-800">
                                  {value}%
                                </span>,
                                <span className="font-medium text-gray-600">
                                  {name} Score
                                </span>,
                              ]}
                              contentStyle={{
                                backgroundColor: "rgba(255, 255, 255, 0.95)",
                                borderRadius: "12px",
                                border: "1px solid #e5e7eb",
                                boxShadow:
                                  "0 10px 25px -5px rgba(0, 0, 0, 0.1)",
                                backdropFilter: "blur(10px)",
                              }}
                              labelStyle={{
                                color: "#374151",
                                fontWeight: "600",
                              }}
                            />
                          </PieChart>
                        </ResponsiveContainer>

                        {/* Center Score Display */}
                        <div className="absolute inset-0 flex items-center justify-center pointer-events-none">
                          <div className="text-center bg-white/90 backdrop-blur-sm rounded-full p-6 shadow-lg border border-indigo-100">
                            <div className="text-3xl font-bold text-gray-800">
                              {pct(results.final_combined_score)}%
                            </div>
                            <div className="text-sm font-medium text-gray-600 mt-1">
                              Overall
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Enhanced Insights Section */}
                  <div className="space-y-8">
                    <div>
                      <h3 className="text-2xl font-bold text-gray-800 mb-6 flex items-center">
                        <div className="p-2 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-xl mr-3">
                          <Star className="h-5 w-5 text-white" />
                        </div>
                        Performance Insights
                      </h3>

                      <div className="space-y-6">
                        {/* Content Score */}
                        <div className="group">
                          <div className="flex justify-between items-center mb-3">
                            <div className="flex items-center">
                              <div className="p-2 bg-indigo-100 rounded-lg mr-3 group-hover:bg-indigo-200 transition-colors">
                                <BookOpen className="h-5 w-5 text-indigo-600" />
                              </div>
                              <div>
                                <span className="text-lg font-bold text-gray-800">
                                  Content Quality
                                </span>
                                <p className="text-sm text-gray-600">
                                  Technical accuracy and depth
                                </p>
                              </div>
                            </div>
                            <div className="text-right">
                              <div
                                className={`text-2xl font-bold ${getScoreColor(
                                  pct(results.avg_content_score)
                                )}`}
                              >
                                {pct(results.avg_content_score)}%
                              </div>
                              <div className="text-sm text-gray-500">
                                {getScoreLabel(pct(results.avg_content_score))}
                              </div>
                            </div>
                          </div>
                          <div className="relative">
                            <div className="w-full bg-gradient-to-r from-gray-200 to-gray-300 rounded-full h-4 shadow-inner">
                              <div
                                className="h-4 rounded-full bg-gradient-to-r from-indigo-500 to-purple-600 shadow-lg relative overflow-hidden"
                                style={{
                                  width: `${pct(results.avg_content_score)}%`,
                                }}
                              >
                                <div className="absolute inset-0 bg-white/20 animate-pulse"></div>
                              </div>
                            </div>
                            <div
                              className="absolute -top-1 -bottom-1 bg-white/30 w-1 rounded-full shadow-lg transition-all duration-300"
                              style={{
                                left: `${pct(results.avg_content_score)}%`,
                              }}
                            ></div>
                          </div>
                        </div>

                        {/* Voice Score */}
                        <div className="group">
                          <div className="flex justify-between items-center mb-3">
                            <div className="flex items-center">
                              <div className="p-2 bg-emerald-100 rounded-lg mr-3 group-hover:bg-emerald-200 transition-colors">
                                <Mic className="h-5 w-5 text-emerald-600" />
                              </div>
                              <div>
                                <span className="text-lg font-bold text-gray-800">
                                  Voice Clarity
                                </span>
                                <p className="text-sm text-gray-600">
                                  Speech quality and articulation
                                </p>
                              </div>
                            </div>
                            <div className="text-right">
                              <div
                                className={`text-2xl font-bold ${getScoreColor(
                                  pct(results.avg_voice_score)
                                )}`}
                              >
                                {pct(results.avg_voice_score)}%
                              </div>
                              <div className="text-sm text-gray-500">
                                {getScoreLabel(pct(results.avg_voice_score))}
                              </div>
                            </div>
                          </div>
                          <div className="relative">
                            <div className="w-full bg-gradient-to-r from-gray-200 to-gray-300 rounded-full h-4 shadow-inner">
                              <div
                                className="h-4 rounded-full bg-gradient-to-r from-emerald-500 to-teal-600 shadow-lg relative overflow-hidden"
                                style={{
                                  width: `${pct(results.avg_voice_score)}%`,
                                }}
                              >
                                <div className="absolute inset-0 bg-white/20 animate-pulse"></div>
                              </div>
                            </div>
                            <div
                              className="absolute -top-1 -bottom-1 bg-white/30 w-1 rounded-full shadow-lg transition-all duration-300"
                              style={{
                                left: `${pct(results.avg_voice_score)}%`,
                              }}
                            ></div>
                          </div>
                        </div>

                        {/* Facial Score */}
                        <div className="group">
                          <div className="flex justify-between items-center mb-3">
                            <div className="flex items-center">
                              <div className="p-2 bg-amber-100 rounded-lg mr-3 group-hover:bg-amber-200 transition-colors">
                                <Video className="h-5 w-5 text-amber-600" />
                              </div>
                              <div>
                                <span className="text-lg font-bold text-gray-800">
                                  Facial Engagement
                                </span>
                                <p className="text-sm text-gray-600">
                                  Eye contact and expressions
                                </p>
                              </div>
                            </div>
                            <div className="text-right">
                              <div
                                className={`text-2xl font-bold ${getScoreColor(
                                  pct(results.avg_facial_score)
                                )}`}
                              >
                                {pct(results.avg_facial_score)}%
                              </div>
                              <div className="text-sm text-gray-500">
                                {getScoreLabel(pct(results.avg_facial_score))}
                              </div>
                            </div>
                          </div>
                          <div className="relative">
                            <div className="w-full bg-gradient-to-r from-gray-200 to-gray-300 rounded-full h-4 shadow-inner">
                              <div
                                className="h-4 rounded-full bg-gradient-to-r from-amber-500 to-orange-500 shadow-lg relative overflow-hidden"
                                style={{
                                  width: `${pct(results.avg_facial_score)}%`,
                                }}
                              >
                                <div className="absolute inset-0 bg-white/20 animate-pulse"></div>
                              </div>
                            </div>
                            <div
                              className="absolute -top-1 -bottom-1 bg-white/30 w-1 rounded-full shadow-lg transition-all duration-300"
                              style={{
                                left: `${pct(results.avg_facial_score)}%`,
                              }}
                            ></div>
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Enhanced Recommendation Cards */}
                    <div className="space-y-4">
                      <h4 className="text-lg font-bold text-gray-800 flex items-center">
                        <CheckCircle className="h-5 w-5 text-green-600 mr-2" />
                        Personalized Recommendations
                      </h4>

                      {/* Dynamic recommendations based on scores */}
                      {pct(results.avg_content_score) < 70 && (
                        <div className="p-4 bg-gradient-to-r from-blue-50 to-indigo-50 rounded-xl border border-blue-200">
                          <div className="flex items-start">
                            <div className="p-2 bg-blue-100 rounded-lg mr-3 flex-shrink-0">
                              <BookOpen className="h-5 w-5 text-blue-600" />
                            </div>
                            <div>
                              <h5 className="font-semibold text-blue-800 mb-1">
                                Improve Content Quality
                              </h5>
                              <p className="text-blue-700 text-sm">
                                Focus on providing more detailed technical
                                explanations and examples in your responses.
                              </p>
                            </div>
                          </div>
                        </div>
                      )}

                      {pct(results.avg_voice_score) < 70 && (
                        <div className="p-4 bg-gradient-to-r from-emerald-50 to-teal-50 rounded-xl border border-emerald-200">
                          <div className="flex items-start">
                            <div className="p-2 bg-emerald-100 rounded-lg mr-3 flex-shrink-0">
                              <Mic className="h-5 w-5 text-emerald-600" />
                            </div>
                            <div>
                              <h5 className="font-semibold text-emerald-800 mb-1">
                                Enhance Voice Quality
                              </h5>
                              <p className="text-emerald-700 text-sm">
                                Practice speaking clearly and at a steady pace.
                                Consider voice modulation exercises.
                              </p>
                            </div>
                          </div>
                        </div>
                      )}

                      {pct(results.avg_facial_score) < 70 && (
                        <div className="p-4 bg-gradient-to-r from-amber-50 to-orange-50 rounded-xl border border-amber-200">
                          <div className="flex items-start">
                            <div className="p-2 bg-amber-100 rounded-lg mr-3 flex-shrink-0">
                              <Video className="h-5 w-5 text-amber-600" />
                            </div>
                            <div>
                              <h5 className="font-semibold text-amber-800 mb-1">
                                Boost Facial Engagement
                              </h5>
                              <p className="text-amber-700 text-sm">
                                Maintain eye contact with the camera and use
                                natural facial expressions to show engagement.
                              </p>
                            </div>
                          </div>
                        </div>
                      )}

                      {/* Positive reinforcement for high scores */}
                      {pct(results.final_combined_score) >= 80 && (
                        <div className="p-4 bg-gradient-to-r from-green-50 to-emerald-50 rounded-xl border border-green-200">
                          <div className="flex items-start">
                            <div className="p-2 bg-green-100 rounded-lg mr-3 flex-shrink-0">
                              <Star className="h-5 w-5 text-green-600" />
                            </div>
                            <div>
                              <h5 className="font-semibold text-green-800 mb-1">
                                Excellent Performance!
                              </h5>
                              <p className="text-green-700 text-sm">
                                You demonstrated strong interview skills across
                                all areas. Keep up the great work!
                              </p>
                            </div>
                          </div>
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        )}

        {activeTab === "details" && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-8"
          >
            {/* Enhanced Question-by-Question Bar Chart */}
            {/* Enhanced Question-by-Question Bar Chart */}
            <div className="bg-gradient-to-br from-white via-indigo-50/20 to-purple-50/30 p-8 rounded-3xl shadow-2xl border border-gray-100/80 backdrop-blur-sm relative overflow-hidden">
              {/* Animated background elements */}
              <div className="absolute top-0 right-0 w-32 h-32 bg-gradient-to-br from-indigo-200/30 to-purple-200/30 rounded-full blur-2xl animate-pulse"></div>
              <div className="absolute bottom-0 left-0 w-24 h-24 bg-gradient-to-br from-blue-200/20 to-cyan-200/20 rounded-full blur-xl animate-pulse delay-700"></div>

              {/* Header Section */}
              <div className="relative z-10 flex flex-col lg:flex-row items-start lg:items-center justify-between mb-8 gap-4">
                <div className="flex items-center">
                  <div className="relative">
                    <div className="absolute inset-0 bg-gradient-to-br from-indigo-600 to-purple-700 rounded-2xl blur-sm opacity-20"></div>
                    <div className="relative p-3 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-2xl shadow-lg">
                      <BarChart3 className="h-8 w-8 text-white" />
                    </div>
                  </div>
                  <div className="ml-4">
                    <h2 className="text-3xl font-bold bg-gradient-to-r from-gray-800 to-gray-600 bg-clip-text text-transparent">
                      Question Analysis
                    </h2>
                    <p className="text-gray-600 mt-1 font-medium">
                      Performance breakdown across all interview questions
                    </p>
                  </div>
                </div>

                {/* Enhanced Statistics Cards */}
                <div className="flex flex-wrap items-center gap-3">
                  <div className="bg-gradient-to-r from-indigo-500 to-purple-600 text-white px-5 py-3 rounded-2xl text-sm font-medium shadow-lg hover:shadow-xl transition-all duration-300 border border-white/20">
                    <div className="flex items-center gap-2">
                      <div className="w-2 h-2 bg-white/80 rounded-full animate-pulse"></div>
                      {results.question_results.length} Questions
                    </div>
                  </div>

                  <div className="bg-white/90 backdrop-blur-sm px-5 py-3 rounded-2xl text-sm font-medium text-gray-700 border border-gray-200/50 shadow-lg hover:shadow-xl transition-all duration-300">
                    <div className="flex items-center gap-2">
                      <div className="w-2 h-2 bg-gradient-to-r from-indigo-500 to-purple-600 rounded-full"></div>
                      Average:{" "}
                      {Math.round(
                        (pct(results.avg_content_score) +
                          pct(results.avg_voice_score) +
                          pct(results.avg_facial_score)) /
                          3
                      )}
                      %
                    </div>
                  </div>

                  {/* Performance Indicator */}
                  <div
                    className={`px-5 py-3 rounded-2xl text-sm font-medium shadow-lg border transition-all duration-300 ${
                      Math.round(
                        (pct(results.avg_content_score) +
                          pct(results.avg_voice_score) +
                          pct(results.avg_facial_score)) /
                          3
                      ) >= 80
                        ? "bg-gradient-to-r from-green-500 to-emerald-600 text-white border-green-300"
                        : Math.round(
                            (pct(results.avg_content_score) +
                              pct(results.avg_voice_score) +
                              pct(results.avg_facial_score)) /
                              3
                          ) >= 60
                        ? "bg-gradient-to-r from-amber-500 to-orange-600 text-white border-amber-300"
                        : "bg-gradient-to-r from-red-500 to-rose-600 text-white border-red-300"
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <Star className="h-4 w-4" fill="currentColor" />
                      {Math.round(
                        (pct(results.avg_content_score) +
                          pct(results.avg_voice_score) +
                          pct(results.avg_facial_score)) /
                          3
                      ) >= 80
                        ? "Excellent"
                        : Math.round(
                            (pct(results.avg_content_score) +
                              pct(results.avg_voice_score) +
                              pct(results.avg_facial_score)) /
                              3
                          ) >= 60
                        ? "Good"
                        : "Improving"}
                    </div>
                  </div>
                </div>
              </div>

              {/* Enhanced Legend with Animations */}
              <div className="relative z-10 flex justify-center mb-8">
                <div className="flex flex-wrap items-center gap-6 bg-white/80 backdrop-blur-md px-8 py-4 rounded-3xl border border-gray-200/50 shadow-xl">
                  <motion.div
                    className="flex items-center gap-3 cursor-pointer hover:scale-105 transition-transform duration-200"
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                  >
                    <div className="relative">
                      <div className="w-5 h-5 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 shadow-lg"></div>
                      <div className="absolute inset-0 w-5 h-5 rounded-xl bg-gradient-to-br from-indigo-400 to-purple-500 animate-ping opacity-20"></div>
                    </div>
                    <span className="text-sm font-semibold text-gray-700">
                      Content Score
                    </span>
                    <div className="text-xs bg-indigo-100 text-indigo-700 px-2 py-1 rounded-full font-medium">
                      {pct(results.avg_content_score)}%
                    </div>
                  </motion.div>

                  <motion.div
                    className="flex items-center gap-3 cursor-pointer hover:scale-105 transition-transform duration-200"
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                  >
                    <div className="relative">
                      <div className="w-5 h-5 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-600 shadow-lg"></div>
                      <div className="absolute inset-0 w-5 h-5 rounded-xl bg-gradient-to-br from-emerald-400 to-teal-500 animate-ping opacity-20"></div>
                    </div>
                    <span className="text-sm font-semibold text-gray-700">
                      Voice Score
                    </span>
                    <div className="text-xs bg-emerald-100 text-emerald-700 px-2 py-1 rounded-full font-medium">
                      {pct(results.avg_voice_score)}%
                    </div>
                  </motion.div>

                  <motion.div
                    className="flex items-center gap-3 cursor-pointer hover:scale-105 transition-transform duration-200"
                    whileHover={{ scale: 1.05 }}
                    whileTap={{ scale: 0.95 }}
                  >
                    <div className="relative">
                      <div className="w-5 h-5 rounded-xl bg-gradient-to-br from-rose-500 to-orange-500 shadow-lg"></div>
                      <div className="absolute inset-0 w-5 h-5 rounded-xl bg-gradient-to-br from-rose-400 to-orange-400 animate-ping opacity-20"></div>
                    </div>
                    <span className="text-sm font-semibold text-gray-700">
                      Facial Score
                    </span>
                    <div className="text-xs bg-rose-100 text-rose-700 px-2 py-1 rounded-full font-medium">
                      {pct(results.avg_facial_score)}%
                    </div>
                  </motion.div>
                </div>
              </div>

              {/* Enhanced Chart Container */}
              <div className="relative z-10 h-[500px] bg-gradient-to-br from-white/60 via-white/40 to-indigo-50/30 backdrop-blur-md rounded-3xl p-8 border border-gray-200/30 shadow-inner">
                {/* Chart Background Grid */}
                <div className="absolute inset-0 opacity-10">
                  <div
                    className="h-full w-full"
                    style={{
                      backgroundImage:
                        "radial-gradient(circle at 1px 1px, rgba(99,102,241,0.3) 1px, transparent 0)",
                      backgroundSize: "40px 40px",
                    }}
                  ></div>
                </div>

                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={chartData}
                    margin={{ top: 30, right: 40, left: 30, bottom: 80 }}
                    barCategoryGap="25%"
                  >
                    <defs>
                      {/* Advanced gradients with multiple stops */}
                      <linearGradient
                        id="contentGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop offset="0%" stopColor="#8B5CF6" stopOpacity={1} />
                        <stop
                          offset="30%"
                          stopColor="#7C3AED"
                          stopOpacity={0.95}
                        />
                        <stop
                          offset="70%"
                          stopColor="#6366F1"
                          stopOpacity={0.9}
                        />
                        <stop
                          offset="100%"
                          stopColor="#4F46E5"
                          stopOpacity={0.85}
                        />
                      </linearGradient>

                      <linearGradient
                        id="voiceGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop offset="0%" stopColor="#34D399" stopOpacity={1} />
                        <stop
                          offset="30%"
                          stopColor="#10B981"
                          stopOpacity={0.95}
                        />
                        <stop
                          offset="70%"
                          stopColor="#059669"
                          stopOpacity={0.9}
                        />
                        <stop
                          offset="100%"
                          stopColor="#047857"
                          stopOpacity={0.85}
                        />
                      </linearGradient>

                      <linearGradient
                        id="facialGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop offset="0%" stopColor="#FB923C" stopOpacity={1} />
                        <stop
                          offset="30%"
                          stopColor="#F59E0B"
                          stopOpacity={0.95}
                        />
                        <stop
                          offset="70%"
                          stopColor="#EF4444"
                          stopOpacity={0.9}
                        />
                        <stop
                          offset="100%"
                          stopColor="#DC2626"
                          stopOpacity={0.85}
                        />
                      </linearGradient>

                      {/* Enhanced glow effects */}
                      <filter
                        id="enhancedGlow"
                        x="-50%"
                        y="-50%"
                        width="200%"
                        height="200%"
                      >
                        <feGaussianBlur stdDeviation="4" result="coloredBlur" />
                        <feMerge>
                          <feMergeNode in="coloredBlur" />
                          <feMergeNode in="SourceGraphic" />
                        </feMerge>
                      </filter>

                      {/* Shimmer effect */}
                      <linearGradient
                        id="shimmer"
                        x1="0%"
                        y1="0%"
                        x2="100%"
                        y2="0%"
                      >
                        <stop offset="0%" stopColor="rgba(255,255,255,0)" />
                        <stop offset="50%" stopColor="rgba(255,255,255,0.4)" />
                        <stop offset="100%" stopColor="rgba(255,255,255,0)" />
                        <animateTransform
                          attributeName="gradientTransform"
                          type="translate"
                          values="-100 0;100 0;-100 0"
                          dur="3s"
                          repeatCount="indefinite"
                        />
                      </linearGradient>
                    </defs>

                    {/* Enhanced Grid */}
                    <CartesianGrid
                      strokeDasharray="3 3"
                      vertical={false}
                      stroke="url(#shimmer)"
                      opacity={0.3}
                      strokeWidth={1.5}
                    />

                    {/* Enhanced Axes */}
                    <XAxis
                      dataKey="question"
                      tick={{
                        fill: "#4B5563",
                        fontSize: 14,
                        fontWeight: 600,
                      }}
                      axisLine={{
                        stroke: "#9CA3AF",
                        strokeWidth: 2,
                      }}
                      tickLine={{
                        stroke: "#9CA3AF",
                        strokeWidth: 2,
                      }}
                      interval={0}
                      height={80}
                      angle={0}
                    />

                    <YAxis
                      domain={[0, 100]}
                      tickFormatter={(v) => `${v}%`}
                      tick={{
                        fill: "#4B5563",
                        fontSize: 14,
                        fontWeight: 600,
                      }}
                      axisLine={{
                        stroke: "#9CA3AF",
                        strokeWidth: 2,
                      }}
                      tickLine={{
                        stroke: "#9CA3AF",
                        strokeWidth: 2,
                      }}
                      width={60}
                    />

                    {/* Enhanced Custom Tooltip */}
                    <Tooltip
                      content={({ active, payload, label }) => {
                        if (active && payload && payload.length) {
                          return (
                            <div className="bg-white/95 backdrop-blur-lg p-6 rounded-2xl shadow-2xl border border-gray-200/50 min-w-[180px]">
                              <div className="text-center mb-4">
                                <p className="font-bold text-gray-800 text-lg">{`Question ${label.replace(
                                  "Q",
                                  ""
                                )}`}</p>
                                <div className="w-full h-0.5 bg-gradient-to-r from-indigo-500 to-purple-600 mt-2 rounded-full"></div>
                              </div>
                              <div className="space-y-3">
                                {payload.map((entry, index) => (
                                  <div
                                    key={index}
                                    className="flex items-center justify-between"
                                  >
                                    <div className="flex items-center">
                                      <div
                                        className="w-4 h-4 rounded-lg mr-3 shadow-sm"
                                        style={{ backgroundColor: entry.color }}
                                      />
                                      <span className="text-sm font-semibold text-gray-700 capitalize">
                                        {entry.dataKey}
                                      </span>
                                    </div>
                                    <div className="flex items-center">
                                      <span className="text-lg font-bold text-gray-800 mr-1">
                                        {entry.value}%
                                      </span>
                                      <div
                                        className={`w-2 h-2 rounded-full ${
                                          entry.value >= 80
                                            ? "bg-green-500"
                                            : entry.value >= 60
                                            ? "bg-yellow-500"
                                            : "bg-red-500"
                                        }`}
                                      ></div>
                                    </div>
                                  </div>
                                ))}
                              </div>
                              <div className="mt-4 pt-3 border-t border-gray-200">
                                <div className="flex justify-between items-center">
                                  <span className="text-sm font-medium text-gray-600">
                                    Average:
                                  </span>
                                  <span className="text-sm font-bold text-gray-800">
                                    {Math.round(
                                      payload.reduce(
                                        (sum, item) => sum + item.value,
                                        0
                                      ) / payload.length
                                    )}
                                    %
                                  </span>
                                </div>
                              </div>
                            </div>
                          );
                        }
                        return null;
                      }}
                    />

                    {/* Enhanced Bars with Animations */}
                    <Bar
                      dataKey="content"
                      fill="url(#contentGradient)"
                      name="Content"
                      barSize={36}
                      radius={[12, 12, 4, 4]}
                      filter="url(#enhancedGlow)"
                    >
                      {chartData.map((entry, index) => (
                        <Cell
                          key={`content-${index}`}
                          fill="url(#contentGradient)"
                        />
                      ))}
                    </Bar>

                    <Bar
                      dataKey="voice"
                      fill="url(#voiceGradient)"
                      name="Voice"
                      barSize={36}
                      radius={[12, 12, 4, 4]}
                      filter="url(#enhancedGlow)"
                    >
                      {chartData.map((entry, index) => (
                        <Cell
                          key={`voice-${index}`}
                          fill="url(#voiceGradient)"
                        />
                      ))}
                    </Bar>

                    <Bar
                      dataKey="facial"
                      fill="url(#facialGradient)"
                      name="Facial"
                      barSize={36}
                      radius={[12, 12, 4, 4]}
                      filter="url(#enhancedGlow)"
                    >
                      {chartData.map((entry, index) => (
                        <Cell
                          key={`facial-${index}`}
                          fill="url(#facialGradient)"
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Enhanced Performance Summary Cards */}

              {/* Additional Insights Section */}
              <div className="relative z-10 mt-8 bg-gradient-to-br from-gray-50 to-white p-6 rounded-2xl border border-gray-200/50 shadow-lg">
                <h3 className="text-lg font-bold text-gray-800 mb-4 flex items-center">
                  <div className="p-2 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-lg mr-3">
                    <BarChart3 className="h-5 w-5 text-white" />
                  </div>
                  Performance Insights
                </h3>

                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                  <div className="text-center p-4 bg-white rounded-xl border border-gray-100 shadow-sm">
                    <div className="text-2xl font-bold text-indigo-600">
                      {Math.max(
                        ...chartData.map((d) =>
                          Math.max(d.content, d.voice, d.facial)
                        )
                      )}
                      %
                    </div>
                    <div className="text-sm text-gray-600 font-medium mt-1">
                      Highest Score
                    </div>
                  </div>

                  <div className="text-center p-4 bg-white rounded-xl border border-gray-100 shadow-sm">
                    <div className="text-2xl font-bold text-emerald-600">
                      {
                        chartData.filter(
                          (d) =>
                            d.content >= 80 || d.voice >= 80 || d.facial >= 80
                        ).length
                      }
                    </div>
                    <div className="text-sm text-gray-600 font-medium mt-1">
                      Strong Answers
                    </div>
                  </div>

                  <div className="text-center p-4 bg-white rounded-xl border border-gray-100 shadow-sm">
                    <div className="text-2xl font-bold text-amber-600">
                      {Math.round(
                        chartData.reduce(
                          (sum, d) =>
                            sum +
                            Math.abs(d.content - d.voice) +
                            Math.abs(d.voice - d.facial) +
                            Math.abs(d.content - d.facial),
                          0
                        ) /
                          (chartData.length * 3)
                      )}
                      %
                    </div>
                    <div className="text-sm text-gray-600 font-medium mt-1">
                      Consistency
                    </div>
                  </div>

                  <div className="text-center p-4 bg-white rounded-xl border border-gray-100 shadow-sm">
                    <div className="text-2xl font-bold text-purple-600">
                      {chartData.findIndex(
                        (d) =>
                          Math.max(d.content, d.voice, d.facial) ===
                          Math.max(
                            ...chartData.map((item) =>
                              Math.max(item.content, item.voice, item.facial)
                            )
                          )
                      ) + 1}
                    </div>
                    <div className="text-sm text-gray-600 font-medium mt-1">
                      Best Question
                    </div>
                  </div>
                </div>
              </div>
            </div>

            {/* Question Details */}
            <div className="bg-white p-8 rounded-2xl shadow-xl border border-indigo-100">
              <h2 className="text-2xl font-bold text-gray-800 flex items-center mb-6">
                <MessageSquare className="h-6 w-6 mr-3 text-indigo-600" />
                Question Details
              </h2>

              <div className="space-y-6">
                {results.question_results.map((q, index) => (
                  <motion.div
                    key={index}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: index * 0.1 }}
                    className="p-6 bg-white border border-gray-200 rounded-xl hover:shadow-md transition-all"
                  >
                    <div className="flex items-start">
                      <div className="bg-indigo-100 text-indigo-800 font-bold rounded-lg w-10 h-10 flex items-center justify-center mr-4 flex-shrink-0">
                        {index + 1}
                      </div>
                      <div className="flex-1">
                        <h3 className="font-semibold text-gray-800 mb-2">
                          {q.question}
                        </h3>
                        <p className="text-gray-600 mb-4">{q.answer}</p>

                        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                          <div className="p-3 bg-indigo-50 rounded-lg">
                            <div className="flex justify-between items-center mb-1">
                              <span className="text-sm font-medium text-gray-700">
                                Content
                              </span>
                              <span
                                className={`text-sm font-bold ${getScoreColor(
                                  pct(q.content_score)
                                )}`}
                              >
                                {pct(q.content_score)}%
                              </span>
                            </div>
                            <div className="w-full bg-gray-200 rounded-full h-2">
                              <div
                                className="h-2 rounded-full bg-indigo-600"
                                style={{ width: `${pct(q.content_score)}%` }}
                              ></div>
                            </div>
                          </div>

                          <div className="p-3 bg-emerald-50 rounded-lg">
                            <div className="flex justify-between items-center mb-1">
                              <span className="text-sm font-medium text-gray-700">
                                Voice
                              </span>
                              <span
                                className={`text-sm font-bold ${getScoreColor(
                                  pct(q.audio_score)
                                )}`}
                              >
                                {pct(q.audio_score)}%
                              </span>
                            </div>
                            <div className="w-full bg-gray-200 rounded-full h-2">
                              <div
                                className="h-2 rounded-full bg-emerald-500"
                                style={{ width: `${pct(q.audio_score)}%` }}
                              ></div>
                            </div>
                          </div>

                          <div className="p-3 bg-amber-50 rounded-lg">
                            <div className="flex justify-between items-center mb-1">
                              <span className="text-sm font-medium text-gray-700">
                                Facial
                              </span>
                              <span
                                className={`text-sm font-bold ${getScoreColor(
                                  pct(q.video_score)
                                )}`}
                              >
                                {pct(q.video_score)}%
                              </span>
                            </div>
                            <div className="w-full bg-gray-200 rounded-full h-2">
                              <div
                                className="h-2 rounded-full bg-amber-500"
                                style={{ width: `${pct(q.video_score)}%` }}
                              ></div>
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>
                  </motion.div>
                ))}
              </div>
            </div>
          </motion.div>
        )}

        {/* Feedback Section */}
        {/* <div className="bg-white p-8 rounded-2xl shadow-xl border border-indigo-100 mt-8">
          <h2 className="text-2xl font-bold text-gray-800 flex items-center mb-6">
            <Smile className="h-6 w-6 mr-3 text-indigo-600" />
            Share Your Feedback
          </h2>

          <div className="bg-indigo-50 p-6 rounded-2xl border border-indigo-100 mb-6">
            <p className="text-indigo-700">
              We value your experience! Let us know how we can improve our
              interview process.
            </p>
            <div className="mt-4 flex gap-2 flex-wrap">
              {QUICK_FEEDBACK_OPTIONS.map((option, index) => (
                <button
                  key={index}
                  onClick={() => toggleFeedback(option)}
                  className={`px-4 py-2 rounded-full text-sm font-medium border transition-all
                    ${
                      selectedFeedbacks.includes(option)
                        ? "bg-indigo-100 border-indigo-300 text-indigo-700 shadow-inner"
                        : "bg-white border-indigo-200 text-indigo-700 hover:bg-indigo-50"
                    }`}
                >
                  {option}
                </button>
              ))}
            </div>
          </div>

          <div className="flex justify-end gap-4">
            <Button
              variant="outline"
              className="border-gray-300"
              onClick={() => setSelectedFeedbacks([])}
              disabled={isSubmittingFeedback}
            >
              Skip Feedback
            </Button>
            <Button
              className="bg-indigo-600 hover:bg-indigo-700"
              onClick={handleFeedbackSubmit}
              disabled={isSubmittingFeedback || selectedFeedbacks.length === 0}
            >
              {isSubmittingFeedback ? (
                <>
                  <Loader2 className="h-4 w-4 mr-2 animate-spin" />
                  Submitting...
                </>
              ) : (
                "Submit Feedback"
              )}
            </Button>
          </div>
        </div> */}
      </main>
    </div>
  );
}

export default InterviewProgress;
