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
        <div className="max-w-7xl mx-auto px-6">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-lg shadow-sm border border-gray-200 bg-indigo-50">
                <FileText className="h-7 w-7 text-blue-600" />
              </div>
              <div>
                <h1 className="text-xl font-semibold text-blue-700">
                  Interview Results
                </h1>
                <div className="flex items-center text-xs text-gray-500">
                  <Clock className="h-3 w-3 mr-1" />
                  <span>
                    Completed {new Date(results.created_at).toLocaleString()}
                  </span>
                </div>
              </div>
            </div>
            <Button
              onClick={() => navigate(`/candidate/${user?.id}/dashboard`)}
              variant="outline"
              className="flex items-center bg-white hover:bg-gray-50 border border-gray-200 text-blue-700 shadow-sm"
            >
              <ChevronLeft className="h-4 w-4 mr-1" />
              Dashboard
            </Button>
          </div>
        </div>
      </header>

      {/* Tab Navigation */}
      <div className="sticky top-16 z-40 bg-white/80 backdrop-blur-md border-b border-indigo-100 shadow-sm">
        <div className="max-w-7xl mx-auto px-6">
          <nav className="flex space-x-1">
            <button
              onClick={() => setActiveTab("overview")}
              className={`flex items-center px-4 py-3 text-sm font-medium transition-all
                ${
                  activeTab === "overview"
                    ? "text-blue-700 border-b-2 border-blue-700"
                    : "text-gray-600 hover:text-indigo-600 hover:bg-indigo-50/50"
                }`}
            >
              <Award className="h-4 w-4 mr-2" />
              Overview
            </button>
            <button
              onClick={() => setActiveTab("details")}
              className={`flex items-center px-4 py-3 text-sm font-medium transition-all
                ${
                  activeTab === "details"
                    ? "text-blue-700 border-b-2 border-blue-700"
                    : "text-gray-600 hover:text-indigo-600 hover:bg-indigo-50/50"
                }`}
            >
              <BarChart3 className="h-4 w-4 mr-2" />
              Detailed Analysis
            </button>
          </nav>
        </div>
      </div>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 relative z-10">
        {activeTab === "overview" && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="space-y-8"
          >
            {/* Overall Score Card */}
            <div className="bg-gradient-to-r from-blue-600 to-indigo-700 rounded-2xl shadow-xl p-6 text-white">
              <div className="flex flex-col md:flex-row items-center justify-between">
                <div>
                  <h2 className="text-xl font-bold flex items-center">
                    <Star className="h-6 w-6 mr-2" fill="white" />
                    Final Score
                  </h2>
                  <p className="text-blue-100 mt-2">
                    Your overall performance score
                  </p>
                </div>
                <div className="mt-4 md:mt-0 text-center">
                  <div className="text-5xl font-bold">
                    {pct(results.final_combined_score)}%
                  </div>
                  <div
                    className={`mt-1 text-sm font-medium ${getScoreColor(
                      pct(results.final_combined_score)
                    )}`}
                  >
                    {getScoreLabel(pct(results.final_combined_score))}
                  </div>
                </div>
              </div>
            </div>

            {/* Stat cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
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
            </div>

            {/* Performance Overview */}
            <div className="bg-white rounded-2xl shadow-lg border border-indigo-100 overflow-hidden">
              <div className="bg-gradient-to-r from-indigo-600 to-blue-600 px-6 py-4 border-b border-indigo-200">
                <h2 className="text-lg font-semibold text-white flex items-center">
                  <Award className="h-5 w-5 mr-2" />
                  Performance Breakdown
                </h2>
              </div>
              <div className="p-8 flex flex-col lg:flex-row items-center">
                <div className="w-full lg:w-1/2 h-80">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <defs>
                        {overviewPie.map((_, idx) => {
                          const [start, end] = getPieChartGradient(idx);
                          return (
                            <linearGradient
                              key={`gradient-${idx}`}
                              id={`gradient-${idx}`}
                              x1="0"
                              y1="0"
                              x2="0"
                              y2="1"
                            >
                              <stop
                                offset="5%"
                                stopColor={start}
                                stopOpacity={0.9}
                              />
                              <stop
                                offset="95%"
                                stopColor={end}
                                stopOpacity={0.7}
                              />
                            </linearGradient>
                          );
                        })}
                      </defs>
                      <Pie
                        data={overviewPie}
                        dataKey="value"
                        cx="50%"
                        cy="50%"
                        innerRadius={60}
                        outerRadius={80}
                        paddingAngle={2}
                        label={({ name, percent }) =>
                          `${name}: ${(percent * 100).toFixed(0)}%`
                        }
                        labelLine={false}
                      >
                        {overviewPie.map((entry, index) => (
                          <Cell
                            key={`cell-${index}`}
                            fill={`url(#gradient-${index})`}
                          />
                        ))}
                      </Pie>
                      <Tooltip
                        formatter={(value) => [`${value}%`, "Score"]}
                        contentStyle={{
                          borderRadius: "8px",
                          border: "1px solid #e5e7eb",
                        }}
                      />
                      <Legend
                        verticalAlign="bottom"
                        formatter={(value) => (
                          <span className="text-gray-700">{value}</span>
                        )}
                      />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div className="w-full lg:w-1/2 mt-8 lg:mt-0 lg:pl-8">
                  <h3 className="text-xl font-bold text-gray-800 mb-4">
                    Performance Insights
                  </h3>

                  <div className="space-y-4">
                    <div>
                      <div className="flex justify-between mb-1">
                        <span className="text-sm font-medium text-gray-700">
                          Content Quality
                        </span>
                        <span
                          className={`text-sm font-bold ${getScoreColor(
                            pct(results.avg_content_score)
                          )}`}
                        >
                          {pct(results.avg_content_score)}%
                        </span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2.5">
                        <div
                          className="h-2.5 rounded-full bg-indigo-600"
                          style={{
                            width: `${pct(results.avg_content_score)}%`,
                          }}
                        ></div>
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between mb-1">
                        <span className="text-sm font-medium text-gray-700">
                          Voice Clarity
                        </span>
                        <span
                          className={`text-sm font-bold ${getScoreColor(
                            pct(results.avg_voice_score)
                          )}`}
                        >
                          {pct(results.avg_voice_score)}%
                        </span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2.5">
                        <div
                          className="h-2.5 rounded-full bg-emerald-500"
                          style={{ width: `${pct(results.avg_voice_score)}%` }}
                        ></div>
                      </div>
                    </div>

                    <div>
                      <div className="flex justify-between mb-1">
                        <span className="text-sm font-medium text-gray-700">
                          Facial Engagement
                        </span>
                        <span
                          className={`text-sm font-bold ${getScoreColor(
                            pct(results.avg_facial_score)
                          )}`}
                        >
                          {pct(results.avg_facial_score)}%
                        </span>
                      </div>
                      <div className="w-full bg-gray-200 rounded-full h-2.5">
                        <div
                          className="h-2.5 rounded-full bg-amber-500"
                          style={{ width: `${pct(results.avg_facial_score)}%` }}
                        ></div>
                      </div>
                    </div>
                  </div>

                  <div className="mt-6 p-4 bg-blue-50 rounded-lg border border-blue-100">
                    <div className="flex">
                      <CheckCircle className="h-5 w-5 text-blue-600 flex-shrink-0 mt-0.5 mr-2" />
                      <p className="text-blue-700 text-sm">
                        <span className="font-medium">Recommendation:</span>{" "}
                        Focus on improving your facial expressions and
                        maintaining consistent eye contact for better
                        engagement.
                      </p>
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
            <div className="bg-gradient-to-br from-white to-gray-50/50 p-8 rounded-3xl shadow-2xl border border-gray-100 backdrop-blur-sm">
              <div className="flex items-center justify-between mb-8">
                <div className="flex items-center">
                  <div className="p-3 bg-gradient-to-br from-indigo-500 to-purple-600 rounded-2xl shadow-lg mr-4">
                    <BarChart3 className="h-8 w-8 text-white" />
                  </div>
                  <div>
                    <h2 className="text-3xl font-bold text-gray-800">
                      Question Analysis
                    </h2>
                    <p className="text-gray-600 mt-1">
                      Performance breakdown across all interview questions
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-3">
                  <div className="bg-gradient-to-r from-indigo-500 to-purple-600 text-white px-4 py-2 rounded-full text-sm font-medium shadow-lg">
                    {results.question_results.length} Questions
                  </div>
                  <div className="bg-white/80 backdrop-blur-sm px-4 py-2 rounded-full text-sm font-medium text-gray-700 border border-gray-200 shadow-sm">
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
              </div>

              {/* Legend with enhanced styling */}
              <div className="flex justify-center mb-8">
                <div className="flex items-center gap-8 bg-white/70 backdrop-blur-sm px-6 py-3 rounded-2xl border border-gray-200 shadow-sm">
                  <div className="flex items-center gap-2">
                    <div className="w-4 h-4 rounded-full bg-gradient-to-r from-indigo-500 to-purple-600 shadow-sm"></div>
                    <span className="text-sm font-medium text-gray-700">
                      Content Score
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-4 h-4 rounded-full bg-gradient-to-r from-emerald-500 to-teal-600 shadow-sm"></div>
                    <span className="text-sm font-medium text-gray-700">
                      Voice Score
                    </span>
                  </div>
                  <div className="flex items-center gap-2">
                    <div className="w-4 h-4 rounded-full bg-gradient-to-r from-rose-500 to-orange-500 shadow-sm"></div>
                    <span className="text-sm font-medium text-gray-700">
                      Facial Score
                    </span>
                  </div>
                </div>
              </div>

              <div className="h-[450px] bg-white/40 backdrop-blur-sm rounded-2xl p-6 border border-gray-200/50">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={chartData}
                    margin={{ top: 20, right: 30, left: 20, bottom: 60 }}
                    barCategoryGap="20%"
                  >
                    <defs>
                      {/* Enhanced gradients for each bar type */}
                      <linearGradient
                        id="contentGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop offset="0%" stopColor="#6366F1" stopOpacity={1} />
                        <stop
                          offset="50%"
                          stopColor="#8B5CF6"
                          stopOpacity={0.9}
                        />
                        <stop
                          offset="100%"
                          stopColor="#A855F7"
                          stopOpacity={0.8}
                        />
                      </linearGradient>

                      <linearGradient
                        id="voiceGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop offset="0%" stopColor="#10B981" stopOpacity={1} />
                        <stop
                          offset="50%"
                          stopColor="#059669"
                          stopOpacity={0.9}
                        />
                        <stop
                          offset="100%"
                          stopColor="#047857"
                          stopOpacity={0.8}
                        />
                      </linearGradient>

                      <linearGradient
                        id="facialGradient"
                        x1="0"
                        y1="0"
                        x2="0"
                        y2="1"
                      >
                        <stop offset="0%" stopColor="#F59E0B" stopOpacity={1} />
                        <stop
                          offset="50%"
                          stopColor="#EF4444"
                          stopOpacity={0.9}
                        />
                        <stop
                          offset="100%"
                          stopColor="#DC2626"
                          stopOpacity={0.8}
                        />
                      </linearGradient>

                      {/* Glow effects */}
                      <filter id="glow">
                        <feGaussianBlur stdDeviation="3" result="coloredBlur" />
                        <feMerge>
                          <feMergeNode in="coloredBlur" />
                          <feMergeNode in="SourceGraphic" />
                        </feMerge>
                      </filter>
                    </defs>

                    <CartesianGrid
                      strokeDasharray="4 4"
                      vertical={false}
                      stroke="#E5E7EB"
                      opacity={0.6}
                      strokeWidth={1}
                    />

                    <XAxis
                      dataKey="question"
                      tick={{
                        fill: "#6B7280",
                        fontSize: 13,
                        fontWeight: 500,
                      }}
                      axisLine={{
                        stroke: "#D1D5DB",
                        strokeWidth: 1,
                      }}
                      tickLine={{
                        stroke: "#D1D5DB",
                        strokeWidth: 1,
                      }}
                      interval={0}
                      height={60}
                    />

                    <YAxis
                      domain={[0, 100]}
                      tickFormatter={(v) => `${v}%`}
                      tick={{
                        fill: "#6B7280",
                        fontSize: 13,
                        fontWeight: 500,
                      }}
                      axisLine={{
                        stroke: "#D1D5DB",
                        strokeWidth: 1,
                      }}
                      tickLine={{
                        stroke: "#D1D5DB",
                        strokeWidth: 1,
                      }}
                      width={50}
                    />

                    <Tooltip content={<CustomTooltip />} />

                    <Bar
                      dataKey="content"
                      fill="url(#contentGradient)"
                      name="Content"
                      barSize={32}
                      radius={[8, 8, 0, 0]}
                      filter="url(#glow)"
                    />
                    <Bar
                      dataKey="voice"
                      fill="url(#voiceGradient)"
                      name="Voice"
                      barSize={32}
                      radius={[8, 8, 0, 0]}
                      filter="url(#glow)"
                    />
                    <Bar
                      dataKey="facial"
                      fill="url(#facialGradient)"
                      name="Facial"
                      barSize={32}
                      radius={[8, 8, 0, 0]}
                      filter="url(#glow)"
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              {/* Performance summary below chart */}
              <div className="mt-6 grid grid-cols-1 md:grid-cols-3 gap-4">
                <div className="bg-gradient-to-br from-indigo-50 to-purple-50 p-4 rounded-xl border border-indigo-100">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center">
                      <BookOpen className="h-5 w-5 text-indigo-600 mr-2" />
                      <span className="font-medium text-gray-700">
                        Content Avg
                      </span>
                    </div>
                    <span className="text-lg font-bold text-indigo-600">
                      {pct(results.avg_content_score)}%
                    </span>
                  </div>
                </div>

                <div className="bg-gradient-to-br from-emerald-50 to-teal-50 p-4 rounded-xl border border-emerald-100">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center">
                      <Mic className="h-5 w-5 text-emerald-600 mr-2" />
                      <span className="font-medium text-gray-700">
                        Voice Avg
                      </span>
                    </div>
                    <span className="text-lg font-bold text-emerald-600">
                      {pct(results.avg_voice_score)}%
                    </span>
                  </div>
                </div>

                <div className="bg-gradient-to-br from-rose-50 to-orange-50 p-4 rounded-xl border border-rose-100">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center">
                      <Video className="h-5 w-5 text-rose-600 mr-2" />
                      <span className="font-medium text-gray-700">
                        Facial Avg
                      </span>
                    </div>
                    <span className="text-lg font-bold text-rose-600">
                      {pct(results.avg_facial_score)}%
                    </span>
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
        <div className="bg-white p-8 rounded-2xl shadow-xl border border-indigo-100 mt-8">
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
        </div>
      </main>
    </div>
  );
}

export default InterviewProgress;
