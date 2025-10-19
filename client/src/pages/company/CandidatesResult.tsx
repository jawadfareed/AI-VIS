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
        className="sticky top-0 bg-white/95 backdrop-blur-md py-3 sm:py-4 z-10 border-b border-gray-100 shadow-sm"
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 flex flex-col sm:flex-row sm:items-center sm:justify-between">
          <div className="flex items-center min-w-0 flex-1">
            <User className="w-5 h-5 sm:w-6 sm:h-6 lg:w-7 lg:h-7 mr-2 text-blue-700 flex-shrink-0" />
            <h1 className="text-lg sm:text-xl lg:text-2xl font-bold text-black truncate">
              Candidate Results
            </h1>
            {/* Mobile buttons - only show on mobile */}
            <div className="flex items-center gap-2 ml-auto sm:hidden">
              <Button
                variant="outline"
                className="text-gray-500 border-gray-200 hover:bg-gray-50 p-2"
                onClick={() => navigate(`/company/${user?.id}/dashboard`)}
              >
                <ArrowLeft className="w-4 h-4" />
              </Button>
              <Button
                // onClick={() => {}}
                className="bg-blue-600 hover:bg-blue-700 text-white px-3 py-2 text-sm"
              >
                <Download className="w-4 h-4 mr-1" />
                Export
              </Button>
            </div>
          </div>
          {/* Desktop buttons - only show on desktop */}
          <div className="hidden sm:flex items-center gap-2 sm:gap-3 flex-shrink-0">
            <Button
              variant="outline"
              className="text-gray-500 border-gray-200 hover:bg-gray-50 text-sm lg:text-base px-3 sm:px-4 py-2"
              onClick={() => navigate(`/company/${user?.id}/dashboard`)}
            >
              <ArrowLeft className="w-4 h-4 mr-2 flex-shrink-0" />
              Dashboard
            </Button>
            <Button
              // onClick={() => {}}
              className="bg-blue-600 hover:bg-blue-700 text-white text-sm lg:text-base px-3 sm:px-4 py-2"
            >
              <Download className="w-4 h-4 mr-2 flex-shrink-0" />
              Export Results
            </Button>
          </div>
        </div>
      </motion.header>

      <main className="py-4 sm:py-6 lg:py-8 px-4 sm:px-6 bg-gray-50 min-h-screen bg-gradient-to-b from-blue-50 to-white">
        <div className="max-w-7xl mx-auto">
          {/* Stats Banner */}
          <motion.div
            variants={fadeInUp}
            initial="hidden"
            animate="visible"
            className="mb-6 sm:mb-8"
          >
            <Card className="border-none shadow-lg bg-gradient-to-r from-blue-600 to-blue-800 overflow-hidden rounded-2xl">
              <div className="p-4 sm:p-6 lg:p-8">
                <h2 className="text-xl sm:text-2xl lg:text-3xl font-bold text-white mb-4 lg:mb-6">
                  Assessment Overview
                </h2>

                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3 sm:gap-4 lg:gap-6 mt-4 lg:mt-6">
                  <div className="bg-white/10 rounded-lg p-3 sm:p-4 lg:p-5">
                    <div className="flex items-center">
                      <UserCheck className="w-6 h-6 sm:w-8 sm:h-8 lg:w-10 lg:h-10 text-blue-200 mr-2 sm:mr-3 flex-shrink-0" />
                      <div className="min-w-0 flex-1">
                        <p className="text-white text-xs sm:text-sm lg:text-base">
                          Total Candidates
                        </p>
                        <p className="text-xl sm:text-2xl lg:text-3xl font-bold text-white">
                          {totalCandidates}
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="bg-white/10 rounded-lg p-3 sm:p-4 lg:p-5">
                    <div className="flex items-center">
                      <Award className="w-6 h-6 sm:w-8 sm:h-8 lg:w-10 lg:h-10 text-blue-200 mr-2 sm:mr-3 flex-shrink-0" />
                      <div className="min-w-0 flex-1">
                        <p className="text-white text-xs sm:text-sm lg:text-base">
                          Top Score
                        </p>
                        <p className="text-xl sm:text-2xl lg:text-3xl font-bold text-white">
                          {topScore.toFixed(1)}/10
                        </p>
                      </div>
                    </div>
                  </div>

                  <div className="bg-white/10 rounded-lg p-3 sm:p-4 lg:p-5">
                    <div className="flex items-center">
                      <Briefcase className="w-6 h-6 sm:w-8 sm:h-8 lg:w-10 lg:h-10 text-blue-200 mr-2 sm:mr-3 flex-shrink-0" />
                      <div className="min-w-0 flex-1">
                        <p className="text-white text-xs sm:text-sm lg:text-base">
                          Open Positions
                        </p>
                        <p className="text-xl sm:text-2xl lg:text-3xl font-bold text-white">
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
            <Card className="border shadow-sm p-4 sm:p-6">
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 sm:gap-4 lg:gap-6">
                {/* Search */}
                <div className="relative col-span-1 sm:col-span-2 lg:col-span-2">
                  <div className="flex items-center mb-1 sm:mb-2">
                    <Search className="w-4 h-4 sm:w-5 sm:h-5 text-gray-500 mr-1 sm:mr-2 flex-shrink-0" />
                    <label className="text-xs sm:text-sm text-gray-600">
                      Search Candidates
                    </label>
                  </div>
                  <input
                    type="text"
                    placeholder="Search by name, position or email..."
                    className="pl-8 sm:pl-10 block w-full rounded-lg border border-gray-300 p-2 sm:p-2.5 lg:p-3 text-sm sm:text-base focus:ring-2 focus:ring-blue-200 focus:border-blue-500"
                    value={searchTerm}
                    onChange={(e) => setSearchTerm(e.target.value)}
                  />
                </div>

                {/* Score Filter */}
                <div>
                  <div className="flex items-center mb-1 sm:mb-2">
                    <SlidersHorizontal className="w-4 h-4 sm:w-5 sm:h-5 text-gray-500 mr-1 sm:mr-2 flex-shrink-0" />
                    <label className="text-xs sm:text-sm text-gray-600">
                      Score Range
                    </label>
                  </div>
                  <label htmlFor="scoreFilter" className="sr-only">
                    Score Range
                  </label>
                  <select
                    id="scoreFilter"
                    className="block w-full rounded-lg border border-gray-300 p-2 sm:p-2.5 lg:p-3 text-sm sm:text-base focus:ring-2 focus:ring-blue-200 focus:border-blue-500"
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
                  <div className="flex items-center mb-1 sm:mb-2">
                    <Briefcase className="w-4 h-4 sm:w-5 sm:h-5 text-gray-500 mr-1 sm:mr-2 flex-shrink-0" />
                    <label className="text-xs sm:text-sm text-gray-600">
                      Position
                    </label>
                  </div>
                  <label htmlFor="positionFilter" className="sr-only">
                    Position
                  </label>
                  <select
                    id="positionFilter"
                    className="block w-full rounded-lg border border-gray-300 p-2 sm:p-2.5 lg:p-3 text-sm sm:text-base focus:ring-2 focus:ring-blue-200 focus:border-blue-500"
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
                  <div className="flex items-center mb-1 sm:mb-2">
                    <Filter className="w-4 h-4 sm:w-5 sm:h-5 text-gray-500 mr-1 sm:mr-2 flex-shrink-0" />
                    <label className="text-xs sm:text-sm text-gray-600">
                      Sort By
                    </label>
                  </div>
                  <div className="flex">
                    <label htmlFor="sortBy" className="sr-only">
                      Sort By
                    </label>
                    <select
                      id="sortBy"
                      className="block w-full rounded-lg border border-gray-300 p-2 sm:p-2.5 lg:p-3 text-sm sm:text-base focus:ring-2 focus:ring-blue-200 focus:border-blue-500"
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
              <div className="flex flex-col justify-center items-center h-48 sm:h-64 lg:h-72 px-4">
                <motion.div
                  animate={{ rotate: 360 }}
                  transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                  className="mb-4"
                >
                  <Loader2 className="h-10 w-10 sm:h-12 sm:w-12 lg:h-14 lg:w-14 text-blue-600" />
                </motion.div>
                <p className="text-sm sm:text-base lg:text-lg text-gray-600 text-center max-w-md">
                  Loading candidate assessment results...
                </p>
              </div>
            ) : error ? (
              <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="bg-gradient-to-r from-red-50 to-pink-50 border border-red-200 rounded-2xl p-6 sm:p-8 lg:p-10 text-center shadow-lg mx-4 sm:mx-0"
              >
                <div className="w-12 h-12 sm:w-16 sm:h-16 lg:w-20 lg:h-20 bg-red-100 rounded-full flex items-center justify-center mx-auto mb-4">
                  <Zap className="h-6 w-6 sm:h-8 sm:w-8 lg:h-10 lg:w-10 text-red-500" />
                </div>
                <p className="text-red-700 font-semibold mb-2 text-base sm:text-lg lg:text-xl">
                  Error loading results
                </p>
                <p className="text-red-600 mb-6 text-sm sm:text-base lg:text-lg px-4 max-w-md mx-auto">
                  {error}
                </p>
                <button
                  onClick={() => window.location.reload()}
                  className="bg-gradient-to-r from-red-500 to-red-600 hover:from-red-600 hover:to-red-700 text-white px-6 sm:px-8 py-3 sm:py-4 rounded-xl font-medium transition-all duration-200 shadow-lg hover:shadow-xl text-sm sm:text-base lg:text-lg"
                >
                  Try Again
                </button>
              </motion.div>
            ) : results.length === 0 ? (
              <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="bg-gradient-to-r from-white to-blue-50/50 rounded-2xl shadow-lg p-8 sm:p-12 lg:p-16 text-center border border-blue-100 mx-4 sm:mx-0"
              >
                <div className="w-16 h-16 sm:w-20 sm:h-20 lg:w-24 lg:h-24 bg-blue-100 rounded-full flex items-center justify-center mx-auto mb-6">
                  <Award className="h-8 w-8 sm:h-10 sm:w-10 lg:h-12 lg:w-12 text-blue-500" />
                </div>
                <h3 className="text-lg sm:text-xl lg:text-2xl font-semibold text-slate-800 mb-3">
                  No interview results yet
                </h3>
                <p className="text-slate-600 mb-8 max-w-lg mx-auto text-sm sm:text-base lg:text-lg px-4">
                  Complete your first interview to see your performance
                  analytics and detailed feedback.
                </p>
                <button
                  onClick={() => navigate("/jobs")}
                  className="bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-700 hover:to-indigo-700 text-white px-6 sm:px-8 lg:px-10 py-3 sm:py-4 lg:py-5 rounded-xl font-medium transition-all duration-200 shadow-lg hover:shadow-xl text-sm sm:text-base lg:text-lg"
                >
                  Browse Available Jobs
                </button>
              </motion.div>
            ) : (
              <div className="space-y-6 sm:space-y-8 lg:space-y-10">
                {results.map((r, index) => (
                  <motion.div
                    key={r.interview_id}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.5, delay: index * 0.1 }}
                    className="bg-white rounded-2xl shadow-lg hover:shadow-xl transition-all duration-300 border border-slate-200/50 overflow-hidden mx-4 sm:mx-0"
                  >
                    {/* Header Section */}
                    <div className="bg-gradient-to-r from-slate-50 to-blue-50/30 p-4 sm:p-6 lg:p-8 border-b border-slate-100">
                      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between">
                        <div className="flex items-start space-x-3 sm:space-x-4 lg:space-x-6">
                          <div className="w-10 h-10 sm:w-12 sm:h-12 lg:w-14 lg:h-14 bg-gradient-to-r from-blue-500 to-indigo-500 rounded-xl flex items-center justify-center shadow-lg flex-shrink-0">
                            <Briefcase className="h-5 w-5 sm:h-6 sm:w-6 lg:h-7 lg:w-7 text-white" />
                          </div>
                          <div className="min-w-0 flex-1">
                            <h2 className="text-lg sm:text-xl lg:text-2xl font-bold text-slate-800 mb-1 truncate">
                              {r.user_name}
                            </h2>
                            <p className="text-slate-600 font-medium text-sm sm:text-base lg:text-lg truncate">
                              {r.job_title}
                            </p>
                          </div>
                        </div>

                        {/* Overall Score Badge */}
                        <div className="mt-4 lg:mt-0 flex justify-center lg:justify-end">
                          <div
                            className={`${getScoreBadgeColor(
                              r.final_combined_score
                            )} rounded-2xl p-3 sm:p-4 lg:p-5 text-white text-center shadow-lg w-full sm:w-auto min-w-0`}
                          >
                            <div className="flex items-center justify-center space-x-2 mb-1">
                              <Zap className="h-4 w-4 sm:h-5 sm:w-5 lg:h-6 lg:w-6 flex-shrink-0" />
                              <span className="text-xs sm:text-sm lg:text-base font-medium opacity-90 truncate">
                                Overall Score
                              </span>
                            </div>
                            <div className="text-xl sm:text-2xl lg:text-3xl font-bold">
                              {r.final_combined_score.toFixed(1)}/10
                            </div>
                          </div>
                        </div>
                      </div>
                    </div>

                    {/* Score Breakdown */}
                    <div className="p-4 sm:p-6 lg:p-8">
                      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 sm:gap-4 lg:gap-6 mb-6 lg:mb-8">
                        <div
                          className={`${getScoreColor(
                            r.avg_content_score
                          )} rounded-xl p-3 sm:p-4 lg:p-5 text-center transition-all duration-200 hover:scale-105 min-w-0`}
                        >
                          <div className="flex items-center justify-center mb-2">
                            <div className="flex-shrink-0">
                              {getPerformanceIcon(r.avg_content_score)}
                            </div>
                            <span className="ml-2 text-xs sm:text-sm lg:text-base font-semibold truncate">
                              Content
                            </span>
                          </div>
                          <div className="text-xl sm:text-2xl lg:text-3xl font-bold">
                            {r.avg_content_score.toFixed(1)}/10
                          </div>
                        </div>

                        <div
                          className={`${getScoreColor(
                            r.avg_voice_score
                          )} rounded-xl p-3 sm:p-4 lg:p-5 text-center transition-all duration-200 hover:scale-105 min-w-0`}
                        >
                          <div className="flex items-center justify-center mb-2">
                            <div className="flex-shrink-0">
                              {getPerformanceIcon(r.avg_voice_score)}
                            </div>
                            <span className="ml-2 text-xs sm:text-sm lg:text-base font-semibold truncate">
                              Audio
                            </span>
                          </div>
                          <div className="text-xl sm:text-2xl lg:text-3xl font-bold">
                            {r.avg_voice_score.toFixed(1)}/10
                          </div>
                        </div>

                        <div
                          className={`${getScoreColor(
                            r.avg_facial_score
                          )} rounded-xl p-3 sm:p-4 lg:p-5 text-center transition-all duration-200 hover:scale-105 min-w-0`}
                        >
                          <div className="flex items-center justify-center mb-2">
                            <div className="flex-shrink-0">
                              {getPerformanceIcon(r.avg_facial_score)}
                            </div>
                            <span className="ml-2 text-xs sm:text-sm lg:text-base font-semibold truncate">
                              Facial
                            </span>
                          </div>
                          <div className="text-xl sm:text-2xl lg:text-3xl font-bold">
                            {r.avg_facial_score.toFixed(1)}/10
                          </div>
                        </div>
                      </div>

                      {/* Question Breakdown */}
                      <div className="bg-slate-50/50 rounded-xl p-4 sm:p-5 lg:p-6">
                        <h3 className="text-base sm:text-lg lg:text-xl font-semibold text-slate-800 mb-4 lg:mb-6 flex items-center">
                          <Award className="h-4 w-4 sm:h-5 sm:w-5 lg:h-6 lg:w-6 text-slate-600 mr-2 flex-shrink-0" />
                          <span className="truncate">
                            Question-by-Question Analysis
                          </span>
                        </h3>
                        <div className="space-y-3 lg:space-y-4 max-h-48 lg:max-h-56 overflow-y-auto pr-2">
                          {r.question_results.map((q) => (
                            <div
                              key={q.order}
                              className="bg-white rounded-lg p-3 sm:p-4 lg:p-5 border border-slate-200/50 hover:border-slate-300 transition-all duration-200"
                            >
                              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 lg:gap-4">
                                <div className="flex-1 min-w-0">
                                  <div className="flex items-start space-x-2 sm:space-x-3 lg:space-x-4">
                                    <span className="inline-flex items-center justify-center w-5 h-5 sm:w-6 sm:h-6 lg:w-7 lg:h-7 bg-blue-100 text-blue-700 text-xs sm:text-sm font-bold rounded-full flex-shrink-0">
                                      {q.order + 1}
                                    </span>
                                    <span className="text-xs sm:text-sm lg:text-base text-slate-700 font-medium leading-relaxed break-words">
                                      {q.question.length > 80
                                        ? `${q.question.substring(0, 80)}...`
                                        : q.question}
                                    </span>
                                  </div>
                                </div>
                                <div className="flex flex-wrap gap-1 sm:gap-2 lg:gap-3 text-xs sm:text-sm lg:text-base flex-shrink-0">
                                  <div
                                    className={`${getScoreColor(
                                      q.content_score
                                    )} px-2 sm:px-3 lg:px-4 py-1 lg:py-2 rounded-lg font-medium whitespace-nowrap`}
                                  >
                                    C: {q.content_score.toFixed(1)}
                                  </div>
                                  <div
                                    className={`${getScoreColor(
                                      q.audio_score
                                    )} px-2 sm:px-3 lg:px-4 py-1 lg:py-2 rounded-lg font-medium whitespace-nowrap`}
                                  >
                                    A: {q.audio_score.toFixed(1)}
                                  </div>
                                  <div
                                    className={`${getScoreColor(
                                      q.video_score
                                    )} px-2 sm:px-3 lg:px-4 py-1 lg:py-2 rounded-lg font-medium whitespace-nowrap`}
                                  >
                                    F: {q.video_score.toFixed(1)}
                                  </div>
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                      </div>

                      {/* Footer */}
                      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between mt-6 lg:mt-8 pt-4 lg:pt-6 border-t border-slate-100 space-y-3 sm:space-y-0">
                        <div className="flex items-center text-slate-500 min-w-0">
                          <Calendar className="h-4 w-4 sm:h-5 sm:w-5 mr-2 flex-shrink-0" />
                          <span className="text-xs sm:text-sm lg:text-base font-medium truncate">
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
                        <div className="flex items-center justify-center sm:justify-end space-x-2 lg:space-x-3 flex-shrink-0">
                          {r.final_combined_score >= 8 && (
                            <div className="flex items-center text-emerald-600 bg-emerald-50 px-3 sm:px-4 lg:px-5 py-1 lg:py-2 rounded-full text-xs sm:text-sm lg:text-base font-medium">
                              <Trophy className="h-3 w-3 sm:h-4 sm:w-4 lg:h-5 lg:w-5 mr-1 flex-shrink-0" />
                              <span className="truncate">Excellent</span>
                            </div>
                          )}
                          {r.final_combined_score >= 6 &&
                            r.final_combined_score < 8 && (
                              <div className="flex items-center text-amber-600 bg-amber-50 px-3 sm:px-4 lg:px-5 py-1 lg:py-2 rounded-full text-xs sm:text-sm lg:text-base font-medium">
                                <Star className="h-3 w-3 sm:h-4 sm:w-4 lg:h-5 lg:w-5 mr-1 flex-shrink-0" />
                                <span className="truncate">Good</span>
                              </div>
                            )}
                          {r.final_combined_score < 6 && (
                            <div className="flex items-center text-blue-600 bg-blue-50 px-3 sm:px-4 lg:px-5 py-1 lg:py-2 rounded-full text-xs sm:text-sm lg:text-base font-medium">
                              <TrendingUp className="h-3 w-3 sm:h-4 sm:w-4 lg:h-5 lg:w-5 mr-1 flex-shrink-0" />
                              <span className="truncate">Improving</span>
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
