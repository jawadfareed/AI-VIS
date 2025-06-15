import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import {
  Briefcase,
  Search,
  Bell,
  User,
  Zap,
  Calendar,
  Loader2,
  ChevronRight,
  Trophy,
  TrendingUp,
  Star,
  Award,
} from "lucide-react";
import { Input } from "../../components/ui/Input";
import { useNavigate } from "react-router-dom";
import api from "../../api";
import { toast } from "react-hot-toast";
import { useAuthStore } from "../../store/authStore";
import { Button } from "../../components/ui/Button";

interface QuestionResult {
  order: number;
  question: string;
  content_score: number;
  audio_score: number;
  video_score: number;
}

interface InterviewResult {
  interview_id: string;
  job_title: string;
  company_name: string;
  final_combined_score: number;
  avg_content_score: number;
  avg_voice_score: number;
  avg_facial_score: number;
  question_results: QuestionResult[];
  created_at: string;
}

export function CandidateResults() {
  const { user } = useAuthStore();
  const navigate = useNavigate();
  const [results, setResults] = useState<InterviewResult[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    if (!user) {
      navigate("/login");
      toast.error("Please login to view results");
      return;
    }
    if (user.role !== "candidate") {
      navigate("/");
      toast.error("Unauthorized access");
      return;
    }
    (async () => {
      try {
        const res = await api.get<InterviewResult[]>(
          `/interviews/candidate/${user.id}/results/`
        );
        setResults(res.data);
      } catch (err: any) {
        setError(err.response?.data?.detail || "Failed to load results");
      } finally {
        setLoading(false);
      }
    })();
  }, [user, navigate]);

  const getScoreColor = (score: number) => {
    if (score >= 8) return "text-emerald-600 bg-emerald-50";
    if (score >= 6) return "text-amber-600 bg-amber-50";
    return "text-red-500 bg-red-50";
  };

  const getScoreBadgeColor = (score: number) => {
    if (score >= 8) return "bg-gradient-to-r from-emerald-500 to-green-500";
    if (score >= 6) return "bg-gradient-to-r from-amber-500 to-orange-500";
    return "bg-gradient-to-r from-red-500 to-pink-500";
  };

  const getPerformanceIcon = (score: number) => {
    if (score >= 8) return <Trophy className="h-5 w-5 text-emerald-600" />;
    if (score >= 6) return <Star className="h-5 w-5 text-amber-600" />;
    return <TrendingUp className="h-5 w-5 text-red-500" />;
  };

  return (
    <div className="min-h-screen bg-gradient-to-b from-blue-100 via-indigo-100 to-white overflow-x-hidden">
      <motion.nav
        initial={{ y: -100 }}
        animate={{ y: 0 }}
        transition={{ type: "spring", stiffness: 120, damping: 20 }}
        className="fixed w-full bg-white/95 backdrop-blur-md py-4 z-50 shadow-md border-b border-blue-100"
      >
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex items-center justify-between h-16">
            <div
              className="flex items-center gap-2 cursor-pointer"
              onClick={() => navigate("/")}
            >
              <div className="p-2 rounded-lg">
                <Briefcase className="h-7 w-7 text-blue-600" />
              </div>
              <span className="text-xl font-bold bg-gradient-to-r from-blue-700 to-blue-500 bg-clip-text text-transparent">
                AI-VIS Jobs
              </span>
            </div>
            <div className="flex-1 max-w-2xl mx-8">
              <Input
                leftIcon={<Search className="h-5 w-5 text-gray-400" />}
                placeholder="Filter results..."
              />
            </div>
            <div className="flex items-center gap-4">
              <Button
                variant="ghost"
                className="p-2 text-gray-600 hover:text-blue-600"
              >
                <Bell className="h-5 w-5" />
              </Button>
              <Button
                variant="ghost"
                className="flex items-center p-2 text-gray-600 hover:text-blue-600"
                onClick={() => navigate(`/candidate/profile/${user?.id}`)}
              >
                <User className="h-5 w-5 sm:mr-2" />
                <span className="hidden sm:inline">Profile</span>
              </Button>
              <Button
                onClick={() => navigate(`/candidate/${user?.id}/dashboard`)}
                variant="outline"
                className="flex items-center p-2 bg-white hover:bg-gray-50 border border-gray-200 text-blue-700"
              >
                <ChevronRight className="h-4 w-4 mr-1 transform rotate-180" />
                Dashboard
              </Button>
            </div>
          </div>
        </div>
      </motion.nav>

      <main className="pt-32 pb-16 px-4">
        <div className="max-w-6xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="text-center mb-8"
          >
            <h1 className="text-4xl font-bold bg-gradient-to-r from-slate-800 via-slate-700 to-slate-600 bg-clip-text text-transparent mb-3">
              Your Interview Results
            </h1>
            <p className="text-slate-600 text-lg">
              Track your performance and celebrate your achievements
            </p>
          </motion.div>

          {loading ? (
            <div className="flex justify-center items-center h-64">
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
              >
                <Loader2 className="h-12 w-12 text-blue-600" />
              </motion.div>
            </div>
          ) : error ? (
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="bg-gradient-to-r from-red-50 to-pink-50 border border-red-200 rounded-2xl p-8 text-center shadow-lg"
            >
              <div className="w-16 h-16 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
                <Zap className="h-8 w-8 text-red-500" />
              </div>
              <p className="text-red-700 font-semibold mb-2 text-lg">
                Error loading results
              </p>
              <p className="text-red-600 mb-6">{error}</p>
              <button
                onClick={() => window.location.reload()}
                className="bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white px-6 py-3 rounded-xl font-medium transition-all duration-200 shadow-lg hover:shadow-xl"
              >
                Try Again
              </button>
            </motion.div>
          ) : results.length === 0 ? (
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              className="bg-gradient-to-r from-white to-blue-50/50 rounded-2xl shadow-lg p-12 text-center border border-blue-100"
            >
              <div className="w-20 h-20 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-6">
                <Award className="h-10 w-10 text-blue-500" />
              </div>
              <h3 className="text-xl font-semibold text-slate-800 mb-3">
                No interview results yet
              </h3>
              <p className="text-slate-600 mb-8 max-w-md mx-auto">
                Complete your first interview to see your performance analytics
                and detailed feedback.
              </p>
              <button
                onClick={() => navigate("/jobs")}
                className="bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white px-8 py-4 rounded-xl font-medium transition-all duration-200 shadow-lg hover:shadow-xl"
              >
                Browse Available Jobs
              </button>
            </motion.div>
          ) : (
            <div className="space-y-8">
              {results.map((r, index) => (
                <motion.div
                  key={r.interview_id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.5, delay: index * 0.1 }}
                  className="bg-white rounded-2xl shadow-lg hover:shadow-xl transition-all duration-300 border border-slate-200/50 overflow-hidden"
                >
                  {/* Header Section */}
                  <div className="bg-gradient-to-r from-slate-50 to-blue-50/30 p-6 border-b border-slate-100">
                    <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between">
                      <div className="flex items-start space-x-4">
                        <div className="w-12 h-12 bg-gradient-to-r from-blue-500 to-indigo-500 rounded-xl flex items-center justify-center shadow-lg">
                          <Briefcase className="h-6 w-6 text-white" />
                        </div>
                        <div>
                          <h2 className="text-xl font-bold text-slate-800 mb-1">
                            {r.job_title}
                          </h2>
                          <p className="text-slate-600 font-medium">
                            {r.company_name}
                          </p>
                        </div>
                      </div>

                      {/* Overall Score Badge */}
                      <div className="mt-4 lg:mt-0">
                        <div
                          className={`${getScoreBadgeColor(
                            r.final_combined_score
                          )} rounded-2xl p-4 text-white text-center shadow-lg`}
                        >
                          <div className="flex items-center justify-center space-x-2 mb-1">
                            <Zap className="h-5 w-5" />
                            <span className="text-sm font-medium opacity-90">
                              Overall Score
                            </span>
                          </div>
                          <div className="text-2xl font-bold">
                            {r.final_combined_score.toFixed(1)}/10
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Score Breakdown */}
                  <div className="p-6">
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                      <div
                        className={`${getScoreColor(
                          r.avg_content_score
                        )} rounded-xl p-4 text-center transition-all duration-200 hover:scale-105`}
                      >
                        <div className="flex items-center justify-center mb-2">
                          {getPerformanceIcon(r.avg_content_score)}
                          <span className="ml-2 text-sm font-semibold">
                            Content
                          </span>
                        </div>
                        <div className="text-2xl font-bold">
                          {r.avg_content_score.toFixed(1)}/10
                        </div>
                      </div>

                      <div
                        className={`${getScoreColor(
                          r.avg_voice_score
                        )} rounded-xl p-4 text-center transition-all duration-200 hover:scale-105`}
                      >
                        <div className="flex items-center justify-center mb-2">
                          {getPerformanceIcon(r.avg_voice_score)}
                          <span className="ml-2 text-sm font-semibold">
                            Audio
                          </span>
                        </div>
                        <div className="text-2xl font-bold">
                          {r.avg_voice_score.toFixed(1)}/10
                        </div>
                      </div>

                      <div
                        className={`${getScoreColor(
                          r.avg_facial_score
                        )} rounded-xl p-4 text-center transition-all duration-200 hover:scale-105`}
                      >
                        <div className="flex items-center justify-center mb-2">
                          {getPerformanceIcon(r.avg_facial_score)}
                          <span className="ml-2 text-sm font-semibold">
                            Facial
                          </span>
                        </div>
                        <div className="text-2xl font-bold">
                          {r.avg_facial_score.toFixed(1)}/10
                        </div>
                      </div>
                    </div>

                    {/* Question Breakdown */}
                    <div className="bg-slate-50/50 rounded-xl p-5">
                      <h3 className="text-lg font-semibold text-slate-800 mb-4 flex items-center">
                        <Award className="h-5 w-5 text-slate-600 mr-2" />
                        Question-by-Question Analysis
                      </h3>
                      <div className="space-y-3 max-h-48 overflow-y-auto pr-2">
                        {r.question_results.map((q) => (
                          <div
                            key={q.order}
                            className="bg-white rounded-lg p-4 border border-slate-200/50 hover:border-slate-300 transition-all duration-200"
                          >
                            <div className="flex flex-col sm:flex-row sm:items-center justify-between">
                              <div className="flex-1 mb-3 sm:mb-0">
                                <span className="inline-flex items-center justify-center w-6 h-6 bg-blue-100 text-blue-700 text-xs font-bold rounded-full mr-3">
                                  {q.order + 1}
                                </span>
                                <span className="text-sm text-slate-700 font-medium">
                                  {q.question.length > 80
                                    ? `${q.question.substring(0, 80)}...`
                                    : q.question}
                                </span>
                              </div>
                              <div className="flex space-x-3 text-sm">
                                <div
                                  className={`${getScoreColor(
                                    q.content_score
                                  )} px-3 py-1 rounded-lg font-medium`}
                                >
                                  C: {q.content_score.toFixed(1)}
                                </div>
                                <div
                                  className={`${getScoreColor(
                                    q.audio_score
                                  )} px-3 py-1 rounded-lg font-medium`}
                                >
                                  A: {q.audio_score.toFixed(1)}
                                </div>
                                <div
                                  className={`${getScoreColor(
                                    q.video_score
                                  )} px-3 py-1 rounded-lg font-medium`}
                                >
                                  V: {q.video_score.toFixed(1)}
                                </div>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>

                    {/* Footer */}
                    <div className="flex items-center justify-between mt-6 pt-4 border-t border-slate-100">
                      <div className="flex items-center text-slate-500">
                        <Calendar className="h-4 w-4 mr-2" />
                        <span className="text-sm font-medium">
                          {new Date(r.created_at).toLocaleDateString("en-US", {
                            month: "long",
                            day: "numeric",
                            year: "numeric",
                          })}
                        </span>
                      </div>
                      <div className="flex items-center space-x-2">
                        {r.final_combined_score >= 8 && (
                          <div className="flex items-center text-emerald-600 bg-emerald-50 px-3 py-1 rounded-full text-sm font-medium">
                            <Trophy className="h-4 w-4 mr-1" />
                            Excellent
                          </div>
                        )}
                        {r.final_combined_score >= 6 &&
                          r.final_combined_score < 8 && (
                            <div className="flex items-center text-amber-600 bg-amber-50 px-3 py-1 rounded-full text-sm font-medium">
                              <Star className="h-4 w-4 mr-1" />
                              Good
                            </div>
                          )}
                        {r.final_combined_score < 6 && (
                          <div className="flex items-center text-blue-600 bg-blue-50 px-3 py-1 rounded-full text-sm font-medium">
                            <TrendingUp className="h-4 w-4 mr-1" />
                            Improving
                          </div>
                        )}
                      </div>
                    </div>
                  </div>
                </motion.div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
