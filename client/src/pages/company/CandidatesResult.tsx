import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import {
  User,
  Search,
  Filter,
  Download,
  ArrowLeft,
  Star,
  Award,
  CheckCircle,
  XCircle,
  ChevronDown,
  ChevronUp,
  BarChart3,
  FileText,
  Briefcase,
  UserCheck,
  Clock,
  SlidersHorizontal,
  Trophy,
  TrendingUp,
  Calendar,
  Zap,
  Loader2,
} from "lucide-react";
import { DashboardLayout } from "../../components/layout/DashboardLayout";
import { Card } from "../../components/ui/Card";
import { Button } from "../../components/ui/Button";
import { useNavigate } from "react-router-dom";
import { useAuthStore } from "../../store/authStore";
import api from "../../api";
import { Job } from "../../types";

import toast from "react-hot-toast";
// Animation variants
const fadeInUp = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0 },
};

const sectionVariants = {
  hidden: { opacity: 0, y: 20 },
  visible: { opacity: 1, y: 0, transition: { duration: 0.6 } },
};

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
  user_name: string;
  final_combined_score: number;
  avg_content_score: number;
  avg_voice_score: number;
  avg_facial_score: number;
  question_results: QuestionResult[];
  created_at: string;
}

const ScoreBadge = ({ score }: { score: string }) => {
  // Convert score to number and determine badge color
  const scoreNum = parseInt(score);
  let badgeClass = "";

  if (scoreNum >= 90) {
    badgeClass = "bg-green-100 text-green-800";
  } else if (scoreNum >= 75) {
    badgeClass = "bg-blue-100 text-blue-800";
  } else if (scoreNum >= 60) {
    badgeClass = "bg-yellow-100 text-yellow-800";
  } else {
    badgeClass = "bg-red-100 text-red-800";
  }

  return (
    <span
      className={`inline-flex items-center px-3 py-1 rounded-full text-sm font-medium ${badgeClass}`}
    >
      {score}
    </span>
  );
};

export function CandidatesResult() {
  const user = useAuthStore((state) => state.user);
  const [searchTerm, setSearchTerm] = useState("");
  const [filterScore, setFilterScore] = useState("all");
  const [filterPosition, setFilterPosition] = useState("all");
  const [sortBy, setSortBy] = useState("score");
  const [sortDirection, setSortDirection] = useState("desc");
  const [expandedCandidate, setExpandedCandidate] = useState<string | null>(
    null
  );
  const [jobs, setJobs] = useState<Job[]>([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();
  const [results, setResults] = useState<InterviewResult[]>([]);
  const [error, setError] = useState("");

  // 1) derive your stats from the real data
  const totalCandidates = results.length;
  const topScore =
    results.length > 0
      ? Math.max(...results.map((r) => r.final_combined_score))
      : 0;

  useEffect(() => {
    const fetchCompanyJobs = async () => {
      try {
        const response = await api.get(`/jobs/company/${user?.id}`);
        const responseData = response.data.results || response.data;
        setJobs(responseData);
      } catch (error) {
        console.error("Error fetching company jobs:", error);
        toast.error("Failed to load job postings");
      } finally {
        setLoading(false);
      }
    };

    fetchCompanyJobs();
  }, [user?.id]);

  useEffect(() => {
    (async () => {
      try {
        if (!user || !user.id) {
          setError("User not found. Please log in again.");
          setLoading(false);
          return;
        }
        const res = await api.get<InterviewResult[]>(
          `/interviews/company/${user.id}/results/`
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
  // Mock candidate results data
  const candidatesData = [
    {
      id: "1",
      name: "John Doe",
      email: "john.doe@example.com",
      position: "Senior Frontend Developer",
      score: "85%",
      strengths: ["React", "JavaScript", "TypeScript", "CSS", "Redux"],
      weaknesses: ["Testing", "Accessibility"],
      feedback:
        "Strong technical skills with deep React knowledge. Shows excellent problem-solving abilities and code organization. Needs improvement in unit testing and accessibility practices.",
      interview_date: "2025-04-28",
      status: "Shortlisted",
      photo: "/api/placeholder/80/80",
      skills_scores: {
        Technical: 88,
        Communication: 82,
        "Problem Solving": 90,
        "Team Collaboration": 78,
      },
      interviewer_notes:
        "Candidate demonstrated strong problem-solving skills during the technical assessment. Code quality was excellent with proper architecture considerations.",
    },
  ];

  const [candidates, setCandidates] = useState(candidatesData);

  // Simulating API loading
  useEffect(() => {
    const timer = setTimeout(() => {
      setCandidates(candidatesData);
      setLoading(false);
    }, 800);

    return () => clearTimeout(timer);
  }, []);

  // Filter and sort candidates
  useEffect(() => {
    let filteredResults = [...candidatesData];

    // Apply search filter
    if (searchTerm) {
      filteredResults = filteredResults.filter(
        (candidate) =>
          candidate.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
          candidate.position.toLowerCase().includes(searchTerm.toLowerCase()) ||
          candidate.email.toLowerCase().includes(searchTerm.toLowerCase())
      );
    }

    // Apply score filter
    if (filterScore !== "all") {
      filteredResults = filteredResults.filter((candidate) => {
        const score = parseInt(candidate.score);
        if (filterScore === "90+") return score >= 90;
        if (filterScore === "80-89") return score >= 80 && score < 90;
        if (filterScore === "70-79") return score >= 70 && score < 80;
        if (filterScore === "<70") return score < 70;
        return true;
      });
    }

    // Apply position filter
    if (filterPosition !== "all") {
      filteredResults = filteredResults.filter(
        (candidate) => candidate.position === filterPosition
      );
    }

    // Apply sorting
    filteredResults.sort((a, b) => {
      let comparison = 0;

      if (sortBy === "score") {
        comparison = parseInt(a.score) - parseInt(b.score);
      } else if (sortBy === "name") {
        comparison = a.name.localeCompare(b.name);
      } else if (sortBy === "date") {
        comparison =
          new Date(a.interview_date).getTime() -
          new Date(b.interview_date).getTime();
      }

      return sortDirection === "asc" ? comparison : -comparison;
    });

    setCandidates(filteredResults);
  }, [searchTerm, filterScore, filterPosition, sortBy, sortDirection]);

  const positions = [
    ...new Set(candidatesData.map((candidate) => candidate.position)),
  ];

  return (
    <DashboardLayout>
      {/* Header */}
      <motion.header
        initial={{ y: -20, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ type: "spring", stiffness: 120, damping: 20 }}
        className="sticky top-0 bg-white/95 backdrop-blur-md py-4 z-10 border-b border-gray-100 shadow-sm"
      >
        <div className="max-w-7xl mx-auto px-6 flex flex-col md:flex-row md:items-center md:justify-between">
          <div className="flex items-center mb-4 md:mb-0">
            <User className="w-6 h-6 mr-2 text-blue-700" />
            <h1 className="text-xl font-bold text-black">
              Candidate Assessment Results
            </h1>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <Button
              variant="outline"
              className="text-gray-500 border-gray-200 hover:bg-gray-50"
              onClick={() => navigate(`/company/${user?.id}/dashboard`)}
            >
              <ArrowLeft className="w-4 h-4 mr-2" />
              Dashboard
            </Button>
            <Button
              // onClick={() => {}}
              className="bg-blue-600 hover:bg-blue-700 text-white"
            >
              <Download className="w-4 h-4 mr-2" />
              Export Results
            </Button>
          </div>
        </div>
      </motion.header>

      <main className="py-6 px-6 bg-gray-50 min-h-screen bg-gradient-to-b from-blue-50 to-white">
        <div className="max-w-7xl mx-auto">
          {/* Stats Banner */}
          <motion.div
            variants={fadeInUp}
            initial="hidden"
            animate="visible"
            className="mb-8"
          >
            <Card className="border-none shadow-lg bg-gradient-to-r from-blue-600 to-blue-800 overflow-hidden rounded-2xl">
              <div className="p-6">
                <h2 className="text-2xl font-bold text-white mb-4">
                  Assessment Overview
                </h2>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 mt-4">
                  <div className="bg-white/10 rounded-lg p-4">
                    <div className="flex items-center">
                      <UserCheck className="w-8 h-8 text-blue-200 mr-3" />
                      <div>
                        <p className="text-white text-sm">Total Candidates</p>
                        <p className="text-2xl font-bold text-white">
                          {totalCandidates}
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="bg-white/10 rounded-lg p-4">
                    <div className="flex items-center">
                      <Award className="w-8 h-8 text-blue-200 mr-3" />
                      <div>
                        <p className="text-white text-sm">Top Score</p>
                        <p className="text-2xl font-bold text-white">
                          {topScore.toFixed(1)}/10
                        </p>
                      </div>
                    </div>
                  </div>

                  {/* <div className="bg-white/10 rounded-lg p-4">
                    <div className="flex items-center">
                      <CheckCircle className="w-8 h-8 text-blue-200 mr-3" />
                      <div>
                        <p className="text-white text-sm">Hired</p>
                        <p className="text-2xl font-bold text-white">
                          {candidatesData.filter(c => c.status === "Hired").length}
                        </p>
                      </div>
                    </div>
                  </div> */}

                  <div className="bg-white/10 rounded-lg p-4">
                    <div className="flex items-center">
                      <Briefcase className="w-8 h-8 text-blue-200 mr-3" />
                      <div>
                        <p className="text-white text-sm">Open Positions</p>
                        <p className="text-2xl font-bold text-white">
                          {jobs.length}
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </Card>
          </motion.div>

          {/* Search and Filters */}
          <motion.div
            variants={fadeInUp}
            initial="hidden"
            animate="visible"
            transition={{ delay: 0.1 }}
            className="mb-6"
          >
            <Card className="border shadow-sm p-4">
              <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
                {/* Search */}
                <div className="relative col-span-2 mt-6">
                  <Search className="w-5 h-5 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" />
                  <input
                    type="text"
                    placeholder="Search candidates by name, position or email..."
                    className="pl-10 block w-full rounded-lg border border-gray-300 p-2 focus:ring-2 focus:ring-blue-200 focus:border-blue-500"
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                  />
                </div>

                {/* Score Filter */}
                <div>
                  <div className="flex items-center mb-1">
                    <SlidersHorizontal className="w-4 h-4 text-gray-500 mr-1" />
                    <label className="text-sm text-gray-600">Score Range</label>
                  </div>
                  <label htmlFor="scoreFilter" className="sr-only">
                    Score Range
                  </label>
                  <select
                    id="scoreFilter"
                    className="block w-full rounded-lg border border-gray-300 p-2 focus:ring-2 focus:ring-blue-200 focus:border-blue-500"
                    value={filterScore}
                    onChange={(e) => setFilterScore(e.target.value)}
                  >
                    <option value="all">All Scores</option>
                    <option value="90+">90% and above</option>
                    <option value="80-89">80% - 89%</option>
                    <option value="70-79">70% - 79%</option>
                    <option value="<70">Below 70%</option>
                  </select>
                </div>

                {/* Position Filter */}
                <div>
                  <div className="flex items-center mb-1">
                    <Briefcase className="w-4 h-4 text-gray-500 mr-1" />
                    <label className="text-sm text-gray-600">Position</label>
                  </div>
                  <label htmlFor="positionFilter" className="sr-only">
                    Position
                  </label>
                  <select
                    id="positionFilter"
                    className="block w-full rounded-lg border border-gray-300 p-2 focus:ring-2 focus:ring-blue-200 focus:border-blue-500"
                    value={filterPosition}
                    onChange={(e) => setFilterPosition(e.target.value)}
                  >
                    <option value="all">All Positions</option>
                    {positions.map((position, index) => (
                      <option key={index} value={position}>
                        {position}
                      </option>
                    ))}
                  </select>
                </div>

                {/* Sort Options */}
                <div>
                  <div className="flex items-center mb-1">
                    <Filter className="w-4 h-4 text-gray-500 mr-1" />
                    <label className="text-sm text-gray-600">Sort By</label>
                  </div>
                  <div className="flex">
                    <label htmlFor="sortBy" className="sr-only">
                      Sort By
                    </label>
                    <select
                      id="sortBy"
                      className="block w-full rounded-lg border border-gray-300 p-2 focus:ring-2 focus:ring-blue-200 focus:border-blue-500"
                      value={sortBy}
                      onChange={(e) => setSortBy(e.target.value)}
                    >
                      <option value="score">Score</option>
                      <option value="name">Name</option>
                      <option value="date">Interview Date</option>
                    </select>
                  </div>
                </div>
              </div>
            </Card>
          </motion.div>

          {/* Candidates List */}
          <motion.div
            variants={sectionVariants}
            initial="hidden"
            animate="visible"
            className="space-y-4"
          >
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
                  Complete your first interview to see your performance
                  analytics and detailed feedback.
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
                              {r.user_name}
                            </h2>
                            <p className="text-slate-600 font-medium">
                              {r.job_title}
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
                            {new Date(r.created_at).toLocaleDateString(
                              "en-US",
                              {
                                month: "long",
                                day: "numeric",
                                year: "numeric",
                              }
                            )}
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
          </motion.div>
        </div>
      </main>
    </DashboardLayout>
  );
}
